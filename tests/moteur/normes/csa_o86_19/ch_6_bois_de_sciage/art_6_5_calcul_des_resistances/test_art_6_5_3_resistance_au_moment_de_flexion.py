"""Tests de 6.5.3 Résistance au moment de flexion (CSA O86:19, p. 64-65)."""

import pytest

from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances.art_6_5_3_resistance_au_moment_de_flexion import (  # noqa: E501
    F_b,
    K_L,
    K_L_poutre_composee,
    espacement_maximal_des_fixations,
    M_r,
    S,
    S_axe_faible,
    rapport_hauteur_largeur_maximal,
    verifier_flexion,
)


def test_F_b():
    assert F_b(11.8) == 11.8  # tous les coefficients à 1
    # 11.8 MPa x (1.15 x 1.1 x 0.84 x 0.75) = 11.8 MPa x 0.79695 = 9.40401 MPa
    assert F_b(11.8, 1.15, 1.1, 0.84, 0.75) == pytest.approx(9.40401)


def test_S():
    # 38 mm x (235 mm)² / 6 = 349 758.33 mm³
    assert S(38, 235) == pytest.approx(349_758.333)
    # Poutre de 2 plis : 76 mm x (235 mm)² / 6 = 699 516.67 mm³
    assert S(76, 235) == pytest.approx(699_516.667)


@pytest.mark.parametrize(
    ("supports", "rapport"),
    [
        ({}, 2.5),  # 6.5.3.2.1 : sans support latéral
        ({"rive_comprimee_maintenue": True}, 2.5),  # sans support aux appuis : 6.5.3.2.1
        ({"support_lateral_aux_appuis": True}, 4.0),  # a)
        ({"support_lateral_aux_appuis": True, "pannes_ou_tirants": True}, 5.0),  # b)
        ({"support_lateral_aux_appuis": True, "rive_comprimee_maintenue": True}, 6.5),  # c)
        (
            {"support_lateral_aux_appuis": True, "rive_comprimee_maintenue": True,
             "entretoises_ou_entremises": True},
            7.5,
        ),  # d)
        (
            {"support_lateral_aux_appuis": True, "rive_comprimee_maintenue": True,
             "rive_tendue_maintenue": True},
            9.0,
        ),  # e) les deux rives
        # Rive tendue seule (sans la rive comprimée) : pas le cas e), reste a)
        ({"support_lateral_aux_appuis": True, "rive_tendue_maintenue": True}, 4.0),
        # Entretoises sans rive comprimée : pas le cas d), reste a)
        ({"support_lateral_aux_appuis": True, "entretoises_ou_entremises": True}, 4.0),
    ],
)
def test_rapport_hauteur_largeur_maximal(supports, rapport):
    assert rapport_hauteur_largeur_maximal(**supports) == rapport


@pytest.mark.parametrize("rapport", [2.5, 4.0, 5.0, 6.5, 7.5, 9.0])
def test_K_L_au_seuil(rapport):
    # d/b exactement au seuil : « ne soit pas supérieur » -> K_L = 1
    assert K_L(40, 40 * rapport, rapport) == 1.0
    # 1 mm de plus : K_L selon 7.5.6.4 (à venir)
    with pytest.raises(ValueError, match="7.5.6.4"):
        K_L(40, 40 * rapport + 1, rapport)


def test_M_r():
    # 0.9 x 11.8 MPa x 349 758.33 mm³ x 1.1 = 4 085 877 N·mm
    assert M_r(11.8, 349_758.333, 1.1, 1.0) == pytest.approx(4_085_877, rel=1e-6)


def test_M_r_38x89_cas_deplace_de_l_ancien_module():
    # Cas déplacé de l'ancien sawn_lumber._tests() (Resistances.bending_moment, retirée à l'étape 7).
    # 38 x 89 mm, f_b = 11.8 MPa, K_Zb = 1.7, autres coefficients à 1 ;
    # d/b = 89 mm / 38 mm = 2.34 <= 2.5 (6.5.3.2.1) -> K_L = 1
    assert K_L(38, 89, rapport_hauteur_largeur_maximal()) == 1.0
    # S = 38 mm x (89 mm)² / 6 = 300 998 mm³ / 6 = 50 166.33 mm³
    assert S(38, 89) == pytest.approx(50_166.333)
    # M_r = 0.9 x 11.8 MPa x 50 166.33 mm³ x 1.7 x 1 = 905 702.98 N·mm (0.906 kN·m)
    assert M_r(F_b(11.8), S(38, 89), 1.7, 1.0) == pytest.approx(905_702.98)


