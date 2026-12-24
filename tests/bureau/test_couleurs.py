"""Tests de bureau/couleurs.py : couleurs de la calculatrice de bureau (sans fenêtre)."""

import pytest

from bureau.animation import composantes
from bureau.couleurs import COULEURS, entre


def _luminance(couleur: str) -> float:
    """Luminance relative d'une couleur (définition de la norme WCAG 2)."""
    canaux = [c / 255 for c in composantes(couleur)]
    rouge, vert, bleu = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in canaux)
    return 0.2126 * rouge + 0.7152 * vert + 0.0722 * bleu


def _contraste(a: str, b: str) -> float:
    claire, foncee = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (claire + 0.05) / (foncee + 0.05)


@pytest.mark.parametrize("role", ["texte", "secondaire", "accent", "erreur"])
def test_textes_lisibles(role):
    assert _contraste("#FFFFFF", "#000000") == pytest.approx(21)  # valeur connue de la norme WCAG
    assert _contraste(COULEURS[role], COULEURS["fond"]) >= 4.5


def test_entre():
    assert entre("fond", "texte", 0) == "#232322"
    assert entre("fond", "texte", 1) == "#f4f1ea"
    # Au quart, de #232322 (35, 35, 34) à #3D3C39 (61, 60, 57) : 41.5, 41.25 et 39.75, arrondis à
    # 42 (au pair), 41 et 40 = #2a2928
    assert entre("fond", "contour", 0.25) == "#2a2928"
