"""
Tests de 12.6.2 à 12.6.4 (disposition, pénétration et éléments latéraux, CSA O86:19, p. 210 à 213).

Valeurs attendues calculées à la main à partir du texte et des tableaux 12.18 et 12.19.
"""

import pytest

from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_6_tire_fond import (
    art_12_6_2_disposition_des_tire_fond_dans_les_assemblages as disposition,
    art_12_6_3_profondeur_de_penetration_des_tire_fond as penetration,
)


def test_tableau_12_18():
    # d_F = 20 mm, S_Q = 70 mm : 4 × 20 = 80 mm ; 2 × 20 = 40 mm ; 7 × 20 = 140 mm ; max(30 ; 35) = 35 mm
    assert disposition.espacements_minimaux_charge_parallele(20, 70) == pytest.approx(
        {"S_P": 80, "S_Q": 40, "a": 80, "a_L": 140, "e": 35}
    )
    # Une seule file : e = 1,5 × 20 = 30 mm
    assert disposition.espacements_minimaux_charge_parallele(20)["e"] == 30
    # d_F = 6,35 mm : 4 d_F = 25,4 mm et 7 d_F = 44,45 mm, donc 50 mm ; d_F = 8 mm : 7 d_F = 56 mm
    petits = disposition.espacements_minimaux_charge_parallele(6.35)
    assert (petits["a"], petits["a_L"]) == (50, 50)
    assert disposition.espacements_minimaux_charge_parallele(8)["a_L"] == 56


@pytest.mark.parametrize(
    ("t", "S_P"),
    [(40, 50), (60, 62.5), (80, 75), (120, 100), (200, 100)],  # d_F = 20 mm : 2 d_F = 40 mm, 6 d_F = 120 mm
)
def test_tableau_12_19_S_P_selon_t(t, S_P):
    # t = 80 mm, à mi-chemin entre 40 et 120 mm : (50 + 100) / 2 = 75 mm
    assert disposition.espacements_minimaux_charge_perpendiculaire(20, t)["S_P"] == pytest.approx(S_P)


def test_tableau_12_19_autres_valeurs():
    # d_F = 20 mm : 3 × 20 = 60 mm ; a = 80 mm ; 1,5 × 20 = 30 mm ; 4 × 20 = 80 mm
    espacements = disposition.espacements_minimaux_charge_perpendiculaire(20, 120)
    assert espacements == pytest.approx({"S_P": 100, "S_Q": 60, "a": 80, "e_P": 30, "e_Q": 80})
    # S_P de l'élément attaché : 80 mm > 60 mm gouverne ; 55 mm ne gouverne pas
    assert disposition.espacements_minimaux_charge_perpendiculaire(20, 120, 80)["S_Q"] == 80
    assert disposition.espacements_minimaux_charge_perpendiculaire(20, 120, 55)["S_Q"] == 60
    assert disposition.espacements_minimaux_charge_perpendiculaire(9.5, 38)["a"] == 50  # 4 × 9,5 = 38 mm


def test_tableau_12_19_t_trop_petit():
    with pytest.raises(ValueError, match="12.19"):
        disposition.espacements_minimaux_charge_perpendiculaire(20, 39.9)


def test_12_6_2_3_et_12_6_2_4_renvoient_a_12_4_3():
    assert disposition.espacements_minimaux_dans_la_rive_du_clt(20)["e_Q"] == 100  # tableau 12.17 : 5 d_F
    assert disposition.une_seule_plaque_d_acier_permise(125)  # « dépasse 125 mm »
    assert not disposition.une_seule_plaque_d_acier_permise(125.1)


@pytest.mark.parametrize(
    ("bois", "plage"),
    [  # d_F = 20 mm
        (disposition.BOIS_DE_FEUILLUS_DENSES, (13, 17)),
        (disposition.SAPIN_DE_DOUGLAS_MELEZE, (12, 15)),
        (disposition.ESSENCES_MOINS_DENSES, (8, 14)),
    ],
)
def test_12_6_2_5_avant_trous(bois, plage):
    assert disposition.avant_trou_de_la_partie_filetee(20, bois) == pytest.approx(plage)


def test_t_2_et_L_t():
    # Tire-fond de 150 mm, filet de 90 mm (pointe de 10 mm comprise), élément latéral de 38 mm.
    # Pointe exclue : la tige finit à 140 mm ; t_2 = 140 - 38 = 102 mm.
    # Le filet commence à 150 - 90 = 60 mm : L_t = 140 - 60 = 80 mm.
    assert penetration.t_2(150, 10, 38, 140) == 102
    assert penetration.L_t(150, 90, 10, 38, 140) == 80
    # Élément latéral de 89 mm : le filet commence à 60 mm, dans l'élément latéral. L_t = t_2 = 140 - 89 = 51 mm
    assert penetration.L_t(150, 90, 10, 89, 140) == penetration.t_2(150, 10, 89, 140) == 51
    # Élément principal de 89 mm : il finit à 38 + 89 = 127 mm. t_2 = 89 mm ; L_t = 127 - 60 = 67 mm
    assert penetration.t_2(150, 10, 38, 89) == 89
    assert penetration.L_t(150, 90, 10, 38, 89) == 67
    # Trop court : 50 - 10 = 40 mm n'atteint pas l'élément principal, qui commence à 89 mm
    assert penetration.t_2(50, 10, 89, 140) == 0


