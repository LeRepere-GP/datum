"""
Page Bois de sciage : bois MSR et MEL de plus de 38 mm de largeur refusé (issue #214, décision de Gabriel).

Titre des tableaux 6.8 et 6.9 (CSA O86:19, p. 57 et 59) : « (38 mm de largeur et toutes hauteurs) ».
"""

import pytest

from tests.test_acces import _connecte


def _champ(at, cle, genre="text_input"):
    return next(w for w in getattr(at, genre) if w.key == cle)


def _page(piece, classement):
    at = _connecte("admin", "mot-admin")
    _champ(at, "piece").set_value(piece).run()
    _champ(at, "materiau_msr_mel", "segmented_control").set_value(classement).run()
    assert not at.exception
    return at


def _refus(at):
    return any("38 mm de largeur seulement" in e.value for e in at.error)


@pytest.mark.parametrize("classement", ["MSR", "MEL"])
@pytest.mark.parametrize("piece", [
    "8x8",  # 184 mm
    "4x6",  # 89 mm
    "6x4",  # à plat : la petite face, 89 mm, est la largeur
    "2-4x6",  # 2 plis de 89 mm
    "39 x 140 mm",  # premier mm au-dessus de 38 mm
    "8x18",  # grande face de plus de 412 mm : refusé aussi, jamais calculé comme du bois visuel
])
def test_plus_de_38_mm_refuse(classement, piece):
    at = _page(piece, classement)
    assert _refus(at)
    assert not at.tabs  # aucun calcul
    assert not any("_r = " in m.value for m in at.markdown)


@pytest.mark.parametrize("classement", ["MSR", "MEL"])
@pytest.mark.parametrize("piece", ["2x6", "2x12", "3-2x10", "6x2", "1.5 x 5.5"])
def test_38_mm_permis(classement, piece):
    at = _page(piece, classement)
    assert not _refus(at)
    assert at.tabs


def test_bois_visuel_permis_puis_retour_du_calcul():
    """Désactiver MSR redonne le calcul et les choix faits avant le refus (supports latéraux) sont gardés."""
    at = _page("4x12", None)
    assert at.tabs
    _champ(at, "flex_a_plat", "toggle").set_value(True).run()
    _champ(at, "materiau_msr_mel", "segmented_control").set_value("MSR").run()
    assert _refus(at) and not at.tabs
    _champ(at, "materiau_msr_mel", "segmented_control").set_value(None).run()
    assert not _refus(at) and at.tabs
    assert _champ(at, "flex_a_plat", "toggle").value is True
