"""
Validation de 6.5.6.2 (compression perpendiculaire au fil, CSA O86:19, p. 71 et 72) avec le tableau de
sélection des appuis en bois de sciage du Manuel de calcul des charpentes en bois 2021 (CWC), vol. 1,
p. 344 et l'exemple 2 du manuel (vol. 1, p. 340).

Les valeurs attendues viennent du manuel : elles sont indépendantes du code de Datum (CLAUDE.md). Le
manuel est dans le dépôt privé datum-retours (« Do not distribute ») : seules les valeurs de la
résistance par mm d'appui et de Q_r sont reprises ici, pour vérifier le calcul.

Le tableau du manuel donne la résistance pondérée à la compression perpendiculaire au fil par mm de
longueur d'appui (kN/mm), pour 4 groupes d'essences et 8 largeurs de poutre (38 à 292 mm). Le manuel la
note q_r ; ce symbole est absent de CSA O86:19, donc le code la nomme « résistance par mm d'appui »
(CLAUDE.md, PR #87). Le manuel (vol. 1, p. 333 à 335) calcule Q_r = q_r L_b (sa notation), multiplié au
besoin par K_D, K_Scp, K_T, K_B et K_Zcp : les valeurs du tableau sont donc celles de
K_D = K_Scp = K_T = K_B = K_Zcp = 1.0. Note du tableau :
« q_r ne varie pas selon la classe de bois » (f_cp est le même pour toutes les classes d'un groupe
d'essences, tableaux 6.4, 6.6 et 6.7).

Le calcul de Datum passe par toute la chaîne du moteur :
    catégorie : 6.2 (categorie_de_bois()) ; section carrée b = d, donc « Lumber » ou « Post » ;
    f_cp      : tableaux 6.4 et 6.7 (resistances_prevues(), 6.3) ;
    Q_r       : phi F_cp A_b K_B K_Zcp, phi = 0.8 (verifier_compression_perpendiculaire_au_fil(),
                6.5.6.2), avec K_B = 1.00 (conditions a) et b) de 6.5.6.5 non remplies) et
                K_Zcp = 1.00 (largeur / hauteur = 1.0, tableau 6.15).

La résistance par mm d'appui se déduit de Q_r avec une longueur d'appui de 1000 mm :
résistance par mm d'appui (kN/mm) = Q_r (N) / 1000 / 1000 mm.

Le manuel arrondit la résistance par mm d'appui à 3 chiffres significatifs : la tolérance est la
moitié du dernier chiffre affiché (ex. 0.213 kN/mm : +/- 0.0005 kN/mm ; 1.07 kN/mm : +/- 0.005 kN/mm).
"""

import math

import pytest

