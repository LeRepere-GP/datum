"""
Tests de 12.6.5 et 12.6.6 (résistance latérale et à l'arrachement des tire-fond, CSA O86:19, p. 213 à 216).

Valeurs attendues calculées à la main à partir des formules de la norme. La validation avec les tableaux du
manuel CWC est dans test_art_12_6_validation_manuel_cwc.py.
"""

import pytest

from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_2_exigences_generales import DETAIL_A, DETAIL_B, DETAIL_C
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_6_tire_fond import (
    art_12_6_5_resistance_laterale as laterale,
    art_12_6_6_resistance_a_l_arrachement as arrachement,
)


def test_P_u_et_Q_u():
    # 1000 N × (1,15 × 0,67 × 1,0) = 770,5 N ; à 90°, bois vert : 1000 N × (1,15 × 0,40) = 460 N
    assert laterale.P_u(1000, K_D=1.15, K_SF=0.67) == pytest.approx(770.5)
    assert laterale.Q_u(1000, K_D=1.15, K_SF=0.40) == pytest.approx(460)
    assert laterale.Q_u(1000, K_T=0.9) == laterale.P_u(1000, K_T=0.9) == pytest.approx(900)


@pytest.mark.parametrize(
    ("t_2", "attendu"),
    [(50, 0.625), (60, 0.75), (65, 0.8125), (80, 1.0), (120, 1.0)],  # d_F = 10 mm : 5 d_F = 50 mm, 8 d_F = 80 mm
)
def test_J_PL(t_2, attendu):
    # t_2 = 65 mm, à mi-chemin : (0,625 + 1,0) / 2 = 0,8125
    assert laterale.J_PL(t_2, 10) == pytest.approx(attendu)


def test_J_PL_penetration_trop_petite():
    with pytest.raises(ValueError, match="12.6.3.3"):
        laterale.J_PL(49.9, 10)
    assert laterale.J_PL(5 * 6.35, 6.35) == pytest.approx(0.625)  # exactement 5 d_F, nombre à virgule


def test_P_r_et_Q_r():
    # 0,6 × 2000 N × 6 × 0,92 × 0,75 = 4968 N
    assert laterale.P_r(2000, 6, 0.92, 0.75) == pytest.approx(4968)
    assert laterale.Q_r(2000, 6, 0.92, 0.75) == pytest.approx(4968)


def test_N_r():
    # 45° : 6000 × 3000 / (6000 × 0,5 + 3000 × 0,5) = 4000 N
    assert laterale.N_r(6000, 3000, 45) == pytest.approx(4000)
    # 30° : 18e6 / (6000 × 0,25 + 3000 × 0,75) = 18e6 / 3750 = 4800 N
    assert laterale.N_r(6000, 3000, 30) == pytest.approx(4800)
    assert laterale.N_r(6000, 3000, 0) == pytest.approx(6000)
    assert laterale.N_r(6000, 3000, 90) == pytest.approx(3000)
    for theta in (-1, 91):
        with pytest.raises(ValueError, match="theta"):
            laterale.N_r(6000, 3000, theta)


def test_resistances_a_l_enfoncement():
    # G = 0,42, d_F = 10 mm : 50 × 0,42 × 0,9 = 18,9 MPa ; CLT × 0,9 = 17,01 MPa ; 22 × 0,42 × 0,9 = 8,316 MPa
    assert laterale.f_i_parallele(0.42, 10) == pytest.approx(18.9)
    assert laterale.f_i_parallele(0.42, 10, laterale.J_x(True)) == pytest.approx(17.01)
    assert laterale.f_i_perpendiculaire(0.42, 10) == pytest.approx(8.316)


def test_acier():
    # Acier doux : 3,0 × (0,8 / 0,6) × 400 = 1600 MPa ; formé à froid : 2,25 × (0,5 / 0,6) × 310 = 581,25 MPa
    doux, froid = laterale.ACIER_DOUX_CSA_S16, laterale.ACIER_FORME_A_FROID_CSA_S136
    assert laterale.f_1_acier(laterale.K_sp(doux), laterale.phi_acier(doux), 400) == pytest.approx(1600)
    assert laterale.f_1_acier(laterale.K_sp(froid), laterale.phi_acier(froid), 310) == pytest.approx(581.25)


