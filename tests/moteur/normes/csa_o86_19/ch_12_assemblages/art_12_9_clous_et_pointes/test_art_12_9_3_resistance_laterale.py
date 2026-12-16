"""Tests de 12.9.3 Résistance latérale des clous et pointes (CSA O86:19, p. 256 à 259).

Les valeurs attendues sont calculées à la main à partir des formules de la norme (écrites en clair dans
chaque commentaire), sans appeler les fonctions testées.
"""

import math

import pytest

from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_9_clous_et_pointes.art_12_9_3_resistance_laterale import (
    ACIER_DOUX_CSA_S16,
    ACIER_FORME_A_FROID_CSA_S136,
    G_CONTREPLAQUE_RESINEUX_CANADIENS_ET_OSB,
    G_CONTREPLAQUE_SAPIN_DE_DOUGLAS,
    J_A,
    J_B,
    J_D,
    J_E,
    J_F,
    MODES_DEUX_ELEMENTS,
    MODES_TROIS_ELEMENTS,
    PHI,
    J_x,
    K_sp,
    N_r,
    N_u,
    f_1_acier,
    f_1_bois,
    f_1_panneau_structural,
    f_3,
    f_y,
    modes_de_rupture,
    n_u,
    n_u_a,
    n_u_b,
    n_u_c,
    n_u_d,
    n_u_e,
    n_u_f,
    n_u_g,
    phi_acier,
)

# Exemple de base : clou de d_F = 3.66 mm dans de l'É-P-S (G = 0.42, tableau A.11), bois massif (J_x = 1).
# f_1 = f_2 = 50 x 0.42 x (1 - 0.01 x 3.66 mm) = 21 x 0.9634 = 20.2314 MPa
F_1_EPS = 50 * 0.42 * (1 - 0.0366)
# f_3 = 110 x 0.42^1.8 x 0.9634 = 110 x 0.209 82 x 0.9634 = 22.235 MPa
F_3_EPS = 110 * math.exp(1.8 * math.log(0.42)) * 0.9634
# f_y = 50 x (16 - 3.66 mm) = 617 MPa
F_Y_366 = 617.0


# --- 12.9.3.1 Généralités

def test_phi():
    assert PHI == 0.8


def test_N_u():
    # Sans coefficient : N_u = n_u
    assert N_u(884.3) == pytest.approx(884.3)
    # 884.3 N x (1.15 x 0.8 x 1.0) = 884.3 N x 0.92 = 813.556 N
    assert N_u(884.3, K_D=1.15, K_SF=0.8, K_T=1.0) == pytest.approx(813.556)


def test_J_E():
    assert J_E() == 1.0
    assert J_E(clouage_en_fil_de_bout=True) == 0.67


def test_J_A():
    assert J_A() == 1.00
    assert J_A(clouage_en_biais=True) == 0.83


def test_J_B():
    assert J_B() == 1.0
    # Clous rivetés du côté éloigné d'un assemblage à deux éléments : 1.6
    assert J_B(clous_rivetes=True, nombre_d_elements=2) == 1.6
    # Trois éléments ou plus : 1.0, même rivetés
    assert J_B(clous_rivetes=True, nombre_d_elements=3) == 1.0
    assert J_B(clous_rivetes=True, nombre_d_elements=4) == 1.0
    assert J_B(clous_rivetes=False, nombre_d_elements=3) == 1.0
    with pytest.raises(ValueError):
        J_B(clous_rivetes=True, nombre_d_elements=0)


def test_J_D():
    assert J_D() == 1.0
    assert J_D(diaphragme_ou_mur_de_refend=True) == 1.3


def test_J_F():
    assert J_F() == 1.0
    # 0.67 x 0.83 = 0.5561 ; x 1.6 = 0.889 76 ; x 1.3 = 1.156 688
    assert J_F(0.67, 0.83, 1.6, 1.3) == pytest.approx(1.156688)


def test_N_r():
    # 0.8 x 813.556 N x 10 clous x 1 plan = 6508.448 N
    assert N_r(813.556, 10, 1) == pytest.approx(6508.448)
    # Deux plans de cisaillement et J_F = 1.3 : 0.8 x 813.556 N x 10 x 2 x 1.3 = 16 921.96 N
    assert N_r(813.556, 10, 2, 1.3) == pytest.approx(16921.9648)
    with pytest.raises(ValueError):
        N_r(813.556, 0, 1)
    with pytest.raises(ValueError):
        N_r(813.556, 10, 0)


# --- 12.9.3.2 Résistances à l'enfoncement

def test_J_x():
    assert J_x() == 1.0
    assert J_x(bois_lamelle_croise=True) == 0.9


