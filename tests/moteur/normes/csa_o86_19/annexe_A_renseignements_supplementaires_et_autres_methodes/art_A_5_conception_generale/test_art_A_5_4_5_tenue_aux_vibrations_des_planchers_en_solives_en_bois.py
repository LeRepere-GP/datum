"""
Tests de A.5.4.5 Tenue aux vibrations des planchers en solives en bois (CSA O86:19, p. 296 à 300).

Valeurs attendues calculées à la main (calculatrice) à partir des équations de la norme.

Plancher de base (cas 1, sans revêtement) : solives de 38 × 235 mm à 400 mm c/c, portée ℓ = 4.0 m,
OSB de 15 mm cloué (tableau A.1 : EI_s∥ = 1400 N•m²/m, EI_s⊥ = 300 N•m²/m, EA_s⊥ = 3.6 × 10⁷ N/m,
ρ_s = 600 kg/m³). Valeurs rondes pour la solive : EI_joist = 400 000 N•m², EA_joist = 8.5 × 10⁷ N,
m_J = 4.0 kg/m. L_1 = 1.22 m est une entrée de test (largeur des panneaux, question à l'utilisateur).

Cas 2 : le même plancher avec 38 mm de béton (tableau A.2 : E_c = 22 × 10⁹ N/m², ρ_c = 2300 kg/m³),
EA_c = E_c t_c = 22 × 10⁹ N/m² × 0.038 m = 8.36 × 10⁸ N/m (EA_c_beton()) et L_1 = ℓ = 4.0 m
(portée du plancher revêtu).
"""

import pytest

from moteur.normes.csa_o86_19.annexe_A_renseignements_supplementaires_et_autres_methodes.art_A_5_conception_generale import (  # noqa: E501
    art_A_5_4_5_tenue_aux_vibrations_des_planchers_en_solives_en_bois as a545,
)

# Données communes, m, N, kg
b_1 = 0.4  # m
l = 4.0  # m
d = 0.235  # m
t_s = 0.015  # m
EI_joist = 400_000.0  # N•m²
EA_joist = 8.5e7  # N
m_J = 4.0  # kg/m
# EI_s∥ et EI_s⊥ en N•m²/m, EA_s∥ et EA_s⊥ en N/m, rho_s en kg/m³ (panneau du tableau A.1)
EI_s_par, EI_s_perp, EA_s_par, EA_s_perp, rho_s = 1400, 300, 5.6e7, 3.6e7, 600

# Cas 2 : béton de 38 mm
t_c = 0.038  # m
E_c = 22e9  # N/m²
EA_c = 8.36e8  # N/m


# --------------------------------------------------------------------------------------------------
# A.5.4.5.1.1 EI_eff
# --------------------------------------------------------------------------------------------------


def test_EI_c():
    # 22e9 N/m² × 0.038³ m³ / 12 = 22e9 × 5.4872e-5 / 12 = 100 598.67 N•m
    assert a545.EI_c(E_c, t_c) == pytest.approx(100_598.667)
    assert a545.EI_c(E_c, 0) == 0  # sans revêtement


def test_EI_u():
    # Cas 1 : 400 000 + 0.4 m × (300 + 0) = 400 120 N•m²
    assert a545.EI_u(EI_joist, b_1, EI_s_perp, 0) == pytest.approx(400_120)
    # Cas 2 : 400 000 + 0.4 × (300 + 100 598.667) = 440 359.47 N•m²
    assert a545.EI_u(EI_joist, b_1, EI_s_perp, 100_598.667) == pytest.approx(440_359.47)


def test_EA_c_beton():
    # Cas 2 : 22e9 N/m² × 0.038 m = 8.36e8 N/m
    assert a545.EA_c_beton(E_c, t_c) == pytest.approx(EA_c)
    assert a545.EA_c_beton(E_c, 0) == 0  # sans revêtement


