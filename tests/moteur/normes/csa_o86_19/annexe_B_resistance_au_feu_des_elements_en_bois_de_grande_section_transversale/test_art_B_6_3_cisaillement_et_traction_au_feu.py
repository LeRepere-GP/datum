"""
Tests de B.6.3 (cisaillement et traction de la section effective, annexe B, CSA O86:19, p. 347 à 351).

Valeurs attendues calculées à la main à partir de la norme, pas recopiées de la sortie du code.
Bois des tests : sapin de Douglas-mélèze n° 1 (tableau 6.7, p. 55), f_v = 1,5 MPa et f_t = 8,1 MPa.
"""

import pytest

from moteur.commun.registre import calculs
from moteur.normes.csa_o86_19.annexe_B_resistance_au_feu_des_elements_en_bois_de_grande_section_transversale import (  # noqa: E501
    art_B_6_resistance_de_la_section_effective as b6,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances import (
    art_6_5_4_resistance_au_cisaillement as art_6_5_4,
    art_6_5_8_resistance_a_la_traction_parallele_au_fil as art_6_5_8,
)


def _cisaillement(charge=None, **kwargs):
    """Poutre de 241 × 292 mm, 60 min, deux côtés et dessous exposés (dessus protégé)."""
    return b6.verifier_cisaillement_au_feu(
        241.0, 292.0, 1.5, 60, 2, 1, effort_tranchant_du_aux_charges_specifiees=charge, **kwargs
    )


def _traction(charge=None, **kwargs):
    """Élément de 241 × 292 mm, 60 min, quatre faces exposées."""
    return b6.verifier_traction_au_feu(
        241.0, 292.0, 8.1, 60, 2, 2, traction_due_aux_charges_specifiees=charge, **kwargs
    )


def test_phi_par_defaut_inchange():
    # 6.5.4.3 : 0,9 × 3 MPa × (2 × 1 000 mm² / 3) = 1 800 N ; B.3.2 (phi = 1,0) : 2 000 N
    assert art_6_5_4.V_r(3.0, 1000.0) == pytest.approx(1800.0)
    assert art_6_5_4.V_r(3.0, 1000.0, phi=1.0) == pytest.approx(2000.0)
    # 6.5.8 : 0,9 × 10 MPa × 1 000 mm² = 9 000 N ; B.3.2 (phi = 1,0) : 10 000 N
    assert art_6_5_8.T_r(10.0, 1000.0) == pytest.approx(9000.0)
    assert art_6_5_8.T_r(10.0, 1000.0, phi=1.0) == pytest.approx(10_000.0)


def test_cisaillement_trois_faces_60_min():
    r = _cisaillement()
    # x_c,n = 0,80 mm/min × 60 min = 48 mm ; x_t = 7 mm : 55 mm par face exposée
    # largeur = 241 - 110 = 131 mm ; hauteur = 292 - 55 = 237 mm ; A_n = 31 047 mm²
    assert r.etape("A_n").valeur == pytest.approx(31_047.0)
    # F_v = 1,5 MPa × 1,5 × 1,15 = 2,5875 MPa
    assert r.etape("F_v").valeur == pytest.approx(2.5875)
    # V_r = 1,0 × 2,5875 MPa × (2 × 31 047 mm² / 3) = 53 556,1 N
    assert r.etape("V_r").valeur == pytest.approx(53_556.075)
    assert r.verification is None


def test_traction_quatre_faces_60_min():
    r = _traction()
    # 131 mm × (292 - 110) mm = 23 842 mm² ; F_t = 8,1 MPa × 1,5 × 1,15 = 13,9725 MPa
    assert r.etape("A_n").valeur == pytest.approx(23_842.0)
    assert r.etape("F_t").valeur == pytest.approx(13.9725)
    # T_r = 1,0 × 13,9725 MPa × 23 842 mm² = 333 132,3 N
    assert r.etape("T_r").valeur == pytest.approx(333_132.345)
    assert r.verification is None


def test_coefficients():
    # Chaque coefficient multiplie la résistance une seule fois
    # 53 556,075 N × 0,88 × 0,75 × 1,2 = 42 416,4 N ; 333 132,345 N × 0,84 × 0,75 × 1,1 = 230 860,7 N
    assert _cisaillement(K_Sv=0.88, K_T=0.75, K_Zv=1.2).etape("V_r").valeur == pytest.approx(42_416.4, abs=0.1)
    assert _traction(K_St=0.84, K_T=0.75, K_Zt=1.1).etape("T_r").valeur == pytest.approx(230_860.7, abs=0.1)


def test_une_face_exposee_10_min():
    # Dessous seulement, aucun coin exposé : x_c,0 = 0,65 × 10 = 6,5 mm ; x_t = 10 / 20 × 7 = 3,5 mm
    # hauteur = 292 - 10 = 282 mm ; A_n = 241 × 282 = 67 962 mm²
    v = b6.verifier_cisaillement_au_feu(241.0, 292.0, 1.5, 10, 0, 1)
    assert v.etape("x_{c,0}").valeur == pytest.approx(6.5)
    assert v.etape("V_r").valeur == pytest.approx(117_234.45)  # 2,5875 × 2 × 67 962 / 3
    t = b6.verifier_traction_au_feu(241.0, 292.0, 8.1, 10, 0, 1)
    assert t.etape("T_r").valeur == pytest.approx(949_599.045)  # 13,9725 × 67 962


@pytest.mark.parametrize("calcul, symbole", [(_cisaillement, "V_r"), (_traction, "T_r")])
def test_B_7(calcul, symbole):
    resistance = calcul().etape(symbole).valeur / 1000  # kN
    moitie = calcul(charge=resistance / 2)
    assert moitie.verification.article == "B.7"
    assert moitie.verification.ratio == pytest.approx(0.5)
    assert moitie.verification.respecte
    # À égalité, le degré n'est pas attribué (« supérieure »)
    assert not calcul(charge=resistance).verification.respecte
    assert not calcul(charge=resistance + 1).verification.respecte


@pytest.mark.parametrize("verifier", [b6.verifier_cisaillement_au_feu, b6.verifier_traction_au_feu])
def test_refus(verifier):
    with pytest.raises(ValueError, match="Aucune face"):
        verifier(241.0, 292.0, 1.5, 60, 0, 0)
    # 180 mm - 110 mm = 70 mm exactement : permis ; 179 mm : 69 mm, refusé (note du tableau B.2)
    verifier(180.0, 292.0, 1.5, 60, 2, 2)
    with pytest.raises(ValueError, match="70 mm"):
        verifier(179.0, 292.0, 1.5, 60, 2, 2)


def test_traction_msr_de_moins_de_64_mm():
    # Tableau 6.8 : hauteur de la section d'origine ; 64 mm permis, 63 mm refusé
    b6.verifier_traction_au_feu(38.0, 64.0, 11.0, 10, 0, 1, categorie="MSR")
    with pytest.raises(ValueError, match="6.8"):
        b6.verifier_traction_au_feu(38.0, 63.0, 11.0, 10, 0, 1, categorie="MSR")


def test_dans_le_catalogue():
    identifiants = {calcul.identifiant for calcul in calculs("csa_o86_19")}
    assert {"B.6.3-cisaillement", "B.6.3-traction"} <= identifiants