def test_f_1_bois():
    assert f_1_bois(0.42, 3.66) == pytest.approx(20.2314)
    # Bois lamellé-croisé : 20.2314 MPa x 0.9 = 18.208 26 MPa
    assert f_1_bois(0.42, 3.66, J_x=0.9) == pytest.approx(18.20826)
    # D.Sap-M (G = 0.49) : 50 x 0.49 x (1 - 0.01 x 3.25 mm) = 24.5 x 0.9675 = 23.703 75 MPa
    assert f_1_bois(0.49, 3.25) == pytest.approx(23.70375)
    with pytest.raises(ValueError):
        f_1_bois(0, 3.66)
    with pytest.raises(ValueError):
        f_1_bois(0.42, 0)


def test_f_3():
    # 110 x 0.42^1.8 x (1 - 0.0366) ; 0.42^1.8 = 0.209 82 -> 22.235 MPa
    assert f_3(0.42, 3.66) == pytest.approx(F_3_EPS)
    assert f_3(0.42, 3.66) == pytest.approx(22.235, abs=0.001)
    # Bois lamellé-croisé : x 0.9
    assert f_3(0.42, 3.66, J_x=0.9) == pytest.approx(0.9 * F_3_EPS)
    with pytest.raises(ValueError):
        f_3(-0.42, 3.66)


def test_f_1_panneau_structural():
    assert G_CONTREPLAQUE_SAPIN_DE_DOUGLAS == 0.49
    assert G_CONTREPLAQUE_RESINEUX_CANADIENS_ET_OSB == 0.42
    # OSB, d_F = 3.25 mm : 104 x 0.42 x (1 - 0.1 x 3.25 mm) = 43.68 x 0.675 = 29.484 MPa
    assert f_1_panneau_structural(0.42, 3.25) == pytest.approx(29.484)
    # Contreplaqué en sapin de Douglas, d_F = 2.84 mm : 104 x 0.49 x 0.716 = 36.487 36 MPa
    assert f_1_panneau_structural(0.49, 2.84) == pytest.approx(36.48736)
    # d_F = 10 mm : (1 - 0.1 x 10) = 0, refusé ; un peu moins de 10 mm : accepté
    with pytest.raises(ValueError, match="10 mm ou plus"):
        f_1_panneau_structural(0.42, 10)
    with pytest.raises(ValueError):
        f_1_panneau_structural(0.42, 12)
    assert f_1_panneau_structural(0.42, 9.9) == pytest.approx(104 * 0.42 * 0.01)


def test_K_sp_et_phi_acier():
    assert K_sp(ACIER_DOUX_CSA_S16) == 3.0
    assert K_sp(ACIER_FORME_A_FROID_CSA_S136) == 2.7
    assert phi_acier(ACIER_DOUX_CSA_S16) == 0.80
    assert phi_acier(ACIER_FORME_A_FROID_CSA_S136) == 0.4
    with pytest.raises(ValueError):
        K_sp("inox")
    with pytest.raises(ValueError):
        phi_acier("inox")


def test_f_1_acier():
    # Acier doux, 350W (f_u = 450 MPa) : 3.0 x (0.80 / 0.8) x 450 MPa = 1350 MPa
    assert f_1_acier(3.0, 0.80, 450) == pytest.approx(1350)
    # Formé à froid SS 230 (f_u = 310 MPa) : 2.7 x (0.4 / 0.8) x 310 MPa = 418.5 MPa
    assert f_1_acier(2.7, 0.4, 310) == pytest.approx(418.5)
    with pytest.raises(ValueError):
        f_1_acier(3.0, 0.80, 0)


def test_f_y():
    assert f_y(3.66) == pytest.approx(F_Y_366)
    # 50 x (16 - 2.84 mm) = 658 MPa
    assert f_y(2.84) == pytest.approx(658)
    # Seuil : d_F = 16 mm donne 0, refusé ; un peu moins : accepté
    with pytest.raises(ValueError, match="16 mm ou plus"):
        f_y(16)
    assert f_y(15.9) == pytest.approx(5)
    with pytest.raises(ValueError):
        f_y(0)


# --- 12.9.3.2 Modes de rupture (deux éléments, É-P-S, d_F = 3.66 mm, t_1 = t_2 = 38 mm)

# Termes communs calculés à la main :
# f_1 d_F² = 20.2314 MPa x 13.3956 mm² = 271.012 N (multiplié ensuite par un nombre sans unité)
F1_DF2 = F_1_EPS * 3.66**2
# 1/6 x f_3 / (f_1 + f_3) x f_y / f_1 = 1/6 x 22.235 / 42.466 x 617 / 20.231 = 2.6614
RAPPORT = F_3_EPS / (F_1_EPS + F_3_EPS) * F_Y_366 / F_1_EPS


def test_mode_a():
    # 20.2314 MPa x 3.66 mm x 38 mm = 2813.783 N
    assert n_u_a(F_1_EPS, 3.66, 38) == pytest.approx(2813.783, abs=0.001)


