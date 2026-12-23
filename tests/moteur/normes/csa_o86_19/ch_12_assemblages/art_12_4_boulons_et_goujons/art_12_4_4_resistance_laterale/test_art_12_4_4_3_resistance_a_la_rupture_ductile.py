"""
Tests de 12.4.4.3 (CSA O86:19, p. 202 à 204). Valeurs calculées à la main.

Exemple : boulon A307 de 3/4 po (d_F = 19.05 mm, f_y = 310 MPa), É-P-S (G = 0.42, tableau A.11), effort
parallèle au fil.
    1 - 0.01 x 19.05 = 0.8095
    f_iP = 50 x 0.42 x 0.8095 = 16.9995 MPa ; f_iQ = 22 x 0.42 x 0.8095 = 7.47978 MPa
    f_1 = f_2 = 16.9995 MPa : f_1 d_F = 323.840 N/mm ; f_1 d_F² = 6169.16 N
    f_2 / (f_1 + f_2) = 0.5 ; f_y / f_1 = 18.2358
    racine(1/6 x 0.5 x 18.2358) = 1.23274 ; racine(2/3 x 0.5 x 18.2358) = 2.46548
"""

import pytest

from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_4_boulons_et_goujons.art_12_4_4_resistance_laterale.art_12_4_4_3_resistance_a_la_rupture_ductile import (  # noqa: E501
    ACIER_DOUX_CSA_S16,
    ACIER_FORME_A_FROID_CSA_S136,
    F_I_BETON_OU_MACONNERIE,
    F_Y_ASTM_A307_ET_SAE_J429_NUANCE_2,
    J_X,
    K_sp,
    N_r,
    f_i_acier,
    f_i_theta,
    f_iP,
    f_iQ,
    f_y,
    modes_de_rupture,
    n_u,
    phi_acier,
)

BOULON = 19.05  # mm


def _arguments(t_1=38, t_2=89, **autres):
    f_1 = f_iP(0.42, BOULON)
    return dict(d_F=BOULON, t_1=t_1, t_2=t_2, f_1=f_1, f_2=f_1, f_y=310) | autres


# --- 12.4.4.3.3.1

def test_enfoncement_du_bois():
    assert f_iP(0.42, BOULON) == pytest.approx(16.9995, abs=1e-4)
    assert f_iQ(0.42, BOULON) == pytest.approx(7.47978, abs=1e-5)


def test_bois_lamelle_croise():
    """J_X = 0,9 réduit f_iP seulement : 16.9995 x 0.9 = 15.2996 MPa."""
    assert (J_X(), J_X(True)) == (1.0, 0.9)
    assert f_iP(0.42, BOULON, J_X(True)) == pytest.approx(15.2996, abs=1e-4)


@pytest.mark.parametrize(
    ("theta", "attendu"),
    [
        (0, 16.9995),  # f_iP
        (90, 7.47978),  # f_iQ
        # 16.9995 x 7.47978 = 127.1525 ; / (16.9995 x 0.5 + 7.47978 x 0.5 = 12.23964) = 10.3886
        (45, 10.3886),
        # 127.1525 / (16.9995 x 0.25 + 7.47978 x 0.75 = 9.85971) = 12.8962
        (30, 12.8962),
    ],
)
def test_enfoncement_selon_l_angle(theta, attendu):
    assert f_i_theta(f_iP(0.42, BOULON), f_iQ(0.42, BOULON), theta) == pytest.approx(attendu, abs=1e-4)


def test_coefficients_de_correction():
    """20 MPa x (1.15 x 0.67 x 0.9) = 13.869 MPa."""
    assert f_i_theta(20, 10, 0, K_D=1.15, K_SF_parallele=0.67, K_T=0.9) == pytest.approx(13.869)


def test_K_SF_selon_la_direction():
    """
    Détail B, bois vert, milieu sec : K_SF = 1.00 à 0° et 0.40 à 90° (tableau 12.1).
    0° : 20 x 1.00 = 20 MPa ; 90° : 10 x 0.40 = 4 MPa ;
    30° : 20 x 4 / (20 x 0.25 + 4 x 0.75) = 80 / 8 = 10 MPa.
    """
    k_sf = dict(K_SF_parallele=1.00, K_SF_perpendiculaire=0.40)
    assert f_i_theta(20, 10, 0, **k_sf) == pytest.approx(20)
    assert f_i_theta(20, 10, 90, **k_sf) == pytest.approx(4)
    assert f_i_theta(20, 10, 30, **k_sf) == pytest.approx(10)


def test_K_SF_egaux_redonnent_la_formule_de_la_norme():
    """Détail C, bois vert : 0.40 aux deux directions = 0.40 x f_i_theta sans K_SF."""
    corrigee = f_i_theta(20, 10, 30, K_SF_parallele=0.40, K_SF_perpendiculaire=0.40)
    assert corrigee == pytest.approx(0.40 * f_i_theta(20, 10, 30))


