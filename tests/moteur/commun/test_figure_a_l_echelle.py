"""Figure à l'échelle (moteur/commun/figure_a_l_echelle.py) : ce qui est dessiné a les vraies dimensions, en mm."""

import re
import xml.etree.ElementTree as ET

import pytest

from moteur.commun.figure_a_l_echelle import Assemblage, figure_a_l_echelle, valeur_affichee
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_9_clous_et_pointes import (
    art_12_9_2_configuration_des_assemblages as art,
)

EPS = art.ESSENCES_EPS_ET_NORDIQUES  # d_F = 4 mm : S_P = 64, S_Q = 32, a = 48 et e = 16 mm
MINIMUMS = art.espacements_minimaux_sur_la_face(4, EPS)


def _figure(angle, n_F=4, trois=False, choisis=None, chevauchement=None, trop_petites=frozenset(), traction=True):
    disposition = (art.disposition_des_clous_a_angle(n_F, 140, 235, angle, 4, EPS, choisis) if angle
                   else art.disposition_des_clous(n_F, 140, 4, EPS, chevauchement, choisis))
    return figure_a_l_echelle(
        Assemblage(38, 140, 38, 235, trois, angle, 4, 76, n_F, disposition, MINIMUMS, traction), "#9E5A00", trop_petites)


def _attaches(svg):
    return [(float(c.get("cx")), float(c.get("cy"))) for c in ET.fromstring(svg).iter("{http://www.w3.org/2000/svg}circle")]


def test_espacements_dessines_en_mm_reels():
    """90°, S_P = 100 mm et S_Q = 60 mm choisis, 4 attaches en 2 x 2 : centrées, à 60 mm en x et 100 mm en y."""
    points = _attaches(_figure(90, choisis={"S_P": 100, "S_Q": 60}))
    assert sorted(points) == [(-30, -50), (-30, 50), (30, -50), (30, 50)]


def test_pieces_paralleles():
    """S_P le long du fil (x) et S_Q en travers (y) : 2 x 2 attaches."""
    points = _attaches(_figure(0, choisis={"S_P": 90, "S_Q": 60}))
    assert sorted(points) == [(-45, -30), (-45, 30), (45, -30), (45, 30)]


@pytest.mark.parametrize("angle", [0, 5, 20, 30, 31, 45, 60, 90])
@pytest.mark.parametrize("n_F", [1, 2, 5, 12, 200])
@pytest.mark.parametrize("trois", [False, True])
def test_svg_valide_et_cotes_modifiables(angle, n_F, trois):
    svg = _figure(angle, n_F, trois, traction=not trois)
    ET.fromstring(svg)  # XML bien formé
    cotes = set(re.findall(r"data-cote='(\w+)'", svg))
    assert {"a", "e"} <= cotes <= {"a", "e", "S_P", "S_Q"} and "nan" not in svg and "inf" not in svg


def test_cote_trop_petite_en_rouge():
    assert "#C00000" in _figure(90, choisis={"S_P": 50}, trop_petites=frozenset({"S_P"}))
    assert "#C00000" not in _figure(90)


def test_valeur_affichee_jamais_sous_le_minimum():
    assert valeur_affichee(77.2, 77.2) == 78  # minimum exigé de 77.2 mm : 77 mm ne suffirait pas
    assert valeur_affichee(77.0, 77.2) == 77
    assert valeur_affichee(90.4, 77.2) == 90