def test_mode_b():
    # 20.2314 MPa x 3.66 mm x 30 mm = 2221.408 N
    assert n_u_b(F_1_EPS, 3.66, 30) == pytest.approx(20.2314 * 3.66 * 30)


def test_mode_c():
    # 1/2 x 20.2314 MPa x 3.66 mm x 38 mm = 1406.892 N
    assert n_u_c(F_1_EPS, 3.66, 38) == pytest.approx(0.5 * 20.2314 * 3.66 * 38)


def test_mode_d():
    # 271.012 N x (racine(2.6614) + 1/5 x 38 / 3.66) = 271.012 x (1.6314 + 2.0765) = 1004.9 N
    attendu = F1_DF2 * (math.sqrt(RAPPORT / 6) + 0.2 * 38 / 3.66)
    assert n_u_d(F_1_EPS, F_3_EPS, F_Y_366, 3.66, 38) == pytest.approx(attendu)
    assert attendu == pytest.approx(1004.9, abs=0.1)


def test_mode_e():
    # t_2 = 30 mm : 271.012 N x (1.6314 + 1/5 x 30 / 3.66) = 271.012 x 3.2707 = 886.4 N
    attendu = F1_DF2 * (math.sqrt(RAPPORT / 6) + 0.2 * 30 / 3.66)
    assert n_u_e(F_1_EPS, F_3_EPS, F_Y_366, 3.66, 30) == pytest.approx(attendu)
    assert attendu == pytest.approx(886.4, abs=0.1)


def test_mode_f():
    # 271.012 N x 1/5 x (38 / 3.66 + 1 x 38 / 3.66) = 271.012 x 0.2 x 20.765 = 1125.5 N
    attendu = F1_DF2 * 0.2 * (38 / 3.66 + 38 / 3.66)
    assert n_u_f(F_1_EPS, F_1_EPS, 3.66, 38, 38) == pytest.approx(attendu)
    assert attendu == pytest.approx(1125.5, abs=0.1)
    # f_2 différent de f_1 : le rapport f_2 / f_1 ne multiplie que t_2.
    # f_2 = 2 f_1 : 271.012 x 0.2 x (38 / 3.66 + 2 x 30 / 3.66) = 271.012 x 0.2 x 26.776 = 1451.3 N
    assert n_u_f(F_1_EPS, 2 * F_1_EPS, 3.66, 38, 30) == pytest.approx(F1_DF2 * 0.2 * (38 + 60) / 3.66)


def test_mode_g():
    # 271.012 N x racine(2/3 x 22.235 / 42.466 x 617 / 20.231) = 271.012 x racine(10.6455) = 884.3 N
    attendu = F1_DF2 * math.sqrt(2 / 3 * RAPPORT)
    assert n_u_g(F_1_EPS, F_3_EPS, F_Y_366, 3.66) == pytest.approx(attendu)
    assert attendu == pytest.approx(884.3, abs=0.1)


def test_modes_a_considerer():
    assert MODES_DEUX_ELEMENTS == ("a", "b", "d", "e", "f", "g")
    assert MODES_TROIS_ELEMENTS == ("a", "c", "d", "g")
    deux = modes_de_rupture(2, 3.66, 38, 38, F_1_EPS, F_1_EPS, F_3_EPS, F_Y_366)
    assert tuple(deux) == MODES_DEUX_ELEMENTS
    trois = modes_de_rupture(3, 3.66, 38, 38, F_1_EPS, F_1_EPS, F_3_EPS, F_Y_366)
    assert tuple(trois) == MODES_TROIS_ELEMENTS


def test_n_u_deux_elements():
    # Deux éléments, t_1 = t_2 = 38 mm : a = b = 2813.8 N, d = 1004.9 N, e = 1004.9 N,
    # f = 1125.5 N, g = 884.3 N -> n_u = 884.3 N (mode g)
    assert n_u(2, 3.66, 38, 38, F_1_EPS, F_1_EPS, F_3_EPS, F_Y_366) == pytest.approx(
        F1_DF2 * math.sqrt(2 / 3 * RAPPORT))


def test_n_u_deux_elements_faible_penetration():
    # t_2 = 5 mm (pénétration faible) : b = 20.2314 x 3.66 x 5 = 370.24 N ;
    # e = 271.012 x (1.6314 + 0.2 x 5 / 3.66) = 271.012 x 1.9046 = 516.2 N ; g = 884.3 N
    # -> n_u = 370.24 N (mode b)
    assert n_u(2, 3.66, 38, 5, F_1_EPS, F_1_EPS, F_3_EPS, F_Y_366) == pytest.approx(
        20.2314 * 3.66 * 5, abs=0.01)


