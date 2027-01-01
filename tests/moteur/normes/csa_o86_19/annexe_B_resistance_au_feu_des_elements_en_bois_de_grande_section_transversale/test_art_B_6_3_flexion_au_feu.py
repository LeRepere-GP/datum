"""
Tests de B.6.3 (flexion de la section effective) et de B.7 (annexe B, CSA O86:19, p. 347 à 351).

Valeurs attendues calculées à la main à partir de la norme, pas recopiées de la sortie du code.
"""

import pytest

from moteur.normes.csa_o86_19.annexe_B_resistance_au_feu_des_elements_en_bois_de_grande_section_transversale import (  # noqa: E501
    art_B_6_resistance_de_la_section_effective as b6,
    art_B_7_degre_de_resistance_au_feu as b7,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances import (
    art_6_5_3_resistance_au_moment_de_flexion as art_6_5_3,
)


def test_M_r_phi_par_defaut_inchange():
    # 6.5.3.1 : phi = 0,9 par défaut ; 0,9 × 10 MPa × 1 000 mm³ = 9 000 N·mm
    assert art_6_5_3.M_r(10.0, 1000.0) == pytest.approx(9000.0)
    # B.3.2 : phi = 1,0 ; 1,0 × 10 MPa × 1 000 mm³ = 10 000 N·mm
    assert art_6_5_3.M_r(10.0, 1000.0, phi=1.0) == pytest.approx(10000.0)


def _poutre_trois_faces(moment=None, **kwargs):
    """191 × 292 mm, 60 min, deux côtés et dessous exposés (dessus protégé), supports aux appuis."""
    return b6.verifier_flexion_au_feu(
        191.0, 292.0, 9.8, 60, 2, 1, K_Zb=1.1, support_lateral_aux_appuis=True,
        moment_du_aux_charges_specifiees=moment, **kwargs,
    )


def test_flexion_au_feu_trois_faces_60_min():
    r = _poutre_trois_faces()
    # Coin exposé : x_c,n = 0,80 mm/min × 60 min = 48 mm (B.4.4) ; x_t = 7 mm (B.5, t >= 20 min)
    assert r.etape("x_{c,n}").valeur == pytest.approx(48.0)
    assert r.etape("x_t").valeur == pytest.approx(7.0)
    # B.6.2 : largeur = 191 mm - 2 × 55 mm = 81 mm ; hauteur = 292 mm - 1 × 55 mm = 237 mm
    largeur, hauteur = (e.valeur for e in r.etapes if e.article == "B.6.2")
    assert largeur == pytest.approx(81.0)
    assert hauteur == pytest.approx(237.0)
    # F_b = 9,8 MPa × 1,5 × (1,15 × 1,0 × 1 × 1) = 16,905 MPa
    assert r.etape("F_b").valeur == pytest.approx(16.905)
    # S = 81 mm × (237 mm)² / 6 = 758 281,5 mm³
    assert r.etape("S").valeur == pytest.approx(758_281.5)
    # d/b = 237 / 81 = 2,93 <= 4 (support aux appuis, 6.5.3.2.3 a) : K_L = 1
    assert r.etape("K_L").valeur == 1.0
    # M_r = 1,0 × 16,905 MPa × 758 281,5 mm³ × 1,1 × 1 = 14 100 624 N·mm (14.10 kN·m)
    assert r.etape("M_r").valeur == pytest.approx(14_100_623.6, rel=1e-6)
    assert r.verification is None
    # Support aux appuis seulement : pas intermédiaire, donc pas de note de B.3.6
    assert not any("B.3.6" in note for note in r.notes)


def test_note_B_3_6_supports_intermediaires():
    # Pannes (6.5.3.2.3 b) : d/b = 2,93 <= 5, K_L = 1, mais les pannes doivent avoir le même degré (B.3.6)
    r = _poutre_trois_faces(pannes_ou_tirants=True)
    assert r.etape("K_L").valeur == 1.0
    assert any("B.3.6" in note and "intermédiaire" in note for note in r.notes)


def test_flexion_au_feu_dessous_seulement_x_c_0():
    # Aucun coin exposé : x_c,0 = 0,65 mm/min × 30 min = 19,5 mm ; x_t = 7 mm
    r = b6.verifier_flexion_au_feu(191.0, 292.0, 9.8, 30, 0, 1)
    assert r.etape("x_{c,0}").valeur == pytest.approx(19.5)
    # hauteur = 292 mm - (19,5 mm + 7 mm) = 265,5 mm ; largeur = 191 mm
    # S = 191 mm × (265,5 mm)² / 6 = 2 243 939,6 mm³
    assert r.etape("S").valeur == pytest.approx(2_243_939.625)
    # d/b = 265,5 / 191 = 1,39 <= 2,5 : K_L = 1 sans support
    # M_r = 1,0 × 16,905 MPa × 2 243 939,6 mm³ × 1 × 1 = 37 933 799 N·mm
    assert r.etape("M_r").valeur == pytest.approx(37_933_799.4, rel=1e-6)


def test_x_t_reduite_sous_20_min():
    # t = 10 min : x_t = 10 / 20 × 7 = 3,5 mm ; x_c,0 = 0,65 × 10 = 6,5 mm ; hauteur = 292 - 10 = 282 mm
    r = b6.verifier_flexion_au_feu(191.0, 292.0, 9.8, 10, 0, 1)
    assert r.etape("x_t").valeur == pytest.approx(3.5)
    hauteur = [e.valeur for e in r.etapes if e.article == "B.6.2"][1]
    assert hauteur == pytest.approx(282.0)


def test_B_7_degre_attribue():
    # 10 kN·m / 14,10 kN·m = 70.92 %
    r = _poutre_trois_faces(moment=10.0)
    assert r.verification.article == "B.7"
    assert r.verification.ratio == pytest.approx(10.0 / 14.1006236, rel=1e-6)
    assert r.verification.respecte


def test_B_7_egalite_non_attribuee():
    # « supérieure à » : résistance = charge spécifiée, le degré n'est pas attribué
    v = b7.verifier_degre_de_resistance_au_feu(14.1, 14.1, "M_r", "kN·m", "moment")
    assert v.ratio == pytest.approx(1.0)
    assert not v.respecte


def test_B_7_resistance_nulle_et_charge_negative():
    assert not b7.verifier_degre_de_resistance_au_feu(1.0, 0.0).respecte
    with pytest.raises(ValueError):
        b7.verifier_degre_de_resistance_au_feu(-1.0, 10.0)


def test_refus_aucune_face_exposee():
    with pytest.raises(ValueError, match="Aucune face"):
        b6.verifier_flexion_au_feu(191.0, 292.0, 9.8, 60, 0, 0)


def test_refus_note_du_tableau_B_2():
    # 140 mm - 2 × 55 mm = 30 mm < 70 mm entre les deux côtés exposés
    with pytest.raises(ValueError, match="70 mm"):
        b6.verifier_flexion_au_feu(140.0, 292.0, 9.8, 60, 2, 1, support_lateral_aux_appuis=True)


def test_refus_K_L_section_effective_elancee():
    # Sans support : d/b de la section effective = 237 / 81 = 2,93 > 2,5 (K_L selon 7.5.6.4, à venir)
    with pytest.raises(ValueError, match="7.5.6.4"):
        b6.verifier_flexion_au_feu(191.0, 292.0, 9.8, 60, 2, 1)


def test_formule_de_x_t_affichee_a_20_min():
    # B.5 : t = 20 min exactement : la trace montre « x_t = 7 mm (t >= 20 min) », pas la formule t / 20 x 7
    r = b6.verifier_flexion_au_feu(191.0, 292.0, 9.8, 20, 2, 1, support_lateral_aux_appuis=True)
    assert r.etape("x_t").valeur == 7
    assert "geq 20" in r.etape("x_t").formule


def test_degre_de_resistance_au_feu_charge_nulle():
    # Aucune charge spécifiée (0 kN·m) : permis, la résistance de 10 kN·m est supérieure
    v = b7.verifier_degre_de_resistance_au_feu(0.0, 10.0)
    assert v.ratio == 0 and v.respecte
