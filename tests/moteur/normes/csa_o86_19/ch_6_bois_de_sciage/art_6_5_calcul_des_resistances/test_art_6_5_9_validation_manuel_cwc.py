"""
Validation de 6.5.9 (flexion et compression combinées, CSA O86:19, p. 74) avec les tableaux de
sélection de mur d'ossature (charges combinées) du Manuel de calcul des charpentes en bois 2021 (CWC),
vol. 1, p. 263 et 270.

Les valeurs attendues viennent du manuel : elles sont indépendantes du code de Datum (CLAUDE.md). Le
manuel est dans le dépôt privé datum-retours (« Do not distribute ») : seules les valeurs de P'_r et de
w'_r sont reprises ici, pour vérifier le calcul.

Ce que donnent les tableaux du manuel (vol. 1, p. 259) : pour chaque montant de mur, des paires
(P'_r, w'_r) qui satisfont l'équation d'interaction de 6.5.9 à 1.0 exactement :
    (P_f / P_r)² + (M_f / M_r) [1 / (1 - P_f / P_E)] = 1
    - P'_r : charge axiale de 0.1 P_r à 0.8 P_r (une ligne par dixième), kN ;
    - w'_r : charge latérale uniforme maximale concomitante, kN/m, avec M_f à mi-hauteur :
        e = 0   : M_f = w'_r L² / 8 ;
        e = d/6 : M_f = w'_r L² / 8 + P'_r e / 2 (charge excentrique en haut et concentrique en bas,
                  manuel, p. 263, note 3 : le moment P'_r e varie de P'_r e en haut à 0 en bas).

Conditions des tableaux (liste de contrôle du manuel, p. 261) : courte durée d'application de la charge
(K_D = 1.15, tableau 5.1, p. 42), milieu sec (K_S = 1.0), bois non traité (K_T = 1.0), montants articulés
aux deux extrémités (K_e = 1.0, L_e = L), flambage selon l'axe faible empêché par le revêtement (K_L = 1.0,
flambage selon la grande face d seulement) et système de cas 2 (K_H du tableau 6.12, p. 62 :
1.40 en flexion et 1.10 en compression parallèle au fil). Le calcul passe par toute la chaîne du moteur :
    f_c, f_b, E_05 : tableau 6.4 (resistances_prevues(), 6.3) ;
    K_H            : tableau 6.12 (K_H(), 6.4.4) ;
    K_Zb           : tableau 6.13 (K_Z(), 6.4.5) ;
    P_r            : phi F_c A K_Zc K_C (6.5.5.2) ;
    M_r            : phi F_b S K_Zb K_L (6.5.3.2) ;
    P_E            : pi² E_05 K_SE K_T I / L_e² (6.5.9) ;
    équation       : equation_d_interaction_en_compression() (6.5.9).

Le manuel arrondit à 3 chiffres significatifs : la tolérance est la moitié du dernier chiffre affiché
(ex. 1.65 kN/m : +/- 0.005 kN/m ; 0.815 kN/m : +/- 0.0005 kN/m). Une case « < 0.1 » du manuel est vérifiée
comme w'_r < 0.1 kN/m. Une case vide n'est pas vérifiée : le manuel la laisse vide quand C_C dépasse 50
(38 x 89 mm de 5.0 m et plus : 5000 mm / 89 mm = 56) ou quand la combinaison dépasse la capacité
(p. 263, note 4). Aux cases vides de la colonne e = d/6, le moteur donne w'_r < 0.1 kN/m (ou négative),
sauf à 38 x 184 mm, L = 3.0 m, ligne 0.7 P_r des deux tableaux : 0.595 kN/m (D-M Sel) et 0.632 kN/m
(É-P-S N° 1/N° 2). La raison de ces deux cases vides n'est pas expliquée par le manuel.
"""

import math

import pytest

