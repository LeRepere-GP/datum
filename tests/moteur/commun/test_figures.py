"""Figures schématiques des vérifications (moteur/commun/figures.py, issue #62)."""

import re

import importlib
import inspect

import pytest

from moteur.commun.figures import figure, figure_avant_le_calcul, section_au_feu
from moteur.commun.resultat import Donnee, Resultat
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances import (
    art_6_5_6_resistance_a_la_compression_perpendiculaire_au_fil as art_6_5_6,
)


def _texte(svg: str) -> str:
    """Texte visible du SVG, sans balises ni espace sans chasse."""
    return re.sub(r"<[^>]+>", "", svg).replace("​", "")


def _appui(**kwargs) -> Resultat:
    donnees = dict(b=38, d=184, L_b=89, f_cp=5.3, largeur_element=38)  # mm ; MPa
    donnees.update(kwargs)
    return art_6_5_6.verifier_compression_perpendiculaire_au_fil(**donnees)


def test_compression_perpendiculaire_symboles_sans_valeurs():
    """Symboles seulement : les valeurs sont dans le tableau des données (demande de l'utilisateur)."""
    svg = figure(_appui(R_f=12))  # kN
    assert svg.startswith("<svg")
    texte = _texte(svg)
    for symbole in ("Lb", "Rf", "b", "d"):
        assert symbole in texte
    assert not any(c.isdigit() for c in texte)  # aucun chiffre dans l'image
    assert "mm" not in texte and "kN" not in texte


def test_appui_plus_etroit_que_l_element():
    # b = 30 mm < b_élément = 89 mm : l'appui est dessiné plus étroit que la section (28 contre 40)
    assert "width='28'" in figure(_appui(b=30, largeur_element=89))
    assert "width='28'" not in figure(_appui())


def test_traits_noirs_et_accent_du_compte():
    """Éléments et appuis en noir pour tous les comptes (règle de Gabriel, 17 déc. 2026, issue #211)."""
    svg = figure(_appui(R_f=12), principale="#112233", accent="#AA5500")
    assert "#000000" in svg and "#112233" not in svg and "#AA5500" in svg
    assert "#233614" not in svg and "#9E5A00" not in svg


def test_verification_sans_figure():
    # 6.5.10 (cisaillement de torsion) n'a pas de figure (6.5.7 en a une depuis l'issue #122)
    assert figure(Resultat("CSA O86:19", "6.5.10", "Cisaillement de torsion")) is None


def test_bois_de_bout_avec_un_x():
    """Convention de dessin : l'élément vu en bout porte un X (figure 6.1) ; les appuis sont hachurés."""
    svg = figure(_appui(R_f=12))
    # X sur l'élément en section (x 196 à 236 ; y 20 à 66) seulement
    assert "M196 20 L236 66 M236 20 L196 66" in svg
    assert "M14 66 L60 90" not in svg  # l'appui en élévation n'a pas de X


def test_element_compose_chaque_pli_avec_son_x():
    """Poutre composée : chaque pli est dessiné vu en bout, avec son X (demande de l'utilisateur)."""
    # 3-2x10 : 3 plis de 38 mm = 114 mm ; largeur d'un pli dans la figure = 76 / 3
    r = _appui(b=114, d=235, largeur_element=114, plis=3)
    svg = figure(r)
    assert svg.count("stroke-width='2.5'/><path") == 3  # 3 rectangles vus en bout, chacun avec un X
    assert any(d.symbole == "" and d.description == "Nombre de plis" and d.valeur == 3 for d in r.donnees)


def test_un_seul_pli_sans_donnee_de_plis():
    r = _appui()
    assert figure(r).count("stroke-width='2.5'/><path") == 1
    assert all(d.description != "Nombre de plis" for d in r.donnees)  # pas de ligne inutile dans la note


def _pres_d_un_appui(**kwargs) -> Resultat:
    donnees = dict(b=38, d=184, L_b_appui=89, L_b_charge=38, f_cp=5.3, largeur_element=38)  # mm ; MPa
    donnees.update(kwargs)
    return art_6_5_6.verifier_compression_perpendiculaire_pres_d_un_appui(**donnees)


def test_compression_pres_d_un_appui_symboles_sans_valeurs():
    texte = _texte(figure(_pres_d_un_appui(P_f=5)))  # kN
    for symbole in ("Pf", "≤ d", "b"):
        assert symbole in texte
    # Aucun chiffre dans l'image, sauf les indices de L_b1 et L_b2 (symboles de 6.5.6.3.2)
    assert not any(c.isdigit() for c in texte.replace("Lb1", "").replace("Lb2", ""))