from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_2_materiaux import categorie_de_bois
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_3_resistances_prevues_et_modules_d_elasticite import (  # noqa: E501
    resistances_prevues,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances.art_6_5_6_resistance_a_la_compression_perpendiculaire_au_fil import (  # noqa: E501
    verifier_compression_perpendiculaire_au_fil,
)

LONGUEUR_D_APPUI = 1000  # mm, pour passer de Q_r (N) à la résistance par mm d'appui (kN/mm)

LARGEURS = (38, 64, 89, 114, 140, 191, 241, 292)  # mm, largeur de poutre des colonnes du manuel

# Codes des groupes d'essences de la base de données (tableau 6.4)
ESSENCES = {
    "Douglas-mélèze": "df",
    "Pruche-sapin": "hf",
    "É-P-S": "spf",
    "Nordiques": "ns",
}


def _f_cp(essence: str, b: float) -> float:
    """
    f_cp (MPa) d'une section carrée b x b mm, classe Select Structural
    (même valeur pour toutes les classes).

    La catégorie vient de 6.2 : « Lumber » (solives et madriers) de 38 à 89 mm, « Post » (poteaux et
    bois carrés) dès 114 mm.
    """
    categorie = categorie_de_bois(b, b)
    return resistances_prevues(categorie, essence, "ss").f_cp


    """Résistance par mm d'appui (kN/mm) du moteur, aux conditions du tableau du manuel (K = 1.0)."""
    """Résistance par mm d'appui (kN/mm) du moteur, aux conditions du tableau du manuel (tous les K = 1.0)."""
    # d = b : largeur / hauteur = 1.0, donc K_Zcp = 1.00 (tableau 6.15, p. 73).
    # Conditions a) et b) de 6.5.6.5 non remplies (valeurs par défaut) : K_B = 1.00.
    r = verifier_compression_perpendiculaire_au_fil(
        b=b, d=b, L_b=LONGUEUR_D_APPUI, f_cp=_f_cp(essence, b)
    )
    Q_r = r.etape("Q_r").valeur  # N
    return Q_r / 1000 / LONGUEUR_D_APPUI  # N -> kN, puis par mm de longueur d'appui


def _tolerance_d_arrondi(valeur_du_manuel: float) -> float:
    """
    Moitié du dernier chiffre d'une valeur arrondie à 3 chiffres significatifs.

    Ex. 0.213 kN/mm : 0.0005 kN/mm ; 1.07 kN/mm : 0.005 kN/mm ; 5.60 MPa : 0.005 MPa.
    """
    exposant = math.floor(math.log10(abs(valeur_du_manuel)))
    return 0.5 * 10 ** (exposant - 2)


# --- Tableau de sélection des appuis, bois de sciage (manuel, vol. 1, p. 344)
# Valeurs du manuel (q_r), résistance par mm d'appui en kN/mm, pour les largeurs de 38, 64, 89, 114, 140,
# 191, 241 et 292 mm

MANUEL_RESISTANCE_PAR_MM_D_APPUI = {
    "Douglas-mélèze": (0.213, 0.358, 0.498, 0.638, 0.784, 1.07, 1.35, 1.64),
    "Pruche-sapin": (0.140, 0.236, 0.328, 0.420, 0.515, 0.703, 0.887, 1.08),
    "É-P-S": (0.161, 0.271, 0.377, 0.483, 0.594, 0.810, 1.02, 1.24),
    "Nordiques": (0.106, 0.179, 0.249, 0.319, 0.392, 0.535, 0.675, 0.818),
}

# Seule case du tableau qui ne concorde pas : Pruche-sapin, 292 mm (voir test_ecart_du_manuel_...).
ECARTS_DU_MANUEL = {("Pruche-sapin", 292)}

CAS_RESISTANCE_PAR_MM_D_APPUI = [
    pytest.param(ESSENCES[essence], b, valeur, id=f"{essence}-{b}")
    for essence, ligne in MANUEL_RESISTANCE_PAR_MM_D_APPUI.items()
    for b, valeur in zip(LARGEURS, ligne)
    if (essence, b) not in ECARTS_DU_MANUEL
]


def test_nombre_de_cas():
    # 4 groupes d'essences x 8 largeurs = 32 cases, dont 1 écart du manuel traité à part
    assert len(CAS_RESISTANCE_PAR_MM_D_APPUI) == 31


@pytest.mark.parametrize("essence, b, resistance_du_manuel", CAS_RESISTANCE_PAR_MM_D_APPUI)
def test_resistance_par_mm_d_appui_du_tableau_de_selection(essence, b, resistance_du_manuel):
    resistance_par_mm_d_appui = _resistance_par_mm_d_appui_du_moteur_en_kN_par_mm(essence, b)
    tolerance = _tolerance_d_arrondi(resistance_du_manuel)  # kN/mm
    assert resistance_par_mm_d_appui == pytest.approx(resistance_du_manuel, abs=tolerance)


def test_resistance_par_mm_d_appui_calcul_a_la_main():
    # Contrôle à la main d'une case du manuel, Douglas-mélèze, largeur de 38 mm :
    # f_cp = 7.0 MPa (tableau 6.4, p. 51), K_B = K_Zcp = 1.00,
    # Q_r = 0.8 x 7.0 MPa x (38 mm x 1000 mm) x 1.00 x 1.00 = 212 800 N
    # résistance par mm d'appui = 212 800 N / 1000 / 1000 mm = 0.2128 kN/mm = 0.213 kN/mm
    # (manuel, p. 344 : 0.213 kN/mm)
    assert _resistance_par_mm_d_appui_du_moteur_en_kN_par_mm("df", 38) == pytest.approx(0.2128)


def test_ecart_du_manuel_pruche_sapin_292_mm():
    # Le manuel donne q_r = 1.08 kN/mm (résistance par mm d'appui) pour la Pruche-sapin de 292 mm de
    # largeur. Selon la norme :
    # f_cp = 4.6 MPa (tableaux 6.4 et 6.7), phi = 0.8 (6.5.6.2, p. 72),
    # résistance par mm d'appui = 0.8 x 4.6 MPa x 292 mm = 1074.56 N/mm = 1.07456 kN/mm,
    # qui s'arrondit à 1.07 kN/mm.
    # La colonne phi F_cp du manuel (3.68 MPa) donne la même valeur : 3.68 MPa x 292 mm = 1.07 kN/mm.
    # Les 7 autres largeurs de la Pruche-sapin concordent : l'écart est une erreur d'arrondi du manuel.
    # Le moteur suit la norme ; il donne 0.5 % de moins que le manuel (conservateur).
    resistance_par_mm_d_appui = _resistance_par_mm_d_appui_du_moteur_en_kN_par_mm("hf", 292)
    assert resistance_par_mm_d_appui == pytest.approx(1.07456)  # kN/mm
    assert round(resistance_par_mm_d_appui, 2) == 1.07  # kN/mm


# --- Colonne phi F_cp du tableau (manuel, vol. 1, p. 344), MPa

MANUEL_PHI_F_CP = {
    "Douglas-mélèze": 5.60,
    "Pruche-sapin": 3.68,
    "É-P-S": 4.24,
    "Nordiques": 2.80,
}


@pytest.mark.parametrize(
    "essence, phi_F_cp_du_manuel",
    [pytest.param(ESSENCES[e], v, id=e) for e, v in MANUEL_PHI_F_CP.items()],
)
@pytest.mark.parametrize("b", (38, 140), ids=("solive-38", "poteau-140"))
def test_phi_F_cp(essence, b, phi_F_cp_du_manuel):
    # phi F_cp = 0.8 x f_cp (K = 1.0), lu à l'étape F_cp de la trace ; même valeur pour les solives
    # (tableau 6.4) et les poteaux (tableau 6.7). Ex. Douglas-mélèze : 0.8 x 7.0 MPa = 5.60 MPa.
    r = verifier_compression_perpendiculaire_au_fil(
        b=b, d=b, L_b=LONGUEUR_D_APPUI, f_cp=_f_cp(essence, b)
    )
    phi = 0.8  # 6.5.6.2, p. 72
    assert phi * r.etape("F_{cp}").valeur == pytest.approx(
        phi_F_cp_du_manuel, abs=_tolerance_d_arrondi(phi_F_cp_du_manuel)
    )


# --- Exemple 2 du manuel (vol. 1, p. 340) : résistance d'appui d'une lisse basse

def test_exemple_2_lisse_basse_Q_r():
    # Lisse basse Douglas-mélèze 38 x 140 mm posée à plat ; un montant de 38 x 140 mm s'y appuie au
    # milieu du mur (loin de l'extrémité, hors des fortes contraintes de flexion) : K_B s'applique.
    #   Largeur de l'élément = 140 mm (perpendiculaire à la charge), hauteur = 38 mm (parallèle à la
    #   charge) : rapport 140 / 38 = 3.68 >= 2.0, donc K_Zcp = 1.15 (tableau 6.15, p. 73).
    #   L_b = 38 mm (épaisseur du montant) : K_B = (38 mm + 9.525 mm) / 38 mm = 1.2507 (tableau 6.16).
    #   A_b = 140 mm x 38 mm = 5320 mm²
    #   Q_r = 0.8 x 7.0 MPa x 5320 mm² x 1.2507 x 1.15 = 42 848 N = 42.8 kN
    # Manuel, p. 340 : Q_r = 0.784 kN/mm x 1.25 x 1.15 x 38 mm = 42.8 kN
    r = verifier_compression_perpendiculaire_au_fil(
        b=140,
        d=38,
        L_b=38,
        # 38 x 140 mm : solives et madriers (6.2), f_cp = 7.0 MPa (tableau 6.4, p. 51)
        f_cp=resistances_prevues(categorie_de_bois(38, 140), "df", "ss").f_cp,
        loin_de_l_extremite=True,
        hors_fortes_contraintes_de_flexion=True,
        largeur_element=140,
    )
    assert r.etape("K_{Zcp}").valeur == pytest.approx(1.15)
    assert r.etape("K_B").valeur == pytest.approx(47.525 / 38)  # (38 mm + 9.525 mm) / 38 mm
    Q_r = r.etape("Q_r").valeur / 1000  # N -> kN
    assert Q_r == pytest.approx(42.8, abs=_tolerance_d_arrondi(42.8))
    # 0.8 x 7.0 MPa x 5320 mm² x 1.2507 x 1.15 = 42 848 N ; / 1000 = 42.8 kN
    assert Q_r == pytest.approx(0.8 * 7.0 * 5320 * (47.525 / 38) * 1.15 / 1000)
