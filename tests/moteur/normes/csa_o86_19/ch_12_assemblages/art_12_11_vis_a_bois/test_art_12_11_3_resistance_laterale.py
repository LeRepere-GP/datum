"""
Tests de 12.11.3 (CSA O86:19, p. 263 à 265). Valeurs calculées à la main.

Exemple : vis de calibre 8 (d_F = 4.16 mm, f_y = 620 MPa, tableau 12.27), É-P-S (G = 0.42, tableau A.11),
t_1 = t_2 = 38 mm.
    f_1 = f_2 = 50 x 0.42 x (1 - 0.0416) = 20.126 MPa
    f_3 = 110 x 0.42^1.8 x (1 - 0.0416) = 110 x 0.20982 x 0.9584 = 22.120 MPa
    racine(1/6 x 22.120 / 42.247 x 620 / 20.126) = 1.6396 ; avec 2/3 : 3.2792
    f_1 d_F = 83.726 N/mm ; f_1 d_F² = 348.30 N
"""

import pytest

from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_11_vis_a_bois.art_12_11_1_generalites import d_F, f_y
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_11_vis_a_bois.art_12_11_3_resistance_laterale import (
    J_A,
    J_E,
    N_r,
    N_u,
    f_1_bois,
    f_3,
    modes_de_rupture,
    n_u,
)

VIS = 4.16  # mm


def _arguments(t_1=38, t_2=38):
    f_1 = f_1_bois(0.42, VIS)
    return dict(d_F=VIS, t_1=t_1, t_2=t_2, f_1=f_1, f_2=f_1, f_3=f_3(0.42, VIS), f_y=f_y(d_F(8)))


def test_resistances_a_l_enfoncement():
    assert f_1_bois(0.42, VIS) == pytest.approx(20.126, abs=0.001)
    assert f_3(0.42, VIS) == pytest.approx(22.120, abs=0.001)


def test_modes_deux_elements():
    modes = modes_de_rupture(2, **_arguments())
    assert list(modes) == ["a", "b", "d", "e", "f", "g"]  # c) : trois éléments seulement
    assert modes["a"] == pytest.approx(3181.6, abs=0.1)  # 83.726 N/mm x 38 mm
    assert modes["b"] == pytest.approx(3181.6, abs=0.1)
    # 348.30 N x (1.6396 + 38 / 4.16 / 5) = 348.30 N x 3.4665 = 1207.4 N
    assert modes["d"] == pytest.approx(1207.4, abs=0.1)
    assert modes["e"] == pytest.approx(1207.4, abs=0.1)
    # 348.30 N x 1/5 x (9.1346 + 9.1346) = 1272.6 N
    assert modes["f"] == pytest.approx(1272.6, abs=0.1)
    assert modes["g"] == pytest.approx(1142.1, abs=0.1)  # 348.30 N x 3.2792


def test_modes_trois_elements():
    modes = modes_de_rupture(3, **_arguments())
    assert list(modes) == ["a", "c", "d", "g"]
    assert modes["c"] == pytest.approx(1590.8, abs=0.1)  # 3181.6 N / 2


def test_n_u_est_la_valeur_moindre():
    assert n_u(2, **_arguments()) == pytest.approx(1142.1, abs=0.1)  # mode g)
    # t_1 = 12.48 mm (3 d_F) : a) 83.726 x 12.48 = 1044.9 N ; d) 348.30 x (1.6396 + 0.6) = 780.0 N ;
    # f) 348.30 / 5 x (3 + 9.1346) = 845.3 N : d) gouverne
    assert n_u(2, **_arguments(t_1=12.48)) == pytest.approx(780.0, abs=0.1)


def test_N_r():
    # N_u = 1142.1 N x (1.15 x 0.8 x 1.0) = 1050.7 N
    assert N_u(1142.1, K_D=1.15, K_SF=0.8) == pytest.approx(1050.7, abs=0.1)
    # N_r = 0.8 x 1000 N x 6 vis x 1 plan = 4800 N
    assert N_r(1000, 6, 1) == pytest.approx(4800)
    # Deux plans, vissage en biais (0.83) et bois de bout (0.67) : 4800 x 2 x 0.83 x 0.67 = 5338.6 N
    assert N_r(1000, 6, 2, J_A(True), J_E(True)) == pytest.approx(5338.56)


@pytest.mark.parametrize("nombre", [1, 4])
def test_nombre_d_elements_refuse(nombre):
    with pytest.raises(ValueError, match="12.11.3.2"):
        n_u(nombre, **_arguments())


def test_valeurs_nulles_ou_negatives_refusees():
    with pytest.raises(ValueError, match="12.11.3 : t_1"):
        n_u(2, **_arguments(t_1=0))
    for arguments in ((0, 6, 1), (1000, 0, 1), (1000, 6, -1)):
        with pytest.raises(ValueError, match="12.11.3"):
            N_r(*arguments)
