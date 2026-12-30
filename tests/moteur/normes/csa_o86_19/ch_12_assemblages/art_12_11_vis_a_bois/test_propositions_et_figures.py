"""
Vis à bois (12.11) : vis et nombre de vis proposés pour l'interface et figures.

Valeurs à la main, calibre 10 de 3 po, 38 mm sur 38 mm, É-P-S : N_r = 1.151 kN par vis (1.15 kN au manuel CWC 2021,
vol. 1, p. 408) ; P_pt = 65 x 0.4 x 38 mm = 988 N par vis, moindre que P_rw = 0.6 x 46.14 N/mm x 38 mm = 1052 N.
"""

import pytest

from moteur.commun.figures import figure
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_11_vis_a_bois import (
    art_12_11_1_generalites as generalites,
    art_12_11_3_resistance_laterale as laterale,
    art_12_11_4_resistance_a_l_arrachement as arrachement,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_9_clous_et_pointes.art_12_9_2_configuration_des_assemblages import (  # noqa: E501
    ESSENCES_EPS_ET_NORDIQUES,
)

ASSEMBLAGE = dict(nombre_d_elements=2, epaisseur_de_l_element_cote_tete=38, epaisseur_de_l_element_principal=38,
                  G=0.42, categorie_d_essences=ESSENCES_EPS_ET_NORDIQUES)
VIS = dict(calibre=10, longueur_de_la_vis=76.2)
TIREE = dict(**VIS, longueur_filetee=50.8, t_1=38, epaisseur_de_l_element_cote_pointe=38, G=0.42)


@pytest.mark.parametrize("N_f, n_F", [(0.1, 1), (1.15, 1), (1.16, 2), (4.6, 4), (4.61, 5), (5.8, 6)])
def test_nombre_requis_charge_laterale(N_f, n_F):
    assert laterale.nombre_requis(N_f, **VIS, **ASSEMBLAGE) == n_F


@pytest.mark.parametrize("n_F", range(1, 40))
def test_nombre_requis_au_ratio_exactement_1(n_F):
    """N_f = N_r exactement : le même nombre de vis et une vérification respectée, malgré l'arrondi."""
    N_f = laterale.verifier_resistance_laterale(n_F=n_F, **VIS, **ASSEMBLAGE).etape("N_r").valeur / 1000
    assert laterale.nombre_requis(N_f, **VIS, **ASSEMBLAGE) == n_F
    assert laterale.verifier_resistance_laterale(n_F=n_F, N_f=N_f, **VIS, **ASSEMBLAGE).verification.respecte


@pytest.mark.parametrize("P_fw, n_F", [(0.988, 1), (0.99, 2), (3.952, 4), (4.5, 5)])
def test_nombre_requis_arrachement(P_fw, n_F):
    assert arrachement.nombre_requis(P_fw, **TIREE) == n_F


def test_nombre_requis_en_biais_et_dans_le_bois_de_bout():
    # J_E = 0.67 : 1.151 x 0.67 = 0.771 kN par vis ; 4.6 / 0.771 = 5.96, donc 6 vis au lieu de 4
    assert laterale.nombre_requis(4.6, vis_posees_dans_le_bois_de_bout=True, **VIS, **ASSEMBLAGE) == 6


def test_nombre_requis_charge_nulle_refusee():
    with pytest.raises(ValueError, match="positive"):
        generalites.nombre_de_vis_requis(0, lambda n_F: 1000 * n_F)


def test_symbole_de_la_resistance_la_moindre():
    assert arrachement.symbole_de_la_resistance(
        arrachement.verifier_resistance_a_l_arrachement(n_F=1, **TIREE)) == "P_{pt}"
    # Durée courte (K_D = 1.15) : les deux augmentent ; filet de 25 mm : P_rw = 692 N < 988 N
    assert arrachement.symbole_de_la_resistance(
        arrachement.verifier_resistance_a_l_arrachement(n_F=1, **TIREE | dict(longueur_filetee=25))) == "P_{rw}"


def test_premiere_vis_acceptee():
    essais = [(10, 50.8), (10, 63.5), (10, 76.2)]
    # Pénétration d'au moins 5 d_F = 24.1 mm : 50.8 - 38 = 12.8 mm refusé ; 63.5 - 38 = 25.5 mm accepté
    assert laterale.premiere_vis_acceptee(essais, **ASSEMBLAGE) == (10, 63.5)
    assert laterale.premiere_vis_acceptee(essais[:1], **ASSEMBLAGE) is None


def test_longueur_filetee_courante():
    assert generalites.longueur_filetee_courante(76.2) == pytest.approx(50.8)


def test_figure_de_la_charge_laterale():
    svg = figure(laterale.verifier_resistance_laterale(n_F=4, **VIS, **ASSEMBLAGE))
    assert svg.count("fill='#FFFFFF'") == 2  # 2 vis en élévation, à tête fraisée
    assert svg.count("<circle") == 4  # vue en plan : 2 rangées de 2 vis
    # Bois de bout : pas de vue en plan (elle montrerait des espacements qui ne sont pas les siens)
    bout = figure(laterale.verifier_resistance_laterale(
        n_F=4, vis_posees_dans_le_bois_de_bout=True, **VIS, **ASSEMBLAGE))
    assert "<circle" not in bout


def test_figure_de_l_arrachement():
    def cote(**entrees):
        svg = figure(arrachement.verifier_resistance_a_l_arrachement(n_F=1, **TIREE | entrees))
        assert ">P<tspan" in svg and ">L<tspan" in svg
        return svg

    # Filet qui commence dans l'élément côté tête : L_pt cotée à partir du joint (y = 80) ; sinon, du filet (y = 94)
    assert "M184 80 V128" in cote()
    assert "M184 94 V128" in cote(longueur_filetee=25)
