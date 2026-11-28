"""Tests de 6.5.7 Résistance à la compression oblique par rapport au fil (CSA O86:19, p. 73)."""

import pytest

from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances.art_6_5_7_resistance_a_la_compression_oblique_par_rapport_au_fil import (  # noqa: E501
    N_r,
)

# Valeurs calculées à la main avec P_r = 100 000 N et Q_r = 20 000 N
P_R = 100_000  # N
Q_R = 20_000  # N


def test_N_r_charge_parallele_au_fil():
    # θ = 0° : sin²θ = 0, cos²θ = 1 -> N_r = P_r Q_r / Q_r = P_r = 100 000 N
    assert N_r(P_R, Q_R, 0) == pytest.approx(100_000)


def test_N_r_charge_perpendiculaire_au_fil():
    # θ = 90° : sin²θ = 1, cos²θ = 0 -> N_r = P_r Q_r / P_r = Q_r = 20 000 N
    assert N_r(P_R, Q_R, 90) == pytest.approx(20_000)


@pytest.mark.parametrize(
    "theta, attendu",
    [
        # θ = 30° : sin²θ = 0.25, cos²θ = 0.75
        # 100 000 N x 20 000 N / (100 000 N x 0.25 + 20 000 N x 0.75) = 2e9 N² / 40 000 N = 50 000 N
        (30, 50_000),
        # θ = 45° : sin²θ = cos²θ = 0.5
        # 2e9 N² / (50 000 N + 10 000 N) = 33 333.33 N
        (45, 33_333.333),
        # θ = 60° : sin²θ = 0.75, cos²θ = 0.25
        # 2e9 N² / (75 000 N + 5 000 N) = 25 000 N
        (60, 25_000),
    ],
)
def test_N_r_angles_intermediaires(theta, attendu):
    assert N_r(P_R, Q_R, theta) == pytest.approx(attendu)


def test_N_r_resistances_egales():
    # P_r = Q_r = 10 000 N : sin²θ + cos²θ = 1 -> N_r = 10 000 N, peu importe θ
    for theta in (0, 17, 45, 72.5, 90):
        assert N_r(10_000, 10_000, theta) == pytest.approx(10_000)


def test_N_r_decroit_de_P_r_a_Q_r():
    # Avec P_r > Q_r, N_r diminue quand θ augmente, de P_r (0°) à Q_r (90°)
    valeurs = [N_r(P_R, Q_R, theta) for theta in range(0, 91, 5)]
    assert all(a > b for a, b in zip(valeurs, valeurs[1:]))


@pytest.mark.parametrize("theta", [-1, 90.5, 180])
def test_N_r_angle_hors_limites(theta):
    with pytest.raises(ValueError):
        N_r(P_R, Q_R, theta)


@pytest.mark.parametrize("P_r, Q_r", [(0, Q_R), (P_R, 0), (-100_000, Q_R), (P_R, -20_000)])
def test_N_r_resistances_non_positives(P_r, Q_r):
    with pytest.raises(ValueError):
        N_r(P_r, Q_r, 45)
