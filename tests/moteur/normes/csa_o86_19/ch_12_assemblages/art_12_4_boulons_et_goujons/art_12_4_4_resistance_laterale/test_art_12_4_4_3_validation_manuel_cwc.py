"""
Validation de 12.4.4.3 avec le manuel CWC 2021 (vol. 1, p. 462, notes p. 464) : 240 valeurs de N'_r.

Bois d'œuvre sur plaque d'acier A36 de 6 mm, boulons A307, charge perpendiculaire au fil : type 8
(cisaillement simple, 2 éléments) et type 10 (cisaillement double, 3 éléments). La plaque est l'élément 1
(latéral) et le bois l'élément 2.
"""

import json
from pathlib import Path

import pytest

from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_4_boulons_et_goujons.art_12_4_4_resistance_laterale.art_12_4_4_3_resistance_a_la_rupture_ductile import (  # noqa: E501
    ACIER_DOUX_CSA_S16,
    F_Y_ASTM_A307_ET_SAE_J429_NUANCE_2,
    K_sp,
    N_r,
    f_i_acier,
    f_i_theta,
    f_iP,
    f_iQ,
    modes_de_rupture,
    n_u,
    phi_acier,
)

RACINE = next(p for p in Path(__file__).parents if (p / "ARCHITECTURE.md").exists())
FICHIER = RACINE / "tests" / "donnees" / "cwc" / "boulons-bois-sur-plaque-d-acier-vol1-p462.json"
DONNEES = json.loads(FICHIER.read_text(encoding="utf-8"))

# Densité relative moyenne, tableau A.11
G = {"Douglas-mélèze": 0.49, "Pruche-sapin": 0.46, "É-P-S": 0.42, "Nordiques": 0.35}
DIAMETRE_MM = {"1/2": 12.7, "5/8": 15.875, "3/4": 19.05, "7/8": 22.225, "1": 25.4}

CAS = [
    (epaisseur, diametre, essence, nombre_d_elements, case)
    for epaisseur, diametre, type_8, type_10 in DONNEES["lignes"]
    for nombre_d_elements, cases in ((2, type_8), (3, type_10))
    for essence, case in zip(DONNEES["essences"], cases, strict=True)
]


def test_nombre_de_valeurs():
    assert len(CAS) == 240


@pytest.mark.parametrize(("epaisseur", "diametre", "essence", "nombre_d_elements", "case"), CAS)
def test_resistance_ductile_et_mode(epaisseur, diametre, essence, nombre_d_elements, case):
    d_F = DIAMETRE_MM[diametre]
    arguments = dict(
        nombre_d_elements=nombre_d_elements,
        d_F=d_F,
        t_1=6,  # mm, plaque d'acier (note 3)
        t_2=epaisseur,
        f_1=f_i_acier(K_sp(ACIER_DOUX_CSA_S16), phi_acier(ACIER_DOUX_CSA_S16), f_u=400),  # MPa, A36 (note 8)
        f_2=f_i_theta(f_iP(G[essence], d_F), f_iQ(G[essence], d_F), theta=90),
        f_y=F_Y_ASTM_A307_ET_SAE_J429_NUANCE_2,
    )
    N_r_attendu, mode_attendu = case[:-1], case[-1]
    N_r_kN = N_r(n_u(**arguments), n_s=nombre_d_elements - 1, n_F=1) / 1000

    # Le manuel donne 3 chiffres significatifs : écart permis d'une demi-unité du dernier chiffre
    decimales = len(N_r_attendu.split(".")[1])
    assert N_r_kN == pytest.approx(float(N_r_attendu), abs=0.5 * 10**-decimales + 1e-9)
    modes = modes_de_rupture(**arguments)
    assert min(modes, key=modes.get) == mode_attendu
