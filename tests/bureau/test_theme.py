"""Tests de bureau/theme.py : couleurs claires et sombres de la calculatrice de bureau (sans fenêtre)."""

import pytest

from bureau.animation import composantes
from bureau.theme import COULEURS, Theme


def _luminance(couleur: str) -> float:
    """Luminance relative d'une couleur (définition de la norme WCAG 2)."""
    canaux = [c / 255 for c in composantes(couleur)]
    rouge, vert, bleu = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in canaux)
    return 0.2126 * rouge + 0.7152 * vert + 0.0722 * bleu


def _contraste(a: str, b: str) -> float:
    claire, foncee = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (claire + 0.05) / (foncee + 0.05)


@pytest.mark.parametrize("nom", ["clair", "sombre"])
@pytest.mark.parametrize("role", ["texte", "secondaire", "accent", "erreur"])
def test_textes_lisibles(nom, role):
    assert _contraste("#FFFFFF", "#000000") == pytest.approx(21)  # valeur connue de la norme WCAG
    assert _contraste(COULEURS[nom][role], COULEURS[nom]["fond"]) >= 4.5


def test_memes_roles_dans_les_deux_themes():
    assert COULEURS["clair"].keys() == COULEURS["sombre"].keys()


def test_changer_de_theme():
    theme = Theme("sombre")
    vues = []
    theme.suivre(lambda: vues.append(theme["fond"]))
    etape = theme.changer("clair")
    assert theme.nom == "clair"
    etape(0.5)
    etape(1)
    # Tout de suite, à mi-chemin et à la fin. Mi-chemin de #232322 (35, 35, 34) et #ECE8DF
    # (236, 232, 223) : 135.5, 133.5 et 128.5, arrondis au pair (136, 134, 128) = #888680
    assert vues == ["#232322", "#888680", "#ece8df"]


def test_changer_pendant_un_fondu():
    """Un second clic pendant le fondu repart des couleurs affichées, sans saut."""
    theme = Theme("sombre")
    theme.changer("clair")(0.5)
    milieu = theme["fond"]
    etape = theme.changer("sombre")
    etape(0)
    assert theme["fond"] == milieu
    etape(1)
    assert theme["fond"] == "#232322"