@pytest.mark.parametrize("t_2", [140, 89])
def test_exemple_du_detail_B_a_30_degres(t_2):
    """
    Exemple de l'issue #61 : É-P-S vert, milieu sec, un boulon A307 de 1/2 po, deux plaques de 38 mm
    parallèles à la charge, élément central à 30° : N_r = 7.29 kN.
    f_1 = 50 x 0.42 x 0.873 = 18.333 MPa ; f_2Q = 22 x 0.42 x 0.873 x 0.40 = 3.22661 MPa
    f_2 = 18.333 x 3.22661 / (18.333 x 0.25 + 3.22661 x 0.75) = 8.4464 MPa
    d) 18.333 x 12.7² x (racine(1/6 x 8.4464 / 26.7794 x 310 / 18.333) + 38 / (5 x 12.7)) = 4557 N
    N_r = 0.8 x 4557 x 2 plans x 1 boulon = 7292 N. Le mode d) gouverne dans les deux cas.
    """
    f_1 = f_iP(0.42, 12.7)
    f_2 = f_i_theta(f_1, f_iQ(0.42, 12.7), 30, K_SF_parallele=1.00, K_SF_perpendiculaire=0.40)
    unitaire = n_u(3, d_F=12.7, t_1=38, t_2=t_2, f_1=f_1, f_2=f_2, f_y=310)
    assert N_r(unitaire, n_s=2, n_F=1) == pytest.approx(7292, abs=2)


@pytest.mark.parametrize("theta", [-1, 90.1])
def test_angle_hors_limites(theta):
    with pytest.raises(ValueError, match="theta"):
        f_i_theta(20, 10, theta)


@pytest.mark.parametrize("fonction", [f_iP, f_iQ])
def test_diametre_sans_sens(fonction):
    with pytest.raises(ValueError, match="0,01 d_F"):
        fonction(0.42, 100)


# --- 12.4.4.3.3.2 et 12.4.4.3.3.3

def test_enfoncement_de_l_acier():
    doux, froid = ACIER_DOUX_CSA_S16, ACIER_FORME_A_FROID_CSA_S136
    assert (K_sp(doux), phi_acier(doux)) == (3.0, 0.8)
    assert (K_sp(froid), phi_acier(froid)) == (2.25, 0.5)  # différents des clous (2,7 et 0,4)
    assert f_i_acier(3.0, 0.8, 450) == pytest.approx(1350)  # 3.0 x 1 x 450 MPa
    assert f_i_acier(2.25, 0.5, 310) == pytest.approx(435.9375)  # 2.25 x 0.625 x 310 MPa


@pytest.mark.parametrize("fonction", [K_sp, phi_acier])
def test_acier_inconnu(fonction):
    with pytest.raises(ValueError, match="acier inconnu"):
        fonction("aluminium")


def test_beton_et_limite_d_elasticite():
    assert F_I_BETON_OU_MACONNERIE == 125
    assert F_Y_ASTM_A307_ET_SAE_J429_NUANCE_2 == 310
    assert f_y(635, 825) == 730  # (635 + 825) / 2 MPa


# --- 12.4.4.3.2

def test_deux_elements():
    modes = modes_de_rupture(2, **_arguments())
    assert list(modes) == ["a", "b", "d", "e", "f", "g"]
    assert modes["a"] == pytest.approx(12305.9, abs=0.5)  # 323.840 x 38
    assert modes["b"] == pytest.approx(28821.8, abs=0.5)  # 323.840 x 89
    assert modes["d"] == pytest.approx(10066.2, abs=0.5)  # 6169.16 x 1.23274 + 12305.9 / 5
    assert modes["e"] == pytest.approx(13369.3, abs=0.5)  # 6169.16 x 1.23274 + 28821.8 / 5
    assert modes["f"] == pytest.approx(8225.5, abs=0.5)  # (12305.9 + 28821.8) / 5
    assert modes["g"] == pytest.approx(15209.9, abs=0.5)  # 6169.16 x 2.46548
    assert n_u(2, **_arguments()) == modes["f"]


def test_trois_elements():
    modes = modes_de_rupture(3, **_arguments())
    assert list(modes) == ["a", "c", "d", "g"]
    assert modes["c"] == pytest.approx(14410.9, abs=0.5)  # 28821.8 / 2
    assert n_u(3, **_arguments()) == modes["d"]


def test_enfoncements_differents():
    """
    Élément 2 chargé perpendiculairement au fil (f_2 = 7.47978 MPa) : d), e) et g) prennent f_2.
    f_2 / (f_1 + f_2) = 0.305556 ; g) 6169.16 x racine(2/3 x 0.305556 x 18.2358) = 11890.1 N
    f) (12305.9 + 7.47978 x 19.05 x 89) / 5 = (12305.9 + 12681.6) / 5 = 4997.5 N
    """
    modes = modes_de_rupture(2, **_arguments(f_2=f_iQ(0.42, BOULON)))
    assert modes["g"] == pytest.approx(11890.1, abs=0.5)
    assert modes["f"] == pytest.approx(4997.5, abs=0.5)


@pytest.mark.parametrize("nombre_d_elements", [1, 4])
def test_nombre_d_elements_refuse(nombre_d_elements):
    with pytest.raises(ValueError, match="12.4.4.3.2"):
        n_u(nombre_d_elements, **_arguments())


# --- 12.4.4.3.1

def test_N_r():
    """0.8 x 10 000 N x 2 plans x 4 boulons = 64 000 N."""
    assert N_r(10_000, n_s=2, n_F=4) == pytest.approx(64_000)


def test_valeurs_nulles_refusees():
    with pytest.raises(ValueError, match="n_F"):
        N_r(10_000, n_s=1, n_F=0)
    with pytest.raises(ValueError, match="t_1"):
        n_u(2, **_arguments(t_1=0))