def test_longueurs_incoherentes():
    with pytest.raises(ValueError, match="pointe"):
        penetration.t_2(100, 100, 38, 140)
    for longueur_filetee in (10, 151):  # filet pas plus long que la pointe, puis plus long que le tire-fond
        with pytest.raises(ValueError, match="filetée"):
            penetration.L_t(150, longueur_filetee, 10, 38, 140)


def test_12_6_3_2_profondeur_maximale():
    # Manuel CWC, tableau 7.14 (vol. 1, p. 498), 1/2 po = 12,7 mm : 114, 127, 140 et 140 mm
    for essence, attendu in (
        (penetration.SAPIN_DE_DOUGLAS_MELEZE, 114),
        (penetration.PRUCHE_SAPIN, 127),
        (penetration.EPINETTE_PIN_SAPIN, 140),
        (penetration.ESSENCES_NORDIQUES, 140),
    ):
        assert penetration.profondeur_maximale_de_penetration(12.7, essence) == pytest.approx(attendu, abs=0.5)
    with pytest.raises(ValueError, match="12.6.6.2"):
        penetration.profondeur_maximale_de_penetration(12.7, "Chêne")


def test_12_6_3_3_et_12_6_4_1():
    assert penetration.profondeur_minimale_de_penetration(12.7) == pytest.approx(63.5)  # 5 × 12,7 mm
    assert penetration.epaisseur_minimale_element_lateral_en_bois(12.7) == pytest.approx(25.4)  # 2 × 12,7 mm


@pytest.mark.parametrize("d_F", [0, -12.7])
def test_diametre_refuse(d_F):
    for appel in (
        lambda: disposition.espacements_minimaux_charge_parallele(d_F),
        lambda: disposition.espacements_minimaux_charge_perpendiculaire(d_F, 100),
        lambda: disposition.avant_trou_de_la_partie_filetee(d_F, disposition.ESSENCES_MOINS_DENSES),
        lambda: penetration.profondeur_maximale_de_penetration(d_F, penetration.PRUCHE_SAPIN),
        lambda: penetration.profondeur_minimale_de_penetration(d_F),
        lambda: penetration.epaisseur_minimale_element_lateral_en_bois(d_F),
    ):
        with pytest.raises(ValueError, match="d_F"):
            appel()


def test_autres_entrees_refusees():
    with pytest.raises(ValueError, match="S_Q"):
        disposition.espacements_minimaux_charge_parallele(20, 0)
    with pytest.raises(ValueError, match="S_P_de_l_element_attache"):
        disposition.espacements_minimaux_charge_perpendiculaire(20, 100, 0)
    with pytest.raises(ValueError, match="bois inconnu"):
        disposition.avant_trou_de_la_partie_filetee(20, "Balsa")
    with pytest.raises(ValueError, match="epaisseur_laterale"):
        penetration.t_2(150, 10, 0, 140)


def test_L_t_tire_fond_filete_sur_toute_sa_longueur():
    # Filet de 150 mm sur un tire-fond de 150 mm, permis : 150 mm - 10 mm (pointe) - 38 mm (latéral) = 102 mm
    assert penetration.L_t(150, 150, 10, 38, 140) == pytest.approx(102)


def test_trois_quarts_de_po_dans_38_mm():
    accepte = penetration.trois_quarts_de_po_dans_38_mm
    assert accepte(19.05, 38)
    # 38.1 mm : la limite de la norme est respectée, l'exception ne sert pas
    assert not any(accepte(d_F, t) for d_F, t in ((19.05, 37.9), (19.05, 38.1), (19.05, 89), (20, 38), (19.5, 38)))
    # Tableau 12.19 : calculé comme t = 2 d_F, donc S_P = 2.5 x 19.05 = 47.625 mm
    assert disposition.espacements_minimaux_charge_perpendiculaire(19.05, 38)["S_P"] == pytest.approx(47.625)
    with pytest.raises(ValueError, match="12.19"):
        disposition.espacements_minimaux_charge_perpendiculaire(19.05, 37.9)


@pytest.mark.parametrize(
    ("t", "parallele", "perpendiculaire", "attendu"),
    [(40, True, False, 80), (40, False, True, 50), (40, True, True, 80),  # d_F = 20 mm : 4 d_F = 80, 2.5 d_F = 50 mm
     (120, False, True, 100), (120, True, True, 100), (120, True, False, 80)],  # 5 d_F = 100 mm
)
def test_S_P_minimum_de_l_element_attache(t, parallele, perpendiculaire, attendu):
    assert disposition.S_P_minimum_de_l_element_attache(20, t, parallele, perpendiculaire) == pytest.approx(attendu)


def test_S_P_minimum_de_l_element_attache_sans_composante():
    with pytest.raises(ValueError, match="composante"):
        disposition.S_P_minimum_de_l_element_attache(20, 40, False, False)
