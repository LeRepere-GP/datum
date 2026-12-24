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
from moteur.normes.csa_o86_19.base_de_donnees import lire

# Tableau A.21 (p. 340-341), transcrit du PDF de la norme, dans l'ordre :
# type : [(calibre, longueur mm, longueur po, diamètre mm, diamètre po)]
TABLEAU_A_21 = {
    "Clous ordinaires en fil d'acier": [
        ("15", 25.4, "1", 1.83, 0.072),
        ("15", 28.58, "1 1/8", 1.83, 0.072),
        ("14", 31.75, "1 1/4", 2.03, 0.083),
        ("13", 38.1, "1 1/2", 2.34, 0.092),
        ("12", 44.45, "1 3/4", 2.64, 0.109),
        ("11 3/4", 50.8, "2", 2.84, 0.112),
        ("11", 57.15, "2 1/4", 2.95, 0.116),
        ("10", 63.5, "2 1/2", 3.25, 0.128),
        ("10", 69.85, "2 3/4", 3.25, 0.128),
        ("9", 76.2, "3", 3.66, 0.144),
        ("9", 82.55, "3 1/4", 3.66, 0.144),
        ("8", 88.9, "3 1/2", 4.06, 0.16),
        ("6", 101.6, "4", 4.88, 0.192),
        ("5", 114.3, "4 1/2", 5.38, 0.22),
        ("4", 127.0, "5", 5.89, 0.238),
        ("3", 139.7, "5 1/2", 6.4, 0.25),
        ("2", 152.4, "6", 7.01, 0.275),
    ],
    "Pointes ordinaires": [
        ("3", 101.6, "4", 6.4, 0.25),
        ("1", 152.4, "6", 7.62, 0.3),
        ("1", 177.8, "7", 7.62, 0.3),
        ("0", 203.2, "8", 8.23, 0.324),
        ("0", 228.6, "9", 8.23, 0.325),
        ("0", 254.0, "10", 8.84, 0.348),
        ("0", 304.8, "12", 8.84, 0.348),
    ],
    "Clous ordinaires vrillés": [
        ("10 1/2", 63.5, "2 1/2", 2.77, 0.109),
        ("9 3/4", 76.2, "3", 3.1, 0.122),
        ("9 3/4", 82.55, "3 1/4", 3.1, 0.122),
        ("8", 88.9, "3 1/2", 3.86, 0.152),
        ("7", 101.6, "4", 4.33, 0.17),
        ("5", 127.0, "5", 4.88, 0.192),
    ],
}

# Tableau A.22 (p. 341-342), type « Ordinaire » : (longueur po, pennyweight, diamètre mm)
TABLEAU_A_22 = [
    ("2", "6d", 2.87),
    ("2 1/4", "7d", 2.87),
    ("2 1/2", "8d", 3.33),
    ("3", "10d", 3.76),
    ("3 1/4", "12d", 3.76),
    ("3 1/2", "16d", 4.11),
    ("4", "20d", 4.88),
    ("4 1/2", "30d", 5.26),
    ("5", "40d", 5.72),
    ("5 1/2", "50d", 6.2),
    ("6", "60d", 6.68),
]


def _par_type(norme: str, type_de_clou: str) -> list:
    return [c for c in clous() if c.norme_de_fabrication == norme and c.type == type_de_clou]


def test_tables_comme_la_norme():
    # Chaque ligne des deux tables, dans l'ordre, sans la dernière colonne (reference)
    lignes = lire("SELECT * FROM clous_et_pointes_selon_csa_b111 ORDER BY rowid")
    assert [tuple(ligne)[:-1] for ligne in lignes] == [
        (type_de_clou, *valeurs) for type_de_clou, clous_du_type in TABLEAU_A_21.items()
        for valeurs in clous_du_type]
    lignes = lire("SELECT * FROM clous_selon_astm_f1667 ORDER BY rowid")
    assert [tuple(ligne)[:-1] for ligne in lignes] == [("Ordinaire", *valeurs) for valeurs in TABLEAU_A_22]


def test_numeros_des_clous():
    # Les entrées gardées par l'utilisateur contiennent ces numéros : 1 à 30 (A.21), 31 à 41 (A.22)
    assert [c.identifiant for c in clous()] == list(range(1, 42))
    assert clou(10).designation == "calibre 9" and clou(10).longueur_po == "3"
    assert clou(36).designation == "16d"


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
    assert liste[-1].norme_de_fabrication == "ASTM F1667" and liste[-1].designation == "60d"


@pytest.mark.parametrize(
    ("norme", "type_de_clou", "longueur_po", "longueur", "d_F", "designation"),
    [
        # Tableau A.21 (CSA B111) : premières, dernières et quelques lignes du milieu
        ("CSA B111", "Clous ordinaires en fil d'acier", "1", 25.40, 1.83, "calibre 15"),
        ("CSA B111", "Clous ordinaires en fil d'acier", "1 1/8", 28.58, 1.83, "calibre 15"),
        ("CSA B111", "Clous ordinaires en fil d'acier", "2", 50.80, 2.84, "calibre 11 3/4"),
        ("CSA B111", "Clous ordinaires en fil d'acier", "3", 76.20, 3.66, "calibre 9"),
        ("CSA B111", "Clous ordinaires en fil d'acier", "6", 152.4, 7.01, "calibre 2"),
        ("CSA B111", "Pointes ordinaires", "4", 101.6, 6.40, "calibre 3"),
        ("CSA B111", "Pointes ordinaires", "12", 304.8, 8.84, "calibre 0"),
        ("CSA B111", "Clous ordinaires vrillés", "2 1/2", 63.50, 2.77, "calibre 10 1/2"),
        ("CSA B111", "Clous ordinaires vrillés", "5", 127.0, 4.88, "calibre 5"),
        # Tableau A.22 (ASTM F1667) : longueur en mm = po x 25.4 mm/po
        ("ASTM F1667", "Ordinaire", "2", 50.80, 2.87, "6d"),
        ("ASTM F1667", "Ordinaire", "3 1/2", 88.90, 4.11, "16d"),
        ("ASTM F1667", "Ordinaire", "6", 152.4, 6.68, "60d"),
    ],
)
def test_lignes_des_tableaux(norme, type_de_clou, longueur_po, longueur, d_F, designation):
    trouves = [c for c in _par_type(norme, type_de_clou) if c.longueur_po == longueur_po]
    assert len(trouves) == 1
    c = trouves[0]
    assert (c.longueur, c.d_F, c.designation) == (longueur, d_F, designation)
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