def test_l_b1_est_la_plus_petite_longueur_d_appui():
    """6.5.6.3.2 (p. 72) : L_b1 = longueur d'appui la plus petite, L_b2 = la plus grande."""
    # Charge 38 mm < appui 89 mm : L_b1 sur le dessus (charge), L_b2 à l'appui
    r = _pres_d_un_appui(L_b_appui=89, L_b_charge=38)  # mm
    donnees = {d.symbole: (d.valeur, d.description) for d in r.donnees}
    assert donnees["L_{b1}"] == (38, "Longueur d'appui la plus petite (charge)")
    assert donnees["L_{b2}"] == (89, "Longueur d'appui la plus grande (appui)")
    svg = figure(r)
    assert svg.index(">L<tspan dy='4' font-size='75%'>b1<") < svg.index(">L<tspan dy='4' font-size='75%'>b2<")
    # Appui 38 mm < charge 89 mm : les symboles s'inversent
    r = _pres_d_un_appui(L_b_appui=38, L_b_charge=89)  # mm
    donnees = {d.symbole: (d.valeur, d.description) for d in r.donnees}
    assert donnees["L_{b1}"] == (38, "Longueur d'appui la plus petite (appui)")
    assert donnees["L_{b2}"] == (89, "Longueur d'appui la plus grande (charge)")
    svg = figure(r)
    assert svg.index(">L<tspan dy='4' font-size='75%'>b2<") < svg.index(">L<tspan dy='4' font-size='75%'>b1<")
    # Longueurs égales : L_b1 est celle de la charge, comme à la figure 6.2 (p. 71)
    r = _pres_d_un_appui(L_b_appui=89, L_b_charge=89)  # mm
    assert dict((d.symbole, d.description) for d in r.donnees)["L_{b1}"].endswith("(charge)")
    # A'_b inchangé : 38 mm x (38 mm + 89 mm) / 2 = 2413 mm² <= 1.5 x 38 mm x 38 mm = 2166 mm²
    # -> A'_b = 2166 mm² dans les deux cas
    for appui, charge in ((89, 38), (38, 89)):
        r = _pres_d_un_appui(L_b_appui=appui, L_b_charge=charge)
        assert r.etape("A'_b").valeur == 2166


def test_compression_pres_d_un_appui_plis():
    r = _pres_d_un_appui(b=114, d=235, largeur_element=114, plis=3)
    svg = figure(r)
    assert svg.count("stroke-width='2.5'/><path") == 3  # 3 plis vus en bout, chacun avec un X
    assert any(d.symbole == "" and d.description == "Nombre de plis" and d.valeur == 3 for d in r.donnees)



# --- Flexion, cisaillement, entaille et compression parallèle (issue #62) ---

from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances import (  # noqa: E402
    art_6_5_3_resistance_au_moment_de_flexion as art_6_5_3,
    art_6_5_4_resistance_au_cisaillement as art_6_5_4,
    art_6_5_5_resistance_a_la_compression_parallele_au_fil as art_6_5_5,
)


def _sans_chiffres(texte: str, *symboles_avec_chiffres: str) -> bool:
    for s in symboles_avec_chiffres:
        texte = texte.replace(s, "")
    return not any(c.isdigit() for c in texte)


def test_flexion():
    # 3-2x10 : 3 plis de 38 mm x 235 mm, plis fixés à au plus 4 d (6.5.3.2.4)
    r = art_6_5_3.verifier_flexion(
        b=114, d=235, f_b=11.8, plis=3, M_f=5,  # 3 x 38 mm = 114 mm ; mm ; MPa ; kN·m
        support_lateral_aux_appuis=True, rive_comprimee_maintenue=True,
        plis_fixes_a_au_plus_4d=True,
    )
    svg = figure(r)
    texte = _texte(svg)
    for symbole in ("Mf", "b", "d"):
        assert symbole in texte
    assert _sans_chiffres(texte)
    assert svg.count("stroke-width='2.5'/><path") == 3  # 3 plis vus en bout, chacun avec un X


