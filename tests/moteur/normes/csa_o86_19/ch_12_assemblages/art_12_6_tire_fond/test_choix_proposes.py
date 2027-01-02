"""Dimensions et espacements proposés par Datum pour les tire-fond (application proactive), calculés à la main."""

import pytest

from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_6_tire_fond import (
    art_12_6_2_disposition_des_tire_fond_dans_les_assemblages as art_12_6_2,
    art_12_6_3_profondeur_de_penetration_des_tire_fond as art_12_6_3,
    art_12_6_6_resistance_a_l_arrachement as art_12_6_6,
)

D = 12.7  # mm, 1/2 po


@pytest.mark.parametrize("longueur, filet", [(101.6, 63.5), (254, 139.7), (278.6, 152), (304.8, 152), (20, 20)])
def test_longueur_filetee_courante(longueur, filet):
    assert art_12_6_3.longueur_filetee_courante(longueur) == pytest.approx(filet)


@pytest.mark.parametrize("laterale, principale, pouces", [
    (6, 140, 5),  # 8 d_F = 101.6 mm : 127 - 7.9 - 6 = 113 mm ; 4 po donne 87.7 mm
    # 4 po ressort (101.6 > 95 mm), mais 3 po ne pénètre que de 62.3 mm < 5 d_F = 63.5 mm : la plus courte qui suffit
    (6, 89, 4),
    (6, 286, 5),
    (44.5, 140, 7),  # 7 po : 125.4 mm ; 6 po : 100.0 mm
])
def test_longueur_proposee(laterale, principale, pouces):
    assert art_12_6_3.longueur_proposee(D, 7.9, laterale, principale) == pytest.approx(pouces * 25.4)


def test_longueur_proposee_sans_J_PL_complet_et_penetration_impossible():
    # 140 mm et 3/4 po : 8 d_F = 152.4 mm impossible ; 5 po = 127 mm est la plus longue qui ne ressort pas (146 mm)
    assert art_12_6_3.longueur_proposee(19.05, 11.1, 6, 140) == pytest.approx(5 * 25.4)
    # 38 mm < 5 d_F = 63.5 mm et même 3 po ressort (76.2 > 44 mm) : la plus courte, pour que le filet reste dans la pièce
    assert art_12_6_3.longueur_proposee(D, 7.9, 6, 38) == pytest.approx(3 * 25.4)
    # 3/4 po dans 89 mm < 5 d_F = 95.3 mm : 3 po ne ressort pas (95 mm), 4 po ressort
    assert art_12_6_3.longueur_proposee(19.05, 11.1, 6, 89) == pytest.approx(3 * 25.4)


def test_longueur_proposee_plus_longue_que_la_pointe():
    # Pointe de 80 mm : 3 po (76.2 mm) est écarté. Aucune ne dépasse 400 mm : la plus longue, que la page refuse
    assert art_12_6_3.longueur_proposee(D, 80, 6, 140) > 80
    assert art_12_6_3.longueur_proposee(D, 400, 6, 140) == pytest.approx(12 * 25.4)


def test_espacements_proposes():
    minimums = art_12_6_2.espacements_minimaux_de_l_assemblage
    # 0° : 4 d_F, 2 d_F, 7 d_F en traction et 4 d_F en compression (50.8 > 50 mm)
    assert minimums(D, 0, 100) == pytest.approx({"S_P": 50.8, "S_Q": 25.4, "a_L": 88.9})
    assert minimums(D, 0, 100, en_traction=False) == pytest.approx({"S_P": 50.8, "S_Q": 25.4, "a": 50.8})
    # 90°, acier, t_2 >= 6 d_F : 5 d_F, 3 d_F et a (aucune extrémité chargée)
    assert minimums(D, 90, 100) == pytest.approx({"S_P": 63.5, "S_Q": 38.1, "a": 50.8})
    # 90°, bois : S_Q = S_P minimum de l'élément attaché = 5 d_F (élément principal)
    assert minimums(D, 90, 100, 38) == pytest.approx({"S_P": 63.5, "S_Q": 63.5, "a": 50.8})
    # Oblique : le plus grand des deux tableaux
    assert minimums(D, 30, 100) == pytest.approx({"S_P": 63.5, "S_Q": 38.1, "a_L": 88.9})
    with pytest.raises(ValueError, match="2 d_F"):
        minimums(D, 90, 100, 20)
    with pytest.raises(ValueError, match="90°"):
        minimums(D, 91, 100)


@pytest.mark.parametrize("d_F, dimension, epaisseur", [(12.7, 65, 6.5), (15.875, 70, 7), (19.05, 75, 7.5)])
def test_rondelle_courante_acceptee_par_12_2_2_4_3(d_F, dimension, epaisseur):
    rondelle = art_12_6_6.rondelle_courante(d_F)
    assert (rondelle.dimension_exterieure, rondelle.epaisseur) == (dimension, epaisseur)


@pytest.mark.parametrize("d_F", [6.35, 9.525, 22.2])
def test_rondelle_courante_hors_du_tableau_12_4(d_F):
    with pytest.raises(ValueError, match="aucune rondelle"):
        art_12_6_6.rondelle_courante(d_F)


@pytest.mark.parametrize("essence, f_cp", [("df", 7.0), ("hf", 4.6), ("spf", 5.3), ("ns", 3.5)])
def test_element_lateral_en_bois_de_sciage(essence, f_cp):
    element = art_12_6_6.element_lateral_en_bois_de_sciage
    assert element(38, 184, essence).f_cp == f_cp and element(38, 184, essence).K_T == 1.0
    assert element(38, 184, essence, incise=True, traite=True).K_T == 0.75  # tableau 6.11, sec
    assert element(38, 184, essence, True, True, True).K_T == 0.85  # humide
    assert element(140, 184, essence, incise=True, traite=True).K_T == 1.0  # plus de 89 mm