def test_EA_c_panneau_de_bois():
    # Décision de l'utilisateur (PR #148) : EA_c = EA_s⊥ du tableau A.1 pour le panneau de revêtement
    # OSB de 15 mm : 3.6e7 N/m (et non E_c t_c = 12 × 300 / 0.015³ × 0.015 = 1.6e7 N/m)
    assert a545.EA_c_panneau_de_bois(3.6e7) == 3.6e7


def test_EA_1():
    # Sans revêtement : EA_1 = EA_s⊥ = 3.6e7 N/m
    assert a545.EA_1(EA_s_perp, 0) == 3.6e7
    # Béton : EA_1 = 3.6e7 N/m + 8.36e8 N/m = 8.72e8 N/m
    assert a545.EA_1(EA_s_perp, EA_c) == pytest.approx(8.72e8)


@pytest.mark.parametrize(
    "colles, revetement, attendu",
    [
        (False, False, 5e6),  # joints mécaniques
        (True, False, 1e8),  # joints collés
        (False, True, 5e6),  # revêtement
        (True, True, 5e6),  # collé avec revêtement : « ou lorsqu'il y a un revêtement »
    ],
)
def test_S_1(colles, revetement, attendu):
    assert a545.S_1(colles, revetement) == attendu


def test_L_1_par_defaut_sans_revetement():
    # Décision de l'utilisateur (PR #148) : 1.22 m (4 pi) par défaut, au lieu de 1.2192 m fixe
    assert a545.L_1_PAR_DEFAUT_SANS_REVETEMENT == 1.22


def test_EA_1_barre():
    # Cas 1 : 0.4 × 3.6e7 / (1 + 10 × 0.4 × 3.6e7 / (5e6 × 1.22²))
    #       = 1.44e7 / (1 + 1.44e8 / 7.442e6) = 1.44e7 / 20.3496 = 707 629.3 N
    assert a545.EA_1_barre(b_1, 3.6e7, 5e6, 1.22) == pytest.approx(707_629.32)
    # Cas 2 : 0.4 × 8.72e8 / (1 + 10 × 0.4 × 8.72e8 / (5e6 × 16)) = 3.488e8 / 44.6 = 7 820 627.8 N
    assert a545.EA_1_barre(b_1, 8.72e8, 5e6, 4.0) == pytest.approx(7_820_627.8)


def test_EA_1_barre_joints_colles_plus_rigide():
    # S_1 plus grand (joints collés) : moins de glissement, EA̅_1 plus grand
    assert a545.EA_1_barre(b_1, 3.6e7, 1e8, 1.22) > a545.EA_1_barre(b_1, 3.6e7, 5e6, 1.22)


def test_A_barre():
    # A̅ = EA_joist + EA̅_1 = 8.5e7 N + 707 629.32 N = 85 707 629.32 N
    assert a545.A_barre(EA_joist, 707_629.32) == pytest.approx(85_707_629.32)


def test_h_1():
    # Cas 1 : 0.235 / 2 + (3.6e7 × 0.015 / 2) / 3.6e7 = 0.1175 + 0.0075 = 0.125 m
    assert a545.h_1(d, EA_s_perp, t_s, 0, 0) == pytest.approx(0.125)
    # Cas 2 : 0.1175 + (3.6e7 × 0.0075 + 8.36e8 × (0.015 + 0.019)) / 8.72e8
    #       = 0.1175 + (2.7e5 + 2.8424e7) / 8.72e8 = 0.1175 + 0.032906 = 0.150406 m
    assert a545.h_1(d, EA_s_perp, t_s, EA_c, t_c) == pytest.approx(0.150406, abs=1e-6)


def test_y_barre():
    # Cas 1 : 0.125 × 707 629.32 / 85 707 629.32 = 0.00103204 m
    assert a545.y_barre(0.125, 707_629.32, 85_707_629.32) == pytest.approx(0.00103204, rel=1e-5)