def test_verifier_flexion_38x235():
    # 38 x 235 mm, É-P-S n° 1/n° 2 : f_b = 11.8 MPa, K_Zb = 1.1 ; d/b = 235 mm / 38 mm = 6.18
    # -> rive comprimée maintenue (6.5:1) requise
    r = verifier_flexion(
        38, 235, 11.8, K_Zb=1.1, support_lateral_aux_appuis=True, rive_comprimee_maintenue=True,
        M_f=4.0,
    )
    assert r.etape("M_r").valeur == pytest.approx(4_085_877, rel=1e-6)  # N·mm
    # 4.0 kN·m / 4.086 kN·m = 0.979 -> respecté
    assert r.verification.ratio == pytest.approx(4.0 / 4.085877, rel=1e-6)
    assert r.verification.respecte


def test_verifier_flexion_ratio_depasse():
    # 6.18 > 4 : support aux appuis seulement -> K_L selon 7.5.6.4
    with pytest.raises(ValueError, match="6.18 > 4"):
        verifier_flexion(38, 235, 11.8, support_lateral_aux_appuis=True)


def test_verifier_flexion_poutre_composee():
    # 3 plis de 38 x 235 mm : b = largeur de l'élément = 3 x 38 mm = 114 mm (3.2, issue #95),
    # d/b = 235 mm / 114 mm = 2.06 <= 2.5
    r = verifier_flexion(114, 235, 11.8, plis=3, plis_fixes_a_au_plus_4d=True)
    assert r.etape("S").valeur == pytest.approx(114 * 235**2 / 6)  # 1 049 275 mm³
    assert r.etape("K_L").valeur == 1.0
    # 0.9 x 11.8 MPa x 1 049 275 mm³ = 11 143 300.5 N·mm
    assert r.etape("M_r").valeur == pytest.approx(11_143_300.5)
    assert r.verification is None


# 6.5.3.2.4 Poutres composées (issue #48, lecture stricte)
def test_espacement_maximal_des_fixations():
    assert espacement_maximal_des_fixations(286) == 1144  # 4 x 286 mm = 1144 mm


def test_K_L_poutre_composee_au_seuil():
    # 2 plis de 38 mm : largeur totale 76 mm ; d = 2.5 x 76 mm = 190 mm -> d/b = 2.5 : K_L = 1
    assert K_L_poutre_composee(76, 190, True) == 1.0
    # 191 mm / 76 mm = 2.51 > 2.5 -> K_L selon 7.5.6.4
    with pytest.raises(ValueError, match="2.51 > 2.5"):
        K_L_poutre_composee(76, 191, True)


def test_K_L_poutre_composee_plis_non_fixes():
    # 3 plis de 38 x 140 mm : 140 mm / 114 mm = 1.23 <= 2.5, mais plis non fixés à 4 d = 560 mm
    with pytest.raises(ValueError, match="4 d = 560 mm"):
        K_L_poutre_composee(114, 140, False)


def test_poutre_composee_sans_les_rapports_de_6_5_3_2_3():
    # Exemple de #48 : 3 plis de 38 x 286 mm, 286 mm / 114 mm = 2.51 > 2.5. Avant : K_L = 1 avec la
    # rive comprimée maintenue (6.5:1). Maintenant : K_L selon 7.5.6.4, même avec tous les supports.
    with pytest.raises(ValueError, match="2.51 > 2.5"):
        verifier_flexion(
            114, 286, 11.8, plis=3, plis_fixes_a_au_plus_4d=True, support_lateral_aux_appuis=True,
            rive_comprimee_maintenue=True, rive_tendue_maintenue=True,
        )


