"""Tests de B.3, B.4 et B.5 (annexe B, CSA O86:19, p. 347 à 350) : valeurs calculées à la main."""

import pytest

from moteur.normes.csa_o86_19.annexe_B_resistance_au_feu_des_elements_en_bois_de_grande_section_transversale import (  # noqa: E501
    art_B_3_coefficients_influant_sur_la_resistance as b3,
    art_B_4_profondeur_de_la_couche_carbonisee as b4,
    art_B_5_epaisseur_de_la_couche_de_resistance_nulle as b5,
)

# --- B.3 Coefficients ---


def test_phi_K_H_et_K_D():
    assert b3.phi() == 1.0  # B.3.2
    assert b3.K_H() == 1.0  # B.3.4
    assert b3.K_D() == 1.15  # B.3.3 : 5.3.2, durée courte (tableau 5.1)


@pytest.mark.parametrize(
    "produit, attendu",
    [
        (b3.BOIS_ET_PLATELAGE, 1.5),
        (b3.BOIS_LAMELLE_COLLE, 1.35),
        (b3.BOIS_LAMELLE_CROISE_V1_V2, 1.5),
        (b3.BOIS_LAMELLE_CROISE_E1_E2_E3, 1.25),
        (b3.BOIS_DE_CHARPENTE_COMPOSITE, 1.25),
    ],
)
def test_K_fi_tableau_B_1(produit, attendu):
    assert b3.K_fi(produit) == attendu


def test_K_fi_produit_inconnu():
    with pytest.raises(ValueError, match="B.1"):
        b3.K_fi("acier")


# --- B.4 Couche carbonisée ---


@pytest.mark.parametrize(
    "produit, o, n",
    [
        (b3.BOIS_ET_PLATELAGE, 0.65, 0.80),
        (b3.BOIS_LAMELLE_COLLE, 0.65, 0.70),
        (b3.BOIS_LAMELLE_CROISE_V1_V2, 0.65, 0.80),
        (b3.BOIS_LAMELLE_CROISE_E1_E2_E3, 0.65, 0.80),
        (b3.BOIS_DE_CHARPENTE_COMPOSITE, 0.65, 0.70),
    ],
)
def test_vitesses_tableau_B_2(produit, o, n):
    assert b4.beta_o(produit) == o
    assert b4.beta_n(produit) == n


def test_vitesses_produit_inconnu():
    with pytest.raises(ValueError, match="B.2"):
        b4.beta_n("acier")


def test_profondeurs_de_carbonisation():
    # Bois de sciage, t = 60 min : x_c,0 = 0.65 mm/min × 60 min = 39 mm ; x_c,n = 0.80 mm/min × 60 min = 48 mm
    assert b4.x_c_0(0.65, 60) == pytest.approx(39.0)
    assert b4.x_c_n(0.80, 60) == pytest.approx(48.0)
    # Lamellé-collé, t = 45 min : x_c,n = 0.70 mm/min × 45 min = 31.5 mm
    assert b4.x_c_n(0.70, 45) == pytest.approx(31.5)


@pytest.mark.parametrize("vitesse", [0, -0.65])
def test_vitesse_invalide(vitesse):
    # Vitesse nulle ou négative : profondeur nulle ou négative (non conservateur), donc refusée
    with pytest.raises(ValueError, match="B.4.3"):
        b4.x_c_0(vitesse, 60)
    with pytest.raises(ValueError, match="B.4.4"):
        b4.x_c_n(vitesse, 60)


@pytest.mark.parametrize("t", [0, -10])
def test_duree_invalide(t):
    with pytest.raises(ValueError, match="B.4"):
        b4.x_c_0(0.65, t)
    with pytest.raises(ValueError, match="B.4"):
        b4.x_c_n(0.80, t)


def test_bois_lamelle_croise_B_4_6():
    clt = b3.BOIS_LAMELLE_CROISE_V1_V2
    # Couche exposée de 35 mm. t = 50 min : x_c,0 = 0.65 mm/min × 50 min = 32.5 mm < 35 mm -> beta_o = 0.65 mm/min
    assert b4.beta_bois_lamelle_croise(clt, 50, 35) == 0.65
    # t = 60 min : x_c,0 = 39 mm > 35 mm (plan de collage dépassé) -> beta_n = 0.80 mm/min
    assert b4.beta_bois_lamelle_croise(clt, 60, 35) == 0.80
    # Égalité : couche de 39 mm, t = 60 min : x_c,0 = 39 mm, plan atteint -> beta_n (conservateur)
    assert b4.beta_bois_lamelle_croise(b3.BOIS_LAMELLE_CROISE_E1_E2_E3, 60, 39) == 0.80


def test_bois_lamelle_croise_entrees_invalides():
    with pytest.raises(ValueError, match="B.4.6"):
        b4.beta_bois_lamelle_croise(b3.BOIS_LAMELLE_COLLE, 60, 35)
    with pytest.raises(ValueError, match="B.4.6"):
        b4.beta_bois_lamelle_croise(b3.BOIS_LAMELLE_CROISE_V1_V2, 60, 0)
    with pytest.raises(ValueError, match="B.4"):
        b4.beta_bois_lamelle_croise(b3.BOIS_LAMELLE_CROISE_V1_V2, 0, 35)


# --- B.5 Couche de résistance nulle ---


@pytest.mark.parametrize(
    "t, attendu",
    [
        (10, 3.5),  # 10 min / 20 min × 7 mm = 3.5 mm
        (15, 5.25),  # 15 min / 20 min × 7 mm = 5.25 mm
        (19.9, 6.965),  # 19.9 min / 20 min × 7 mm = 6.965 mm (juste sous le seuil)
        (20, 7.0),  # seuil : t >= 20 min -> 7 mm
        (60, 7.0),
        (120, 7.0),
    ],
)
def test_x_t(t, attendu):
    assert b5.x_t(t) == pytest.approx(attendu)


@pytest.mark.parametrize("t", [0, -5])
def test_x_t_duree_invalide(t):
    with pytest.raises(ValueError, match="B.5"):
        b5.x_t(t)