def test_cisaillement():
    r = art_6_5_4.verifier_cisaillement(b=38, d=235, f_v=1.5, plis=1, V_f=5)  # mm ; MPa ; kN
    svg = figure(r)
    texte = _texte(svg)
    for symbole in ("Vf", "b", "d"):
        assert symbole in texte
    assert _sans_chiffres(texte)
    assert svg.count("stroke-width='2.5'/><path") == 1


def test_cisaillement_a_l_entaille():
    # Figure 6.1 : d_n et e
    r = art_6_5_4.verifier_cisaillement_par_fissuration(
        b=38, d=235, d_n=50, e=100, plis=2, V_f=5  # mm ; kN
    )
    svg = figure(r)
    texte = _texte(svg)
    for symbole in ("dn", "e", "Vf", "b", "d"):
        assert symbole in texte
    assert _sans_chiffres(texte)
    assert svg.count("stroke-width='2.5'/><path") == 2


def test_compression_parallele():
    r = art_6_5_5.verifier_compression_parallele_au_fil(
        b=89, d=89, L=3000, L_selon_b=3000, L_selon_d=3000, f_c=11.5, E_05=6500, P_f=10  # mm ; MPa ; kN
    )
    svg = figure(r)
    texte = _texte(svg)
    for symbole in ("Pf", "L", "L(b)", "L(d)", "Ke(b)", "Ke(d)", "b", "d"):
        assert symbole in texte
    assert _sans_chiffres(texte)
    # Entraxes selon b et selon d = L : pas d'appui latéral intermédiaire (2 appuis latéraux en tête seulement)
    assert svg.count("y='105'") == 0


def test_compression_parallele_appui_lateral_intermediaire():
    # L_(b) = 1500 mm < L = 3000 mm : appui latéral intermédiaire dans la vue selon b seulement
    r = art_6_5_5.verifier_compression_parallele_au_fil(
        b=38, d=140, L=3000, L_selon_b=1500, L_selon_d=3000, f_c=11.5, E_05=6500, K_e_selon_b=0.8  # mm ; MPa
    )
    svg = figure(r)
    assert svg.count("y='105'") == 1
    # K_e(b) entré en chiffre est dans la trace (6.5.5.1 : L_e = K_e L = 0.8 x 1500 mm = 1200 mm)
    assert r.etape("L_{e(b)}").valeur == 1200


def test_toutes_les_figures_ont_la_meme_largeur():
    """Même largeur de SVG (360 ou plus) : texte de taille semblable dans la note PDF."""
    import re as _re

    resultats = [
        art_6_5_4.verifier_cisaillement(b=38, d=235, f_v=1.5),
        art_6_5_5.verifier_compression_parallele_au_fil(
            b=89, d=89, L=3000, L_selon_b=3000, L_selon_d=3000, f_c=11.5, E_05=6500
        ),
        _appui(),
        _pres_d_un_appui(),
    ]
    for r in resultats:
        largeur = float(_re.search(r"viewBox='[-\d.]+ [-\d.]+ ([\d.]+)", figure(r)).group(1))
        assert 330 <= largeur <= 390


# --- Figures avant le calcul (retours #9, #13 et #14 : afficher la figure avant d'entrer les valeurs)

def test_figure_avant_le_calcul_de_chaque_verification():
    """Chaque vérification a sa figure sans données : mêmes symboles qu'après le calcul."""
    symboles = {
        "6.5.3": ("Mf", "b", "d"),
        "6.5.4.3": ("Vf", "b", "d"),
        "6.5.4.4": ("dn", "e", "Vf", "b", "d"),
        "6.5.5": ("Pf", "L(b)", "Ke(b)", "L(d)", "Ke(d)", "b", "d"),
        "6.5.6.2": ("Lb", "Rf", "b", "d"),
        "6.5.6.3": ("Lb1", "Lb2", "Pf", "b", "d"),
        "6.5.8": ("Tf", "b", "d"),
    }
    for article, attendus in symboles.items():
        svg = figure_avant_le_calcul(article)
        assert svg.startswith("<svg"), article
        texte = _texte(svg)
        for symbole in attendus:
            assert symbole in texte, (article, symbole)
        assert _sans_chiffres(texte, "Lb1", "Lb2"), article


def test_figure_avant_le_calcul_plis():
    # 1 pli par défaut, 3 plis : 3 pièces vues en bout, chacune avec un X
    assert figure_avant_le_calcul("6.5.3").count("stroke-width='2.5'/><path") == 1
    assert figure_avant_le_calcul("6.5.3", plis=3).count("stroke-width='2.5'/><path") == 3


