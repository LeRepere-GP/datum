"""
Tests de 12.4.4.2 et de 12.4.4.4 à 12.4.4.7 (CSA O86:19, p. 201 à 207). Valeurs calculées à la main.
"""

import pytest

from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_4_boulons_et_goujons.art_12_4_4_resistance_laterale.art_12_4_4_2_exigences import (  # noqa: E501
    P_r,
    resistance_a_un_angle,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_4_boulons_et_goujons.art_12_4_4_resistance_laterale.art_12_4_4_4_resistance_au_cisaillement_de_file import (  # noqa: E501
    K_ls,
    PR_ij,
    PR_ri,
    a_cri,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_4_boulons_et_goujons.art_12_4_4_resistance_laterale.art_12_4_4_5_resistance_au_dechirement_de_groupe import (  # noqa: E501
    PG_ri,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_4_boulons_et_goujons.art_12_4_4_resistance_laterale.art_12_4_4_7_resistance_au_fendage import (  # noqa: E501
    QS_i,
    QS_ri,
    d_e,
)


# --- 12.4.4.4 Cisaillement de file

def test_faces_chargees():
    assert (K_ls(element_interieur=False), K_ls(element_interieur=True)) == (0.65, 1.0)


def test_a_cri():
    assert a_cri(100, 76) == 76
    assert a_cri(60, 76) == 60
    assert a_cri(60) == 60  # une seule attache : pas de S_P
    # Élément en compression (issue #61) : a = 50 mm remplace a_L ; S_P = 76 mm, donc a_cri = 50 mm
    assert a_cri(50, 76) == 50


def test_cisaillement_de_file():
    """1.2 x 1.5 MPa x 0.65 x 38 mm x 2 x 50 mm = 4446 N ; avec 1.15 x 0.96 x 0.9 : 4417.55 N."""
    assert PR_ij(1.5, 0.65, 38, 2, 50) == pytest.approx(4446)
    assert PR_ij(1.5, 0.65, 38, 2, 50, K_D=1.15, K_Sv=0.96, K_T=0.9) == pytest.approx(4417.55, abs=0.01)


def test_la_file_la_plus_faible_vaut_pour_toutes():
    """0.7 x 3000 N x 3 files = 6300 N."""
    assert PR_ri([4000, 3000, 5000]) == pytest.approx(6300)


# --- 12.4.4.5 Déchirement de groupe

def test_dechirement_de_groupe():
    """0.7 x ((4000 + 6000) / 2 + 5.5 x 1000) = 7350 N ; K_D K_St K_T = 0.5 sur la traction : 5425 N."""
    assert PG_ri(4000, 6000, 5.5, 1000) == pytest.approx(7350)
    assert PG_ri(4000, 6000, 5.5, 1000, K_D=0.65, K_St=0.8, K_T=0.5 / 0.52) == pytest.approx(5425)


# --- 12.4.4.7 Fendage

def test_fendage():
    """
    d = 200 mm, e_P = 50 mm : d_e = 150 mm ; racine(150 / (1 - 0.75)) = racine(600) = 24.4949
    QS_i = 14 x 38 x 24.4949 = 13 031.3 N ; QS_ri = 0.7 x 13 031.3 = 9121.9 N
    """
    assert d_e(200, 50) == 150
    assert QS_i(38, 150, 200) == pytest.approx(13031.3, abs=0.1)
    assert QS_ri(13031.3) == pytest.approx(9121.9, abs=0.1)
    assert QS_ri(1000, K_D=1.15, K_SF=0.4, K_T=0.9) == pytest.approx(289.8)  # 700 x 0.414


# --- 12.4.4.2 Exigences

def test_P_r_est_la_moindre():
    assert P_r(3000, 2000, 4000) == 2000
    assert P_r(3000, None, None) == 3000  # élément en compression


def test_resistance_a_un_angle():
    """30° : 8000 x 2000 / (8000 x 0.25 + 2000 x 0.75) = 16e6 / 3500 = 4571.43 N."""
    assert resistance_a_un_angle(8000, 2000, 0) == pytest.approx(8000)
    assert resistance_a_un_angle(8000, 2000, 90) == pytest.approx(2000)
    assert resistance_a_un_angle(8000, 2000, 30) == pytest.approx(4571.43, abs=0.01)


@pytest.mark.parametrize(
    "appel",
    [
        lambda: a_cri(0, 50),
        lambda: PR_ij(1.5, 0.65, 38, 0, 50),
        lambda: PR_ri([]),
        lambda: PG_ri(4000, 6000, 5.5, -1),
        lambda: PG_ri(0, 6000, 5.5, 1000),
        lambda: d_e(200, 200),
        lambda: d_e(200, 0),
        lambda: QS_i(38, 200, 200),
        lambda: QS_ri(0),
        lambda: P_r(0, 2000, 4000),
        lambda: resistance_a_un_angle(0, 2000, 30),
        lambda: resistance_a_un_angle(8000, 2000, 91),
    ],
)
def test_valeurs_refusees(appel):
    with pytest.raises(ValueError, match="12.4.4"):
        appel()


def test_PG_ri_aire_nette_nulle_permise():
    # Une seule file : A_PGi = 0 mm². 0,7 x (4000 N + 6000 N) / 2 = 3500 N
    assert PG_ri(4000, 6000, 5.5, 0) == pytest.approx(3500)


@pytest.mark.parametrize(
    "appel",
    [
        lambda: QS_i(0, 150, 200),
        lambda: QS_i(38, 0, 200),
        lambda: resistance_a_un_angle(8000, 0, 30),
    ],
)
def test_valeurs_nulles_refusees(appel):
    with pytest.raises(ValueError, match="12.4.4"):
        appel()
