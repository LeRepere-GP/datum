"""
Validation de 12.6.5 (résistance latérale des tire-fond) avec le manuel CWC 2021, vol. 1, p. 502 et 503.

Valeurs indépendantes du code. L'arrachement (tableau 7.15, p. 498) n'est pas utilisé : ses valeurs ne suivent
pas la formule de 12.6.6.1 de CSA O86:19 (ex. É-P-S, 1/4 po : 18.6 N/mm au manuel, 34.7 N/mm par la formule).
"""

import json
from pathlib import Path

import pytest

from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_6_tire_fond import art_12_6_5_resistance_laterale as art

RACINE = next(p for p in Path(__file__).parents if (p / "ARCHITECTURE.md").exists())
G = {"Douglas-mélèze": 0.49, "Pruche-sapin": 0.46, "É-P-S": 0.42, "Nordiques": 0.35}  # tableau A.11
D_F = {"1/4": 6.35, "3/8": 9.525, "1/2": 12.7, "5/8": 15.875, "3/4": 19.05}  # mm (1 po = 25,4 mm)


def _donnees(nom):
    return json.loads((RACINE / "tests" / "donnees" / "cwc" / nom).read_text(encoding="utf-8"))


BOIS = _donnees("tire-fond-lateral-bois-vol1-p502.json")
ACIER = _donnees("tire-fond-lateral-acier-vol1-p503.json")


def _penetration(d_F, L_p):
    """Pénétration non arrondie, mm : le multiple entier de d_F (5 à 8) imprimé au mm près."""
    multiple = round(L_p / d_F)
    assert multiple in (5, 6, 7, 8)
    assert multiple * d_F == pytest.approx(L_p, abs=0.51)
    return multiple * d_F


def _resistance(d_F, t_1, t_2, f_1, f_2):
    """P'_r ou Q'_r d'un tire-fond, kN."""
    unitaire = art.resistance_laterale_unitaire(d_F, t_1, t_2, f_1, f_2)
    return art.P_r(art.P_u(unitaire), 1, 1.0, art.J_PL(t_2, d_F)) / 1000


def _concorde(valeur, imprime):
    """À une unité près du dernier chiffre imprimé (le manuel arrondit parfois autrement : 1.565 -> 1.57)."""
    decimales = len(imprime.partition(".")[2])
    return abs(valeur - float(imprime)) < 10**-decimales


@pytest.mark.parametrize("ligne", BOIS["lignes"], ids=lambda ligne: "-".join(map(str, ligne[:3])))
def test_plaque_de_jonction_en_bois(ligne):
    diametre, t_1, L_p, *valeurs = ligne
    d_F = D_F[diametre]
    t_2 = _penetration(d_F, L_p)
    for i, essence in enumerate(BOIS["essences"]):
        parallele, perpendiculaire = art.f_i_parallele(G[essence], d_F), art.f_i_perpendiculaire(G[essence], d_F)
        # (f_1, f_2) : P'_r, puis Q'_r de la note 3, puis Q'_r de la note 4
        cas = ((parallele, parallele), (parallele, perpendiculaire), (perpendiculaire, parallele))
        for (f_1, f_2), imprime in zip(cas, valeurs[3 * i:3 * i + 3], strict=True):
            assert _concorde(_resistance(d_F, t_1, t_2, f_1, f_2), imprime), (essence, imprime)


@pytest.mark.parametrize("ligne", ACIER["lignes"], ids=lambda ligne: "-".join(map(str, ligne[:2])))
def test_plaque_de_jonction_en_acier_a36_de_4_mm(ligne):
    diametre, L_p, *valeurs = ligne
    d_F = D_F[diametre]
    t_2 = _penetration(d_F, L_p)
    acier = art.ACIER_DOUX_CSA_S16
    f_1 = art.f_1_acier(art.K_sp(acier), art.phi_acier(acier), 400)  # A36 : f_u = 400 MPa
    for i, essence in enumerate(ACIER["essences"]):
        cas = (art.f_i_parallele(G[essence], d_F), art.f_i_perpendiculaire(G[essence], d_F))
        for f_2, imprime in zip(cas, valeurs[2 * i:2 * i + 2], strict=True):
            assert _concorde(_resistance(d_F, 4, t_2, f_1, f_2), imprime), (essence, imprime)
