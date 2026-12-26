"""
Validation de 12.9.3 avec une plaque côté tête : tableaux de sélection de clous et de pointes du Manuel de calcul
des charpentes en bois 2021 (CWC), vol. 1, p. 374, 378, 380, 382 et 384 (contreplaqué en sapin de Douglas, OSB,
acier de faible épaisseur de 0.91 et 1.9 mm, acier ASTM A36 de 4.76 mm). Valeurs indépendantes du code de Datum.

Conditions des tableaux (notes de la p. 385) : résistance pondérée d'un clou, un plan de cisaillement, K' = J_F = 1 ;
f_u = 310 MPa (acier léger) et 400 MPa (A36). « Pénétration maximale » (note 4) : celle à partir de laquelle la
résistance n'augmente plus, ou la longueur du clou moins l'épaisseur de la plaque. Le vrai clou, dans un élément
principal plus épais que sa longueur, donne donc exactement ce cas.
"""

import json
from pathlib import Path

import pytest

from moteur.normes.csa_o86_19.annexe_A_renseignements_supplementaires_et_autres_methodes.tableaux.tableau_A_21_et_A_22_dimensions_des_clous_et_des_pointes import (  # noqa: E501
    clou_entre_a_la_main,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_9_clous_et_pointes import (
    art_12_9_2_configuration_des_assemblages as art_12_9_2,
    art_12_9_3_resistance_laterale as art_12_9_3,
)

RACINE = next(d for d in Path(__file__).resolve().parents if (d / "moteur").is_dir() and (d / "tests").is_dir())
TABLEAUX = json.loads(
    (RACINE / "tests/donnees/cwc/clous-et-plaques-vol1-p374-384.json").read_text(encoding="utf-8")
)["tableaux"]
# Densités du tableau A.11, dans l'ordre des colonnes : Douglas-mélèze, pruche-sapin, É-P-S et essences nordiques
DENSITES = (0.49, 0.46, 0.42, 0.35)


@pytest.mark.parametrize("tableau", TABLEAUX, ids=lambda t: f"{t['plaque']}, p. {t['page']}")
def test_tableau_de_selection_de_clous(tableau):
    plaque = art_12_9_3.Plaque(getattr(art_12_9_3, tableau["materiau"]), tableau["f_u"])
    assert len(tableau["lignes"]) == 34
    ecarts = []
    for epaisseur, longueur_po, d_F, *resistances in tableau["lignes"]:
        clou = clou_entre_a_la_main(d_F, longueur_po * 25.4)  # 1 po = 25.4 mm
        for G, attendue in zip(DENSITES, resistances, strict=True):
            r = art_12_9_3.verifier_resistance_laterale(
                clou, 2, epaisseur, 300, G, 1, art_12_9_2.ESSENCES_EPS_ET_NORDIQUES, plaque=plaque,
            )
            calculee = r.etape("N_r").valeur / 1000  # N -> kN
            # Le manuel arrondit à 3 chiffres significatifs : au plus 0.5 % d'écart (ex. 1.00 pour 1.005)
            if calculee != pytest.approx(attendue, rel=0.006):
                ecarts.append((epaisseur, longueur_po, d_F, G, attendue, round(calculee, 4)))
    assert ecarts == []