def test_EI_eff_cas_1():
    # 400 120 + 707 629.32 × 0.125² - 85 707 629.32 × 0.00103204² = 411 085.4 N•m²
    EA_1_barre = a545.EA_1_barre(b_1, a545.EA_1(EA_s_perp, 0), a545.S_1(False, False), 1.22)
    A_barre = a545.A_barre(EA_joist, EA_1_barre)
    h_1 = a545.h_1(d, EA_s_perp, t_s, 0, 0)
    y_barre = a545.y_barre(h_1, EA_1_barre, A_barre)
    EI_u = a545.EI_u(EI_joist, b_1, EI_s_perp, 0)
    assert a545.EI_eff(EI_u, EA_1_barre, h_1, A_barre, y_barre) == pytest.approx(411_085.4, rel=1e-6)


def test_EI_eff_cas_2_beton():
    # 440 359.47 + 7 820 627.8 × 0.150406² - (8.5e7 + 7 820 627.8) × 0.0126725² = 602 371.1 N•m²
    EI_c = a545.EI_c(E_c, t_c)
    EA_1_barre = a545.EA_1_barre(b_1, a545.EA_1(EA_s_perp, EA_c), a545.S_1(False, True), l)
    A_barre = a545.A_barre(EA_joist, EA_1_barre)
    h_1 = a545.h_1(d, EA_s_perp, t_s, EA_c, t_c)
    y_barre = a545.y_barre(h_1, EA_1_barre, A_barre)
    EI_u = a545.EI_u(EI_joist, b_1, EI_s_perp, EI_c)
    assert a545.EI_eff(EI_u, EA_1_barre, h_1, A_barre, y_barre) == pytest.approx(602_371.1, rel=1e-6)


def test_EI_eff_sans_glissement_de_solive():
    # EA_joist = 0 : Ā = EA̅_1, ȳ = h_1, EI_eff = EI_u (le sous-plancher seul n'ajoute rien par
    # l'effet composite)
    assert a545.EI_eff(1000, 50, 0.1, 50, 0.1) == pytest.approx(1000)


# --------------------------------------------------------------------------------------------------
# A.5.4.5.1.2 m_L
# --------------------------------------------------------------------------------------------------


def test_m_L_sans_revetement():
    # 4.0 + 600 × 0.015 × 0.4 = 4.0 + 3.6 = 7.6 kg/m
    assert a545.m_L(m_J, rho_s, t_s, b_1) == pytest.approx(7.6)


def test_m_L_avec_beton():
    # 7.6 + 2300 × 0.038 × 0.4 = 7.6 + 34.96 = 42.56 kg/m
    assert a545.m_L(m_J, rho_s, t_s, b_1, 2300, t_c) == pytest.approx(42.56)


# --------------------------------------------------------------------------------------------------
# A.5.4.5.1.3 K_tss
# --------------------------------------------------------------------------------------------------


def test_K_j():
    # 411 085.42 / 4³ = 6423.21 N/m
    assert a545.K_j(411_085.42, l) == pytest.approx(6423.21, rel=1e-6)


def test_h_3():
    # (0.015 + 0.038) / 2 = 0.0265 m
    assert a545.h_3(t_s, t_c) == pytest.approx(0.0265)
    assert a545.h_3(t_s, 0) == pytest.approx(0.0075)


def test_K_L_sous_plancher_seulement():
    # 0.585 × 4 × 1400 / 0.4³ = 3276 / 0.064 = 51 187.5 N/m
    assert a545.K_L_sous_plancher_seulement(l, EI_s_par, b_1) == pytest.approx(51_187.5)


def test_K_L_sous_plancher_et_revetement():
    # 0.585 × 4 × (1400 + 100 598.667 + 8.36e8 × 5.6e7 / 8.92e8 × 0.0265²) / 0.4³
    # 8.36e8 × 5.6e7 / 8.92e8 = 52 484 305 N/m ; × 0.0265² = 36 857.1 N•m
    # = 2.34 × (1400 + 100 598.667 + 36 857.1) / 0.064 = 2.34 × 138 855.8 / 0.064 = 5 076 914 N/m
    K_L = a545.K_L_sous_plancher_et_revetement(l, EI_s_par, 100_598.667, EA_c, EA_s_par, 0.0265, b_1)
    assert K_L == pytest.approx(5_076_914, rel=1e-6)


