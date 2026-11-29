"""Tests de 6.5.9 Résistance à la flexion et à la charge axiale combinées (CSA O86:19, p. 74)."""

import math

import pytest

from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances.art_6_5_9_resistance_a_la_flexion_et_a_la_charge_axiale_combinees import (
    P_E,
    equation_d_interaction_en_compression,
    equation_d_interaction_en_traction,
)


# ÉQUATION D'INTERACTION EN COMPRESSION
def test_compression_cas_typique():
    # P_f = 20 000 N, P_r = 50 000 N, M_f = 2 000 000 N·mm, M_r = 5 000 000 N·mm, P_E = 100 000 N
    # (20 000 N / 50 000 N)² = 0.4² = 0.16
    # 1 / (1 - 20 000 N / 100 000 N) = 1 / 0.8 = 1.25
    # (2e6 N·mm / 5e6 N·mm) x 1.25 = 0.4 x 1.25 = 0.5
    # 0.16 + 0.5 = 0.66
    assert equation_d_interaction_en_compression(20_000, 50_000, 2_000_000, 5_000_000, 100_000) == pytest.approx(
        0.66
    )


def test_compression_ratio_exactement_1_flexion_seule():
    # P_f = 0 N : pas d'amplification (1 / (1 - 0) = 1) ; M_f = M_r = 5 000 000 N·mm -> 0 + 1 = 1.00
    assert equation_d_interaction_en_compression(0, 50_000, 5_000_000, 5_000_000, 100_000) == pytest.approx(1.0)


def test_compression_ratio_exactement_1_compression_seule():
    # M_f = 0 N·mm, P_f = P_r = 50 000 N -> (50 000 N / 50 000 N)² + 0 = 1.00
    assert equation_d_interaction_en_compression(50_000, 50_000, 0, 5_000_000, 100_000) == pytest.approx(1.0)


def test_compression_charges_nulles():
    # P_f = 0 N et M_f = 0 N·mm -> 0
    assert equation_d_interaction_en_compression(0, 50_000, 0, 5_000_000, 100_000) == 0


def test_compression_amplification_quand_P_f_approche_P_E():
    # P_f = 99 000 N, P_E = 100 000 N : 1 / (1 - 0.99) = 100
    # P_r = 200 000 N : (99 000 N / 200 000 N)² = 0.495² = 0.245025
    # M_f / M_r = 1 000 N·mm / 5 000 000 N·mm = 0.0002 ; x 100 = 0.02
    # 0.245025 + 0.02 = 0.265025
    assert equation_d_interaction_en_compression(99_000, 200_000, 1_000, 5_000_000, 100_000) == pytest.approx(
        0.265025
    )


@pytest.mark.parametrize("P_f", [100_000, 150_000])
def test_compression_P_f_egale_ou_superieure_a_P_E_refusee(P_f):
    # P_f >= P_E = 100 000 N : 1 - P_f / P_E <= 0, l'élément flambe -> calcul refusé
    with pytest.raises(ValueError):
        equation_d_interaction_en_compression(P_f, 200_000, 1_000_000, 5_000_000, 100_000)


@pytest.mark.parametrize(
    "P_f, P_r, M_f, M_r, P_E_",
    [
        (-1, 50_000, 2_000_000, 5_000_000, 100_000),  # P_f négative
        (20_000, 50_000, -1, 5_000_000, 100_000),  # M_f négatif
        (20_000, 0, 2_000_000, 5_000_000, 100_000),  # P_r nulle
        (20_000, 50_000, 2_000_000, 0, 100_000),  # M_r nulle
        (0, 50_000, 2_000_000, 5_000_000, 0),  # P_E nulle
        (0, 50_000, 2_000_000, 5_000_000, -100_000),  # P_E négative
    ],
)
def test_compression_valeurs_invalides(P_f, P_r, M_f, M_r, P_E_):
    with pytest.raises(ValueError):
        equation_d_interaction_en_compression(P_f, P_r, M_f, M_r, P_E_)