def test_n_u_trois_elements_mode_c():
    # Trois éléments, élément central mince (t_2 = 10 mm) : c = 1/2 x 20.2314 x 3.66 x 10 = 370.24 N,
    # plus petit que g = 884.3 N -> n_u = mode c. Le mode b (f_2 d_F t_2 = 740.5 N) n'est pas considéré,
    # et e (516.2 N avec t_2 = 5 mm) non plus.
    assert n_u(3, 3.66, 38, 10, F_1_EPS, F_1_EPS, F_3_EPS, F_Y_366) == pytest.approx(
        0.5 * 20.2314 * 3.66 * 10, abs=0.01)


def test_n_u_trois_elements_ignore_b_e_f():
    # t_2 = 5 mm donnerait b = 370.24 N et e = 516.2 N à deux éléments ; à trois éléments, seuls
    # a, c, d et g comptent : c = 1/2 x 20.2314 x 3.66 x 5 = 185.12 N (le plus petit).
    trois = modes_de_rupture(3, 3.66, 38, 5, F_1_EPS, F_1_EPS, F_3_EPS, F_Y_366)
    assert "b" not in trois and "e" not in trois and "f" not in trois
    assert n_u(3, 3.66, 38, 5, F_1_EPS, F_1_EPS, F_3_EPS, F_Y_366) == pytest.approx(
        0.5 * 20.2314 * 3.66 * 5, abs=0.01)


def test_n_u_plaque_d_acier():
    # Plaque d'acier doux 350W côté tête (f_1 = 1350 MPa, t_1 = 3 mm), bois É-P-S côté pointe
    # (f_2 = 20.2314 MPa, f_3 = 22.235 MPa, t_2 = 38 mm), d_F = 3.66 mm, deux éléments.
    # a = 1350 x 3.66 x 3 = 14 823 N ; b = 20.2314 x 3.66 x 38 = 2813.8 N
    # f_1 d_F² = 1350 x 13.3956 = 18 084.06 N ; f_3 / (f_1 + f_3) = 22.235 / 1372.235 = 0.016 204
    # f_y / f_1 = 617 / 1350 = 0.457 04 ; produit = 0.007 405 6
    # g = 18 084.06 x racine(2/3 x 0.007 405 6) = 18 084.06 x 0.070 265 = 1270.7 N
    # d = 18 084.06 x (racine(0.007 405 6 / 6) + 0.2 x 3 / 3.66) = 18 084.06 x (0.035 133 + 0.163 93)
    #   = 3599.9 N
    # e = 18 084.06 x (0.035 133 + 0.2 x 38 / 3.66) = 18 084.06 x 2.1116 = 38 186 N
    # f = 18 084.06 x 0.2 x (3 / 3.66 + 20.2314 / 1350 x 38 / 3.66) = 18 084.06 x 0.2 x 0.975 27
    #   = 3527.4 N
    # -> n_u = 1270.7 N (mode g)
    f_acier = 1350.0
    produit = F_3_EPS / (f_acier + F_3_EPS) * F_Y_366 / f_acier
    attendu = f_acier * 3.66**2 * math.sqrt(2 / 3 * produit)
    assert attendu == pytest.approx(1270.7, abs=0.1)
    assert n_u(2, 3.66, 3, 38, f_acier, F_1_EPS, F_3_EPS, F_Y_366) == pytest.approx(attendu)


def test_n_u_refus():
    with pytest.raises(ValueError, match="deux ou à trois éléments"):
        n_u(4, 3.66, 38, 38, F_1_EPS, F_1_EPS, F_3_EPS, F_Y_366)
    with pytest.raises(ValueError):
        n_u(1, 3.66, 38, 38, F_1_EPS, F_1_EPS, F_3_EPS, F_Y_366)
    with pytest.raises(ValueError):
        n_u(2, 3.66, 0, 38, F_1_EPS, F_1_EPS, F_3_EPS, F_Y_366)
    with pytest.raises(ValueError):
        n_u(2, 3.66, 38, 38, F_1_EPS, F_1_EPS, F_3_EPS, -617)


def test_chaine_complete():
    # 10 clous de 3.66 mm, deux éléments en É-P-S de 38 mm, K_D = 1.0, K_SF = 1.0, K_T = 1.0,
    # aucun coefficient J : N_r = 0.8 x 884.3 N x 10 x 1 = 7074 N
    n = n_u(2, 3.66, 38, 38, f_1_bois(0.42, 3.66), f_1_bois(0.42, 3.66), f_3(0.42, 3.66), f_y(3.66))
    assert N_r(N_u(n), 10, 1, J_F()) == pytest.approx(0.8 * F1_DF2 * math.sqrt(2 / 3 * RAPPORT) * 10)
    assert N_r(N_u(n), 10, 1, J_F()) == pytest.approx(7074, abs=1)