def test_K_L_revetement_nul_egal_sous_plancher_seulement():
    # Sans revêtement (EI_c = EA_c = 0), les deux équations de K_L donnent la même valeur
    assert a545.K_L_sous_plancher_et_revetement(l, EI_s_par, 0, 0, EA_s_par, 0.0075, b_1) == (
        pytest.approx(a545.K_L_sous_plancher_seulement(l, EI_s_par, b_1))
    )


def test_K_1():
    # K_1 = K_j / (K_j + K_L) = 6423.21 N/m / (6423.21 N/m + 51 187.5 N/m) = 0.111493
    assert a545.K_1(6423.21, 51_187.5) == pytest.approx(0.111493, rel=1e-5)


@pytest.mark.parametrize(
    "K_1, attendu",
    [
        (0, 0.0294),  # bornes : 0.0294
        (1, 1.3914),  # 0.0294 + 0.536 + 0.516 + 0.31 = 1.3914
        # 0.0294 + 0.536 × 0.111493^0.25 + 0.516 × 0.111493^0.5 + 0.31 × 0.111493^0.75
        # = 0.0294 + 0.536 × 0.577846 + 0.516 × 0.333906 + 0.31 × 0.192946 = 0.571234
        (0.111493327, 0.571234),
    ],
)
def test_K_tss(K_1, attendu):
    assert a545.K_tss(K_1) == pytest.approx(attendu, rel=1e-5)


@pytest.mark.parametrize("K_1", [-0.01, 1.01])
def test_K_tss_hors_bornes(K_1):
    with pytest.raises(ValueError, match="A.5.4.5.1.3"):
        a545.K_tss(K_1)


# --------------------------------------------------------------------------------------------------
# A.5.4.5.1 l_v
# --------------------------------------------------------------------------------------------------


def test_l_v():
    # 0.122 × 411 085.42^0.284 / (0.571234^0.14 × 7.6^0.15) = 3.8251 m
    assert a545.l_v(411_085.42, 0.571234, 7.6) == pytest.approx(3.82508, rel=1e-5)


def test_l_v_chaine_complete_cas_1():
    # Toute la chaîne des fonctions simples, cas 1 : ℓ_v = 3.8251 m (< ℓ = 4.0 m)
    EA_1_barre = a545.EA_1_barre(b_1, a545.EA_1(EA_s_perp, 0), a545.S_1(False, False), 1.22)
    A_barre = a545.A_barre(EA_joist, EA_1_barre)
    h_1 = a545.h_1(d, EA_s_perp, t_s, 0, 0)
    EI_eff = a545.EI_eff(
        a545.EI_u(EI_joist, b_1, EI_s_perp, 0), EA_1_barre, h_1, A_barre,
        a545.y_barre(h_1, EA_1_barre, A_barre),
    )
    K_tss = a545.K_tss(a545.K_1(a545.K_j(EI_eff, l), a545.K_L_sous_plancher_seulement(l, EI_s_par, b_1)))
    m_L = a545.m_L(m_J, rho_s, t_s, b_1)
    assert a545.l_v(EI_eff, K_tss, m_L) == pytest.approx(3.825080, rel=1e-6)


