"""
Page Assemblages, onglet Boulons (12.4.4, issue #61) : résultat affiché d'emblée et mêmes valeurs que le manuel CWC.

Valeurs attendues (manuel CWC 2021, vol. 1, transcrites dans tests/donnees/cwc/), boulons de 1/2 po, É-P-S n° 1/n° 2 :
- bois de 38 mm x 140 mm entre deux plaques d'acier (p. 469), 2 files à 38 mm, S_P de 2 po : 8.29 kN pour 2 boulons par
  file (G, déchirement de groupe) et 10.7 kN pour 3. Toutes les ruptures fragiles sont proportionnelles à l'épaisseur ;
  pour un 4x6 (89 mm) : 8.29 kN x 89 / 38 = 19.4 kN, sous N_r ;
- trois éléments parallèles de 38 mm (p. 445) : 8.29 kN, l'élément principal seul gouverne.
"""

import re
from unittest import mock

import pytest

import acces
from tests.test_acces import _connecte_aux_assemblages
from tests.test_page_vis import _lignes
from tests.test_page_vis import _page as _page_des_attaches

NOM = "Boulons : résistance latérale (12.4.4)"


def _page(at=None, **valeurs):
    return _page_des_attaches(at, attache="boulons", **valeurs)


def _onglet(at):
    return next(t for t in at.tabs if t.label == "Boulons")


def _maximale(at):
    texte = next(m.value for m in _onglet(at).markdown if m.value.startswith("$N_f$ maximale"))
    return float(re.search(r"\\text\{([\d.]+) kN", texte).group(1))


def _erreurs(at):
    return " ".join(e.value for e in _onglet(at).error)


def _proposes(at):
    return tuple(next(n for n in at.number_input if n.key == cle).placeholder
                 for cle in ("boulons_par_file", "boulons_files"))


def test_resultat_deja_affiche_a_l_ouverture():
    at = _page()
    assert _maximale(at) == pytest.approx(8.29 * 89 / 38, rel=0.005)
    assert _proposes(at) == ("Proposé : 2", "Proposé : 2")
    # Résumé : la charge maximale (rupture fragile), jamais N_r = 63.1 kN, non conservatrice
    ligne = _lignes(at, "12.4.4")[0]
    assert "19.4 kN" in ligne and "Charge manquante" in ligne and "63.1" not in ligne


def test_valeurs_du_manuel_cwc():
    at = _page(boulons_entre_acier_piece="2x6")
    assert _maximale(at) == pytest.approx(8.29, rel=0.005)
    at = _page(at, boulons_par_file=3)
    assert _maximale(at) == pytest.approx(10.7, rel=0.005)
    # Trois éléments en bois : même valeur, l'élément principal de 38 mm est chargé par ses deux faces (K_ls = 1.0)
    at = _page(at, boulons_assemblage="Trois éléments en bois", boulons_par_file=2, boulons_files=2)
    assert _maximale(at) == pytest.approx(8.29, rel=0.005)


def test_nombre_de_boulons_propose_selon_N_f():
    at = _page(boulons_nf="40 kN")
    par_file, files = (int(p.split(" : ")[1]) for p in _proposes(at))
    assert "Conforme" in _lignes(at, "12.4.4")[0]
    # Un boulon de moins ne suffit pas, peu importe la disposition
    for n_c in range(1, par_file * files):
        for n_R in range(1, 5):
            if n_c * n_R == par_file * files - 1:
                at = _page(at, boulons_par_file=n_c, boulons_files=n_R)
                assert any(statut in _lignes(at, "12.4.4")[0] for statut in ("Non conforme", "Non calculé"))


def test_nombre_entre_a_la_main_respecte():
    at = _page(boulons_nf="40 kN", boulons_par_file=2, boulons_files=2)
    assert "Non conforme" in _lignes(at, "12.4.4")[0]


def test_aucune_disposition_ne_suffit():
    at = _page(boulons_nf="900 kN")
    assert "Aucune disposition essayée" in _erreurs(at)
    assert "Non conforme" in _lignes(at, "12.4.4")[0]


