"""Tests de 12.9.4 Résistance à l'arrachement des clous et pointes (CSA O86:19, p. 259 et 260).

Les valeurs attendues sont calculées à la main à partir des formules de la norme (écrites en clair dans
chaque commentaire), sans appeler les fonctions testées.
"""

import pytest

from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_9_clous_et_pointes import (
    art_12_9_3_resistance_laterale as lateral,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_9_clous_et_pointes.art_12_9_4_resistance_a_l_arrachement import (  # noqa: E501
    PHI,
    J_A,
    J_B,
    J_x,
    P_rw,
    Y_w,
    verifier_arrachement_permis,
    y_w,
)


def test_phi():
    assert PHI == 0.6  # 12.9.4.2 (p. 259)


# --- 12.9.4.1 et 12.9.4.3 : cas permis et refusés

def test_arrachement_permis_charge_courte():
    verifier_arrachement_permis("courte")  # ne lève rien


@pytest.mark.parametrize("duree", ["normale", "continue", "inconnue"])
def test_arrachement_refuse_si_charge_pas_courte(duree):
    with pytest.raises(ValueError, match="12.9.4.1"):
        verifier_arrachement_permis(duree)


def test_arrachement_refuse_en_bout():
    with pytest.raises(ValueError, match="12.9.4.3"):
        verifier_arrachement_permis("courte", clous_plantes_en_bout=True)


# --- 12.9.4.2 : y_w, Y_w, J_A, J_B, J_x et P_rw

def test_y_w_clou_de_3_po_dans_l_eps():
    # Clou de 3 po (d_F = 3.66 mm, tableau A.21) dans l'É-P-S (G = 0.42, tableau A.11) :
    # 3.66^0.82 = 2.8976 ; 0.42^2.2 = 0.14833
    # y_w = 16.4 x 2.8976 x 0.14833 x 1.0 = 7.048 N/mm
    assert y_w(3.66, 0.42) == pytest.approx(7.048, abs=0.001)


def test_y_w_bois_lamelle_croise():
    # J_x = 0.9 : y_w = 7.048 N/mm x 0.9 = 6.343 N/mm
    assert y_w(3.66, 0.42, J_x=J_x(bois_lamelle_croise=True)) == pytest.approx(6.343, abs=0.001)


def test_y_w_sapin_de_douglas():
    # d_F = 4.88 mm, G = 0.49 : 4.88^0.82 = 3.6685 ; 0.49^2.2 = 0.20817
    # y_w = 16.4 x 3.6685 x 0.20817 = 12.524 N/mm
    assert y_w(4.88, 0.49) == pytest.approx(12.524, abs=0.002)


def test_Y_w():
    # Y_w = y_w (K_SF K_T) = 7.048 N/mm x (0.67 x 1.0) = 4.722 N/mm
    assert Y_w(7.048, K_SF=0.67, K_T=1.0) == pytest.approx(4.722, abs=0.001)
    assert Y_w(7.048) == 7.048  # K_SF = K_T = 1 par défaut


def test_J_A_arrachement_different_du_lateral():
    assert J_A(clouage_en_biais=True) == 0.67  # 12.9.4.2 (p. 260)
    assert J_A() == 1.00
    assert lateral.J_A(clouage_en_biais=True) == 0.83  # 12.9.3.1 : autre valeur, même symbole


def test_J_B_et_J_x_repris_de_12_9_3():
    # Mêmes valeurs en 12.9.4.2 qu'en 12.9.3 : 1.6 (rivetés, 2 éléments) ou 1.0 ; J_x = 0.9 ou 1.0
    assert J_B(clous_rivetes=True, nombre_d_elements=2) == 1.6
    assert J_B(clous_rivetes=True, nombre_d_elements=3) == 1.0
    assert J_B() == 1.0
    assert J_x(bois_lamelle_croise=True) == 0.9


def test_P_rw_dix_clous():
    # 10 clous de 3 po dans l'É-P-S, pénétration L_p = 30 mm, coefficients à 1 :
    # P_rw = 0.6 x 7.048 N/mm x 30 mm x 10 x 1.00 x 1.0 = 1268.6 N
    assert P_rw(7.0477, 30, 10) == pytest.approx(1268.6, abs=0.1)


def test_P_rw_clouage_en_biais_et_rivete():
    # P_rw = 0.6 x 7.048 N/mm x 30 mm x 10 x 0.67 x 1.6 = 1359.9 N
    assert P_rw(7.0477, 30, 10, J_A=0.67, J_B=1.6) == pytest.approx(1359.9, abs=0.1)


@pytest.mark.parametrize(
    "appel",
    [
        lambda: y_w(0, 0.42),
        lambda: y_w(3.66, 0),
        lambda: P_rw(7.0, 0, 10),
        lambda: P_rw(7.0, 30, 0),
    ],
)
def test_valeurs_nulles_refusees(appel):
    with pytest.raises(ValueError, match="12.9.4"):
        appel()
