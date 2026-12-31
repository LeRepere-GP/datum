"""Tests de A.12.6.5.4 : déformation latérale des assemblages à tire-fond (CSA O86:19, p. 330 et 331)."""

import pytest

from moteur.normes.csa_o86_19.annexe_A_renseignements_supplementaires_et_autres_methodes.art_A_12_assemblages import (
    art_A_12_6_5_4_deformation_laterale_des_assemblages_a_tire_fond as art,
)


@pytest.mark.parametrize(("diametre_po", "attendu"), [
    # Tableau A.12 (p. 331)
    (3 / 16, 1.00), (1 / 4, 0.97), (5 / 16, 0.85), (3 / 8, 0.76), (7 / 16, 0.71), (1 / 2, 0.65), (5 / 8, 0.60),
    (3 / 4, 0.55), (7 / 8, 0.52), (1, 0.50),
])
def test_J_Q(diametre_po, attendu):
    assert art.J_Q(diametre_po * 25.4) == attendu


def test_J_Q_diametre_arrondi_ou_absent():
    assert art.J_Q(9.5) == 0.76  # 3/8 po = 9,525 mm
    for d_F in (0, 10, 12, 28.575):
        with pytest.raises(ValueError, match="A.12"):
            art.J_Q(d_F)


def test_k_et_Delta():
    # É-P-S, G = 0,42 : 5,04 x 0,42 - 0,29 = 1,8268
    # k_P = 1,8268 x 1,5 (acier) x 0,92 (J_G) x 0,67 (K_SF) = 1,68906 MPa
    k_P = art.k_P(0.42, art.J_Y_PLAQUES_EN_ACIER, 0.92, 0.67)
    assert k_P == pytest.approx(1.68906, rel=1e-5)
    # k_Q = 1,8268 x 0,65 (1/2 po) x 0,92 x 0,67 = 0,731925 MPa
    k_Q = art.k_Q(0.42, 0.65, 0.92, 0.67)
    assert k_Q == pytest.approx(0.731925, rel=1e-5)
    # Sans J_G ni K_SF : k_P = 1,8268 x 1,5 = 2,7402 MPa
    assert art.k_P(0.42, 1.5) == pytest.approx(2.7402)
    # Plaque en bois, J_Y = 1,0 (défaut) : k_P = 1,8268 MPa
    assert art.k_P(0.42) == art.k_P(0.42, art.J_Y_PLAQUES_EN_BOIS) == pytest.approx(1.8268)
    # À 30° : 1,68906 x 0,731925 / (1,68906 x 0,25 + 0,731925 x 0,75) = 1,236265 / 0,971209 = 1,27291 MPa
    assert art.k_theta(k_P, k_Q, 30) == pytest.approx(1.27291, rel=1e-5)
    assert art.k_theta(k_P, k_Q, 0) == pytest.approx(k_P)
    assert art.k_theta(k_P, k_Q, 90) == pytest.approx(k_Q)
    # 4 tire-fond de 12,7 mm, pénétration de 100 mm, P = 5000 N, k = 2,7402 MPa :
    # 5000 / (2,7402 x 12,7 x 100 x 4) = 5000 / 13 920,2 = 0,359190 mm
    assert art.Delta(5000, 2.7402, 12.7, 100, 4) == pytest.approx(0.359190, rel=1e-5)


@pytest.mark.parametrize("appel", [
    lambda: art.k_P(0, 1.5), lambda: art.k_P(0.05, 1.5), lambda: art.k_P(0.42, 0), lambda: art.k_P(0.42, 1.5, 0),
    lambda: art.k_Q(0.42, 0), lambda: art.k_Q(0.42, 0.65, 1, 0), lambda: art.k_theta(1, 1, -1),
    lambda: art.k_theta(1, 1, 90.1), lambda: art.k_theta(0, 1, 45), lambda: art.Delta(0, 1, 12.7, 100, 4),
    lambda: art.Delta(5000, 1, 12.7, 100, 0),
])
def test_valeurs_invalides(appel):
    with pytest.raises(ValueError):
        appel()