def test_figure_avant_le_calcul_appui_pleine_largeur():
    # Sans b ni b_élément : l'appui a la largeur de la section (40 unités), pas plus étroit (28)
    svg = figure_avant_le_calcul("6.5.6.2")
    assert "width='28'" not in svg


def test_figure_avant_le_calcul_l_b1_sur_le_dessus():
    """Sans longueurs d'appui : L_b1 sur le dessus (charge), comme la figure 6.2 (p. 71)."""
    svg = figure_avant_le_calcul("6.5.6.3")
    assert svg.index(">L<tspan dy='4' font-size='75%'>b1<") < svg.index(">L<tspan dy='4' font-size='75%'>b2<")


@pytest.mark.parametrize(
    "article",
    ["6.5.3", "6.5.4.3", "6.5.4.4", "6.5.5", "6.5.5.4", "6.5.6.2", "6.5.6.3", "6.5.7", "6.5.8", "6.5.9", "A.6.5.5.3"],
)
def test_figure_avant_le_calcul_traits_noirs(article):
    svg = figure_avant_le_calcul(article, principale="#123456", accent="#ABCDEF")
    assert "#000000" in svg and "#ABCDEF" in svg
    assert "#123456" not in svg and "#233614" not in svg


def test_figure_avant_le_calcul_article_sans_figure():
    assert figure_avant_le_calcul("6.5.10") is None
    assert figure_avant_le_calcul("") is None


def test_figure_de_l_embrevement():
    # 6.5.7 appliqué à un embrèvement (issue #122) : cotes « profondeur », L_b et θ, avant le calcul
    svg = figure_avant_le_calcul("6.5.7")
    assert svg.startswith("<svg") and "profondeur" in svg and "θ" in svg
    # Section b × d à droite seulement si demandée (l'interface la montre dans « Matériaux »)
    assert "b</text>" in svg
    assert "b</text>" not in figure_avant_le_calcul("6.5.7", avec_section=False)


def test_flexion_et_charge_axiale():
    """6.5.9 (issue #124) : P_f vers l'élément (compression) ou T_f vers l'extérieur (traction) et M_f."""
    compression = figure_avant_le_calcul("6.5.9")
    assert ">P<tspan" in compression and ">M<tspan" in compression and ">T<tspan" not in compression
    # Flèche de gauche vers l'élément (x 6 -> 38) en compression
    assert "M6 50 H38" in compression
    traction = figure(Resultat(
        "CSA O86:19", "6.5.9", "Flexion et traction combinées",
        donnees=[Donnee("T_f", "Charge axiale pondérée en traction", 10, "kN", "force")],
    ))
    assert ">T<tspan" in traction and "M38 50 H6" in traction
    # Même figure pour l'équation détaillée de l'annexe
    assert figure_avant_le_calcul("A.6.5.9") == compression


# --- Petites icônes des types de calcul (issue #89) ---
from moteur.commun.figures import DOSSIER_ICONES, icone, icone_de_l_article  # noqa: E402


@pytest.mark.parametrize("nom", sorted(p.stem for p in DOSSIER_ICONES.glob("*.svg")))
def test_icone_traits_noirs_et_accent_du_compte(nom):
    """
    Traits noirs (règle de Gabriel, 17 déc. 2026, issue #211) et accent du compte ; il ne reste aucune
    couleur de la marque.
    """
    svg = icone(nom, principale="#112233", accent="#AA5500")
    assert svg.lstrip().startswith("<svg")
    assert "#000000" in svg and "#112233" not in svg and "#AA5500" in svg
    assert "#233614" not in svg.upper() and "#9E5A00" not in svg.upper()


def test_icone_accent_vert_reste_vert():
    """Un compte dont l'accent est le vert de la marque : la charge reste verte, seul l'élément est noir."""
    svg = icone("traction", accent="#233614")
    assert svg.count("#000000") == 1  # 1 trait principal
    assert svg.count("#233614") == 1  # 1 charge


def test_icone_par_defaut():
    """Sans couleurs de compte : le fichier, avec le vert de la marque remplacé par le noir."""
    fichier = (DOSSIER_ICONES / "flexion.svg").read_text(encoding="utf-8")
    assert "#233614" in fichier
    assert icone("flexion") == fichier.replace("#233614", "#000000")