def test_elements_perpendiculaires():
    # Élément principal de 140 mm, 2 boulons à S_Q = 50.8 mm : e_Q = (140 - 50.8) / 2 = 44.6 mm < 4 d_F = 50.8 mm.
    # Une seule rangée est donc proposée : e_Q = 70 mm.
    at = _page(boulons_assemblage="Trois éléments en bois", boulons_angle=90)
    assert _proposes(at) == ("Proposé : 1", "Proposé : 2")
    # Fendage : d_e = 70 mm, QS = 14 x 38 x racine(70 / (1 - 0.5)) = 6295 N ; Q_r = 0.7 x 6295 N = 4406 N
    assert _maximale(at) == pytest.approx(4.406, abs=0.006)
    assert any("Cisaillement" in w.value for w in _onglet(at).warning)
    at = _page(at, boulons_par_file=2)
    assert "12.4.3.2" in _erreurs(at)
    assert "Non calculé" in _lignes(at, "12.4.4")[0]


def test_compression():
    # Ni déchirement de groupe ni traction nette (12.4.4.5) : PR_rT = 0.7 x 2 files x 1.2 x 1.5 MPa x 1.0 x 89 mm
    # x 2 boulons x min(a ; S_P) = 50.8 mm = 22 786 N
    at = _page(boulons_sens="Compression")
    assert _maximale(at) == pytest.approx(22.8, abs=0.05)
    assert "Déchirement" not in " ".join(m.value for m in _onglet(at).markdown)


def test_espacement_sous_le_minimum_refuse():
    at = _page(boulons_S_P="40 mm")
    # Un seul boulon par file reste permis : S_P sans objet
    assert _proposes(at)[0] == "Proposé : 1"
    at = _page(at, boulons_par_file=2)
    assert "12.4.3.1" in _erreurs(at)


@pytest.mark.parametrize("cle, valeur", [
    ("boulons_entre_acier_piece", "abc"), ("boulons_entre_acier_piece", "2-2x6"),
    ("boulons_entre_acier_piece", "1x4 brut"), ("boulons_S_P", "abc"), ("boulons_a_L_principal", "0"),
    ("boulons_t_plaque_acier_doux", "abc"),
])
def test_entree_refusee_aucun_calcul(cle, valeur):
    at = _page(**{cle: valeur})
    assert not [m for m in _onglet(at).markdown if m.value.startswith("$N_f$ maximale")]
    assert "Non calculé" in _lignes(at, "12.4.4")[0]


def test_bois_vert_pris_de_la_piece():
    # Tableau 12.1, 2 files et plaque commune (détail C) : K_SF réduit N_r ; PG_rT inchangée. Même K_SF que la case.
    at = _page(boulons_entre_acier_piece="4x6 vert", boulons_par_file=1, boulons_files=2, boulons_a_L_principal="300 mm")
    vert = _maximale(at)
    at = _page(at, boulons_vert=True)
    assert _maximale(at) == vert
    at = _page(boulons_entre_acier_piece="4x6", boulons_par_file=1, boulons_files=2, boulons_a_L_principal="300 mm")
    assert _maximale(at) > vert


def test_msr_et_charpente_legere_offerts_selon_la_piece():
    at = _page(boulons_entre_acier_piece="2x4")
    options = next(s for s in at.selectbox if s.key == "boulons_entre_acier_classe").options
    assert any("charpente légère" in o for o in options) and "MSR 1650-1.5" in options
    at = _page(boulons_entre_acier_piece="4x6")
    options = next(s for s in at.selectbox if s.key == "boulons_entre_acier_classe").options
    assert not any("MSR" in o or "légère" in o for o in options)


def test_valeurs_par_defaut_marquees_dans_la_note():
    at = _page(boulons_S_P="4 po", boulons_nf="20 kN", boulons_bois_traite=True)
    with mock.patch("interface_note.resume_et_note") as note:
        at.run()
    trace = note.call_args.args[1][NOM]
    assert not any(v.startswith("S_P") for v in trace.valeurs_par_defaut)
    assert any(v.startswith("a_L") for v in trace.valeurs_par_defaut)
    assert any("proposé par Datum" in n for n in trace.notes)
    # Bois traité : la note ne dit pas aussi « Bois non traité »
    assert any("4.3.2" in n for n in trace.notes)
    assert not any("non traité" in t for t in [*trace.notes, *(d.description for d in trace.donnees)])


def test_acces_a_l_onglet_boulons_seul():
    with mock.patch.dict(acces.ACCES, {acces.LANTIER: frozenset({"boulons", "note_pdf"})}):
        at = _connecte_aux_assemblages("mot-lantier")
        assert [t.label for t in at.tabs][0] == "Boulons"


