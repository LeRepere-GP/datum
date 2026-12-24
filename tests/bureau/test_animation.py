"""
Tests de bureau/animation.py : calculs des animations de la calculatrice de bureau (sans fenêtre).

Valeurs attendues calculées à la main.
"""

import pytest

from bureau.animation import adoucir, avancement, melanger, secousse


def test_adoucir():
    assert adoucir(0) == 0
    assert adoucir(1) == 1
    assert adoucir(0.5) == pytest.approx(0.875)  # 1 - (1 - 0.5)³ = 1 - 0.125
    assert adoucir(-1) == 0 and adoucir(2) == 1  # borné de 0 à 1


def test_melanger():
    # Noir vers blanc au quart : 255 x 0.25 = 63.75, arrondi à 64 = 0x40
    assert melanger("#000000", "#FFFFFF", 0.25) == "#404040"
    # Bornes : couleur de départ à 0, d'arrivée à 1 (sable et vert forêt de la marque)
    assert melanger("#F4F1EA", "#233614", 0) == "#f4f1ea"
    assert melanger("#F4F1EA", "#233614", 1) == "#233614"
    assert melanger("#F4F1EA", "#233614", 3) == "#233614"  # borné
    with pytest.raises(ValueError, match="couleur invalide"):
        melanger("#FFF", "#000000", 0.5)


def test_secousse():
    assert secousse(0, 10) == 0  # au repos au début
    assert secousse(1, 10) == pytest.approx(0, abs=1e-9)  # et à la fin
    # 3 oscillations : à t = 1/12, sin(2π x 3 / 12) = sin(π/2) = 1, amorti de (1 - 1/12) :
    # 10 px x 11/12 = 9.17 px
    assert secousse(1 / 12, 10) == pytest.approx(10 * 11 / 12)


def test_avancement():
    assert avancement(0, 400) == 0
    assert avancement(100, 400) == 0.25  # 100 ms / 400 ms
    assert avancement(400, 400) == 1  # l'état final est atteint à la fin de la durée
    assert avancement(900, 400) == 1  # et le reste si une image arrive en retard
    assert avancement(0, 0) == 1  # durée nulle : état final tout de suite