def test_modes_de_rupture():
    # d_F = 10 mm, t_1 = 40 mm, t_2 = 80 mm, f_1 = f_2 = 20 MPa, f_y = 310 MPa
    # a) 20 × 10 × 40 = 8000 N ; b) 20 × 10 × 80 = 16 000 N
    # c) 2000 × (racine(1/6 × 1/2 × 15,5) + 0,2 × 4) = 2000 × (1,136515 + 0,8) = 3873,0 N
    # d) 2000 × (1,136515 + 0,2 × 8) = 5473,0 N ; e) 2000 × 0,2 × (4 + 8) = 4800 N
    # f) 2000 × racine(2/3 × 1/2 × 15,5) = 2000 × 2,273030 = 4546,1 N
    modes = laterale.modes_de_rupture(10, 40, 80, 20, 20)
    assert list(modes) == list("abcdef")
    assert modes == pytest.approx({"a": 8000, "b": 16000, "c": 3873.03, "d": 5473.03, "e": 4800, "f": 4546.06}, abs=0.01)
    assert laterale.resistance_laterale_unitaire(10, 40, 80, 20, 20) == modes["c"]


def test_bout_et_rive():
    assert laterale.resistance_laterale_maximale_en_bout_ou_en_rive(3000, False) == pytest.approx(2000)  # 2/3
    assert laterale.resistance_laterale_maximale_en_bout_ou_en_rive(3000, True) == pytest.approx(1500)  # 1/2


def test_J_E():
    assert arrachement.J_E() == 1.00
    assert arrachement.J_E(arrachement.BOIS_DE_BOUT) == 0.75
    assert arrachement.J_E(arrachement.RIVE_DU_CLT) == 0.67
    with pytest.raises(ValueError, match="position"):
        arrachement.J_E("Biais")


def test_arrachement():
    # d_F = 12,7 mm, G = 0,42 : 12,7^0,82 = 8,0374 ; 0,42^1,77 = 0,215352 ; 59 × 8,0374 × 0,215352 = 102,12 N/mm
    y_w = arrachement.y_w(12.7, 0.42)
    assert y_w == pytest.approx(102.12, abs=0.05)
    assert arrachement.y_w(12.7, 0.42, arrachement.J_x(True)) == pytest.approx(0.9 * y_w)
    # K_D = 1,15 : 100 × 1,15 = 115 N/mm ; 0,6 × 115 × 80 mm × 4 = 22 080 N ; × 0,75 en bout = 16 560 N
    Y_w = arrachement.Y_w(100, K_D=1.15)
    assert arrachement.Y_w(100, 1.15, 0.27, 0.9) == pytest.approx(27.945)  # 100 x 1.15 x 0.27 x 0.9, N/mm
    assert arrachement.P_rw(Y_w, 80, 4) == pytest.approx(22080)
    assert arrachement.P_rw(Y_w, 80, 4, arrachement.J_E(arrachement.BOIS_DE_BOUT)) == pytest.approx(16560)


@pytest.mark.parametrize("nul", [0, -1])
def test_valeurs_refusees(nul):
    for appel in (
        lambda: laterale.P_u(nul),
        lambda: laterale.Q_u(nul),
        lambda: laterale.J_PL(nul, 10),
        lambda: laterale.P_r(nul, 1, 1, 1),
        lambda: laterale.Q_r(1000, nul, 1, 1),
        lambda: laterale.N_r(nul, 1000, 45),
        lambda: laterale.f_i_parallele(nul, 10),
        lambda: laterale.f_i_perpendiculaire(nul, 10),
        lambda: laterale.f_1_acier(3, 0.8, nul),
        lambda: laterale.modes_de_rupture(10, nul, 80, 20, 20),
        lambda: laterale.resistance_laterale_maximale_en_bout_ou_en_rive(nul, True),
        lambda: arrachement.P_rw(100, nul, 1),
    ):
        with pytest.raises(ValueError, match="plus grand que 0"):
            appel()


@pytest.mark.parametrize(
    ("detail", "position", "vert_sec", "vert_humide"),
    [  # tableau 12.1 (p. 175) : arrachement à 90° du fil dans la face, à 0° dans le bois de bout
        (DETAIL_A, arrachement.AUTRES_CAS, 1.00, 0.67),
        (DETAIL_B, arrachement.AUTRES_CAS, 0.40, 0.27),
        (DETAIL_B, arrachement.BOIS_DE_BOUT, 1.00, 0.67),
        (DETAIL_C, arrachement.AUTRES_CAS, 0.40, 0.27),
        (DETAIL_C, arrachement.BOIS_DE_BOUT, 0.40, 0.27),
    ],
)
def test_K_SF_a_l_arrachement(detail, position, vert_sec, vert_humide):
    K_SF = arrachement.K_SF_a_l_arrachement
    assert K_SF(detail, position) == 1.00
    assert K_SF(detail, position, milieu_humide=True) == 0.67
    assert K_SF(detail, position, True) == vert_sec
    assert K_SF(detail, position, True, True) == vert_humide


def test_K_SF_a_l_arrachement_refuse():
    for detail, position in (("D", arrachement.AUTRES_CAS), (DETAIL_A, arrachement.RIVE_DU_CLT), (DETAIL_A, "?")):
        with pytest.raises(ValueError):
            arrachement.K_SF_a_l_arrachement(detail, position)
