"""Tests de 12.2.2.3.4, J_G : tableaux 12.2 et 12.3 (CSA O86:19, p. 176 et 178 à 180) et manuel CWC 2021."""

import json
import math
from pathlib import Path

import pytest

from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_2_exigences_generales import (
    J_G_plaques_en_acier,
    J_G_plaques_en_bois,
)

RACINE = next(p for p in Path(__file__).parents if (p / "ARCHITECTURE.md").exists())
MANUEL = json.loads(
    (RACINE / "tests" / "donnees" / "cwc" / "action-de-groupe-vol1-p543-544.json").read_text(encoding="utf-8"))


def _concorde(valeur, imprime):
    """À une unité près du dernier chiffre imprimé (le manuel arrondit parfois autrement)."""
    return abs(valeur - float(imprime)) < 10 ** -len(imprime.partition(".")[2])


@pytest.mark.parametrize("ligne", MANUEL["plaques_en_bois"], ids=lambda ligne: f"{ligne[0]}-{ligne[1]}")
def test_plaques_en_bois_tableau_7_21_du_manuel(ligne):
    rapport, aire, imprimes = ligne
    for n, imprime in zip(range(2, 13), imprimes.split(), strict=True):
        # L'aire la plus petite peut être celle de l'élément principal ou des plaques de jonction
        assert _concorde(n * J_G_plaques_en_bois(n, aire, aire / rapport), imprime), n
        assert _concorde(n * J_G_plaques_en_bois(n, aire / rapport, aire), imprime), n


@pytest.mark.parametrize("ligne", MANUEL["plaques_en_acier"], ids=lambda ligne: f"{ligne[0]}-{ligne[1]}")
def test_plaques_en_acier_tableau_7_22_du_manuel(ligne):
    rapport, A_m, imprimes = ligne
    for n, imprime in zip(range(2, 13), imprimes.split(), strict=True):
        assert _concorde(n * J_G_plaques_en_acier(n, A_m, A_m / rapport), imprime), n


@pytest.mark.parametrize(("A_m", "A_s", "attendu"), [
    # 6 attaches, le moindre des aires = 5320 mm² (38 x 140 mm), ligne « < 8000 » : 0,68 à 0,5 et 0,78 à 1,0
    (5320, 5320 / 0.75, 0.73),  # rapport 0,75 : (0,68 + 0,78) / 2
    (5320, 5320 / 0.6, 0.70),  # interpolé : 0,68 + 0,10 x (0,6 - 0,5) / 0,5
    (5320, 5320 / 0.25, 0.63),  # extrapolé : 0,68 - 0,10 x (0,5 - 0,25) / 0,5
    (5320 / 0.25, 5320, 0.63),  # élément principal plus gros que les plaques : même rapport
])
def test_plaques_en_bois_interpolation_et_extrapolation(A_m, A_s, attendu):
    assert J_G_plaques_en_bois(6, A_m, A_s) == pytest.approx(attendu)


@pytest.mark.parametrize(("aire", "attendu"), [
    # Aires égales (rapport 1,0), 12 attaches
    (7999, 0.44), (8000, 0.44), (8000.5, 0.44), (8001, 0.51), (12000, 0.51), (12000.5, 0.51), (12001, 0.64),
    (18000, 0.64), (18001, 0.75), (26000, 0.75), (26001, 0.80), (42000, 0.80), (42001, 0.85),
])
def test_plaques_en_bois_limites_des_lignes(aire, attendu):
    assert J_G_plaques_en_bois(12, aire, aire) == attendu


@pytest.mark.parametrize(("A_m", "attendu"), [
    # Rapport 15 (plage 12 à 18), 12 attaches
    (26001, 0.58), (42000, 0.58), (42001, 0.69), (76000, 0.69), (76001, 0.78), (130000, 0.78), (130001, 0.87),
])
def test_plaques_en_acier_limites_des_lignes(A_m, attendu):
    assert J_G_plaques_en_acier(12, A_m, A_m / 15) == attendu


