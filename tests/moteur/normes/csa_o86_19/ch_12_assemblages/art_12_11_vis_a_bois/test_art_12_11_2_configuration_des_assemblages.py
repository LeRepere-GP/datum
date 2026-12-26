"""Tests de 12.11.2 (CSA O86:19, p. 262, tableau 12.28 et figure 12.17). Valeurs calculées à la main."""

import pytest

from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_11_vis_a_bois.art_12_11_2_configuration_des_assemblages import (
    avant_trou_arrachement,
    avant_trou_charge_laterale,
    avant_trous_exiges,
    epaisseur_minimale_element_central,
    epaisseur_minimale_element_cote_tete,
    penetration_minimale_element_cote_pointe,
)


@pytest.mark.parametrize(("G", "exiges"), [(0.42, False), (0.49, False), (0.50, True), (0.61, True)])
def test_avant_trous_exiges(G, exiges):
    # « à moins que la densité [...] soit inférieure à 0,50 » : exigés à G = 0.50 exactement
    assert avant_trous_exiges(G) is exiges


@pytest.mark.parametrize(("G", "lateral", "arrachement"), [
    (0.49, None, None),  # G < 0.50 : aucun avant-trou exigé
    (0.50, 3.4, 2.1),  # 0.85 x 4 mm = 3.4 mm ; 0.7 x 3 mm = 2.1 mm
    (0.60, 3.4, 2.1),  # 0.6 est dans la première colonne (0,5 <= G <= 0,6)
    (0.61, 4.0, 2.7),  # d_S = 4 mm ; 0.9 x 3 mm = 2.7 mm
])
def test_tableau_12_28(G, lateral, arrachement):
    # Tige d_S = 4 mm, partie filetée d_R = 3 mm
    if lateral is None:
        assert avant_trou_charge_laterale(4, G) is None
        assert avant_trou_arrachement(3, G) is None
    else:
        assert avant_trou_charge_laterale(4, G) == pytest.approx(lateral)
        assert avant_trou_arrachement(3, G) == pytest.approx(arrachement)


def test_valeurs_refusees():
    with pytest.raises(ValueError, match="G doit"):
        avant_trous_exiges(0)
    with pytest.raises(ValueError, match="d_S doit"):
        avant_trou_charge_laterale(0, 0.5)
    with pytest.raises(ValueError, match="d_R doit"):
        avant_trou_arrachement(-1, 0.5)


def test_figure_12_17_vis_calibre_8():
    # Figure 12.17 (p. 256), d_F = 4.16 mm, bois : côté tête 3 d_F = 12.48 mm ; élément central
    # 8 d_F = 33.28 mm ; pénétration côté pointe 5 d_F = 20.8 mm
    assert epaisseur_minimale_element_cote_tete(4.16, False) == pytest.approx(12.48)
    assert epaisseur_minimale_element_central(4.16, False) == pytest.approx(33.28)
    assert penetration_minimale_element_cote_pointe(4.16) == pytest.approx(20.8)