@pytest.mark.parametrize(
    "article, nom",
    [
        ("6.5.3", "flexion"),
        ("6.5.4.3", "cisaillement"),
        ("6.5.4.4", "cisaillement_entaille"),
        ("6.5.5", "compression_parallele"),
        ("6.5.6.2", "compression_perpendiculaire"),
        ("6.5.6.3", "compression_pres_appui"),
        ("6.5.7", "compression_oblique"),  # 6.5.7 Compression oblique, embrèvement (issue #122)
        ("6.5.8", "traction"),  # 6.5.8 Résistance à la traction parallèle au fil
        ("6.5.9", "flexion_et_charge_axiale"),  # 6.5.9 Flexion et charge axiale combinées
        ("12.9.3", "clous"),
        ("12.11.3", "vis"),  # résistance latérale des vis à bois
        ("12.11.4", "vis"),  # arrachement des vis à bois
        ("12.4.4", "boulons"),
        ("12.6.5", "tire_fond"),
        ("12.6.6", "tire_fond"),
    ],
)
def test_icone_de_l_article(article, nom):
    assert icone_de_l_article(article) == icone(nom)


def test_article_sans_icone():
    assert icone_de_l_article("6.5.10") is None  # cisaillement de torsion : pas d'icône
    assert icone_de_l_article("") is None


def test_icone_absente():
    with pytest.raises(FileNotFoundError):
        icone("n_existe_pas")


def test_icones_des_degres_de_retenue():
    """
    Issue #90 : une icône par ligne du tableau A.4, dans l'ordre de la norme ; le K_e du nom du fichier
    (ex. « 3_ke_1_00.svg ») est celui du tableau ; traits noirs (issue #211).
    """
    from moteur.commun.figures import icones_des_degres_de_retenue
    from moteur.normes.csa_o86_19.annexe_A_renseignements_supplementaires_et_autres_methodes.art_A_6_bois_de_sciage import (  # noqa: E501
        art_A_6_5_5_1_coefficient_de_longueur_effective as art_A,
    )

    fichiers = sorted((DOSSIER_ICONES / "conditions_d_appui").glob("*_ke_*.svg"))
    assert [f.stem.split("_")[0] for f in fichiers] == ["1", "2", "3", "4", "5", "6", "7"]
    assert [float(f.stem.split("_ke_")[1].replace("_", ".")) for f in fichiers] == [
        K_e for _, K_e in art_A.TABLEAU_A_4
    ]
    icones = icones_des_degres_de_retenue(principale="#112233")
    assert len(icones) == len(art_A.TABLEAU_A_4) == 7
    assert all("#000000" in i and "#112233" not in i and "#233614" not in i for i in icones)


# --- Section de l'élément dans « Matériaux » plutôt que dans chaque onglet (retour #12) ---

from moteur.commun.figures import largeur_de_la_vue, section_de_l_element  # noqa: E402

_AVEC_LA_SECTION_DE_L_ELEMENT = ("6.5.3", "6.5.4.3", "6.5.4.4", "6.5.5")


def _x_du_pli(svg: str) -> int:
    """Nombre de pièces vues en bout (rectangle à trait de 2.5 suivi de son X)."""
    return svg.count("stroke-width='2.5'/><path")


def test_figures_sans_la_section_de_l_element():
    """Sans section : plus de pièce vue en bout, plus de cotes b et d ; l'élévation reste."""
    elevation = {"6.5.3": ("Mf",), "6.5.4.3": ("Vf",), "6.5.4.4": ("dn", "e", "Vf"),
                 "6.5.5": ("Pf", "L(b)", "Ke(b)", "L(d)", "Ke(d)", "L")}
    for article in _AVEC_LA_SECTION_DE_L_ELEMENT:
        avec = figure_avant_le_calcul(article, plis=3)
        sans = figure_avant_le_calcul(article, plis=3, avec_section=False)
        assert _x_du_pli(avec) == 3 and _x_du_pli(sans) == 0, article
        texte = _texte(sans)
        for symbole in elevation[article]:
            assert symbole in texte, (article, symbole)
        # Les cotes b et d sont les dernières étiquettes de la section : absentes sans la section
        assert not re.search(r">[bd]</text>", sans), article
        assert re.search(r">b</text>", avec) and re.search(r">d</text>", avec), article
        assert largeur_de_la_vue(sans) < largeur_de_la_vue(avec), article


