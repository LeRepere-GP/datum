"""
interface_unites.depasse() : une dimension entrée dépasse-t-elle vraiment une limite, au-delà de
l'arrondi entre les po et les mm (1/32 po = 25.4 mm/po / 32 = 0.79375 mm) ?
"""

import pytest

import interface_unites as iu


def test_tolerance_d_un_trente_deuxieme_de_pouce():
    assert iu.TOLERANCE_DES_DIMENSIONS == pytest.approx(0.79375)  # mm


@pytest.mark.parametrize(
    "valeur_entree, limite, attendu",
    [
        (38.0, 38.0, False),       # égale à la limite
        (37.0, 38.0, False),       # plus petite
        (1.5 * 25.4, 38.0, False),  # 1.5 po = 38.1 mm sur un 2x de 38 mm : arrondi seulement
        (38.79375, 38.0, False),   # exactement au seuil (38 mm + 1/32 po) : pas de dépassement
        (38.8, 38.0, True),        # 0.8 mm de plus : dépassement
        (2 * 25.4, 38.0, True),    # 2 po = 50.8 mm
        (3 * 25.4, 76.0, False),   # 3 po = 76.2 mm sur 2 plis de 38 mm = 76 mm
    ],
)
def test_depasse(valeur_entree, limite, attendu):
    assert iu.depasse(valeur_entree, limite) is attendu