from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_3_resistances_prevues_et_modules_d_elasticite import (  # noqa: E501
    resistances_prevues,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_4_coefficients_de_correction import (
    CAS_2,
    COMPRESSION_PARALLELE,
    FLEXION,
    K_H,
    K_Z,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances.art_6_5_3_resistance_au_moment_de_flexion import (  # noqa: E501
    F_b,
    M_r,
    S,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances.art_6_5_5_resistance_a_la_compression_parallele_au_fil import (  # noqa: E501
    C_C,
    F_c,
    K_C,
    K_Zc,
    L_e,
    P_r,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances.art_6_5_9_resistance_a_la_flexion_et_a_la_charge_axiale_combinees import (  # noqa: E501
    AXE_FORT,
    I,
    P_E,
    equation_d_interaction_en_compression,
)

b = 38  # mm, épaisseur des montants des tableaux du manuel
K_D_COURTE_DUREE = 1.15  # tableau 5.1 (p. 42) : durée d'application « courte » (liste de contrôle, p. 261)
K_e = 1.0  # montants articulés aux deux extrémités (liste de contrôle du manuel, p. 261)

# Case « < 0.1 » du manuel (w'_r inférieure à 0.1 kN/m)
MOINS_DE_0_1 = "< 0.1"


def _tolerance_d_arrondi(valeur_du_manuel: float) -> float:
    """
    Moitié du dernier chiffre d'une valeur arrondie à 3 chiffres significatifs (même unité).

    Ex. 1.65 kN/m : 0.005 kN/m ; 0.815 kN/m : 0.0005 kN/m ; 10.9 kN : 0.05 kN.
    """
    exposant = math.floor(math.log10(abs(valeur_du_manuel)))
    return 0.5 * 10 ** (exposant - 2)


def _montant_du_moteur(essence: str, classe: str, d: float, L: float) -> tuple[float, float, float]:
    """
    P_r, M_r et P_E d'un montant de 38 mm x d, calculés par le moteur aux conditions du manuel.

    Args:
        essence (str): Code du groupe d'essences de la base de données (tableau 6.4).
        classe (str): Code de la classe.
        d (float): Grande face du montant, mm (flambage et flexion selon cette dimension).
        L (float): Hauteur du montant, mm.

    Returns:
        tuple[float, float, float]: P_r (N), M_r (N·mm) et P_E (N).
    """
    r = resistances_prevues("Lumber", essence, classe)

    # 6.5.5.2 : compression parallèle au fil, flambage selon d (axe faible retenu par le revêtement)
    F_c_corrigee = F_c(r.f_c, K_D=K_D_COURTE_DUREE, K_H=K_H(COMPRESSION_PARALLELE, CAS_2))  # MPa
    K_Zc_du_montant = K_Zc(d, L)
    longueur_effective = L_e(K_e, L)  # mm
    K_C_du_montant = K_C(F_c_corrigee, K_Zc_du_montant, C_C(longueur_effective, d), r.E_05)
    P_r_du_montant = P_r(F_c_corrigee, b * d, K_Zc_du_montant, K_C_du_montant)  # N

    # 6.5.3.2 : flexion selon d, K_L = 1.0 (revêtement fixé à la face comprimée)
    F_b_corrigee = F_b(r.f_b, K_D=K_D_COURTE_DUREE, K_H=K_H(FLEXION, CAS_2))  # MPa
    M_r_du_montant = M_r(F_b_corrigee, S(b, d), K_Z(FLEXION, b, d, "Lumber"))  # N·mm

    # 6.5.9 : P_E dans le plan du moment (selon d), K_SE = K_T = 1.0
    P_E_du_montant = P_E(r.E_05, K_SE=1, K_T=1, I=I(b, d, AXE_FORT), L_e=longueur_effective)  # N
    return P_r_du_montant, M_r_du_montant, P_E_du_montant


def _w_r_maximal(P: float, e: float, L: float, P_r_: float, M_r_: float, P_E_: float) -> float:
    """
    Charge latérale uniforme w'_r (kN/m) qui amène l'équation d'interaction de 6.5.9 à 1.0 sous P.

    L'équation est linéaire en M_f : on obtient le terme de compression (M_f = 0 N·mm) et le
    coefficient d'amplification (M_f = M_r) avec equation_d_interaction_en_compression() du moteur, puis
        M_f maximal = M_r (1 - terme de compression) / amplification ;
        w'_r = 8 (M_f maximal - P e / 2) / L² (moment à mi-hauteur, P e / 2 nul si e = 0 mm).

    Args:
        P (float): Charge axiale P'_r, N.
        e (float): Excentricité en haut du montant, mm.
        L (float): Hauteur du montant, mm.
        P_r_ (float): P_r, N.
        M_r_ (float): M_r, N·mm.
        P_E_ (float): P_E, N.

    Returns:
        float: w'_r, kN/m (N/mm = kN/m).
    """
    terme_de_compression = equation_d_interaction_en_compression(P, P_r_, 0, M_r_, P_E_)
    amplification = equation_d_interaction_en_compression(P, P_r_, M_r_, M_r_, P_E_) - terme_de_compression
    M_f_maximal = M_r_ * (1 - terme_de_compression) / amplification  # N·mm
    return 8 * (M_f_maximal - P * e / 2) / L**2  # N/mm = kN/m


# Valeurs du manuel. Pour chaque (d en mm, L en m) : 8 lignes (P'_r en kN, w'_r en kN/m à e = 0,
# w'_r en kN/m à e = d/6), de 0.1 P_r à 0.8 P_r. None : case vide.

# --- Douglas-mélèze, Select Structural (manuel, vol. 1, p. 263)
MANUEL_DOUGLAS_MELEZE_SELECT_STRUCTURAL = {
    (89, 3.0): [
        (1.67, 1.65, 1.64), (3.34, 1.46, 1.44), (5.00, 1.25, 1.22), (6.67, 1.03, 0.990),
        (8.34, 0.815, 0.760), (10.0, 0.602, 0.536), (11.7, 0.406, 0.329), (13.3, 0.234, 0.146),
    ],
    (89, 4.0): [
        (0.796, 0.941, 0.938), (1.59, 0.846, 0.840), (2.39, 0.738, 0.730), (3.18, 0.623, 0.612),
        (3.98, 0.505, 0.490), (4.78, 0.386, 0.369), (5.57, 0.272, 0.252), (6.37, 0.167, 0.144),
    ],
    (140, 3.0): [
        (6.20, 3.38, 3.31), (12.4, 3.00, 2.87), (18.6, 2.59, 2.40), (24.8, 2.15, 1.89),
        (31.0, 1.71, 1.39), (37.2, 1.28, 0.892), (43.4, 0.874, 0.424), (49.6, 0.515, None),
    ],
    (140, 4.0): [
        (3.69, 1.89, 1.87), (7.38, 1.67, 1.63), (11.1, 1.43, 1.37), (14.8, 1.18, 1.09),
        (18.5, 0.927, 0.819), (22.1, 0.683, 0.554), (25.8, 0.459, 0.308), (29.5, 0.263, None),
    ],
    (140, 5.0): [
        (2.23, 1.22, 1.21), (4.45, 1.08, 1.06), (6.68, 0.933, 0.908), (8.91, 0.776, 0.742),
        (11.1, 0.616, 0.575), (13.4, 0.461, 0.411), (15.6, 0.316, 0.257), (17.8, 0.186, 0.120),
    ],
    (140, 6.0): [
        (1.40, 0.851, 0.847), (2.80, 0.764, 0.756), (4.21, 0.666, 0.655), (5.61, 0.561, 0.546),
        (7.01, 0.453, 0.435), (8.41, 0.345, 0.324), (9.82, 0.243, 0.217), (11.2, 0.148, 0.119),
    ],
    (140, 7.0): [
        (0.926, 0.630, 0.628), (1.85, 0.570, 0.567), (2.78, 0.502, 0.497), (3.70, 0.428, 0.421),
        (4.63, 0.351, 0.342), (5.55, 0.272, 0.262), (6.48, 0.195, 0.183), (7.40, 0.123, 0.109),
    ],
    (184, 3.0): [
        (10.9, 5.09, 4.94), (21.8, 4.63, 4.33), (32.6, 4.09, 3.65), (43.5, 3.51, 2.91),
        (54.4, 2.89, 2.15), (65.3, 2.26, 1.37), (76.2, 1.63, None), (87.1, 1.04, None),
    ],
    (184, 4.0): [
        (7.69, 2.82, 2.76), (15.4, 2.51, 2.40), (23.1, 2.18, 2.00), (30.7, 1.82, 1.58),
        (38.4, 1.45, 1.16), (46.1, 1.09, 0.737), (53.8, 0.753, 0.340), (61.5, 0.449, None),
    ],
    (184, 5.0): [
        (5.24, 1.79, 1.77), (10.5, 1.59, 1.54), (15.7, 1.37, 1.29), (20.9, 1.13, 1.03),
        (26.2, 0.892, 0.764), (31.4, 0.662, 0.508), (36.7, 0.448, 0.268), (41.9, 0.260, None),
    ],
    (184, 6.0): [
        (3.57, 1.25, 1.24), (7.13, 1.11, 1.08), (10.7, 0.955, 0.918), (14.3, 0.792, 0.743),
        (17.8, 0.628, 0.567), (21.4, 0.468, 0.395), (25.0, 0.319, 0.234), (28.5, 0.187, None),
    ],
    (184, 7.0): [
        (2.47, 0.922, 0.915), (4.95, 0.823, 0.811), (7.42, 0.713, 0.695), (9.89, 0.597, 0.572),
        (12.4, 0.478, 0.447), (14.8, 0.360, 0.323), (17.3, 0.250, 0.206), (19.8, 0.150, 0.100),
    ],
}

# --- É-P-S, N° 1/N° 2 (manuel, vol. 1, p. 270 ; tableau de l'exemple de mur d'ossature, p. 259 à 262)
MANUEL_EPS_N1_N2 = {
    (89, 3.0): [
        (1.21, 1.19, 1.18), (2.42, 1.06, 1.04), (3.63, 0.911, 0.887), (4.84, 0.758, 0.726),
        (6.05, 0.603, 0.563), (7.26, 0.451, 0.403), (8.47, 0.309, 0.254), (9.67, 0.183, 0.119),
    ],
    (89, 4.0): [
        (0.593, 0.674, 0.672), (1.19, 0.607, 0.603), (1.78, 0.532, 0.525), (2.37, 0.450, 0.441),
        (2.96, 0.366, 0.355), (3.56, 0.281, 0.268), (4.15, 0.200, 0.184), (4.74, 0.123, 0.106),
    ],
    (140, 3.0): [
        (4.17, 2.44, 2.40), (8.35, 2.19, 2.11), (12.5, 1.92, 1.79), (16.7, 1.62, 1.45),
        (20.9, 1.31, 1.10), (25.0, 1.01, 0.747), (29.2, 0.712, 0.409), (33.4, 0.438, None),
    ],
    (140, 4.0): [
        (2.60, 1.36, 1.35), (5.21, 1.21, 1.18), (7.81, 1.05, 1.00), (10.4, 0.875, 0.814),
        (13.0, 0.698, 0.622), (15.6, 0.525, 0.433), (18.2, 0.361, 0.255), (20.8, 0.215, None),
    ],
    (140, 5.0): [
        (1.62, 0.873, 0.867), (3.24, 0.780, 0.768), (4.85, 0.677, 0.659), (6.47, 0.567, 0.543),
        (8.09, 0.454, 0.424), (9.71, 0.344, 0.307), (11.3, 0.239, 0.196), (12.9, 0.144, MOINS_DE_0_1),
    ],
    (140, 6.0): [
        (1.04, 0.610, 0.607), (2.07, 0.549, 0.544), (3.11, 0.480, 0.472), (4.15, 0.406, 0.395),
        (5.19, 0.329, 0.316), (6.22, 0.253, 0.237), (7.26, 0.179, 0.160), (8.30, 0.110, MOINS_DE_0_1),
    ],
    (140, 7.0): [
        (0.692, 0.451, 0.450), (1.38, 0.409, 0.406), (2.08, 0.361, 0.357), (2.77, 0.308, 0.303),
        (3.46, 0.253, 0.247), (4.15, 0.197, 0.189), (4.84, 0.142, 0.133),
        (5.54, MOINS_DE_0_1, MOINS_DE_0_1),
    ],
    (184, 3.0): [
        (7.00, 3.68, 3.58), (14.0, 3.38, 3.19), (21.0, 3.03, 2.74), (28.0, 2.63, 2.25),
        (35.0, 2.20, 1.73), (42.0, 1.76, 1.18), (49.0, 1.30, None), (56.0, 0.847, None),
    ],
    (184, 4.0): [
        (5.16, 2.04, 2.00), (10.3, 1.84, 1.76), (15.5, 1.61, 1.49), (20.7, 1.37, 1.21),
        (25.8, 1.11, 0.913), (31.0, 0.856, 0.619), (36.1, 0.609, 0.332), (41.3, 0.378, None),
    ],
    (184, 5.0): [
        (3.65, 1.29, 1.28), (7.30, 1.16, 1.12), (11.0, 1.00, 0.950), (14.6, 0.841, 0.770),
        (18.3, 0.675, 0.586), (21.9, 0.511, 0.404), (25.6, 0.356, 0.230), (29.2, 0.214, None),
    ],
    (184, 6.0): [
        (2.55, 0.898, 0.889), (5.11, 0.802, 0.785), (7.66, 0.696, 0.670), (10.2, 0.583, 0.548),
        (12.8, 0.467, 0.423), (15.3, 0.353, 0.301), (17.9, 0.245, 0.184), (20.4, 0.147, MOINS_DE_0_1),
    ],
    (184, 7.0): [
        (1.80, 0.661, 0.657), (3.61, 0.593, 0.584), (5.41, 0.517, 0.503), (7.22, 0.435, 0.417),
        (9.02, 0.351, 0.328), (10.8, 0.267, 0.240), (12.6, 0.187, 0.156), (14.4, 0.114, MOINS_DE_0_1),
    ],
}

TABLEAUX = {
    ("df", "ss"): ("D-M-Sel", MANUEL_DOUGLAS_MELEZE_SELECT_STRUCTURAL),
    ("spf", "n1-n2"): ("EPS-N1N2", MANUEL_EPS_N1_N2),
}

CAS = [
    pytest.param(essence, classe, d, L_en_m, ligne, valeurs, id=f"{nom}-38x{d}-{L_en_m}m-{ligne}P_r")
    for (essence, classe), (nom, tableau) in TABLEAUX.items()
    for (d, L_en_m), lignes in tableau.items()
    for ligne, valeurs in enumerate(lignes, start=1)
]


def _verifier_w_r(w_r_du_moteur: float, w_r_du_manuel) -> None:
    """Compare w'_r du moteur à une case du manuel (valeur, « < 0.1 » ou vide)."""
    if w_r_du_manuel is None:
        return  # case vide du manuel : rien à comparer
    if w_r_du_manuel == MOINS_DE_0_1:
        assert w_r_du_moteur < 0.1  # kN/m
        return
    assert w_r_du_moteur == pytest.approx(w_r_du_manuel, abs=_tolerance_d_arrondi(w_r_du_manuel))


@pytest.mark.parametrize("essence, classe, d, L_en_m, ligne, valeurs", CAS)
def test_tableaux_de_mur_d_ossature(essence, classe, d, L_en_m, ligne, valeurs):
    P_du_manuel, w_r_e_nulle, w_r_e_d_sur_6 = valeurs
    L = L_en_m * 1000  # m -> mm
    P_r_, M_r_, P_E_ = _montant_du_moteur(essence, classe, d, L)

    # P'_r : ligne n du tableau = n/10 de P_r (de 0.1 P_r à 0.8 P_r, manuel, p. 259)
    P = ligne / 10 * P_r_  # N
    assert P / 1000 == pytest.approx(P_du_manuel, abs=_tolerance_d_arrondi(P_du_manuel))

    _verifier_w_r(_w_r_maximal(P, 0, L, P_r_, M_r_, P_E_), w_r_e_nulle)
    _verifier_w_r(_w_r_maximal(P, d / 6, L, P_r_, M_r_, P_E_), w_r_e_d_sur_6)


def test_nombre_de_cas():
    # 2 tableaux x 12 combinaisons (d, L) x 8 lignes = 192 cas, chacun avec P'_r et deux w'_r
    assert len(CAS) == 192


def test_exemple_du_manuel_a_la_main():
    # Exemple de mur d'ossature du manuel (p. 259 à 262) : É-P-S N° 1/N° 2, 38 x 140 mm, L = 3.0 m,
    # cas de charge N° 1, P'_r = 29.2 kN et w'_r = 0.712 kN/m (e = 0). Contrôle à la main :
    #   Tableau 6.4 (p. 51) : f_c = 11.5 MPa, f_b = 11.8 MPa, E_05 = 6500 MPa
    #   F_c = 11.5 MPa x 1.15 x 1.10 = 14.5475 MPa
    #   K_Zc = 6.3 (140 mm x 3000 mm)^-0.13 = 1.1704 ; C_C = 3000 mm / 140 mm = 21.429
    #   K_C = [1 + 14.5475 MPa x 1.1704 x 21.429³ / (35 x 6500 MPa)]^-1 = [1 + 0.73638]^-1 = 0.57591
    #   P_r = 0.8 x 14.5475 MPa x 5320 mm² x 1.1704 x 0.57591 = 41 731 N
    #   P'_r = 0.7 P_r = 29 212 N = 29.2 kN (manuel : 29.2 kN)
    #   F_b = 11.8 MPa x 1.15 x 1.40 = 18.998 MPa ; S = 38 mm x (140 mm)² / 6 = 124 133 mm³
    #   M_r = 0.9 x 18.998 MPa x 124 133 mm³ x 1.4 (K_Zb, tableau 6.13) = 2 971 439 N·mm
    #   P_E = pi² x 6500 MPa x 8 689 333 mm⁴ / (3000 mm)² = 61 938 N
    #   w'_r = 8 x 2 971 439 N·mm x (1 - 0.7²) x (1 - 29 212 N / 61 938 N) / (3000 mm)²
    #        = 8 x 2 971 439 N·mm x 0.51 x 0.52837 / 9 000 000 mm² = 0.7117 N/mm = 0.712 kN/m
    #        (manuel : 0.712 kN/m)
    P_r_, M_r_, P_E_ = _montant_du_moteur("spf", "n1-n2", 140, 3000)
    assert P_r_ == pytest.approx(41_731, abs=1)  # N
    assert M_r_ == pytest.approx(2_971_439, abs=1)  # N·mm
    assert P_E_ == pytest.approx(61_938, abs=1)  # N
    assert _w_r_maximal(0.7 * P_r_, 0, 3000, P_r_, M_r_, P_E_) == pytest.approx(0.7117, abs=0.0001)  # kN/m