def test_classe_choisie_gardee_quand_la_piece_change():
    """La classe ne revient pas en silence à n° 1/n° 2, plus résistante, quand les dimensions changent."""
    def classe(at):
        return next(s for s in at.selectbox if s.key == "boulons_entre_acier_classe").value

    at = _page(boulons_entre_acier_classe="n3-stud")
    for piece in ("2x6", "4x4", "4x6"):
        at = _page(at, boulons_entre_acier_piece=piece)
        assert classe(at) == "n3-stud"
    # Non offerte pour un 6x6 (tableau 6.7) : n1 prise, avec un message qui reste et une marque « † » au Résumé
    def remplacee(at):
        return any("non offerte" in w.value for w in at.warning)  # étape « Éléments »

    at = _page(at, boulons_entre_acier_piece="6x6", boulons_S_P="4 po", boulons_a_L_principal="4 po", boulons_S_Q="2 po")
    at = _page(at, boulons_nf="5 kN")
    assert classe(at) == "n1" and remplacee(at) and "†" in _lignes(at, "12.4.4")[0]
    # La classe voulue revient avec la pièce
    at = _page(at, boulons_entre_acier_piece="4x6")
    assert classe(at) == "n3-stud" and not remplacee(at) and "†" not in _lignes(at, "12.4.4")[0]
    # Classe choisie à la main : plus de message et c'est elle qui est gardée
    at = _page(at, boulons_entre_acier_piece="6x6")
    at = _page(at, boulons_entre_acier_classe="n2")
    assert classe(at) == "n2" and not remplacee(at)
    at = _page(at, boulons_entre_acier_piece="8x8")
    assert classe(at) == "n2" and not remplacee(at)


def test_voir_plus_montre_la_rupture_ductile():
    assert any("N_r = \\phi_y" in m.value for m in _onglet(_page()).markdown)


def test_bois_incise_K_T_du_tableau_6_11():
    """f_v et f_t réduits de K_T (décision de Gabriel, 31 déc. 2026) : 19.4 kN x 0.75 = 14.6 kN à l'état sec."""
    at = _page(boulons_bois_incise=True)
    assert _maximale(at) == pytest.approx(8.29 * 89 / 38 * 0.75, rel=0.006)
    assert any("Bois traité" in w.value for w in _onglet(at).warning)  # incisé : considéré comme traité (issue #210)
    # Plus de 89 mm d'épaisseur (6x6) : K_T = 1.00 (issue #45)
    at = _page(at, boulons_entre_acier_piece="6x6")
    incise = _maximale(at)
    assert _maximale(_page(at, boulons_bois_incise=False)) == incise


def test_charge_oblique_plaques_d_acier():
    # 4x6 à 45° : Q_r gouverne avec P_r (12.4.4.2 d)). 2 files à 38.1 mm : e_Q = (140 - 38.1) / 2 = 50.95 mm >= 4 d_F
    at = _page(boulons_angle=45)
    assert _proposes(at) == ("Proposé : 2", "Proposé : 2")
    # P_r = 19.42 kN (comme à 0°). d_e = 89.05 mm ; QS = 14 x 89 x racine(89.05 / (1 - 0.63607)) = 19 491 N ;
    # Q_r = 13.64 kN ; d) : 19.42 x 13.64 / ((19.42 + 13.64) / 2) = 16.03 kN
    assert _maximale(at) == pytest.approx(16.03, abs=0.05)  # affiché avec 3 chiffres
    assert any("Cisaillement" in w.value for w in _onglet(at).warning)
    # 90° : fendage seulement
    assert _maximale(_page(at, boulons_angle=90)) == pytest.approx(13.64, abs=0.05)


def test_pieces_de_bois_a_un_angle():
    at = _page(boulons_assemblage="Trois éléments en bois", boulons_lateral_piece="2x8", boulons_principal_piece="4x8",
               boulons_angle=60, boulons_par_file=2, boulons_files=2)
    assert not at.exception and not _onglet(at).error
    en_traction = _maximale(at)
    # Élément latéral en compression : l'élément principal reste considéré en traction (choix prudent), noté
    at = _page(at, boulons_sens="Compression")
    assert not at.exception and not _onglet(at).error
    assert _maximale(at) == pytest.approx(en_traction, rel=0.01)
    assert any(n.key == "boulons_a_L_principal" for n in at.text_input)
    assert any(n.key == "boulons_a_lateral" for n in at.text_input)
