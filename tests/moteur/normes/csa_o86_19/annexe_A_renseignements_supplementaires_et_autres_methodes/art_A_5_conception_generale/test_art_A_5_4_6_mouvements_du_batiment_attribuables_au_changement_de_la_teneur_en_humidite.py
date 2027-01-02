"""Tests de A.5.4.6 : retrait ou gonflement S = D × (M_i - M_f) × c (CSA O86:19, p. 301-302)."""

import pytest

from moteur.normes.csa_o86_19.annexe_A_renseignements_supplementaires_et_autres_methodes.art_A_5_conception_generale.art_A_5_4_6_mouvements_du_batiment_attribuables_au_changement_de_la_teneur_en_humidite import (
    M_i,
    S,
    c,
    sens_du_mouvement,
)


# M_i : moindre de la teneur initiale et de 28 %
@pytest.mark.parametrize(
    "teneur_initiale, attendu",
    [(19, 19), (28, 28), (35, 28), (0, 0)],  # sous 28 %, au seuil, au-dessus, nulle
)
def test_M_i(teneur_initiale, attendu):
    assert M_i(teneur_initiale) == attendu


def test_M_i_negative():
    with pytest.raises(ValueError, match="A.5.4.6"):
        M_i(-1)


def test_c():
    assert c(parallele_au_fil=False) == 0.002
    assert c(parallele_au_fil=True) == 0.00005


def test_S_retrait_perpendiculaire_au_fil():
    # Solive de 38 × 235 mm, bois vert (35 %) qui sèche à 12 %, largeur de 235 mm :
    # M_i = min(35 %, 28 %) = 28 % ; S = 235 mm × (28 - 12) × 0,002 = 7.52 mm de retrait
    assert S(235, M_i(35), 12, c(False)) == pytest.approx(7.52)


def test_S_retrait_parallele_au_fil():
    # Poteau de 3000 mm de long, 19 % -> 12 % : S = 3000 mm × 7 × 0,00005 = 1.05 mm de retrait
    assert S(3000, M_i(19), 12, c(True)) == pytest.approx(1.05)
    assert sens_du_mouvement(M_i(19), 12) == "retrait"


def test_S_gonflement_en_valeur_absolue():
    # 140 mm, 12 % -> 19 % : 140 mm × (12 - 19) × 0,002 = -1.96 mm, donc S = 1.96 mm de gonflement
    # (valeur absolue, décision de l'utilisateur, PR #140)
    assert S(140, M_i(12), 19, c(False)) == pytest.approx(1.96)
    assert sens_du_mouvement(M_i(12), 19) == "gonflement"


def test_S_gonflement_au_dessus_de_28_pourcent():
    # M_f n'est pas plafonné à 28 % (seul M_i l'est, A.5.4.6) : 140 mm, 12 % -> 35 % :
    # S = |140 mm × (12 - 35) × 0,002| = 6.44 mm de gonflement (pas 4.48 mm avec M_f = 28 %)
    assert S(140, M_i(12), 35, c(False)) == pytest.approx(6.44)
    assert sens_du_mouvement(M_i(12), 35) == "gonflement"


@pytest.mark.parametrize(
    "M_i_, M_f, attendu",
    # retrait, gonflement, égalité (seuil), valeurs nulles
    [(28, 12, "retrait"), (12, 19, "gonflement"), (15, 15, "aucun mouvement"), (0, 0, "aucun mouvement"), (0, 12, "gonflement")],
)
def test_sens_du_mouvement(M_i_, M_f, attendu):
    assert sens_du_mouvement(M_i_, M_f) == attendu


def test_S_nul_sans_changement():
    # M_i = M_f : aucun mouvement
    assert S(235, 15, 15, 0.002) == 0
    # D = 0 mm : aucun mouvement
    assert S(0, 28, 12, 0.002) == 0


def test_S_autre_coefficient():
    # Coefficient d'une essence (renvoi * de A.5.4.6) : 150 mm × (28 - 12) × 0,0025 = 6.0 mm
    assert S(150, M_i(35), 12, 0.0025) == pytest.approx(6.0)


@pytest.mark.parametrize(
    "D, M_i_, M_f, c_",
    [(-1, 28, 12, 0.002), (100, -1, 12, 0.002), (100, 28, -1, 0.002), (100, 28, 12, -0.002), (100, 35, 12, 0.002)],
)
def test_S_valeurs_invalides(D, M_i_, M_f, c_):
    with pytest.raises(ValueError, match="A.5.4.6"):
        S(D, M_i_, M_f, c_)


@pytest.mark.parametrize("D, M_i_, M_f, c_", [(0, 19, 8, 0.002), (235, 0, 0, 0.002), (235, 19, 8, 0)])
def test_S_valeurs_nulles_permises(D, M_i_, M_f, c_):
    # « positifs ou nuls » : une dimension (mm), une teneur en humidité (%) ou un coefficient nul donne 0 mm
    assert S(D, M_i_, M_f, c_) == 0
