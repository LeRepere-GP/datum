"""Tests des tableaux A.21 et A.22 (CSA O86:19, annexe A, p. 340 à 342). Valeurs lues dans les tableaux."""

from fractions import Fraction

import pytest

from moteur.normes.csa_o86_19.annexe_A_renseignements_supplementaires_et_autres_methodes.tableaux.tableau_A_21_et_A_22_dimensions_des_clous_et_des_pointes import (  # noqa: E501
    ENTRE_A_LA_MAIN,
    FABRICANT_GENERIQUE,
    clou,
    clou_entre_a_la_main,
    clous,
    fabricants,
)


def _par_type(norme: str, type_de_clou: str) -> list:
    return [c for c in clous() if c.norme_de_fabrication == norme and c.type == type_de_clou]


def test_nombre_de_lignes_des_tableaux():
    # Tableau A.21 : 17 clous ordinaires, 7 pointes ordinaires, 6 clous vrillés ; tableau A.22 : 11 clous
    assert len(_par_type("CSA B111", "Clous ordinaires en fil d'acier")) == 17
    assert len(_par_type("CSA B111", "Pointes ordinaires")) == 7
    assert len(_par_type("CSA B111", "Clous ordinaires vrillés")) == 6
    assert len(_par_type("ASTM F1667", "Ordinaire")) == 11
    assert len(clous()) == 41


def test_fabricants():
    assert fabricants() == [FABRICANT_GENERIQUE]
    assert len(clous(FABRICANT_GENERIQUE)) == 41
    assert clous("Fabricant absent") == []


def test_ordre_csa_b111_puis_astm_f1667():
    liste = clous()
    assert liste[0].norme_de_fabrication == "CSA B111" and liste[0].longueur_po == "1"
    assert liste[-1].norme_de_fabrication == "ASTM F1667" and liste[-1].pennyweight == "60d"


@pytest.mark.parametrize(
    ("norme", "type_de_clou", "longueur_po", "longueur", "d_F", "calibre", "pennyweight"),
    [
        # Tableau A.21 (CSA B111) : premières, dernières et quelques lignes du milieu
        ("CSA B111", "Clous ordinaires en fil d'acier", "1", 25.40, 1.83, "15", None),
        ("CSA B111", "Clous ordinaires en fil d'acier", "1 1/8", 28.58, 1.83, "15", None),
        ("CSA B111", "Clous ordinaires en fil d'acier", "2", 50.80, 2.84, "11 3/4", None),
        ("CSA B111", "Clous ordinaires en fil d'acier", "3", 76.20, 3.66, "9", None),
        ("CSA B111", "Clous ordinaires en fil d'acier", "6", 152.4, 7.01, "2", None),
        ("CSA B111", "Pointes ordinaires", "4", 101.6, 6.40, "3", None),
        ("CSA B111", "Pointes ordinaires", "12", 304.8, 8.84, "0", None),
        ("CSA B111", "Clous ordinaires vrillés", "2 1/2", 63.50, 2.77, "10 1/2", None),
        ("CSA B111", "Clous ordinaires vrillés", "5", 127.0, 4.88, "5", None),
        # Tableau A.22 (ASTM F1667) : longueur en mm = po x 25.4 mm/po
        ("ASTM F1667", "Ordinaire", "2", 50.80, 2.87, None, "6d"),
        ("ASTM F1667", "Ordinaire", "3 1/2", 88.90, 4.11, None, "16d"),
        ("ASTM F1667", "Ordinaire", "6", 152.4, 6.68, None, "60d"),
    ],
)
def test_lignes_des_tableaux(norme, type_de_clou, longueur_po, longueur, d_F, calibre, pennyweight):
    trouves = [c for c in _par_type(norme, type_de_clou) if c.longueur_po == longueur_po]
    assert len(trouves) == 1
    c = trouves[0]
    assert (c.longueur, c.d_F, c.calibre, c.pennyweight) == (longueur, d_F, calibre, pennyweight)
    assert c.fabricant == FABRICANT_GENERIQUE
    assert c.reference.startswith("CSA O86:19, tableau A.2")


def test_longueurs_en_mm_et_en_po_concordent():
    # 1 po = 25.4 mm : la longueur en mm de chaque ligne correspond à sa longueur en po (au 0.01 mm près)
    for c in clous():
        # ex. "2 1/2" -> 2 + 1/2 = 2.5 po
        po = sum(Fraction(morceau) for morceau in c.longueur_po.split())
        assert c.longueur == pytest.approx(float(po) * 25.4, abs=0.01), c.nom


def test_clou_par_identifiant_et_nom():
    premier = clous()[9]  # 10e ligne du tableau A.21 : clou ordinaire de 3 po, calibre 9
    assert clou(premier.identifiant) == premier
    assert premier.nom == "Clous ordinaires en fil d'acier 3 po (calibre 9), d_F = 3.66 mm, CSA B111"


def test_clou_inconnu():
    with pytest.raises(ValueError, match="Aucun clou"):
        clou(9999)


def test_clou_entre_a_la_main():
    c = clou_entre_a_la_main(3.76, 88.9)
    assert (c.d_F, c.longueur, c.fabricant, c.identifiant) == (3.76, 88.9, ENTRE_A_LA_MAIN, None)
    assert c.longueur_po == "3.50"  # 88.9 mm / 25.4 mm/po = 3.50 po


@pytest.mark.parametrize(("d_F", "longueur"), [(0, 88.9), (-1, 88.9), (3.76, 0)])
def test_clou_entre_a_la_main_valeurs_nulles_refusees(d_F, longueur):
    with pytest.raises(ValueError, match="plus grand"):
        clou_entre_a_la_main(d_F, longueur)