# P_E
def test_P_E_cas_typique():
    # 38 x 140 mm, flexion autour de l'axe fort : I = 38 mm x (140 mm)³ / 12 = 8 689 333 mm⁴
    # E_05 = 5500 MPa, K_SE = 1.00, K_T = 1.00, L_e = 3000 mm
    # P_E = π² x 5500 MPa x 8 689 333 mm⁴ / (3000 mm)²
    #     = 9.8696 x 5500 x 8 689 333 / 9 000 000 = 52 409 N
    assert P_E(5500, 1.0, 1.0, 38 * 140**3 / 12, 3000) == pytest.approx(52_409.06, rel=1e-6)


def test_P_E_avec_K_SE_et_K_T():
    # Même cas avec K_SE = 0.94 (service humide) et K_T = 1.00 : 52 409 N x 0.94 = 49 265 N
    assert P_E(5500, 0.94, 1.0, 38 * 140**3 / 12, 3000) == pytest.approx(49_264.52, rel=1e-6)


def test_P_E_valeurs_simples():
    # E_05 = 1000 MPa, K_SE = K_T = 1, I = 1 000 000 mm⁴, L_e = 1000 mm
    # P_E = π² x 1000 MPa x 1e6 mm⁴ / 1e6 mm² = π² x 1000 N = 9869.6 N
    assert P_E(1000, 1, 1, 1_000_000, 1000) == pytest.approx(math.pi**2 * 1000)


def test_P_E_inverse_du_carre_de_L_e():
    # Doubler L_e divise P_E par 4 (L_e² au dénominateur)
    assert P_E(1000, 1, 1, 1_000_000, 2000) == pytest.approx(P_E(1000, 1, 1, 1_000_000, 1000) / 4)


@pytest.mark.parametrize(
    "E_05, K_SE, K_T, I, L_e",
    [
        (0, 1, 1, 1_000_000, 1000),
        (1000, 0, 1, 1_000_000, 1000),
        (1000, 1, 0, 1_000_000, 1000),
        (1000, 1, 1, 0, 1000),
        (1000, 1, 1, 1_000_000, 0),
        (1000, 1, 1, 1_000_000, -1000),
    ],
)
def test_P_E_valeurs_invalides(E_05, K_SE, K_T, I, L_e):
    with pytest.raises(ValueError):
        P_E(E_05, K_SE, K_T, I, L_e)


# ÉQUATION D'INTERACTION EN TRACTION
def test_traction_cas_typique():
    # 10 000 N / 40 000 N + 1 000 000 N·mm / 4 000 000 N·mm = 0.25 + 0.25 = 0.50
    assert equation_d_interaction_en_traction(10_000, 40_000, 1_000_000, 4_000_000) == pytest.approx(0.5)


def test_traction_ratio_exactement_1():
    # 30 000 N / 60 000 N + 3 000 000 N·mm / 6 000 000 N·mm = 0.5 + 0.5 = 1.00
    assert equation_d_interaction_en_traction(30_000, 60_000, 3_000_000, 6_000_000) == pytest.approx(1.0)


def test_traction_depassee():
    # 45 000 N / 60 000 N + 3 000 000 N·mm / 6 000 000 N·mm = 0.75 + 0.5 = 1.25 (> 1 : non conforme)
    assert equation_d_interaction_en_traction(45_000, 60_000, 3_000_000, 6_000_000) == pytest.approx(1.25)


def test_traction_charges_nulles():
    assert equation_d_interaction_en_traction(0, 60_000, 0, 6_000_000) == 0


@pytest.mark.parametrize(
    "T_f, T_r, M_f, M_r",
    [
        (-1, 60_000, 3_000_000, 6_000_000),
        (30_000, 60_000, -1, 6_000_000),
        (30_000, 0, 3_000_000, 6_000_000),
        (30_000, 60_000, 3_000_000, 0),
    ],
)
def test_traction_valeurs_invalides(T_f, T_r, M_f, M_r):
    with pytest.raises(ValueError):
        equation_d_interaction_en_traction(T_f, T_r, M_f, M_r)
