"""Tests de 12.2.1.7.2, tableau 12.1 : K_SF des attaches (CSA O86:19, p. 174-175)."""

import pytest

from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_2_exigences_generales import (
    CHARGES_D_ARRACHEMENT,
    CHARGES_LATERALES,
    DETAIL_A,
    DETAIL_B,
    DETAIL_C,
    K_SF,
    K_SF_boulons_goujons_et_tire_fond,
)


@pytest.mark.parametrize(
    ("charge", "vert", "humide", "attendu"),
    [
        # Tableau 12.1, ligne « Charges latérales » : 1,00 ; 0,67 ; 0,80 ; 0,67
        (CHARGES_LATERALES, False, False, 1.00),
        (CHARGES_LATERALES, False, True, 0.67),
        (CHARGES_LATERALES, True, False, 0.80),
        (CHARGES_LATERALES, True, True, 0.67),
        # Ligne « Charges d'arrachement » : 1,00 ; 0,67 ; 0,40 ; 0,40
        (CHARGES_D_ARRACHEMENT, False, False, 1.00),
        (CHARGES_D_ARRACHEMENT, False, True, 0.67),
        (CHARGES_D_ARRACHEMENT, True, False, 0.40),
        (CHARGES_D_ARRACHEMENT, True, True, 0.40),
    ],
)
def test_tableau_12_1(charge, vert, humide, attendu):
    assert K_SF(charge, bois_vert_a_la_fabrication=vert, milieu_humide=humide) == attendu


def test_valeurs_par_defaut():
    """Charge latérale, bois sec à la fabrication, milieu sec : 1,00."""
    assert K_SF() == 1.00


def test_attache_ou_charge_inconnue():
    with pytest.raises(ValueError, match="Tableau 12.1"):
        K_SF(attache="Boulons")
    with pytest.raises(ValueError, match="Tableau 12.1"):
        K_SF(charge="Charges de torsion")


# --- Tableau 12.1, « Boulons, goujons, goujons forcés, tire-fond »

SANS_REDUCTION = (1.00, 0.67, 1.00, 0.67)  # sec-sec, sec-humide, vert-sec, vert-humide
AVEC_REDUCTION = (1.00, 0.67, 0.40, 0.27)


@pytest.mark.parametrize(
    ("detail", "theta", "attendus"),
    [
        (DETAIL_A, 0, SANS_REDUCTION),
        (DETAIL_A, 45, SANS_REDUCTION),
        (DETAIL_A, 90, SANS_REDUCTION),
        (DETAIL_B, 0, SANS_REDUCTION),
        (DETAIL_B, 90, AVEC_REDUCTION),
        (DETAIL_C, 0, AVEC_REDUCTION),
        (DETAIL_C, 45, AVEC_REDUCTION),
        (DETAIL_C, 90, AVEC_REDUCTION),
    ],
)
def test_tableau_12_1_boulons(detail, theta, attendus):
    conditions = [(False, False), (False, True), (True, False), (True, True)]  # (vert, humide)
    assert tuple(K_SF_boulons_goujons_et_tire_fond(detail, theta, *c) for c in conditions) == attendus


def test_tableau_12_1_boulons_detail_B_angle_intermediaire():
    """Entre 0° et 90°, le bois sec a la même valeur sur les deux lignes ; le bois vert est refusé."""
    assert K_SF_boulons_goujons_et_tire_fond(DETAIL_B, 45) == 1.00
    assert K_SF_boulons_goujons_et_tire_fond(DETAIL_B, 45, milieu_humide=True) == 0.67
    with pytest.raises(ValueError, match="0° et à 90° seulement"):
        K_SF_boulons_goujons_et_tire_fond(DETAIL_B, 45, bois_vert_a_la_fabrication=True)


def test_tableau_12_1_boulons_entrees_refusees():
    with pytest.raises(ValueError, match="détail"):
        K_SF_boulons_goujons_et_tire_fond("D", 0)
    with pytest.raises(ValueError, match="angle"):
        K_SF_boulons_goujons_et_tire_fond(DETAIL_A, 91)