def test_figure_avec_la_section_par_defaut():
    """Note PDF : chaque page garde la section (décision de l'utilisateur, retour #12)."""
    r = art_6_5_4.verifier_cisaillement(b=38, d=235, f_v=1.5)
    assert figure(r) == figure(r, avec_section=True)
    assert _x_du_pli(figure(r)) == 1
    assert _x_du_pli(figure(r, avec_section=False)) == 0


def test_figures_de_6_5_6_gardent_la_section_sur_l_appui():
    """6.5.6 : la section montre la largeur d'appui b (6.5.6.2) ; elle reste dans l'onglet."""
    for article in ("6.5.6.2", "6.5.6.3"):
        assert (figure_avant_le_calcul(article, avec_section=False)
                == figure_avant_le_calcul(article)), article
    assert figure(_appui(), avec_section=False) == figure(_appui())


def test_section_de_l_element():
    for plis in (1, 2, 3, 4, 5):
        svg = section_de_l_element(plis)
        assert svg.startswith("<svg") and svg.endswith("</svg>")
        assert _x_du_pli(svg) == plis
        assert _texte(svg) == "bd"  # symboles seulement, aucun chiffre


def test_section_de_l_element_b_sur_toute_la_largeur():
    """b = largeur de l'élément (3.2, p. 35) : la cote b couvre tous les plis."""
    # 1 pli : 40 unités ; 2 plis : 2 x 38 = 76 ; 5 plis : 5 x 16 = 80
    def cote_b(svg: str, x: float) -> float:
        """Longueur de la cote horizontale qui part de x (la cote b), en unités du SVG."""
        fin = re.search(rf"M{x:g} [\d.]+ H([\d.]+) M{x:g} ", svg).group(1)
        return float(fin) - x

    for plis, largeur in ((1, 40), (2, 76), (5, 80)):
        assert cote_b(section_de_l_element(plis), 0) == largeur, plis
    # Les figures des vérifications aussi (issue #95) : 2 plis de 38 unités = 76, section à x = 240
    assert cote_b(figure_avant_le_calcul("6.5.3", plis=2), 240) == 76


def test_section_de_l_element_largeur_de_la_vue():
    # 1 pli : 40 unités + 50 (cote d) = 90 ; 2 plis : 2 x 38 = 76 + 50 = 126 ;
    # 5 plis : 76 / 5 = 15.2 < 16, donc 5 x 16 = 80 + 50 = 130
    assert largeur_de_la_vue(section_de_l_element(1)) == 90
    assert largeur_de_la_vue(section_de_l_element(2)) == 126
    assert largeur_de_la_vue(section_de_l_element(5)) == 130


def test_section_de_l_element_traits_noirs():
    svg = section_de_l_element(2, principale="#123456", accent="#ABCDEF")
    assert "#000000" in svg and "#123456" not in svg and "#ABCDEF" in svg
    assert "#233614" not in svg and "#9E5A00" not in svg


def test_largeur_de_la_vue():
    assert largeur_de_la_vue("<svg viewBox='-24 0 384 146'></svg>") == 384
    with pytest.raises(ValueError):
        largeur_de_la_vue("<svg></svg>")


# --- 6.5.8 Traction parallèle au fil

def test_traction_symboles_sans_valeurs():
    from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances.art_6_5_8_resistance_a_la_traction_parallele_au_fil import (  # noqa: E501
        verifier_traction,
    )

    r = verifier_traction(b=38, d=140, f_t=5.5, K_Zt=1.3, T_f=20)
    svg = figure(r)
    texte = _texte(svg)
    assert texte.count("Tf") == 2  # T_f aux deux bouts
    assert "b" in texte and "d" in texte
    assert not re.search(r"\d", texte)  # symboles seulement, pas de valeurs
    # Interface : sans la section (montrée une seule fois dans « Matériaux », retour #12)
    assert "viewBox='0 0 220 124'" in figure(r, avec_section=False)


def test_traction_element_compose():
    # 3 plis : 3 pièces vues en bout, chacune avec un X (2 de plus qu'avec 1 pli)
    motif = "stroke-width='2.5'/><path"
    un_pli = figure_avant_le_calcul("6.5.8").count(motif)
    assert figure_avant_le_calcul("6.5.8", plis=3).count(motif) == un_pli + 2



