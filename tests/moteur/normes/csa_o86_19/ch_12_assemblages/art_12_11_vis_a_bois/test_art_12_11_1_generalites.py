"""Tests de 12.11.1 (CSA O86:19, tableau 12.27, p. 262). Valeurs lues dans le tableau."""

import pytest

from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_11_vis_a_bois.art_12_11_1_generalites import CALIBRES, d_F, f_y


@pytest.mark.parametrize(("calibre", "diametre", "limite"), [
    (6, 3.50, 690), (8, 4.16, 620), (10, 4.82, 550), (12, 5.48, 550),  # mm et MPa
])
def test_tableau_12_27(calibre, diametre, limite):
    assert d_F(calibre) == diametre
    assert f_y(diametre) == pytest.approx(limite, rel=1e-12)


def test_calibres():
    assert CALIBRES == (6, 8, 10, 12)


@pytest.mark.parametrize(("diametre", "limite"), [
    # Mi-chemin entre 3.50 et 4.16 mm : (690 + 620) / 2 = 655 MPa
    (3.83, 655),
    # Quart du chemin entre 4.16 et 4.82 mm : 4.16 + 0.66 / 4 = 4.325 mm ; 620 - 70 / 4 = 602.5 MPa
    (4.325, 602.5),
    # Entre 4.82 et 5.48 mm : même valeur aux deux bouts, 550 MPa
    (5.0, 550),
])
def test_f_y_interpolation(diametre, limite):
    assert f_y(diametre) == pytest.approx(limite)


@pytest.mark.parametrize("diametre", [3.49, 5.49, 0, -4])
def test_f_y_hors_du_tableau(diametre):
    with pytest.raises(ValueError, match="hors du tableau"):
        f_y(diametre)


def test_calibre_absent():
    with pytest.raises(ValueError, match=r"tire-fond \(12.6\)"):
        d_F(14)
    with pytest.raises(ValueError, match="absent du tableau") as erreur:
        d_F(5)
    assert "tire-fond" not in str(erreur.value)
