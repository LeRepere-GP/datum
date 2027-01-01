"""Tests de A.6.5.9 Flexion et compression combinées, équation détaillée (CSA O86:19, p. 309 et 310)."""

import math

import pytest

from moteur.normes.csa_o86_19.annexe_A_renseignements_supplementaires_et_autres_methodes.art_A_6_bois_de_sciage.art_A_6_5_9_flexion_et_compression_combinees import (  # noqa: E501
    equation_d_interaction_detaillee,
    verifier_flexion_et_compression_detaillee,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances.art_6_5_9_resistance_a_la_flexion_et_a_la_charge_axiale_combinees import (  # noqa: E501
    AXE_FAIBLE,
    AXE_FORT,
)


# FONCTION SIMPLE
def test_equation_detaillee_cas_typique():
    # P_f = 20 000 N, P_r = 50 000 N, M_f = 2 000 000 N·mm, M_r = 5 000 000 N·mm, P_E = 100 000 N,
    # Δ_L = 10 mm
    # (20 000 N / 50 000 N)² = 0.16 ; 1 / (1 - 20 000 N / 100 000 N) = 1.25
    # 20 000 N x 10 mm x 1.25 = 250 000 N·mm ; (2 000 000 + 250 000) N·mm / 5 000 000 N·mm = 0.45
    # 0.16 + 0.45 = 0.61
    assert equation_d_interaction_detaillee(20_000, 50_000, 2_000_000, 5_000_000, 100_000, 10) == pytest.approx(
        0.61
    )


def test_equation_detaillee_sans_fleche_laterale():
    # Δ_L = 0 mm : aucun moment additionnel ; M_f n'est pas amplifié en A.6.5.9
    # 0.16 + 2 000 000 N·mm / 5 000 000 N·mm = 0.16 + 0.4 = 0.56
    assert equation_d_interaction_detaillee(20_000, 50_000, 2_000_000, 5_000_000, 100_000, 0) == pytest.approx(
        0.56
    )


def test_equation_detaillee_ratio_exactement_1():
    # P_f = 0 N, M_f = M_r : 0 + 5 000 000 N·mm / 5 000 000 N·mm = 1.00
    assert equation_d_interaction_detaillee(0, 50_000, 5_000_000, 5_000_000, 100_000, 10) == pytest.approx(1.0)


@pytest.mark.parametrize(
    "valeurs",
    [
        (-1, 50_000, 1, 5_000_000, 100_000, 10),  # P_f négative
        (1, 50_000, -1, 5_000_000, 100_000, 10),  # M_f négatif
        (1, 50_000, 1, 5_000_000, 100_000, -1),  # Δ_L négative
        (1, 0, 1, 5_000_000, 100_000, 10),  # P_r nulle
        (1, 50_000, 1, 0, 100_000, 10),  # M_r nulle
        (100_000, 50_000, 1, 5_000_000, 100_000, 10),  # P_f = P_E
        (120_000, 50_000, 1, 5_000_000, 100_000, 10),  # P_f > P_E
    ],
)
def test_equation_detaillee_valeurs_invalides(valeurs):
    with pytest.raises(ValueError):
        equation_d_interaction_detaillee(*valeurs)


# VÉRIFICATION
def test_verification_detaillee_axe_fort():
    # 2x6, L = 3000 mm, K_e = 1, E_05 = 6500 MPa : P_E = 61 938 N (voir les tests de 6.5.9)
    # P_f = 10 kN, P_r = 60 000 N, M_f = 0.5 kN·m, M_r = 3 000 000 N·mm, Δ_L = 5 mm
    # (10 000 N / 60 000 N)² = 0.027 78 ; 1 / (1 - 10 000 N / 61 938 N) = 1.192 53
    # 10 000 N x 5 mm x 1.192 53 = 59 627 N·mm ; (500 000 + 59 627) N·mm / 3 000 000 N·mm = 0.186 54
    # total = 0.214 32
    r = verifier_flexion_et_compression_detaillee(38, 140, AXE_FORT, 3000, 1, 6500, 10, 60_000, 0.5, 3_000_000, 5)
    assert r.article == "A.6.5.9"
    assert r.verification.article == "A.6.5.9"
    assert r.verification.ratio == pytest.approx(0.21432, rel=1e-4)
    assert r.verification.respecte


def test_verification_detaillee_P_f_atteint_P_E():
    # Axe faible : P_E = 4563.2 N < P_f = 10 000 N : non conforme, sans ratio
    r = verifier_flexion_et_compression_detaillee(38, 140, AXE_FAIBLE, 3000, 1, 6500, 10, 60_000, 0.5, 3_000_000, 5)
    assert not r.verification.respecte and math.isinf(r.verification.ratio)
    assert r.verification.motif


def test_verification_detaillee_fleche_negative_refusee():
    with pytest.raises(ValueError):
        verifier_flexion_et_compression_detaillee(38, 140, AXE_FORT, 3000, 1, 6500, 10, 60_000, 0.5, 3_000_000, -1)


@pytest.mark.parametrize("P_r, M_r, P_E", [(0, 3e6, 6e4), (6e4, 0, 6e4), (6e4, 3e6, 0)])  # N, N·mm, N
def test_resistance_nulle_message_clair(P_r, M_r, P_E):
    with pytest.raises(ValueError, match="P_r, M_r et P_E doivent être positives"):
        equation_d_interaction_detaillee(0, P_r, 500_000, M_r, P_E, 5)


def test_charges_et_fleche_nulles_permises():
    # Aucune charge ni flèche : membre de gauche = 0, conforme (une valeur nulle n'est pas négative)
    assert equation_d_interaction_detaillee(0, 60_000, 0, 3_000_000, 61_938, 0) == 0
    r = verifier_flexion_et_compression_detaillee(38, 140, AXE_FORT, 3000, 1, 6500, 0, 60_000, 0, 3_000_000, 0)
    assert r.verification.ratio == 0 and r.verification.respecte


def test_verification_detaillee_P_f_exactement_egale_a_P_E():
    # 2x6, L = 3000 mm, axe fort : P_E = 61 938 N. À P_f = P_E : non conforme avec un motif, sans erreur
    def verifier(P_f):  # kN
        return verifier_flexion_et_compression_detaillee(
            38, 140, AXE_FORT, 3000, 1, 6500, P_f, 60_000, 0.5, 3_000_000, 5
        )

    p_e = verifier(1).etape("P_E").valeur  # N
    assert p_e / 1000 * 1000 == p_e  # égalité exacte malgré la conversion de N à kN
    r = verifier(p_e / 1000)
    assert not r.verification.respecte and math.isinf(r.verification.ratio)
    assert r.verification.motif