@pytest.mark.parametrize(("rapport", "attendu"), [
    # A_m = 32 768 mm² (ligne 26 001 à 42 000), 8 attaches ; à la limite, la première des deux plages
    (2, 0.70), (12, 0.70), (12.1, 0.75), (18, 0.75), (18.1, 0.79), (24, 0.79), (24.1, 0.74), (30, 0.74),
    (30.25, 0.68), (35, 0.68), (35.25, 0.63), (42, 0.63),
])
def test_plaques_en_acier_limites_des_rapports(rapport, attendu):
    A_m = 32768
    A_s = A_m / rapport
    assert A_m / A_s == rapport  # la limite est testée exactement, malgré l'arrondi des nombres à virgule
    assert J_G_plaques_en_acier(8, A_m, A_s) == attendu


def test_plaques_en_acier_limite_malgre_l_arrondi():
    # A_s = A_m / 12 peut donner un rapport de 12.000000000000002 : la plage « 2 à 12 » gouverne quand même
    A_m = 32768
    A_s = A_m / math.nextafter(12, 13)
    assert A_m / A_s > 12
    assert J_G_plaques_en_acier(8, A_m, A_s) == 0.70


def test_plaques_en_acier_limite_de_12_sans_ligne_dans_une_des_plages():
    # A_m/A_s = 12 avec A_m = 144 000 mm² : seule la plage 12 à 18 a une ligne « > 130 000 »
    assert J_G_plaques_en_acier(12, 144000, 12000) == 0.87
    # A_m/A_s = 12 avec A_m = 24 000 mm² : seule la plage 2 à 12 a une ligne « 16 000 à 26 000 »
    assert J_G_plaques_en_acier(12, 24000, 2000) == 0.42


def test_nombre_entier_ecrit_avec_un_point_decimal():
    # 3.0 est un nombre entier d'attaches : même valeur que 3 (tableau 12.2, « < 8000 », rapport 1,0 : 0,97)
    assert J_G_plaques_en_bois(3.0, 5320, 5320) == 0.97
    assert J_G_plaques_en_acier(3.0, 30000, 3000) == 0.96  # tableau 12.3, 2 à 12, 26 001 à 42 000


@pytest.mark.parametrize("n", [1, 2])
def test_une_ou_deux_attaches(n):
    assert J_G_plaques_en_bois(n, 5320, 50000) == 1
    assert J_G_plaques_en_acier(n, 5320, 500) == 1  # A_m hors du tableau : 1,00 dans toutes les lignes


@pytest.mark.parametrize(("A_m", "A_s"), [
    (15999, 2000),  # A_m sous la première ligne de la plage 2 à 12
    (130001, 13000),  # rapport 10 : pas de ligne « > 130 000 »
    (26000, 26000 / 15),  # plage 12 à 18 : commence à 26 001 mm²
    (30000, 15001),  # rapport de moins de 2
    (43000, 1000),  # rapport 43
])
def test_plaques_en_acier_hors_du_tableau(A_m, A_s):
    with pytest.raises(ValueError, match="Tableau 12.3"):
        J_G_plaques_en_acier(3, A_m, A_s)


@pytest.mark.parametrize("fonction", [J_G_plaques_en_bois, J_G_plaques_en_acier])
@pytest.mark.parametrize("arguments", [
    (0, 20000, 2000), (-1, 20000, 2000), (2.5, 20000, 2000), (13, 20000, 2000), (3, 0, 2000), (3, 20000, 0),
    (3, -1, 2000),
])
def test_valeurs_invalides(fonction, arguments):
    with pytest.raises(ValueError):
        fonction(*arguments)


def test_plage_2_a_12_derniere_aire_du_tableau():
    # Tableau 12.3 (p. 179) : A_m = 130 000 mm² exactement, rapport de 10 : ligne 76 001 à 130 000, 3 attaches
    assert J_G_plaques_en_acier(3, 130000, 13000) == 0.99