def test_l_v_chaine_complete_cas_2_beton():
    # Cas 2 : EI_eff = 602 371.1 N•m², K_1 = 0.0018505, K_tss = 0.165532, m_L = 42.56 kg/m
    # ℓ_v = 0.122 × 602 371.1^0.284 / (0.165532^0.14 × 42.56^0.15) = 3.9160 m
    EI_c = a545.EI_c(E_c, t_c)
    EA_1_barre = a545.EA_1_barre(b_1, a545.EA_1(EA_s_perp, EA_c), a545.S_1(False, True), l)
    A_barre = a545.A_barre(EA_joist, EA_1_barre)
    h_1 = a545.h_1(d, EA_s_perp, t_s, EA_c, t_c)
    EI_eff = a545.EI_eff(
        a545.EI_u(EI_joist, b_1, EI_s_perp, EI_c), EA_1_barre, h_1, A_barre,
        a545.y_barre(h_1, EA_1_barre, A_barre),
    )
    K_L = a545.K_L_sous_plancher_et_revetement(l, EI_s_par, EI_c, EA_c, EA_s_par, a545.h_3(t_s, t_c), b_1)
    K_1 = a545.K_1(a545.K_j(EI_eff, l), K_L)
    assert K_1 == pytest.approx(0.00185046, rel=1e-5)
    K_tss = a545.K_tss(K_1)
    assert K_tss == pytest.approx(0.165532, rel=1e-5)
    m_L = a545.m_L(m_J, rho_s, t_s, b_1, 2300, t_c)
    assert a545.l_v(EI_eff, K_tss, m_L) == pytest.approx(3.916044, rel=1e-6)


# --------------------------------------------------------------------------------------------------
# A.5.4.5.1, notes 1 à 3 (décisions de l'utilisateur, PR #148)
# --------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "portees_multiples, beton, attendu",
    [
        (False, False, 0.0),  # simple portée : pas d'augmentation
        (True, False, 0.20),  # portées multiples : + 20 %
        (True, True, 0.0),  # « ne s'applique pas aux planchers revêtus de ciment »
        (False, True, 0.0),
    ],
)
def test_augmentation_de_EI_eff_note_1(portees_multiples, beton, attendu):
    assert a545.augmentation_de_EI_eff_note_1(portees_multiples, beton) == attendu


def test_EI_eff_augmente():
    # 411 085.42 N•m² × 1.20 = 493 302.504 N•m²
    assert a545.EI_eff_augmente(411_085.42, 0.20) == pytest.approx(493_302.504)
    assert a545.EI_eff_augmente(411_085.42, 0.0) == pytest.approx(411_085.42)


def test_note_1_seulement_dans_l_v():
    # Décision de l'utilisateur (PR #148) : les + 20 % de la note 1 vont seulement dans l'équation de
    # ℓ_v ; K_j, donc K_tss, garde l'EI_eff non augmenté. Cas 1, plancher à portées multiples :
    # EI_eff = 411 085.42 N•m² (non augmenté) et 493 302.504 N•m² (augmenté de 20 %).
    EI_eff_non_augmente = 411_085.42  # N•m²
    EI_eff_note_1 = a545.EI_eff_augmente(EI_eff_non_augmente, a545.augmentation_de_EI_eff_note_1(True, False))
    K_L = a545.K_L_sous_plancher_seulement(l, EI_s_par, b_1)
    # K_tss par la chaîne K_j → K_1 → K_tss, avec l'EI_eff NON augmenté : 0.571234
    # (même valeur que test_l_v_chaine_complete_cas_1)
    K_tss_non_augmente = a545.K_tss(a545.K_1(a545.K_j(EI_eff_non_augmente, l), K_L))
    assert K_tss_non_augmente == pytest.approx(0.571234, rel=1e-5)
    # Avec l'EI_eff augmenté, K_j (donc K_tss) serait différent : le test distingue les deux choix
    K_tss_avec_EI_eff_augmente = a545.K_tss(a545.K_1(a545.K_j(EI_eff_note_1, l), K_L))
    assert K_tss_avec_EI_eff_augmente != pytest.approx(K_tss_non_augmente, rel=1e-5)
    # m_L = 7.6 kg/m
    # ℓ_v = 0.122 × 493 302.504^0.284 / (0.571234^0.14 × 7.6^0.15)
    #     = 3.82508 m × 1.20^0.284 = 3.82508 m × 1.053143 = 4.02836 m
    assert a545.l_v(EI_eff_note_1, K_tss_non_augmente, 7.6) == pytest.approx(4.02836, rel=1e-5)


