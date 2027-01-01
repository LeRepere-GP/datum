"""Tests de 6.5.9 Résistance à la flexion et à la charge axiale combinées (CSA O86:19, p. 74)."""

import math

import pytest

from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances.art_6_5_9_resistance_a_la_flexion_et_a_la_charge_axiale_combinees import (
    AXE_FAIBLE,
    AXE_FORT,
    I,
    MOTIF_P_F_ATTEINT_P_E,
    P_E,
    equation_d_interaction_en_compression,
    equation_d_interaction_en_traction,
    verifier_flexion_et_compression,
    verifier_flexion_et_traction,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances.art_6_5_5_resistance_a_la_compression_parallele_au_fil import (  # noqa: E501
    BOULONS,
    CLOUS,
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


# MOMENT D'INERTIE DANS LE PLAN DU MOMENT (section pleine)
def test_I_axe_fort_et_axe_faible():
    # 2x6 : b = 38 mm, d = 140 mm
    # Axe fort : 38 mm x (140 mm)³ / 12 = 38 x 2 744 000 / 12 = 8 689 333.3 mm⁴
    assert I(38, 140, AXE_FORT) == pytest.approx(38 * 140**3 / 12)
    # Axe faible : 140 mm x (38 mm)³ / 12 = 140 x 54 872 / 12 = 640 173.3 mm⁴
    assert I(38, 140, AXE_FAIBLE) == pytest.approx(140 * 38**3 / 12)


@pytest.mark.parametrize(("b", "d", "axe"), [(0, 140, AXE_FORT), (38, -1, AXE_FAIBLE), (38, 140, "oblique")])
def test_I_valeurs_invalides(b, d, axe):
    with pytest.raises(ValueError):
        I(b, d, axe)


# VÉRIFICATION : FLEXION ET COMPRESSION COMBINÉES (décisions de l'issue #124)
# 2x6 (b = 38 mm, d = 140 mm), L = 3000 mm, K_e = 1, E_05 = 6500 MPa, K_SE = K_T = 1,
# P_r = 60 000 N (de 6.5.5), M_r = 3 000 000 N·mm (de 6.5.3).
# Axe fort : L_e = 1 x 3000 mm = 3000 mm ; I = 8 689 333.3 mm⁴ ;
# P_E = π² x 6500 MPa x 8 689 333.3 mm⁴ / (3000 mm)² = 9.8696 x 6500 x 8 689 333.3 / 9 000 000 = 61 938 N
def _compression(axe=AXE_FORT, P_f=10, M_f=0.5, b=38, plis=1, assemblage=None, K_T=1):
    return verifier_flexion_et_compression(
        b=b, d=140, axe=axe, L=3000, K_e=1, E_05=6500, P_f=P_f, P_r=60_000, M_f=M_f, M_r=3_000_000,
        K_T=K_T, plis=plis, assemblage=assemblage,
    )


def test_verification_axe_fort():
    r = _compression()
    assert r.etape("L_{e(d)}").valeur == pytest.approx(3000)
    assert r.etape("P_E").valeur == pytest.approx(61_938, rel=1e-4)
    # (10 000 N / 60 000 N)² = 0.027 78 ; 1 / (1 - 10 000 N / 61 938 N) = 1.192 53 ;
    # 500 000 N·mm / 3 000 000 N·mm x 1.192 53 = 0.198 76 ; total = 0.226 54
    assert r.verification.ratio == pytest.approx(0.22654, rel=1e-4)
    assert r.verification.respecte
    assert r.verification.message() == "État limite respecté : 22.65%"


def test_K_T_du_module_d_elasticite_dans_P_E():
    # Décision 1 : K_T multiplie E_05 dans P_E. K_T = 0.75 : P_E = 0.75 x 61 938 N = 46 454 N
    r = _compression(K_T=0.75)
    assert r.etape("P_E").valeur == pytest.approx(0.75 * 61_938, rel=1e-4)


def test_verification_axe_faible_P_f_atteint_P_E():
    # Axe faible : I = 640 173.3 mm⁴ ; P_E = 9.8696 x 6500 MPa x 640 173.3 mm⁴ / 9 000 000 mm² = 4563.2 N
    # P_f = 10 kN = 10 000 N >= 4563.2 N : non conforme, sans ratio (décision 4)
    r = _compression(axe=AXE_FAIBLE)
    assert r.etape("L_{e(b)}").valeur == pytest.approx(3000)
    assert r.etape("P_E").valeur == pytest.approx(4563.2, rel=1e-4)
    v = r.verification
    assert not v.respecte and math.isinf(v.ratio)
    assert (v.symbole_charge, v.charge, v.symbole_resistance) == ("P_f", 10, "P_E")
    assert v.resistance == pytest.approx(4.5632, rel=1e-4)  # kN
    assert v.message() == f"État limite dépassé : {MOTIF_P_F_ATTEINT_P_E}"
    # Aucune étape d'équation d'interaction (le terme serait infini ou négatif)
    assert not [e for e in r.etapes if "Équation" in e.description]


def test_verification_ratio_exactement_1_conforme():
    # P_f = 0 kN et M_f = M_r = 3 kN·m : 0 + 1 x 1 / (1 - 0) = 1.00, conforme (« <= 1 »)
    r = _compression(P_f=0, M_f=3)
    assert r.verification.ratio == pytest.approx(1.0)
    assert r.verification.respecte


def test_verification_depassee():
    # M_f = 3 kN·m : 0.027 78 + 1 x 1.192 53 = 1.220 31 > 1
    r = _compression(M_f=3)
    assert r.verification.ratio == pytest.approx(1.22031, rel=1e-4)
    assert not r.verification.respecte


def test_element_compose_axe_faible_methode_de_6_5_5_4():
    # Décision : 2 plis de 2x6 cloués (b = 76 mm), P_f = 5 kN, selon l'axe faible (flambage selon b)
    # Section pleine : I = 140 mm x (76 mm)³ / 12 = 140 x 438 976 / 12 = 5 121 386.7 mm⁴
    #   P_E = 9.8696 x 6500 MPa x 5 121 386.7 mm⁴ / 9 000 000 mm² = 36 505 N ; réduite à 60 % : 21 903 N
    # Plis seuls : I d'un pli = 640 173.3 mm⁴ ; P_E d'un pli = 4563.2 N ; 2 plis : 9126.4 N
    # P_E = max(21 903 N ; 9126.4 N) = 21 903 N
    r = _compression(axe=AXE_FAIBLE, P_f=5, b=76, plis=2, assemblage=CLOUS)
    assert r.etape("P_E").valeur == pytest.approx(0.60 * 36_505, rel=1e-4)
    assert [e.valeur for e in r.etapes if "somme des plis" in e.description] == [
        pytest.approx(9126.4, rel=1e-4)
    ]
    # (5000 N / 60 000 N)² = 0.006 94 ; 1 / (1 - 5000 N / 21 903 N) = 1.295 82 ;
    # 0.166 67 x 1.295 82 = 0.215 97 ; total = 0.222 92
    assert r.verification.ratio == pytest.approx(0.22292, rel=1e-4)
    assert r.notes  # exigences d'assemblage de 6.5.5.4.2 en notes (non vérifiées par Datum)


def test_element_compose_boulonne_75_pourcent():
    r = _compression(axe=AXE_FAIBLE, P_f=5, b=76, plis=2, assemblage=BOULONS)
    assert r.etape("P_E").valeur == pytest.approx(0.75 * 36_505, rel=1e-4)


def test_element_compose_axe_fort_sans_reduction():
    # Selon l'axe fort, le coefficient est omis (6.5.5.4.6) : I = 76 mm x (140 mm)³ / 12, P_E pleine
    # = 2 x 61 938 N = 123 876 N
    r = _compression(axe=AXE_FORT, b=76, plis=2, assemblage=CLOUS)
    assert r.etape("P_E").valeur == pytest.approx(2 * 61_938, rel=1e-4)
    assert not r.notes


def test_element_compose_axe_faible_sans_assemblage_refuse():
    with pytest.raises(ValueError, match="assemblage"):
        _compression(axe=AXE_FAIBLE, b=76, plis=2)


def test_element_compose_axe_faible_plus_de_5_plis_refuse():
    # 6.5.5.4.1 : de 2 à 5 plis
    with pytest.raises(ValueError, match="2 à 5 plis"):
        _compression(axe=AXE_FAIBLE, b=228, plis=6, assemblage=CLOUS)


@pytest.mark.parametrize(("P_f", "M_f"), [(-1, 0.5), (10, -0.5)])
def test_verification_charges_negatives_refusees(P_f, M_f):
    with pytest.raises(ValueError):
        _compression(P_f=P_f, M_f=M_f)


def test_verification_axe_inconnu_refuse():
    with pytest.raises(ValueError, match="Axe"):
        _compression(axe="oblique")


# VÉRIFICATION : FLEXION ET TRACTION COMBINÉES
def test_verification_traction():
    # 10 000 N / 60 000 N + 500 000 N·mm / 3 000 000 N·mm = 0.166 67 + 0.166 67 = 0.333 33
    r = verifier_flexion_et_traction(T_f=10, T_r=60_000, M_f=0.5, M_r=3_000_000)
    assert r.verification.ratio == pytest.approx(1 / 3)
    assert r.verification.respecte


def test_verification_traction_ratio_exactement_1():
    # 30 000 N / 60 000 N + 1 500 000 N·mm / 3 000 000 N·mm = 0.5 + 0.5 = 1.00, conforme
    r = verifier_flexion_et_traction(T_f=30, T_r=60_000, M_f=1.5, M_r=3_000_000)
    assert r.verification.ratio == pytest.approx(1.0)
    assert r.verification.respecte


def test_verification_traction_depassee():
    # 45 000 N / 60 000 N + 1 500 000 N·mm / 3 000 000 N·mm = 0.75 + 0.5 = 1.25
    r = verifier_flexion_et_traction(T_f=45, T_r=60_000, M_f=1.5, M_r=3_000_000)
    assert r.verification.ratio == pytest.approx(1.25)
    assert not r.verification.respecte


@pytest.mark.parametrize("P_r, M_r, P_E_", [(0, 5e6, 1e5), (5e4, 0, 1e5), (5e4, 5e6, 0)])  # N, N·mm, N
def test_compression_resistance_nulle_message_clair(P_r, M_r, P_E_):
    # Le message nomme les résistances (et non « P_f doit être inférieure à P_E » ni une division par zéro)
    with pytest.raises(ValueError, match="P_r, M_r et P_E doivent être positives"):
        equation_d_interaction_en_compression(0, P_r, 2_000_000, M_r, P_E_)


@pytest.mark.parametrize("b, d", [(0, 140), (38, 0)])  # mm
def test_I_dimension_nulle(b, d):
    with pytest.raises(ValueError, match="6.5.9"):
        I(b, d, AXE_FORT)


def test_P_f_exactement_egale_a_P_E():
    # 2x6, L = 3000 mm, axe fort : P_E = 61 938 N. À P_f = P_E, 1 - P_f / P_E = 0 : non conforme avec un
    # motif, sans erreur
    r = verifier_flexion_et_compression(38, 140, AXE_FORT, 3000, 1, 6500, 1, 60_000, 0.5, 3_000_000)
    p_e = r.etape("P_E").valeur  # N
    assert p_e / 1000 * 1000 == p_e  # égalité exacte malgré la conversion de N à kN
    r = verifier_flexion_et_compression(38, 140, AXE_FORT, 3000, 1, 6500, p_e / 1000, 60_000, 0.5, 3_000_000)
    assert not r.verification.respecte and math.isinf(r.verification.ratio)
    assert r.verification.motif


def test_verification_sans_charge_axiale_ou_sans_moment():
    # Une valeur nulle est permise. P_f = 0 kN : (500 000 N·mm / 3 000 000 N·mm) = 0,16667
    r = verifier_flexion_et_compression(38, 140, AXE_FORT, 3000, 1, 6500, 0, 60_000, 0.5, 3_000_000)
    assert r.verification.ratio == pytest.approx(0.16667, abs=1e-5)
    # M_f = 0 kN·m : (10 000 N / 60 000 N)² = 0,02778
    r = verifier_flexion_et_compression(38, 140, AXE_FORT, 3000, 1, 6500, 10, 60_000, 0, 3_000_000)
    assert r.verification.ratio == pytest.approx(0.02778, abs=1e-5)