def test_clous_t_1_cote_sur_la_grandeur_qui_le_donne():
    """
    12.9.3.2, trois éléments : t_1 = min(épaisseur côté tête ; pénétration côté pointe). Clou de 101.6 mm et
    d_F = 4.33 mm, éléments de 38 mm : pénétration = 101.6 - 76 = 25.6 mm < 38 mm, donc la cote t_1 est sur
    l'élément côté pointe (y de 88 à 103, avec une ligne de rappel). Élément côté tête de 19 mm et élément
    central de 38 mm : pénétration = min(101.6 - 57 ; 38) = 38 mm > 19 mm, donc la cote est sur l'élément côté
    tête (y de 40 à 60).
    """
    from moteur.normes.csa_o86_19.annexe_A_renseignements_supplementaires_et_autres_methodes.tableaux.tableau_A_21_et_A_22_dimensions_des_clous_et_des_pointes import (  # noqa: E501
        clou_entre_a_la_main,
    )
    from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_9_clous_et_pointes import (
        art_12_9_2_configuration_des_assemblages as art_12_9_2,
        art_12_9_3_resistance_laterale as art_12_9_3,
    )

    def hauteur_de_t_1(cote_tete: float) -> float:
        svg = figure(art_12_9_3.verifier_resistance_laterale(
            clou_entre_a_la_main(4.33, 101.6), 3, cote_tete, 38, 0.42, 4, art_12_9_2.ESSENCES_EPS_ET_NORDIQUES,
            epaisseur_de_l_element_cote_pointe=38,
        ))
        # Position de l'étiquette « t_1 » : au milieu de sa cote, 6 plus bas
        return float(re.search(r"<text x='-20' y='([\d.]+)'[^>]*>t<tspan[^>]*>1<", svg).group(1)) - 6

    assert hauteur_de_t_1(38) == (88 + 103) / 2
    assert hauteur_de_t_1(19) == (40 + 60) / 2


# --- Résistance au feu (annexe B, figure approuvée par Gabriel le 27 déc. 2026)

_AU_FEU = "moteur.normes.csa_o86_19.annexe_B_resistance_au_feu_des_elements_en_bois_de_grande_section_transversale"


@pytest.mark.parametrize("laterales", [0, 1, 2])
@pytest.mark.parametrize("dessus_dessous", [0, 1, 2])
def test_section_au_feu_selon_les_faces(laterales, dessus_dessous):
    """Couches cotées, coin exposé (x_c,n) ou non (x_c,0), protections et traits noirs, jamais verts."""
    if laterales == dessus_dessous == 0:
        return  # aucune face exposée : la page n'affiche pas de figure
    svg = section_au_feu(laterales, dessus_dessous)
    texte = _texte(svg)
    assert ("xc,n" in texte) is (laterales > 0 and dessus_dessous > 0)
    assert ("xc,0" in texte) is (laterales == 0 or dessus_dessous == 0)
    # Une cote x_t par face latérale exposée et une à droite si le dessous est exposé
    assert texte.count("xt") == laterales + (dessus_dessous > 0)
    # Une bande par face protégée, plus sa case de légende s'il y en a
    protegees = 4 - laterales - dessus_dessous
    assert svg.count("#E4E4E4") == protegees + (protegees > 0)
    assert ("Plancher" in texte) is ((laterales, dessus_dessous) == (2, 1))
    assert "#233614" not in svg and "#9E5A00" not in svg


def test_figure_au_feu_de_chaque_verification():
    """Même figure dans l'interface et dans la note : les faces viennent de la trace de B.6.3."""
    b6 = importlib.import_module(f"{_AU_FEU}.art_B_6_resistance_de_la_section_effective")
    for description_b, description_d in (
        ("Faces latérales exposées", "Faces exposées (dessus et dessous)"),
        ("Faces exposées qui bornent la largeur b", "Faces exposées qui bornent la hauteur d"),
    ):
        # Descriptions lues dans le code des vérifications : un changement de texte ferait disparaître la figure
        source = inspect.getsource(b6)
        assert f'"{description_b}"' in source and f'"{description_d}"' in source
        r = Resultat("CSA O86:19", "B.6.3", "", donnees=[Donnee("", description_b, 2), Donnee("", description_d, 1)])
        assert figure(r) == section_au_feu(2, 1)
    assert figure_avant_le_calcul("B.6.3") is None  # faces inconnues


# --- Boulons (12.4.4) : figures approuvées par Gabriel (30 déc. 2026)

