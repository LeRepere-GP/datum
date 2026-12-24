"""
Tests de 12.4.3 (disposition des boulons et des goujons, CSA O86:19, p. 195 à 199).

Valeurs attendues calculées à la main à partir des tableaux 12.15 à 12.17.
"""

import pytest

from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_4_boulons_et_goujons import (
    art_12_4_3_disposition_des_boulons_et_des_goujons as art,
)


def test_tableau_12_15_boulon_de_19_05_mm():
    # d_F = 19,05 mm (3/4 po), S_Q = 80 mm : 4 d_F = 76,2 mm ; 3 d_F = 57,15 mm ; 5 d_F = 95,25 mm
    # e_P = max(1,5 × 19,05 = 28,575 mm ; 80 / 2 = 40 mm) = 40 mm
    assert art.espacements_minimaux_charge_parallele(19.05, 80) == pytest.approx(
        {"S_P": 76.2, "S_Q": 57.15, "a": 76.2, "a_L": 95.25, "e_P": 40.0}
    )


def test_tableau_12_15_minimum_de_50_mm():
    # d_F = 9,5 mm : 4 d_F = 38 mm et 5 d_F = 47,5 mm, donc a = a_L = 50 mm
    espacements = art.espacements_minimaux_charge_parallele(9.5)
    assert espacements["a"] == 50
    assert espacements["a_L"] == 50
    # d_F = 12,7 mm : 4 d_F = 50,8 mm et 5 d_F = 63,5 mm dépassent 50 mm
    espacements = art.espacements_minimaux_charge_parallele(12.7)
    assert espacements["a"] == pytest.approx(50.8)
    assert espacements["a_L"] == pytest.approx(63.5)


def test_tableau_12_15_e_P_selon_S_Q():
    # d_F = 20 mm : 1,5 d_F = 30 mm. S_Q = 60 mm : S_Q / 2 = 30 mm, égal ; S_Q = 62 mm : 31 mm gouverne
    assert art.espacements_minimaux_charge_parallele(20)["e_P"] == 30  # une seule file
    assert art.espacements_minimaux_charge_parallele(20, 60)["e_P"] == 30
    assert art.espacements_minimaux_charge_parallele(20, 62)["e_P"] == 31


def test_tableau_12_16():
    # d_F = 20 mm : 3 × 20 = 60 mm ; a = max(80 ; 50) = 80 mm ; 1,5 × 20 = 30 mm ; 4 × 20 = 80 mm
    assert art.espacements_minimaux_charge_perpendiculaire(20) == pytest.approx(
        {"S_P": 60, "S_Q": 60, "a": 80, "e_P": 30, "e_Q": 80}
    )
    assert art.espacements_minimaux_charge_perpendiculaire(9.5)["a"] == 50  # 4 × 9,5 = 38 mm


def test_tableau_12_17():
    # d_F = 20 mm : e_Q = 5 × 20 = 100 mm (et non 80 mm comme au tableau 12.16)
    assert art.espacements_minimaux_dans_la_rive_du_clt(20) == pytest.approx(
        {"S_R": 80, "S_C": 60, "a": 80, "a_L": 100, "e_P": 30, "e_Q": 100}
    )
    petits = art.espacements_minimaux_dans_la_rive_du_clt(9.5)  # 38 mm et 47,5 mm : minimum de 50 mm
    assert (petits["a"], petits["a_L"]) == (50, 50)


def test_12_4_3_4_files_exterieures():
    assert art.une_seule_plaque_d_acier_permise(0)  # une seule file
    assert art.une_seule_plaque_d_acier_permise(125)  # « dépasse 125 mm » : 125 mm est permis
    assert not art.une_seule_plaque_d_acier_permise(125.1)
    with pytest.raises(ValueError):
        art.une_seule_plaque_d_acier_permise(-1)


@pytest.mark.parametrize("d_F", [0, -12.7])
def test_diametre_refuse(d_F):
    for fonction in (
        art.espacements_minimaux_charge_parallele,
        art.espacements_minimaux_charge_perpendiculaire,
        art.espacements_minimaux_dans_la_rive_du_clt,
    ):
        with pytest.raises(ValueError, match="d_F"):
            fonction(d_F)


def test_S_Q_refuse():
    with pytest.raises(ValueError, match="S_Q"):
        art.espacements_minimaux_charge_parallele(20, 0)
