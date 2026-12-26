"""Tests du groupe de clous centré sur l'axe des éléments (règle de Gabriel, 24 déc. 2026)."""

import pytest

from moteur.commun.groupe_centre import clous_de_chaque_rangee, places_centrees


@pytest.mark.parametrize(("nombre", "rangees", "attendu"), [
    (5, 3, [2, 1, 2]), (7, 3, [2, 3, 2]), (10, 4, [3, 2, 2, 3]), (8, 4, [2, 2, 2, 2]), (7, 5, [2, 1, 1, 1, 2]),
    (3, 1, [3]),
    (7, 4, None),  # nombre impair et aucune rangée sur l'axe
])
def test_clous_de_chaque_rangee(nombre, rangees, attendu):
    assert clous_de_chaque_rangee(nombre, rangees) == attendu


def test_places_centrees():
    # 2 clous décalés dans 3 files d'une place : les deux files extérieures, pas les deux premières
    assert places_centrees(2, 3, 1, un_seul_axe=True) == [(0, 0), (2, 0)]
    assert places_centrees(1, 3, 1) == [(1, 0)]
    # 5 clous dans une grille de 3 x 3 : les coins et le centre
    assert places_centrees(5, 3, 3) == [(0, 0), (0, 2), (1, 1), (2, 0), (2, 2)]
    # 2 clous dans 2 x 2 : opposés par rapport au centre (croisement des axes), ou de part et d'autre d'un seul axe
    assert places_centrees(2, 2, 2) == [(0, 0), (1, 1)]
    assert places_centrees(2, 2, 2, un_seul_axe=True) == [(0, 0), (1, 0)]
    assert places_centrees(0, 0, 0) == []


def test_places_centrees_impossibles():
    assert places_centrees(3, 2, 2) is None  # aucune place au centre
    assert places_centrees(7, 2, 3) is None  # plus de clous que de places
