"""Tests de 12.11.4 (CSA O86:19, p. 265 et 266). Valeurs calculées à la main."""

import pytest

from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_11_vis_a_bois.art_12_11_4_resistance_a_l_arrachement import (
    J_x,
    P_pt_acier,
    P_pt_bois,
    P_rw,
    Y_w,
    resistance_ponderee_a_l_arrachement,
    verifier_arrachement_permis,
    y_w,
)


def test_y_w():
    # Calibre 8, É-P-S : 4.16^0.82 = 3.21852 ; 0.42^1.77 = 0.215353 ; 59 x 3.21852 x 0.215353 = 40.894 N/mm
    assert y_w(4.16, 0.42) == pytest.approx(40.894, abs=0.001)
    # Calibre 12, sapin de Douglas : 59 x 4.03460 x 0.282909 = 67.344 N/mm
    assert y_w(5.48, 0.49) == pytest.approx(67.344, abs=0.001)
    # Bois lamellé-croisé : 40.894 N/mm x 0.9 = 36.805 N/mm
    assert y_w(4.16, 0.42, J_x(True)) == pytest.approx(36.805, abs=0.001)


def test_Y_w():
    # 40 N/mm x (1.15 x 1.0 x 0.67) = 30.82 N/mm ; contrairement aux clous, K_D en fait partie
    assert Y_w(40, K_D=1.15, K_SF=0.67) == pytest.approx(30.82)
    assert Y_w(40, K_T=0.9) == pytest.approx(36)
    assert Y_w(40) == 40


def test_P_rw():
    # 0.6 x 40 N/mm x 25 mm x 4 vis = 2400 N
    assert P_rw(40, 25, 4) == pytest.approx(2400)


def test_P_pt():
    # a) Acier : 1.5 x 0.4 x 3 mm x 8 mm x 400 MPa x 4 vis = 23 040 N
    assert P_pt_acier(3, 8, 400, 4) == pytest.approx(23040)
    # b) Bois : 65 x 0.4 x 38 mm x 4 vis x 1.15 = 4544.8 N
    assert P_pt_bois(38, 4, K_D=1.15) == pytest.approx(4544.8)
    assert P_pt_bois(38, 4) == pytest.approx(3952)


def test_la_moindre_des_deux_resistances():
    assert resistance_ponderee_a_l_arrachement(2400, 3952) == 2400
    assert resistance_ponderee_a_l_arrachement(4000, 3952) == 3952


def test_fil_de_bout_refuse():
    verifier_arrachement_permis(False)  # permis : aucune erreur
    with pytest.raises(ValueError, match="12.11.4.4"):
        verifier_arrachement_permis(True)


@pytest.mark.parametrize(("fonction", "arguments"), [
    (y_w, (0, 0.42)), (y_w, (4.16, -0.42)), (Y_w, (0,)), (P_rw, (40, 0, 4)), (P_rw, (40, 25, 0)),
    (P_pt_acier, (3, 8, 0, 4)), (P_pt_acier, (3, -8, 400, 4)), (P_pt_bois, (0, 4)), (P_pt_bois, (38, 4, 0)),
])
def test_valeurs_nulles_ou_negatives_refusees(fonction, arguments):
    with pytest.raises(ValueError, match="12.11.4"):
        fonction(*arguments)
