"""Tests du tableau A.11 Valeurs de densité (p. 330)."""

import pytest

from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_3_resistances_prevues_et_modules_d_elasticite import (  # noqa: E501
    classes,
    resistances_prevues,
)
from moteur.normes.csa_o86_19.annexe_A_renseignements_supplementaires_et_autres_methodes.tableaux import (  # noqa: E501
    tableau_A_11_valeurs_de_densite as tableau,
)


@pytest.mark.parametrize(
    "essence, E, attendu",
    [
        ("df", 0, 0.49), ("hf", 0, 0.46), ("spf", 0, 0.42), ("ns", 0, 0.35),
        ("courant", 8300, 0.42), ("normal", 11700, 0.42),
        ("normal", 12400, 0.47), ("rare", 13100, 0.47),
        ("courant", 13800, 0.50), ("normal", 16500, 0.50),
    ],
)
def test_G(essence, E, attendu):
    assert tableau.G(essence, E) == attendu


@pytest.mark.parametrize("E", [8000, 12000, 13500, 17000])
def test_G_hors_tableau(E):
    with pytest.raises(ValueError):
        tableau.G("normal", E)


def test_G_toutes_les_classes_MSR_et_MEL():
    # Chaque classe MSR et MEL de la base de données (tableaux 6.8 et 6.9) a une densité G au
    # tableau A.11 : l'onglet Compression perpendiculaire la propose comme valeur par défaut.
    # (Test déplacé de sawn_lumber._tests.)
    for categorie, groupes in {"MSR": ("courant", "normal", "rare"), "MEL": ("normal",)}.items():
        for groupe in groupes:
            codes = classes(categorie, groupe)
            assert codes  # le groupe contient bien des classes
            for classe in codes:
                E = resistances_prevues(categorie, groupe, classe).E  # MPa
                assert 0.30 <= tableau.G(groupe, E) <= 0.80


@pytest.mark.parametrize(
    "essence, E, attendu",
    [
        # É-P-S : colonne « Classes E du MSR (ou MEL) de É-P-S »
        ("spf", 11700, 0.42), ("spf", 12400, 0.47), ("spf", 13800, 0.50),
        # Autres essences : bois classé visuellement (note *), peu importe la classe E
        ("df", 13800, 0.49), ("hf", 13800, 0.46), ("ns", 8300, 0.35), ("ns", 13800, 0.35),
    ],
)
def test_G_du_bois_classe_mecaniquement(essence, E, attendu):
    assert tableau.G_du_bois_classe_mecaniquement(essence, E) == attendu


def test_G_du_bois_classe_mecaniquement_essence_inconnue():
    with pytest.raises(ValueError, match="inconnu"):
        tableau.G_du_bois_classe_mecaniquement("courant", 11000)
