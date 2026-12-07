"""
Validation de 6.5.3 (moment de flexion, CSA O86:19) et 6.5.4 (cisaillement) avec les tableaux de
sélection de solive « Bois de sciage (Résistance et rigidité) » du Manuel de calcul des charpentes en
bois 2021 (CWC), vol. 1, p. 48 (38 mm), 49 (64 mm) et 50 (89 mm).

Les valeurs attendues viennent du manuel : elles sont indépendantes du code de Datum (CLAUDE.md). Le
manuel est dans le dépôt privé datum-retours (« Do not distribute ») : seules les valeurs de M_r et de
V_r sont reprises ici, pour vérifier le calcul.

Conditions des tableaux du manuel (vol. 1, p. 41, « Liste de contrôle : Solives (Résistance et
rigidité) ») : durée normale (K_D = 1.0), milieu sec (K_S = 1.0), bois non traité (K_T = 1.0), sans
entaille (K_N = 1.0, A_n = A_g) et stabilité latérale assurée (K_L = 1.0). Deux colonnes :
    « Élément simple »          : K_H = 1.00 (aucun cas de 6.4.4) ;
    « Système de cas N° 2 »     : K_H = 1.40 (tableau 6.12, cas 2, bois classé visuellement).
Le calcul de Datum passe par toute la chaîne du moteur :
    f_b et f_v : tableau 6.4 (resistances_prevues(), 6.3) ;
    K_H        : tableau 6.12 (K_H(), 6.4.4) ;
    K_Zb, K_Zv : tableau 6.13 (K_Z(), 6.4.5) ;
    M_r        : phi F_b S K_Zb K_L, phi = 0.9 (verifier_flexion(), 6.5.3.1) ;
    V_r        : phi F_v (2 A_n / 3) K_Zv, phi = 0.9 (verifier_cisaillement(), 6.5.4.3).

Le manuel arrondit à 3 chiffres significatifs (M_r en kN·m, V_r en kN) : la tolérance est la moitié du
dernier chiffre affiché (ex. 1.27 kN·m : +/- 0.005 kN·m ; 0.768 kN·m : +/- 0.0005 kN·m ;
11.0 kN : +/- 0.05 kN).

La colonne E_s I (rigidité) n'est pas reprise : elle ne fait pas partie de 6.5.3 ni de 6.5.4. Les
tableaux du bois MSR (vol. 1, p. 51) ne sont pas repris non plus (autre validation).
"""

import math

import pytest