@pytest.mark.parametrize(
    "fixe, espacement, beton, attendu",
    [
        (False, 1.5, False, 0.0),  # sans contreventement latéral
        (True, 1.5, False, 0.05),  # + 5 %
        (True, 2.0, False, 0.05),  # « ne dépasse pas 2 m » : 2.0 m exactement permis
        (True, 2.01, False, 0.0),  # 2.01 m > 2 m
        (True, 1.5, True, 0.0),  # « pas autorisée si le plancher est revêtu de ciment »
    ],
)
def test_augmentation_de_l_v_note_2(fixe, espacement, beton, attendu):
    assert a545.augmentation_de_l_v_note_2(fixe, espacement, beton) == attendu


@pytest.mark.parametrize(
    "platre, raccords, revetement, attendu",
    [
        (False, False, False, 0.0),  # sans plaques de plâtre
        (True, False, False, 0.05),  # plâtre fixé directement : + 5 %
        (True, True, False, 0.0),  # raccords d'isolation acoustique : pas autorisée
        (True, False, True, 0.0),  # revêtement pris en considération (béton ou bois) : pas autorisée
    ],
)
def test_augmentation_de_l_v_note_3(platre, raccords, revetement, attendu):
    assert a545.augmentation_de_l_v_note_3(platre, raccords, revetement) == attendu


@pytest.mark.parametrize(
    "note_2, note_3, attendu",
    [
        (0.0, 0.0, 3.82508),  # aucune augmentation
        (0.05, 0.0, 4.016334),  # 3.82508 m × 1.05 = 4.016334 m
        (0.0, 0.05, 4.016334),
        # Cumul additif (décision de l'utilisateur) : 3.82508 m × 1.10 = 4.207588 m
        # (et non 3.82508 × 1.05 × 1.05 = 4.217151 m)
        (0.05, 0.05, 4.207588),
    ],
)
def test_l_v_augmentee(note_2, note_3, attendu):
    assert a545.l_v_augmentee(3.82508, note_2, note_3) == pytest.approx(attendu, rel=1e-6)


# --------------------------------------------------------------------------------------------------
# Valeurs refusées (calculs de base en valeurs positives seulement)
# --------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "appel",
    [
        lambda: a545.l_v(-1, 0.5, 7.6),
        lambda: a545.l_v(4e5, 0, 7.6),
        lambda: a545.l_v(4e5, 0.5, 0),
        lambda: a545.EI_c(-1, 0.038),
        lambda: a545.EI_u(-1, 0.4, 300, 0),
        lambda: a545.EA_1(-1, 0),
        lambda: a545.EA_1_barre(0.4, 3.6e7, 0, 1.22),
        lambda: a545.EA_1_barre(0.4, 3.6e7, 5e6, 0),
        lambda: a545.A_barre(-1, 0),
        lambda: a545.h_1(0.235, 0, 0.015, 0, 0),
        lambda: a545.y_barre(0.125, 1, 0),
        lambda: a545.EI_eff(1, 1, 1, 1, -1),
        lambda: a545.m_L(-1, 600, 0.015, 0.4),
        lambda: a545.K_j(4e5, 0),
        lambda: a545.h_3(-0.015, 0),
        lambda: a545.K_L_sous_plancher_seulement(4, 1400, 0),
        lambda: a545.K_L_sous_plancher_et_revetement(4, 1400, 0, 0, 0, 0.0075, 0.4),
        lambda: a545.K_1(0, 0),
        lambda: a545.EA_c_beton(-1, 0.038),
        lambda: a545.EA_c_panneau_de_bois(-1),
        lambda: a545.EI_eff_augmente(-1, 0.2),
        lambda: a545.augmentation_de_l_v_note_2(True, -1, False),
        lambda: a545.l_v_augmentee(3.8, -0.05, 0),
    ],
)
def test_valeurs_refusees(appel):
    with pytest.raises(ValueError, match="A.5.4.5"):
        appel()
