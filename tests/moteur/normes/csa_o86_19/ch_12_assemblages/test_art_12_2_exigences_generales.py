"""Tests de 12.2.1.7.2, tableau 12.1 : K_SF des clous, pointes et vis à bois (CSA O86:19, p. 174-175)."""

import pytest

from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_2_exigences_generales import (
    CHARGES_D_ARRACHEMENT,
    CHARGES_LATERALES,
    K_SF,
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
