"""Tests des tableaux A.1 (panneaux de sous-plancher) et A.2 (matériaux de revêtement) (p. 300)."""

import pytest

from moteur.normes.csa_o86_19.annexe_A_renseignements_supplementaires_et_autres_methodes.tableaux import (  # noqa: E501
    tableau_A_1_et_A_2_proprietes_des_panneaux_de_sous_plancher_et_des_materiaux_de_revetement as tableau,
)

# Tableau A.1 recopié de la norme (p. 300) : type, t_s (mm), EI_s∥ (N•m²/m), EI_s⊥ (N•m²/m),
# EA_s∥ (N/m), EA_s⊥ (N/m), ρ_s (kg/m³)
TABLEAU_A_1 = [
    ("OSB", 12, 1100, 220, 5.5e7, 3.6e7, 600),
    ("OSB", 15, 1400, 300, 5.6e7, 3.6e7, 600),
    ("OSB", 18, 2800, 720, 7.5e7, 4.4e7, 600),
    ("OSB", 22, 6100, 2100, 9.9e7, 5.5e7, 600),
    ("OSB", 28.5, 11000, 4400, 10.8e7, 6.1e7, 600),
    ("DFP", 12.5, 1700, 350, 9.4e7, 4.7e7, 550),
    ("DFP", 15.5, 3000, 630, 9.4e7, 4.7e7, 550),
    ("DFP", 18.5, 4600, 1300, 9.4e7, 4.7e7, 550),
    ("DFP", 20.5, 5800, 1900, 9.4e7, 4.7e7, 550),
    ("DFP", 22.5, 7600, 2500, 12.0e7, 7.5e7, 550),
    ("DFP", 25.5, 11000, 3700, 12.0e7, 7.1e7, 550),
    ("DFP", 28.5, 14000, 5700, 14.0e7, 9.5e7, 550),
    ("DFP", 31.5, 18000, 7400, 14.0e7, 9.5e7, 550),
    ("CSP", 12.5, 1400, 350, 7.9e7, 4.7e7, 500),
    ("CSP", 15.5, 2300, 630, 7.9e7, 4.7e7, 500),
    ("CSP", 18.5, 3900, 1400, 10.0e7, 7.1e7, 500),
    ("CSP", 20.5, 4600, 1900, 7.9e7, 4.7e7, 500),
    ("CSP", 22.5, 5700, 2200, 10.0e7, 7.1e7, 500),
    ("CSP", 25.5, 8000, 3400, 10.0e7, 7.1e7, 500),
    ("CSP", 28.5, 11000, 5200, 13.0e7, 9.5e7, 500),
    ("CSP", 31.5, 14000, 6700, 13.0e7, 9.5e7, 500),
]


@pytest.mark.parametrize("type_, t_s, EI_par, EI_perp, EA_par, EA_perp, rho", TABLEAU_A_1)
def test_tableau_A_1_toutes_les_lignes(type_, t_s, EI_par, EI_perp, EA_par, EA_perp, rho):
    ligne = tableau.tableau_A_1(type_, t_s)
    assert ligne.t_s == t_s
    assert ligne.EI_s_parallele == EI_par
    assert ligne.EI_s_perpendiculaire == EI_perp
    assert ligne.EA_s_parallele == pytest.approx(EA_par)
    assert ligne.EA_s_perpendiculaire == pytest.approx(EA_perp)
    assert ligne.rho_s == rho


def test_epaisseurs_offertes():
    assert tableau.epaisseurs_offertes("OSB") == [12, 15, 18, 22, 28.5]
    assert tableau.epaisseurs_offertes("DFP") == [12.5, 15.5, 18.5, 20.5, 22.5, 25.5, 28.5, 31.5]
    assert tableau.epaisseurs_offertes("CSP") == [12.5, 15.5, 18.5, 20.5, 22.5, 25.5, 28.5, 31.5]


def test_nombre_de_lignes():
    # 5 lignes OSB + 8 DFP + 8 CSP = 21 lignes au tableau A.1
    assert sum(len(tableau.epaisseurs_offertes(t)) for t in tableau.TYPES_DE_PANNEAUX) == 21


def test_type_absent():
    with pytest.raises(ValueError, match="tableau A.1"):
        tableau.tableau_A_1("MDF", 15)
    with pytest.raises(ValueError, match="tableau A.1"):
        tableau.epaisseurs_offertes("osb")  # la casse compte


def test_epaisseur_absente():
    # 15.5 mm existe en DFP et CSP, pas en OSB (15 mm) : pas d'interpolation
    with pytest.raises(ValueError, match="15.5 mm absente"):
        tableau.tableau_A_1("OSB", 15.5)


def test_tableau_A_2_beton():
    assert tableau.E_c_BETON == 22e9  # N/m²
    assert tableau.rho_c_BETON == 2300  # kg/m³


def test_E_c_panneau_de_bois():
    # Revêtement OSB de 15 mm : E_c = 12 × 300 N•m²/m / (0.015 m)³ = 3600 / 3.375e-6 = 1.0667e9 N/m²
    assert tableau.E_c_panneau_de_bois(300, 0.015) == pytest.approx(1.0666667e9)


@pytest.mark.parametrize("EI, t_c", [(300, 0), (300, -0.01), (-1, 0.015)])
def test_E_c_panneau_de_bois_refuse(EI, t_c):
    with pytest.raises(ValueError):
        tableau.E_c_panneau_de_bois(EI, t_c)


def test_E_c_panneau_de_bois_refuse_une_epaisseur_en_mm():
    # t_s = 15 mm du tableau A.1 passé sans conversion en m : refusé (E_c serait faux d'un facteur 10⁹)
    with pytest.raises(ValueError, match="en m"):
        tableau.E_c_panneau_de_bois(300, 15.0)
    # Limite : 1 m exactement est accepté (E_c = 12 × 300 N•m²/m / (1 m)³ = 3600 N/m²)
    assert tableau.E_c_panneau_de_bois(300, 1.0) == pytest.approx(3600.0)