from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_3_resistances_prevues_et_modules_d_elasticite import (  # noqa: E501
    resistances_prevues,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_4_coefficients_de_correction import (
    CAS_2,
    CISAILLEMENT_LONGITUDINAL,
    FLEXION,
    K_H,
    K_Z,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances.art_6_5_3_resistance_au_moment_de_flexion import (  # noqa: E501
    verifier_flexion,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances.art_6_5_4_resistance_au_cisaillement import (  # noqa: E501
    verifier_cisaillement,
)

HAUTEURS = (89, 114, 140, 184, 235, 286)  # mm, grande face d des tableaux du manuel

# Codes des groupes d'essences de la base de données (tableau 6.4)
ESSENCES = {
    "Douglas-mélèze": "df",
    "Pruche-sapin": "hf",
    "É-P-S": "spf",
    "Nordiques": "ns",
}
# Classes des tableaux du manuel : Select Structural et N° 1/N° 2
CLASSES = {"SS": "ss", "N°1/N°2": "n1-n2"}

ELEMENT_SIMPLE = None  # aucun cas de 6.4.4 : K_H = 1.00
SYSTEME_CAS_2 = CAS_2  # tableau 6.12, cas 2, bois classé visuellement : K_H = 1.40


def _M_r_du_moteur_en_kN_m(essence: str, classe: str, b: float, d: float, cas: str | None) -> float:
    """
    M_r (kN·m) calculé par le moteur, aux conditions des tableaux du manuel.

    Le manuel suppose K_L = 1.0 (stabilité latérale assurée, liste de contrôle, point 5). Les supports
    latéraux sont donc choisis pour que K_L = 1 (les deux rives maintenues, 6.5.3.2.3 : d/b <= 9.0),
    ce qui couvre la solive la plus élancée des tableaux (38 x 286 mm : d/b = 7.53). Le test
    _verifier_K_L_egal_1 s'assure que K_L vaut bien 1.
    """
    f_b = resistances_prevues("Lumber", essence, classe).f_b  # MPa
    r = verifier_flexion(
        b=b,
        d=d,
        f_b=f_b,
        K_H=K_H(FLEXION, cas),
        K_Zb=K_Z(FLEXION, b, d, "Lumber"),
        support_lateral_aux_appuis=True,
        rive_comprimee_maintenue=True,
        rive_tendue_maintenue=True,
    )
    assert r.etape("K_L").valeur == 1
    return r.etape("M_r").valeur / 1e6  # N·mm -> kN·m


def _V_r_du_moteur_en_kN(essence: str, classe: str, b: float, d: float, cas: str | None) -> float:
    """V_r (kN) calculé par le moteur, aux conditions des tableaux du manuel (sans entaille : d_n = 0)."""
    f_v = resistances_prevues("Lumber", essence, classe).f_v  # MPa
    r = verifier_cisaillement(
        b=b,
        d=d,
        f_v=f_v,
        K_H=K_H(CISAILLEMENT_LONGITUDINAL, cas),
        K_Zv=K_Z(CISAILLEMENT_LONGITUDINAL, b, d, "Lumber"),
    )
    return r.etape("V_r").valeur / 1000  # N -> kN


def _tolerance_d_arrondi(valeur_du_manuel: float) -> float:
    """
    Moitié du dernier chiffre d'une valeur arrondie à 3 chiffres significatifs (même unité).

    Ex. 0.768 kN·m : 0.0005 kN·m ; 1.27 kN·m : 0.005 kN·m ; 11.0 kN : 0.05 kN ; 109 kN : 0.5 kN.
    """
    exposant = math.floor(math.log10(abs(valeur_du_manuel)))
    return 0.5 * 10 ** (exposant - 2)


# Valeurs du manuel, une ligne par hauteur d = 89, 114, 140, 184, 235 et 286 mm :
# (M_r élément simple en kN·m, V_r élément simple en kN, M_r cas 2 en kN·m, V_r cas 2 en kN)

# --- 38 mm (manuel, vol. 1, p. 48)
MANUEL_38_MM = {
    ("SS", "Douglas-mélèze"): (
        (1.27, 6.55, 1.77, 9.18), (1.83, 7.41, 2.57, 10.4), (2.58, 8.49, 3.61, 11.9),
        (3.82, 9.57, 5.35, 13.4), (5.71, 11.2, 8.00, 15.7), (7.69, 12.4, 10.8, 17.3),
    ),
    ("SS", "Pruche-sapin"): (
        (1.23, 5.52, 1.72, 7.73), (1.78, 6.24, 2.49, 8.73), (2.50, 7.15, 3.50, 10.0),
        (3.71, 8.05, 5.19, 11.3), (5.54, 9.43, 7.76, 13.2), (7.46, 10.4, 10.4, 14.6),
    ),
    ("SS", "É-P-S"): (
        (1.27, 5.17, 1.77, 7.24), (1.83, 5.85, 2.57, 8.19), (2.58, 6.70, 3.61, 9.38),
        (3.82, 7.55, 5.35, 10.6), (5.71, 8.84, 8.00, 12.4), (7.69, 9.78, 10.8, 13.7),
    ),
    ("SS", "Nordiques"): (
        (0.814, 4.48, 1.14, 6.28), (1.18, 5.07, 1.65, 7.10), (1.66, 5.81, 2.32, 8.13),
        (2.45, 6.54, 3.44, 9.16), (3.67, 7.66, 5.14, 10.7), (4.94, 8.48, 6.92, 11.9),
    ),
    ("N°1/N°2", "Douglas-mélèze"): (
        (0.768, 6.55, 1.07, 9.18), (1.11, 7.41, 1.56, 10.4), (1.56, 8.49, 2.19, 11.9),
        (2.32, 9.57, 3.24, 13.4), (3.46, 11.2, 4.85, 15.7), (4.66, 12.4, 6.53, 17.3),
    ),
    ("N°1/N°2", "Pruche-sapin"): (
        (0.844, 5.52, 1.18, 7.73), (1.22, 6.24, 1.71, 8.73), (1.72, 7.15, 2.41, 10.0),
        (2.55, 8.05, 3.57, 11.3), (3.81, 9.43, 5.33, 13.2), (5.13, 10.4, 7.18, 14.6),
    ),
    ("N°1/N°2", "É-P-S"): (
        (0.906, 5.17, 1.27, 7.24), (1.31, 5.85, 1.84, 8.19), (1.85, 6.70, 2.58, 9.38),
        (2.73, 7.55, 3.83, 10.6), (4.09, 8.84, 5.72, 12.4), (5.50, 9.78, 7.70, 13.7),
    ),
    ("N°1/N°2", "Nordiques"): (
        (0.583, 4.48, 0.817, 6.28), (0.844, 5.07, 1.18, 7.10), (1.19, 5.81, 1.66, 8.13),
        (1.76, 6.54, 2.46, 9.16), (2.63, 7.66, 3.68, 10.7), (3.54, 8.48, 4.96, 11.9),
    ),
}

# --- 64 mm (manuel, vol. 1, p. 49)
MANUEL_64_MM = {
    ("SS", "Douglas-mélèze"): (
        (2.13, 11.0, 2.99, 15.5), (3.09, 12.5, 4.32, 17.5), (4.35, 14.3, 6.09, 20.0),
        (6.44, 16.1, 9.01, 22.6), (9.62, 18.9, 13.5, 26.4), (13.0, 20.9, 18.1, 29.2),
    ),
    ("SS", "Pruche-sapin"): (
        (2.07, 9.30, 2.90, 13.0), (2.99, 10.5, 4.19, 14.7), (4.21, 12.0, 5.90, 16.9),
        (6.24, 13.6, 8.74, 19.0), (9.33, 15.9, 13.1, 22.2), (12.6, 17.6, 17.6, 24.6),
    ),
    ("SS", "É-P-S"): (
        (2.13, 8.71, 2.99, 12.2), (3.09, 9.85, 4.32, 13.8), (4.35, 11.3, 6.09, 15.8),
        (6.44, 12.7, 9.01, 17.8), (9.62, 14.9, 13.5, 20.8), (13.0, 16.5, 18.1, 23.1),
    ),
    ("SS", "Nordiques"): (
        (1.37, 7.55, 1.92, 10.6), (1.98, 8.54, 2.78, 12.0), (2.79, 9.78, 3.91, 13.7),
        (4.13, 11.0, 5.79, 15.4), (6.18, 12.9, 8.65, 18.1), (8.32, 14.3, 11.7, 20.0),
    ),
    ("N°1/N°2", "Douglas-mélèze"): (
        (1.29, 11.0, 1.81, 15.5), (1.87, 12.5, 2.62, 17.5), (2.63, 14.3, 3.69, 20.0),
        (3.90, 16.1, 5.46, 22.6), (5.83, 18.9, 8.16, 26.4), (7.85, 20.9, 11.0, 29.2),
    ),
    ("N°1/N°2", "Pruche-sapin"): (
        (1.42, 9.30, 1.99, 13.0), (2.06, 10.5, 2.88, 14.7), (2.90, 12.0, 4.06, 16.9),
        (4.29, 13.6, 6.01, 19.0), (6.41, 15.9, 8.98, 22.2), (8.64, 17.6, 12.1, 24.6),
    ),
    ("N°1/N°2", "É-P-S"): (
        (1.53, 8.71, 2.14, 12.2), (2.21, 9.85, 3.09, 13.8), (3.11, 11.3, 4.35, 15.8),
        (4.60, 12.7, 6.44, 17.8), (6.88, 14.9, 9.63, 20.8), (9.27, 16.5, 13.0, 23.1),
    ),
    ("N°1/N°2", "Nordiques"): (
        (0.980, 7.55, 1.30, 10.6), (1.42, 8.54, 1.99, 12.0), (2.00, 9.78, 2.80, 13.7),
        (2.96, 11.0, 4.15, 15.4), (4.43, 12.9, 6.20, 18.1), (5.97, 14.3, 8.35, 20.0),
    ),
}

# --- 89 mm (manuel, vol. 1, p. 50)
MANUEL_89_MM = {
    ("SS", "Douglas-mélèze"): (
        (2.97, 15.4, 4.15, 21.5), (4.58, 18.5, 6.41, 25.9), (6.48, 21.3, 9.07, 29.8),
        (9.69, 24.3, 13.6, 34.0), (14.6, 28.6, 20.4, 40.1), (19.8, 31.9, 27.7, 44.7),
    ),
    ("SS", "Pruche-sapin"): (
        (2.88, 12.9, 4.03, 18.1), (4.44, 15.6, 6.22, 21.8), (6.28, 17.9, 8.79, 25.1),
        (9.40, 20.4, 13.2, 28.6), (14.2, 24.1, 19.8, 33.7), (19.2, 26.9, 26.9, 37.6),
    ),
    ("SS", "É-P-S"): (
        (2.97, 12.1, 4.15, 17.0), (4.58, 14.6, 6.41, 20.5), (6.48, 16.8, 9.07, 23.5),
        (9.69, 19.2, 13.6, 26.8), (14.6, 22.6, 20.4, 31.6), (19.8, 25.2, 27.7, 35.3),
    ),
    ("SS", "Nordiques"): (
        (1.91, 10.5, 2.67, 14.7), (2.94, 12.7, 4.12, 17.7), (4.16, 14.6, 5.82, 20.4),
        (6.23, 16.6, 8.72, 23.2), (9.38, 19.6, 13.1, 27.4), (12.7, 21.8, 17.8, 30.6),
    ),
    ("N°1/N°2", "Douglas-mélèze"): (
        (1.80, 15.4, 2.52, 21.5), (2.78, 18.5, 3.89, 25.9), (3.92, 21.3, 5.49, 29.8),
        (5.88, 24.3, 8.23, 34.0), (8.85, 28.6, 12.4, 40.1), (12.0, 31.9, 16.8, 44.7),
    ),
    ("N°1/N°2", "Pruche-sapin"): (
        (1.98, 12.9, 2.77, 18.1), (3.05, 15.6, 4.27, 21.8), (4.32, 17.9, 6.04, 25.1),
        (6.46, 20.4, 9.05, 28.6), (9.73, 24.1, 13.6, 33.7), (13.2, 26.9, 18.5, 37.6),
    ),
    ("N°1/N°2", "É-P-S"): (
        (2.12, 12.1, 2.97, 17.0), (3.28, 14.6, 4.59, 20.5), (4.63, 16.8, 6.48, 23.5),
        (6.93, 19.2, 9.71, 26.8), (10.4, 22.6, 14.6, 31.6), (14.2, 25.2, 19.8, 35.3),
    ),
    ("N°1/N°2", "Nordiques"): (
        (1.37, 10.5, 1.91, 14.7), (2.11, 12.7, 2.95, 17.7), (2.98, 14.6, 4.18, 20.4),
        (4.47, 16.6, 6.25, 23.2), (6.72, 19.6, 9.41, 27.4), (9.13, 21.8, 12.8, 30.6),
    ),
}

MANUEL = {38: MANUEL_38_MM, 64: MANUEL_64_MM, 89: MANUEL_89_MM}  # b, mm : tableau du manuel


# Indices des colonnes dans chaque ligne du manuel
M_R_SIMPLE, V_R_SIMPLE, M_R_CAS_2, V_R_CAS_2 = 0, 1, 2, 3

# Écarts du manuel (pas de la norme ni du moteur) : ces cases sont vérifiées à part, avec la valeur de
# la norme (voir test_ecart_du_manuel_nordiques_n1_n2_64_x_89). (classe, essence, b, d, colonne)
ECARTS_DU_MANUEL = {
    ("N°1/N°2", "Nordiques", 64, 89, M_R_SIMPLE),
    ("N°1/N°2", "Nordiques", 64, 89, M_R_CAS_2),
}


def _cas(indice: int, cas: str | None) -> list:
    """
    Cas de test d'une colonne du manuel : (essence, classe, b, d, cas de système, valeur du manuel).

    Les cases de ECARTS_DU_MANUEL sont exclues (vérifiées à part).
    """
    return [
        pytest.param(
            ESSENCES[essence], CLASSES[classe], b, d, cas, ligne[indice],
            id=f"{essence}-{classe}-{b}x{d}",
        )
        for b, tableau in MANUEL.items()
        for (classe, essence), lignes in tableau.items()
        for d, ligne in zip(HAUTEURS, lignes)
        if (classe, essence, b, d, indice) not in ECARTS_DU_MANUEL
    ]


@pytest.mark.parametrize("essence, classe, b, d, cas, M_r_du_manuel", _cas(M_R_SIMPLE, ELEMENT_SIMPLE))
def test_M_r_element_simple(essence, classe, b, d, cas, M_r_du_manuel):
    M_r = _M_r_du_moteur_en_kN_m(essence, classe, b, d, cas)
    assert M_r == pytest.approx(M_r_du_manuel, abs=_tolerance_d_arrondi(M_r_du_manuel))


@pytest.mark.parametrize("essence, classe, b, d, cas, M_r_du_manuel", _cas(M_R_CAS_2, SYSTEME_CAS_2))
def test_M_r_systeme_cas_2(essence, classe, b, d, cas, M_r_du_manuel):
    M_r = _M_r_du_moteur_en_kN_m(essence, classe, b, d, cas)
    assert M_r == pytest.approx(M_r_du_manuel, abs=_tolerance_d_arrondi(M_r_du_manuel))


@pytest.mark.parametrize("essence, classe, b, d, cas, V_r_du_manuel", _cas(V_R_SIMPLE, ELEMENT_SIMPLE))
def test_V_r_element_simple(essence, classe, b, d, cas, V_r_du_manuel):
    V_r = _V_r_du_moteur_en_kN(essence, classe, b, d, cas)
    assert V_r == pytest.approx(V_r_du_manuel, abs=_tolerance_d_arrondi(V_r_du_manuel))


@pytest.mark.parametrize("essence, classe, b, d, cas, V_r_du_manuel", _cas(V_R_CAS_2, SYSTEME_CAS_2))
def test_V_r_systeme_cas_2(essence, classe, b, d, cas, V_r_du_manuel):
    V_r = _V_r_du_moteur_en_kN(essence, classe, b, d, cas)
    assert V_r == pytest.approx(V_r_du_manuel, abs=_tolerance_d_arrondi(V_r_du_manuel))


def test_M_r_calcul_a_la_main():
    # Contrôle à la main d'une ligne du manuel, Douglas-mélèze Select Structural 38 x 89 mm :
    # f_b = 16.5 MPa (tableau 6.4), K_Zb = 1.7 (tableau 6.13, d = 89 mm, face étroite 38 mm),
    # S = 38 mm x (89 mm)² / 6 = 50 166.33 mm³,
    # M_r = 0.9 x 16.5 MPa x 50 166.33 mm³ x 1.7 x 1.0 = 1 266 449 N·mm = 1.27 kN·m
    # (manuel, p. 48 : 1.27 kN·m). Système de cas N° 2 : x 1.40 = 1.773 kN·m (manuel : 1.77 kN·m).
    assert _M_r_du_moteur_en_kN_m("df", "ss", 38, 89, ELEMENT_SIMPLE) == pytest.approx(1.2664491, rel=1e-6)
    assert _M_r_du_moteur_en_kN_m("df", "ss", 38, 89, SYSTEME_CAS_2) == pytest.approx(1.7730287, rel=1e-6)


def test_V_r_calcul_a_la_main():
    # Contrôle à la main, Douglas-mélèze Select Structural 38 x 89 mm :
    # f_v = 1.9 MPa (tableau 6.4), K_Zv = 1.7 (tableau 6.13), A_n = 38 mm x 89 mm = 3382 mm²,
    # V_r = 0.9 x 1.9 MPa x (2 x 3382 mm² / 3) x 1.7 = 6554.32 N = 6.55 kN (manuel, p. 48 : 6.55 kN).
    # Système de cas N° 2 : x 1.40 = 9176.04 N = 9.18 kN (manuel : 9.18 kN).
    assert _V_r_du_moteur_en_kN("df", "ss", 38, 89, ELEMENT_SIMPLE) == pytest.approx(6.554316, rel=1e-6)
    assert _V_r_du_moteur_en_kN("df", "ss", 38, 89, SYSTEME_CAS_2) == pytest.approx(9.1760424, rel=1e-6)


def test_ecart_du_manuel_nordiques_n1_n2_64_x_89():
    # Le manuel (p. 49) donne M_r = 0.980 kN·m (élément simple) et 1.30 kN·m (système de cas N° 2) pour
    # les Nordiques N° 1/N° 2, 64 x 89 mm. La norme donne :
    # f_b = 7.6 MPa (tableau 6.4, p. 51 de CSA O86:19), K_Zb = 1.7 (tableau 6.13, d = 89 mm),
    # S = 64 mm x (89 mm)² / 6 = 84 490.67 mm³,
    # M_r = 0.9 x 7.6 MPa x 84 490.67 mm³ x 1.7 = 982 457 N·mm = 0.982 kN·m (manuel : 0.980 kN·m) ;
    # cas 2 : x 1.40 = 1 375 440 N·mm = 1.38 kN·m (manuel : 1.30 kN·m).
    # Contrôles : la ligne 38 x 89 mm du manuel (0.583 kN·m) donne bien 0.583 x 64 mm / 38 mm = 0.982 kN·m ;
    # dans toutes les autres lignes, le cas 2 vaut 1.40 fois l'élément simple, mais 1.30 / 0.980 = 1.33.
    # Le moteur garde la valeur de la norme.
    assert _M_r_du_moteur_en_kN_m("ns", "n1-n2", 64, 89, ELEMENT_SIMPLE) == pytest.approx(0.98245747, rel=1e-6)
    assert _M_r_du_moteur_en_kN_m("ns", "n1-n2", 64, 89, SYSTEME_CAS_2) == pytest.approx(1.37544046, rel=1e-6)
