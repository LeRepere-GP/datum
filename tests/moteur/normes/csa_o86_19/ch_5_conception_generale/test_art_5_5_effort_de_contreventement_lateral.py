"""Tests de 5.5 Effort de contreventement latéral sur les membrures d'âme en compression des fermes de
toit en bois (CSA O86:19, p. 46). Valeurs calculées à la main : effort = 1,25 % de la force."""

import pytest

import general_design
from moteur.normes.csa_o86_19.ch_5_conception_generale.art_5_5_effort_de_contreventement_lateral_sur_les_membrures_d_ame_en_compression_des_fermes_de_toit_en_bois import (  # noqa: E501
    effort_de_contreventement_lateral,
)


@pytest.mark.parametrize(
    ("force_de_compression_axiale", "attendu"),
    [
        (10_000.0, 125.0),  # 10 000 N x 0.0125 = 125 N
        (48_000.0, 600.0),  # 48 000 N x 0.0125 = 600 N
        (1.0, 0.0125),  # 1 N x 0.0125 = 0.0125 N
        (0.0, 0.0),  # force nulle : effort nul
    ],
)
def test_effort_de_contreventement_lateral(force_de_compression_axiale, attendu):
    assert effort_de_contreventement_lateral(force_de_compression_axiale) == pytest.approx(attendu)


def test_force_negative_refusee():
    # Calculs de base : valeurs positives seulement (CLAUDE.md)
    with pytest.raises(ValueError, match="5.5"):
        effort_de_contreventement_lateral(-1.0)


def test_ancien_module_inchange():
    # general_design.lateral_brace (kN) appelle le nouveau moteur : 100 kN x 0.0125 = 1.25 kN, comme avant
    assert general_design.lateral_brace(force=100) == pytest.approx(1.25)
    assert general_design.lateral_brace(force=0) == 0