def _boulons(plaques=0, elements=3, n_c=2, n_R=2, traction=True, perpendiculaires=False, angle=0) -> str:
    """Figure d'un assemblage boulonné : 4x8 entre des plaques d'acier (plaques = 1 ou 2) ou 2x8 en bois."""
    from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_4_boulons_et_goujons.art_12_4_4_resistance_laterale import (
        art_12_4_4_2_exigences as art,
    )

    def element(theta, t=38):
        classe = next(c for c in art.classes_de_bois(t, 235, "spf") if c.classe == "n1-n2")
        return art.element_en_bois_de_sciage(t, 235, "spf", classe, theta, 63.5, traction)

    if plaques:
        e = element(angle, 89)
        return figure(art.verifier_bois_sur_plaques_d_acier(
            plaques, 6, 400, e.t, e.d, e.G, 12.7, angle, n_c, n_R, 63.5, 50.8, 38.1, f_v=e.f_v, f_t=e.f_t,
            categorie=e.categorie, element_en_traction=traction))
    return figure(art.verifier_bois_sur_bois(
        elements, element(0), element(90 if perpendiculaires else angle), 12.7, n_c, n_R, 50.8, 44 if angle else 38.1,
        90 if perpendiculaires else angle))


@pytest.mark.parametrize("options, t_1, S_Q", [
    (dict(plaques=2), 2, 1), (dict(plaques=1), 1, 1), (dict(elements=3), 2, 1), (dict(elements=2), 1, 1),
    (dict(plaques=2, n_R=1), 2, 0), (dict(perpendiculaires=True), 2, 2),
    (dict(perpendiculaires=True, elements=2, n_c=1, n_R=1), 1, 0),
])
def test_boulons_epaisseurs_et_files(options, t_1, S_Q):
    texte = _texte(_boulons(**options))
    # Une cote t_1 par élément latéral ; éléments perpendiculaires : S_Q vu dans chacun des deux éléments
    assert (texte.count("t1"), texte.count("t2"), texte.count("SQ")) == (t_1, 1, S_Q)


@pytest.mark.parametrize("options", [dict(plaques=2), dict(elements=3), dict(perpendiculaires=True)])
def test_boulons_en_compression(options):
    """En compression : distance d'extrémité a au lieu de a_L (figure 12.5) et charges inversées."""
    assert "aL" in _texte(_boulons(**options))
    svg = _boulons(traction=False, **options)
    assert "aL" not in _texte(svg) and svg != _boulons(**options)


@pytest.mark.parametrize("options, S_P, S_Q", [
    (dict(plaques=2), 1, 1),  # une plaque n'a pas de fil : cotes du bois seulement
    (dict(elements=3), 2, 2),  # S_P et S_Q vus dans chacun des deux éléments
    (dict(elements=2, n_c=1, n_R=1), 0, 0),  # un seul boulon
])
def test_boulons_a_un_angle(options, S_P, S_Q):
    """Figures approuvées par Gabriel (31 déc. 2026) : le groupe suit l'angle des deux pièces."""
    svg = _boulons(angle=60, **options)
    texte = _texte(svg)
    assert (texte.count("SP"), texte.count("SQ"), texte.count("aL"), texte.count("θ")) == (S_P, S_Q, 1, 1)
    assert "eQ" in texte and "#233614" not in svg
    assert svg.count("<circle") == options.get("n_c", 2) * options.get("n_R", 2)
    comprime = _boulons(angle=60, traction=False, **options)
    assert "aL" not in _texte(comprime) and comprime != svg


def test_boulons_plaques_a_90_degres():
    traction, compression = (_texte(_boulons(plaques=1, angle=90, traction=sens)) for sens in (True, False))
    assert "θ" in traction and "aL" not in traction + compression
    # Rive chargée en haut si la plaque tire vers le haut, en bas si elle pousse vers le bas
    assert traction.index("eQ") < traction.index("eP") and compression.index("eP") < compression.index("eQ")


def test_boulons_au_plus_trois_files_de_trois():
    # Boulon vu de face : un cercle chacun
    assert _boulons(plaques=2, n_c=5, n_R=3).count("<circle") == 9


def test_boulons_plaques_hachurees_et_traits_noirs():
    svg = _boulons(plaques=2)
    assert "#233614" not in svg and "#9E5A00" in svg
    assert svg.count("stroke-width='0.8'/>") == 2  # hachures : une par plaque
    assert "stroke-width='0.8'/>" not in _boulons(elements=3)
