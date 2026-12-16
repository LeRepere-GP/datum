"""
Tests de bureau/historique.py : logique de la calculatrice d'unités de bureau, sans fenêtre.

La fenêtre elle-même (bureau/calculatrice_unites.py, Tkinter) est vérifiée sur Windows par
.github/workflows/calculatrice-bureau.yml : l'exécutable construit calcule « 8" x 600 mm en m² » et
compare le résultat à 0.122 m².

Valeurs attendues calculées à la main : 1 po = 25.4 mm ; 1 pi = 304.8 mm ; 1 lb = 4.448 221 6 N.
"""

import pytest

from bureau.historique import TAILLE_DE_L_HISTORIQUE, Historique, valeur_a_copier


def test_valeur_a_copier():
    assert valeur_a_copier("0.122 m²") == "0.122"
    assert valeur_a_copier("10.0 kN·m") == "10.0"
    assert valeur_a_copier("12.0") == "12.0"  # résultat sans unité


def test_calcul_ajoute_au_debut_de_l_historique():
    historique = Historique()
    # 8 po x 600 mm = 121 920 mm² = 0.122 m²
    calcul = historique.calculer('  8" x 600 mm en m²  ')
    assert calcul.dans("m²") == pytest.approx(0.12192)
    # 5 kN x 2 m = 10 kN·m ; 100 psf x 12 pi = 1200 plf
    historique.calculer("5 kN * 2 m")
    historique.calculer("100 psf x 12 pi en plf")
    assert historique.lignes() == [
        "100 psf x 12 pi en plf = 1200 plf",
        "5 kN * 2 m = 10.0 kN·m",
        '8" x 600 mm en m² = 0.122 m²',  # espaces du début et de la fin retirées
    ]
    assert historique.expression(2) == '8" x 600 mm en m²'
    # Chiffres significatifs : 0.121 92 m² avec 5 chiffres
    assert historique.lignes(5)[2] == '8" x 600 mm en m² = 0.12192 m²'


def test_expression_repetee_deplacee_au_debut():
    historique = Historique()
    historique.calculer("5 kN * 2 m")
    historique.calculer("2000 lb en kg")
    historique.calculer("5 kN * 2 m")
    assert [texte for texte, _ in historique.calculs] == ["5 kN * 2 m", "2000 lb en kg"]


def test_erreur_ou_texte_vide_ne_change_pas_l_historique():
    historique = Historique()
    historique.calculer("5 kN * 2 m")
    with pytest.raises(ValueError, match="incompatibles"):
        historique.calculer("3 po + 2 kN")
    with pytest.raises(ValueError, match="valeur vide"):
        historique.calculer("   ")
    assert len(historique.calculs) == 1


def test_taille_limite_et_effacer():
    historique = Historique()
    for n in range(1, TAILLE_DE_L_HISTORIQUE + 3):  # 22 calculs : 1 mm, 2 mm, ..., 22 mm
        historique.calculer(f"{n} mm")
    assert len(historique.calculs) == TAILLE_DE_L_HISTORIQUE == 20
    assert historique.expression(0) == "22 mm"  # le plus récent
    assert historique.expression(19) == "3 mm"  # 1 mm et 2 mm sont sortis
    historique.effacer()
    assert historique.calculs == [] and historique.lignes() == []