def test_element_simple_inchange():
    # Un pli : les rapports de 6.5.3.2.3 s'appliquent toujours (38 x 286 mm, 7.53 <= 9)
    r = verifier_flexion(
        38, 286, 11.8, support_lateral_aux_appuis=True, rive_comprimee_maintenue=True,
        rive_tendue_maintenue=True,
    )
    assert r.etape("K_L").valeur == 1.0


# --- Flexion selon l'axe faible (à plat, issue #124) ---


def test_S_axe_faible():
    # 235 mm x (38 mm)² / 6 = 235 mm x 1444 mm² / 6 = 56 556.67 mm³
    assert S_axe_faible(38, 235) == pytest.approx(56_556.667)


def test_axe_faible_element_simple():
    # 2x10 (38 x 235 mm) à plat, f_b = 11.8 MPa, K_Zb = 1.1, autres coefficients à 1
    # S = 56 556.67 mm³ ; K_L = 1 (38 mm / 235 mm = 0.16 <= 2.5)
    # M_r = 0.9 x 11.8 MPa x 56 556.67 mm³ x 1.1 x 1 = 660 695 N·mm = 0.660695 kN·m
    r = verifier_flexion(38, 235, 11.8, K_Zb=1.1, axe="faible", M_f=0.3)
    assert r.etape("S").valeur == pytest.approx(56_556.667)
    assert r.etape("K_L").valeur == 1
    assert r.etape("M_r").valeur == pytest.approx(660_695, rel=1e-5)
    # 0.3 kN·m / 0.660695 kN·m = 0.45407
    assert r.verification.ratio == pytest.approx(0.45407, rel=1e-4)
    assert r.verification.respecte


def test_axe_faible_ignore_les_supports_lateraux():
    # À plat, K_L = 1 sans support latéral : un 2x12 (38 x 286 mm, d/b = 7.5 selon l'axe fort) passe
    # M_r = 0.9 x 10 MPa x (286 mm x (38 mm)² / 6 = 68 830.67 mm³) = 619 476 N·mm
    r = verifier_flexion(38, 286, 10, axe="faible")
    assert r.etape("M_r").valeur == pytest.approx(619_476, rel=1e-5)
    # Selon l'axe fort, sans support latéral : refusé (K_L selon 7.5.6.4, à venir)
    with pytest.raises(ValueError, match="7.5.6.4"):
        verifier_flexion(38, 286, 10)


def test_axe_faible_element_compose_somme_des_plis():
    # 3 plis de 2x10 (b = 114 mm, d = 235 mm) à plat, f_b = 11.8 MPa, K_Zb = 1.1
    # Un pli : S = 56 556.67 mm³ ; 0.9 x 11.8 MPa x 56 556.67 mm³ x 1.1 = 660 695 N·mm
    # M_r = 3 x 660 695 N·mm = 1 982 085 N·mm (et non la section pleine : 235 x 114² / 6 = 509 010 mm³)
    r = verifier_flexion(114, 235, 11.8, plis=3, K_Zb=1.1, axe="faible", M_f=2.0)
    assert r.etape("S").valeur == pytest.approx(56_556.667)
    assert r.etape("M_r").valeur == pytest.approx(1_982_085, rel=1e-5)
    assert any("somme des M_r des plis" in note for note in r.notes)
    # 2.0 kN·m / 1.982085 kN·m = 1.00904 : non respecté
    assert r.verification.ratio == pytest.approx(1.00904, rel=1e-4)
    assert not r.verification.respecte


def test_axe_faible_au_seuil():
    # M_f = M_r exactement (0.660695 kN·m pour le 2x10 à plat) : ratio = 1.00, respecté (5.1.2)
    r = verifier_flexion(38, 235, 11.8, K_Zb=1.1, axe="faible", M_f=0.66069498)
    assert r.verification.ratio == pytest.approx(1.0)
    assert r.verification.respecte


def test_axe_inconnu():
    with pytest.raises(ValueError, match="Axe de flexion inconnu"):
        verifier_flexion(38, 235, 11.8, axe="x")


def test_axe_faible_element_simple_sans_texte_des_plis():
    # Un seul pli : la trace ne parle pas de plis (texte réservé aux éléments composés)
    r = verifier_flexion(38, 235, 11.8, axe="faible")
    assert not any("pli" in note for note in r.notes)
    assert "pli" not in r.etape("S").description
