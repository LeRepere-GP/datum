"""Tests de la note de calcul PDF (moteur/commun/note_de_calcul, issue #50)."""

import dataclasses
import io
import re

import pytest
from pypdf import PdfReader

from moteur.commun.note_de_calcul import (
    Apparence,
    EnTete,
    donnees_de_la_note,
    formater_nombre,
    formater_valeur,
    nom_du_pdf,
    produire_pdf,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances import (
    art_6_5_3_resistance_au_moment_de_flexion as art_6_5_3,
    art_6_5_4_resistance_au_cisaillement as art_6_5_4,
    art_6_5_5_resistance_a_la_compression_parallele_au_fil as art_6_5_5,
)

ENTETE = EnTete("Client", "Projet", "Adresse", "2026-001", "2026-11-19", "Ingénieur", "000000")


def flexion(M_f=4.0):
    # 38 x 235 mm, f_b = 11.8 MPa, K_Zb = 1.1 : M_r = 4 085 877 N·mm (test de 6.5.3)
    return art_6_5_3.verifier_flexion(
        38, 235, 11.8, K_Zb=1.1, support_lateral_aux_appuis=True, rive_comprimee_maintenue=True,
        M_f=M_f,
    )


def test_formater_nombre():
    assert formater_nombre(4085877.0) == "4085877"  # >= 1000 : entier
    assert formater_nombre(349758.333) == "349758"
    assert formater_nombre(11.8) == "11.80"  # 10 à 1000 : 2 décimales, point décimal
    assert formater_nombre(1.1) == "1.1"  # < 10 : 4 chiffres significatifs
    assert formater_nombre(0.794512) == "0.7945"


def test_formater_valeur_deux_unites():
    assert formater_valeur(38, "mm", "dimension") == "38 mm (1.50 po)"  # 38 mm / 25.4 mm/po
    assert formater_valeur(11.8, "MPa") == "11.80 MPa"
    assert formater_valeur("S-P-F") == "S-P-F"


def test_donnees_de_la_note():
    note = donnees_de_la_note([("Solive S-1", flexion())], ENTETE)
    assert note["entete"]["norme"] == "CSA O86:19"
    assert note["entete"]["client"] == "Client"
    r = note["resultats"][0]
    assert (r["titre"], r["element"], r["article"]) == ("Résistance au moment de flexion", "Solive S-1", "6.5.3")
    assert r["donnees"][0]["valeur"] == "38 mm (1.50 po)"  # b
    assert r["etapes"][-1]["symbole"] == "M_r"
    assert r["etapes"][-1]["resultat"] == "4090000 N·mm"  # 4 085 877 N·mm, 3 chiffres significatifs
    v = r["verification"]
    # 4.0 kN·m / 4.086 kN·m = 97.90 %
    assert v["ratio"] == "97.90 %"
    assert v["respecte"] is True
    assert v["charge"].startswith("4.00 kN·m (")  # 3 chiffres significatifs


def test_verification_absente():
    note = donnees_de_la_note([("Solive S-1", flexion(M_f=None))], ENTETE)
    assert note["resultats"][0]["verification"] is None


def test_produire_pdf():
    entaille = art_6_5_4.verifier_cisaillement_par_fissuration(38, 235, 20, 100, V_f=7.5)
    pdf = produire_pdf([("Solive S-1", flexion()), ("Solive S-1", entaille)], ENTETE)
    assert pdf.startswith(b"%PDF")
    assert len(pdf) > 10_000  # octets


def test_produire_pdf_sans_verification():
    with pytest.raises(ValueError, match="Aucune vérification"):
        produire_pdf([], ENTETE)


def test_calcul_sur_une_ligne():
    from moteur.commun.note_de_calcul import calcul_en_latex

    assert calcul_en_latex("S = b d^2 / 6", "38 \\times 235^2 / 6") == "S = b d^2 / 6 = 38 \\times 235^2 / 6"


def test_calcul_long_sur_plusieurs_lignes():
    from moteur.commun.note_de_calcul import LONGUEUR_UNE_LIGNE, calcul_en_latex

    formule = "K_N = " + "x" * LONGUEUR_UNE_LIGNE
    calcul = calcul_en_latex(formule, "1.86")
    # Égalités alignées : K_N &= ... \\ &= 1.86
    assert calcul.startswith("\\begin{aligned} K_N &= ")
    assert calcul.endswith(" \\\\ &= 1.86 \\end{aligned}")


def test_apparence_par_defaut_et_personnalisee():
    from moteur.commun.note_de_calcul import Apparence

    defaut = donnees_de_la_note([("S-1", flexion())], ENTETE)["apparence"]
    assert defaut == {
        "logo": None,
        "principale": "#233614",
        "accent": "#9E5A00",
        "police_titres": None,
        "police_texte": None,
    }
    logo = bytes([137, 80, 78, 71])  # début d'un fichier PNG
    perso = donnees_de_la_note(
        [("S-1", flexion())], ENTETE, Apparence(logo, "#003366", "#CC0000")
    )["apparence"]
    assert perso == {
        "logo": [137, 80, 78, 71],
        "principale": "#003366",
        "accent": "#CC0000",
        "police_titres": None,
        "police_texte": None,
    }


def test_produire_pdf_couleurs_personnalisees():
    from moteur.commun.note_de_calcul import Apparence

    pdf = produire_pdf([("S-1", flexion())], ENTETE, Apparence(principale="#003366", accent="#CC0000"))
    assert pdf.startswith(b"%PDF")


def test_sources_des_donnees():
    # Références à la norme dans le tableau des données (revue de la PR #55)
    r = art_6_5_3.verifier_flexion(
        38, 235, 11.8, support_lateral_aux_appuis=True, rive_comprimee_maintenue=True,
        source_resistances="Tableau 6.4",
    )
    sources = {d.symbole: d.source for d in r.donnees}
    assert sources["f_b"] == "Tableau 6.4"
    assert sources["K_D"] == "Tableau 5.1"
    assert sources["K_{Sb}"] == "Tableau 6.10"
    assert sources["K_T"] == "Tableau 6.11"
    assert sources["K_H"] == "Tableau 6.12"
    assert sources["K_{Zb}"] == "Tableau 6.13"


def test_ratio_une_seule_fois():
    v = donnees_de_la_note([("S-1", flexion())], ENTETE)["resultats"][0]["verification"]
    assert v["ratio"] == "97.90 %"
    assert v["message"] == "État limite respecté"  # sans répéter le ratio
    depasse = donnees_de_la_note([("S-1", flexion(M_f=5.0))], ENTETE)["resultats"][0]["verification"]
    assert depasse["message"] == "État limite dépassé"  # 5.0 kN·m / 4.086 kN·m = 122.37 %


def test_meme_nombre_de_chiffres_significatifs_dans_les_calculs():
    from moteur.commun.note_de_calcul import formater_resultat

    # 11.8 MPa x 145.04 psi/MPa = 1711.4 psi -> 1710 psi (3 chiffres significatifs)
    assert formater_resultat(11.8, "MPa", "contrainte") == "11.8 MPa (1710 psi)"
    assert formater_resultat(0.794512) == "0.795"
    r = donnees_de_la_note([("S-1", flexion())], ENTETE)["resultats"][0]
    # Substitution de M_r : chaque valeur avec 3 chiffres significatifs (349 758 mm³ -> 350000)
    assert r"0.9 \times 11.8 \times 350000 \times 1.10 \times 1.00" in r["etapes"][-1]["calcul"]


def test_avertissement_en_test_dans_la_note():
    note = donnees_de_la_note([("S-1", flexion(), True), ("S-1", flexion())], ENTETE)
    assert [r["en_test"] for r in note["resultats"]] == [True, False]
    assert produire_pdf([("S-1", flexion(), True)], ENTETE).startswith(b"%PDF")


def test_produire_pdf_polices_absentes(tmp_path):
    # Polices introuvables (dossier vide) : Typst prend la police par défaut, sans erreur
    from moteur.commun.note_de_calcul import Apparence

    ap = Apparence(police_titres="Rift", police_texte="DIN 2014", dossier_polices=tmp_path)
    assert produire_pdf([("S-1", flexion())], ENTETE, ap).startswith(b"%PDF")


@pytest.mark.parametrize(
    ("titre", "date", "dossier", "attendu"),
    [
        ("2x6", "2026-11-20", "LR-26-012", "20261120_LR-26-012_2x6.pdf"),
        ("3-2x10", "2026-11-20", "LR-26-012", "20261120_LR-26-012_3-2x10.pdf"),
        # espaces du titre -> « _ », caractères interdits -> « - », sans répétitions
        ("Poutre P-1 : 3-2x10", "2026-11-20", "LR-26-012", "20261120_LR-26-012_Poutre_P-1-3-2x10.pdf"),
        ('a/b\\c*?"<>|d', "2026-11-20", "", "20261120_a-b-c-d.pdf"),
        ("  Solive   S-1  ", "2026-11-20", " LR 26/012 ", "20261120_LR-26-012_Solive_S-1.pdf"),
        ("3.5x11.25 brut", "2026-01-05", "LR-26-001", "20260105_LR-26-001_3.5x11.25_brut.pdf"),
        # parties vides omises, avec leur « _ »
        ("Poutre  P-1 / S-2", "2026-11-20", "", "20261120_Poutre_P-1-S-2.pdf"),
        ("2x6", "2026-11-20", "", "20261120_2x6.pdf"),
        ("", "2026-11-20", "LR-26-012", "20261120_LR-26-012.pdf"),
        ("2x6", "", "", "2x6.pdf"),
        ("", "", "", "note_de_calcul.pdf"),
        (" / ", "", " ", "note_de_calcul.pdf"),
    ],
)
def test_nom_du_pdf(titre, date, dossier, attendu):
    # datum-retours #4 : AAAAMMJJ_NUMERO-AA-XXX_titre.pdf
    assert nom_du_pdf(titre, date, dossier) == attendu


def test_commentaires():
    # datum-retours #3 : commentaires sur la première page, sans espaces inutiles autour
    assert donnees_de_la_note([("2x6", flexion())], ENTETE)["commentaires"] == ""
    note = donnees_de_la_note([("2x6", flexion())], ENTETE, commentaires="  Ligne 1\nLigne 2 \n")
    assert note["commentaires"] == "Ligne 1\nLigne 2"


def test_produire_pdf_avec_commentaires():
    sans = produire_pdf([("2x6", flexion())], ENTETE)
    avec = produire_pdf([("2x6", flexion())], ENTETE, commentaires="Vérifier l'appui.\nVoir plan S-2.")
    assert avec.startswith(b"%PDF") and len(avec) > len(sans)
    # sur la première page, à côté de la vérification : pas de page de plus
    pages = re.compile(rb"/Type\s*/Page(?!s)")
    assert len(pages.findall(avec)) == len(pages.findall(sans)) == 1


def test_commentaire_par_calcul():
    """datum-retours #21 : un commentaire par calcul, 4e élément facultatif du tuple."""
    # Sans 4e élément (anciens appels) : aucun commentaire et « en test » reste lu
    note = donnees_de_la_note([("2x6", flexion()), ("2x6", flexion(), True)], ENTETE)
    assert [r["commentaire"] for r in note["resultats"]] == ["", ""]
    assert [r["en_test"] for r in note["resultats"]] == [False, True]
    # Avec commentaire : espaces autour retirés, lignes conservées ; None compte comme aucun
    note = donnees_de_la_note(
        [("2x6", flexion(), False, "  Appui sur poutre P-2.\nVoir détail 3 \n"), ("2x6", flexion(), True, None)],
        ENTETE,
    )
    assert note["resultats"][0]["commentaire"] == "Appui sur poutre P-2.\nVoir détail 3"
    assert note["resultats"][0]["en_test"] is False
    assert note["resultats"][1]["commentaire"] == ""
    assert note["resultats"][1]["en_test"] is True
    # Le commentaire n'entre pas dans les commentaires généraux
    assert note["commentaires"] == ""


def test_produire_pdf_avec_commentaire_par_calcul():
    pages = re.compile(rb"/Type\s*/Page(?!s)")
    sans = produire_pdf([("2x6", flexion())], ENTETE)
    # Commentaire du calcul seul : en bas de la page de la vérification, pas de page de plus
    avec = produire_pdf([("2x6", flexion(), False, "Appui sur poutre P-2.")], ENTETE)
    assert avec.startswith(b"%PDF") and len(avec) > len(sans)
    assert len(pages.findall(avec)) == 1
    # Commentaires généraux et commentaire du calcul sur la même page (une seule vérification)
    les_deux = produire_pdf(
        [("2x6", flexion(), False, "Appui sur poutre P-2.")], ENTETE, commentaires="Voir plan S-2."
    )
    assert len(les_deux) > len(avec) and len(pages.findall(les_deux)) == 1
    # Deux vérifications : page résumé + 2 pages ; le commentaire va sur la page de son calcul
    deux = produire_pdf(
        [("2x6", flexion(), False, "Appui sur poutre P-2."), ("2x6", flexion(M_f=3.0), True, "")],
        ENTETE,
        commentaires="Voir plan S-2.",
    )
    assert len(pages.findall(deux)) == 3
    # Commentaire vide ou sans calcul vérifié (charge pondérée absente) : le PDF se produit
    assert produire_pdf([("2x6", flexion(M_f=None), False, "Note")], ENTETE).startswith(b"%PDF")


def test_figure_schematique_dans_la_note():
    """Issue #62 : la figure de 6.5.6.2 est dans les données de la note et le PDF se produit."""
    from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances import (
        art_6_5_6_resistance_a_la_compression_perpendiculaire_au_fil as art_6_5_6,
    )

    r = art_6_5_6.verifier_compression_perpendiculaire_au_fil(
        b=38, d=184, L_b=89, f_cp=5.3, R_f=12  # mm ; MPa ; kN
    )
    note = donnees_de_la_note([("2x8", r)], EnTete(), Apparence(principale="#112233"))
    assert note["resultats"][0]["figure_svg"].startswith("<svg")
    # Éléments et appuis en noir pour tous les comptes (issue #211)
    assert "#000000" in note["resultats"][0]["figure_svg"]
    assert "#112233" not in note["resultats"][0]["figure_svg"]
    assert produire_pdf([("2x8", r)], EnTete()).startswith(b"%PDF")


def test_icone_a_cote_du_titre():
    """Issue #89 : l'icône de la vérification est dans les données de la note : traits noirs, accent du compte."""
    note = donnees_de_la_note(
        [("2x10", flexion())], EnTete(), Apparence(principale="#112233", accent="#AA5500")
    )
    svg = note["resultats"][0]["icone_svg"]
    assert svg.lstrip().startswith("<svg") and "#000000" in svg and "#AA5500" in svg
    assert "#112233" not in svg
    assert produire_pdf([("2x10", flexion())], ENTETE).startswith(b"%PDF")


def test_verification_sans_icone():
    r = flexion()
    r.article = "6.5.10"  # cisaillement de torsion : pas d'icône (6.5.7 en a une, issue #122)
    assert donnees_de_la_note([("2x10", r)], EnTete())["resultats"][0]["icone_svg"] is None
    assert produire_pdf([("2x10", r)], ENTETE).startswith(b"%PDF")


def test_verification_avec_motif_sans_ratio():
    # 6.5.9 (issue #124, décision 4) : P_f >= P_E -> non conforme, sans ratio, avec le motif.
    # 2x6 selon l'axe faible, L = 3000 mm : P_E = 4563.2 N < P_f = 10 kN.
    from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances import (
        art_6_5_9_resistance_a_la_flexion_et_a_la_charge_axiale_combinees as art_6_5_9,
    )

    r = art_6_5_9.verifier_flexion_et_compression(38, 140, art_6_5_9.AXE_FAIBLE, 3000, 1, 6500, 10, 60_000, 0.5,
                                                  3_000_000)
    # Deux vérifications : la page résumé est produite (à partir de 2 vérifications, PR #93)
    note = donnees_de_la_note([("Poteau P-1", r), ("Poteau P-1", flexion())], ENTETE)
    v = note["resultats"][0]["verification"]
    assert v["ratio"] == "—"  # ratio infini : pas de « inf % »
    assert v["respecte"] is False
    assert "flambe dans le plan du moment" in v["message"]
    ligne = note["resume"][0]
    assert ligne["ratio"] == "—"
    assert ligne["gouverne"]  # ratio infini : c'est la vérification qui gouverne
    produire_pdf([("Poteau P-1", r)], ENTETE)  # le PDF se produit sans erreur


def test_produire_pdf_flexion_et_charge_axiale():
    """6.5.9 (issue #124) : équation d'interaction sans symbole ni unité, motif P_f >= P_E et A.6.5.9."""
    from moteur.normes.csa_o86_19.annexe_A_renseignements_supplementaires_et_autres_methodes.art_A_6_bois_de_sciage.art_A_6_5_9_flexion_et_compression_combinees import (  # noqa: E501
        verifier_flexion_et_compression_detaillee,
    )
    from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances.art_6_5_9_resistance_a_la_flexion_et_a_la_charge_axiale_combinees import (  # noqa: E501
        verifier_flexion_et_compression,
        verifier_flexion_et_traction,
    )

    # 2x6 (38 mm x 140 mm), L = 3000 mm, K_e = 1, E_05 = 6500 MPa ; P_f = 5 kN, P_r = 50 000 N,
    # M_f = 1 kN·m, M_r = 1 845 614 N·mm
    commun = dict(b=38, d=140, axe="fort", L=3000, K_e=1, E_05=6500, P_r=50_000, M_f=1.0, M_r=1_845_614)
    traces = [
        ("Poteau C-1", verifier_flexion_et_compression(P_f=5.0, **commun)),
        ("Poteau C-1", verifier_flexion_et_compression_detaillee(P_f=5.0, Delta_L=10, **commun)),
        # P_f = 70 kN >= P_E = 61.9 kN : non conforme avec un motif, sans ratio
        ("Poteau C-2", verifier_flexion_et_compression(P_f=70.0, **commun)),
        ("Tirant T-1", verifier_flexion_et_traction(T_f=10.0, T_r=34_234.2, M_f=1.0, M_r=1_845_614)),
    ]
    assert produire_pdf(traces, ENTETE).startswith(b"%PDF")


def test_longue_formule_sans_symbole_sur_deux_lignes():
    """datum-retours #33 : sans symbole (pas de « = »), une longue formule est coupée elle aussi."""
    from moteur.commun.note_de_calcul import LONGUEUR_UNE_LIGNE, calcul_en_latex

    formule = "x" * LONGUEUR_UNE_LIGNE
    assert calcul_en_latex(formule, "1 + 2") == rf"\begin{{aligned}} & {formule} \\ &= 1 + 2 \end{{aligned}}"
    assert calcul_en_latex("3 d_F", "3 x 4") == "3 d_F = 3 x 4"  # courte : une seule ligne


def test_petite_dimension_et_nombre_entier():
    """
    datum-retours #33 : le diamètre d'un clou n'est pas arrondi au mm (3.66 mm / 25.4 = 0.1441 po) et un
    nombre compté s'écrit sans décimales. Une dimension courante garde son format.
    """
    from moteur.commun.note_de_calcul import formater_resultat, formater_valeur

    assert formater_valeur(3.66, "mm", "dimension") == "3.66 mm (0.144 po)"
    assert formater_valeur(38, "mm", "dimension") == "38 mm (1.50 po)"
    assert formater_resultat(3) == "3"
    assert formater_resultat(1.0) == "1.00"


def test_nombre_entier_sans_decimales():
    """Un nombre de clous reste entier dans la note : « 11 », pas « 11.00 »."""
    assert formater_nombre(11) == "11"
    assert formater_nombre(11.0) == "11.00"


# --- Calcul sur plusieurs pages : résultat seulement sur la dernière (demande de Gabriel, 2 janv. 2027) ---


def compression_composee(nombre_d_etapes=None, avec_notes=True, P_f=40.0):
    """
    2-2x6 cloués en compression (6.5.5.4), le calcul de la demande de Gabriel : étapes et notes sur 2 pages.
    nombre_d_etapes : garde seulement ce nombre d'étapes, répétées au besoin (mise en page seulement).
    """
    r = art_6_5_5.verifier_compression_parallele_element_compose(
        largeur_d_un_pli=38, nombre_de_plis=2, d=140, L=2438, L_selon_b=1500, L_selon_d=2438,
        f_c=11.5, E_05=6500, assemblage=art_6_5_5.CLOUS, P_f=P_f,
    )
    etapes = r.etapes if nombre_d_etapes is None else (r.etapes * 5)[:nombre_d_etapes]
    return dataclasses.replace(r, etapes=etapes, notes=r.notes if avec_notes else [])


def textes_des_pages(resultats, commentaires=""):
    """Texte de chaque page de la note PDF."""
    pdf = produire_pdf(resultats, ENTETE, commentaires=commentaires)
    return [page.extract_text() for page in PdfReader(io.BytesIO(pdf)).pages]


def resultats_par_page(pages):
    """Nombre d'encadrés « Vérification (article) » sur chaque page."""
    return [page.count("Vérification (") for page in pages]


def test_resultat_sur_la_derniere_page_du_calcul():
    pages = textes_des_pages([("2-2x6", compression_composee())])
    assert resultats_par_page(pages) == [0, 1]
    assert "Résistance pondérée (plus petite des deux)" in pages[1]  # dernière étape : P_r
    # La case des initiales et du sceau reste sur chaque page
    assert all("Initiales et sceau" in page for page in pages)


def test_chaque_calcul_garde_son_resultat_sur_sa_derniere_page():
    compose = compression_composee()
    pages = textes_des_pages([("A", flexion()), ("B", compose), ("C", flexion()), ("D", compose)])
    # Page résumé, flexion (1 page), compression (2 pages), flexion (1 page), compression (2 pages)
    assert resultats_par_page(pages) == [0, 1, 0, 1, 1, 0, 1]


@pytest.mark.parametrize("avec_notes", [True, False])
@pytest.mark.parametrize("nombre_d_etapes", [0, 1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 26, 27, 28, 29, 30, 50])
def test_resultat_une_seule_fois_et_jamais_seul(nombre_d_etapes, avec_notes):
    """Peu importe où le calcul s'arrête dans la page, le résultat suit la dernière étape ou la dernière note."""
    r = compression_composee(nombre_d_etapes, avec_notes)
    pages = textes_des_pages([("2-2x6", r)])
    assert resultats_par_page(pages) == [0] * (len(pages) - 1) + [1]
    # Rien n'est perdu ni répété : autant d'étapes et de notes imprimées que dans la trace (la première étape
    # revient à chaque répétition du calcul)
    if r.etapes:
        description = r.etapes[0].description
        attendu = sum(e.description == description for e in r.etapes)
        assert sum(page.count(description) for page in pages) == attendu
    assert sum(page.count("•") for page in pages) == len(r.notes)
    # Dernière page d'un calcul de plusieurs pages : au moins une étape ou une note avec le résultat
    if len(pages) > 1:
        assert "•" in pages[-1] or any(e.description in pages[-1] for e in r.etapes)


def test_commentaires_a_cote_du_resultat():
    """Les commentaires suivent le résultat ; très longs, ils ne le séparent pas de la fin de la note."""
    pages = textes_des_pages([("2-2x6", compression_composee(), False, "Voir détail 3.")], "Voir plan S-2.")
    assert ["Voir détail 3." in page for page in pages] == [False, True]
    assert ["Voir plan S-2." in page for page in pages] == [False, True]
    pages = textes_des_pages([("2-2x6", compression_composee())], "Ligne\n" * 45)
    assert resultats_par_page(pages) == [0] * (len(pages) - 1) + [1]


def test_sans_charge_aucun_resultat():
    # Charge pondérée absente : aucune vérification, le calcul est quand même imprimé au complet
    pages = textes_des_pages([("2-2x6", compression_composee(P_f=None))])
    assert resultats_par_page(pages) == [0, 0]
    assert "Résistance pondérée (plus petite des deux)" in pages[1]


@pytest.mark.parametrize("nombre_de_lignes, en_test", [(34, False), (32, True)])
def test_resultat_suit_les_etapes_quand_la_premiere_page_est_pleine(nombre_de_lignes, en_test):
    """Long commentaire : aucune étape n'entre avec le résultat sur la première page (revue de la PR #244)."""
    commentaire = "\n".join(["Ligne"] * nombre_de_lignes)
    pages = textes_des_pages([("2x10", flexion(), en_test, commentaire)])
    assert resultats_par_page(pages) == [0] * (len(pages) - 1) + [1]


def test_calcul_qui_remplit_presque_la_page_reste_sur_une_page():
    """Un calcul qui entre tout juste avec son résultat n'est pas coupé en deux (revue de la PR #244)."""
    assert len(textes_des_pages([("2x10", flexion(), False, "\n".join(["Ligne"] * 23))])) == 1
    assert len(textes_des_pages([("2-2x6", compression_composee(8, avec_notes=False))])) == 1
