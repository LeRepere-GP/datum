"""
Tests de B.6.3 (compression parallèle au fil de la section effective, annexe B, CSA O86:19, p. 347 à 351).

Valeurs attendues calculées à la main à partir de la norme, pas recopiées de la sortie du code.
Poteau des tests : sapin de Douglas-mélèze n° 1 (tableau 6.7, p. 55), f_c = 12,2 MPa et E = 10 500 MPa.
"""

import pytest

from moteur.commun.registre import calculs
from moteur.normes.csa_o86_19.annexe_B_resistance_au_feu_des_elements_en_bois_de_grande_section_transversale import (  # noqa: E501
    art_B_6_resistance_de_la_section_effective as b6,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances import (
    art_6_5_5_resistance_a_la_compression_parallele_au_fil as art_6_5_5,
)


def _poteau_quatre_faces(charge=None, L_selon_b=2000.0, **kwargs):
    """241 × 292 mm, L = 4 000 mm, appui latéral à mi-hauteur selon b, 60 min, quatre faces exposées."""
    return b6.verifier_compression_au_feu(
        241.0, 292.0, 4000.0, L_selon_b, 4000.0, 12.2, 10500.0, 60, 2, 2,
        compression_due_aux_charges_specifiees=charge, **kwargs,
    )


def test_P_r_phi_par_defaut_inchange():
    # 6.5.5.2.4 : phi = 0,8 ; 0,8 × 10 MPa × 1 000 mm² = 8 000 N. B.3.2 : phi = 1,0 ; 10 000 N
    assert art_6_5_5.P_r(10.0, 1000.0, 1.0, 1.0) == pytest.approx(8000.0)
    assert art_6_5_5.P_r(10.0, 1000.0, 1.0, 1.0, phi=1.0) == pytest.approx(10000.0)


def test_poteau_quatre_faces_60_min():
    r = _poteau_quatre_faces()
    # x_c,n = 0,80 mm/min × 60 min = 48 mm ; x_t = 7 mm : 55 mm par face exposée
    # largeur = 241 - 110 = 131 mm ; hauteur = 292 - 110 = 182 mm ; A = 23 842 mm²
    assert r.etape("A").valeur == pytest.approx(23_842.0)
    assert r.etape("A").grandeur == "aire"  # affichée aussi en po² dans la note de calcul
    # F_c = 12,2 MPa × 1,5 × (1,15 × 1,0 × 1 × 1) = 21,045 MPa
    assert r.etape("F_c").valeur == pytest.approx(21.045)
    # Selon b : C_C = 2 000 / 131 = 15,267 ; K_Zc = 6,3 × (241 × 4 000)^-0,13 = 1,0505 (section d'origine)
    assert r.etape("C_{C(b)}").valeur == pytest.approx(15.2672, abs=1e-4)
    assert r.etape("K_{Zc(b)}").valeur == pytest.approx(1.0505, abs=1e-4)
    # K_C = [1 + 21,045 × K_Zc × 15,267³ / (35 × 10 500)]^-1, avec E moyen
    assert r.etape("K_{C(b)}").valeur == pytest.approx(0.8237, abs=1e-4)
    assert r.etape("P_{r(b)}").valeur == pytest.approx(434_164.7, rel=1e-5)
    # Selon d : C_C = 4 000 / 182 = 21,978
    assert r.etape("C_{C(d)}").valeur == pytest.approx(21.9780, abs=1e-4)
    assert r.etape("K_{Zc(d)}").valeur == pytest.approx(1.0246, abs=1e-4)
    assert r.etape("P_{r(d)}").valeur == pytest.approx(316_787.6, rel=1e-5)
    # 6.5.5.2.1 : la plus petite des deux
    assert r.etape("P_r").valeur == pytest.approx(316_787.6, rel=1e-5)
    assert r.verification is None


def test_K_SE_et_K_T_restent_dans_K_C():
    # Décision de Gabriel (issue #30) : K_SE = 0,90 reste dans K_C ; F_c = 21,045 MPa × 0,91 = 19,151 MPa
    r = _poteau_quatre_faces(K_Sc=0.91, K_SE=0.9)
    assert r.etape("F_c").valeur == pytest.approx(19.15095)
    assert r.etape("P_{r(d)}").valeur == pytest.approx(287_052.5, rel=1e-5)
    # K_T = 0,75 est au numérateur (dans F_c) et au dénominateur de K_C : K_C ne change pas
    sans, avec = _poteau_quatre_faces(), _poteau_quatre_faces(K_T=0.75)
    assert avec.etape("K_{C(d)}").valeur == pytest.approx(sans.etape("K_{C(d)}").valeur)
    assert avec.etape("P_r").valeur == pytest.approx(0.75 * sans.etape("P_r").valeur)


def test_une_face_exposee_x_c_0():
    # Une face latérale, 30 min, aucun coin exposé : x_c,0 = 0,65 × 30 = 19,5 mm ; largeur = 241 - 26,5 = 214,5 mm
    r = b6.verifier_compression_au_feu(241.0, 292.0, 4000.0, 4000.0, 4000.0, 12.2, 10500.0, 30, 1, 0)
    assert r.etape("x_{c,0}").valeur == pytest.approx(19.5)
    # A = 214,5 mm × 292 mm = 62 634 mm² ; C_C(b) = 4 000 / 214,5 = 18,648 gouverne
    assert r.etape("A").valeur == pytest.approx(62_634.0)
    assert r.etape("P_r").valeur == pytest.approx(996_131.7, rel=1e-5)


def _notes_d_excentricite(r):
    return [note for note in r.notes if "le centre de la section effective se déplace" in note]


def test_note_d_excentricite():
    # Une face latérale, 30 min : perte de 0.65 mm/min x 30 min + 7 mm = 26.5 mm ; centre déplacé de 13.25 mm
    poteau = (241.0, 292.0, 4000.0, 4000.0, 4000.0, 12.2, 10500.0, 30)
    (note,) = _notes_d_excentricite(b6.verifier_compression_au_feu(*poteau, 1, 0))
    assert "selon b" in note
    # Trois faces, coin exposé : perte de 0.80 mm/min x 30 min + 7 mm = 31 mm ; centre déplacé de 15.5 mm selon d
    (note,) = _notes_d_excentricite(b6.verifier_compression_au_feu(*poteau, 2, 1))
    assert "selon d" in note and "15.5 mm" in note
    # Quatre faces : perte égale de chaque côté, aucune note
    assert _notes_d_excentricite(b6.verifier_compression_au_feu(*poteau, 2, 2)) == []
    # Même règle en traction
    (note,) = _notes_d_excentricite(b6.verifier_traction_au_feu(241.0, 292.0, 8.1, 30, 2, 1))
    assert "selon d" in note and "15.5 mm" in note
    assert _notes_d_excentricite(b6.verifier_traction_au_feu(241.0, 292.0, 8.1, 30, 2, 2)) == []


def test_note_B_3_7_appui_intermediaire():
    assert any("B.3.7" in note for note in _poteau_quatre_faces().notes)
    assert not any("B.3.7" in note for note in _poteau_quatre_faces(L_selon_b=4000.0).notes)


def test_B_7():
    p_r = 316_787.6 / 1000  # kN
    attribue = _poteau_quatre_faces(charge=200.0)
    assert attribue.verification.article == "B.7"
    assert attribue.verification.ratio == pytest.approx(200.0 / p_r, rel=1e-5)
    assert attribue.verification.respecte
    # À égalité, le degré n'est pas attribué (« supérieure à »)
    exacte = _poteau_quatre_faces().etape("P_r").valeur / 1000
    assert not _poteau_quatre_faces(charge=exacte).verification.respecte
    assert not _poteau_quatre_faces(charge=p_r + 1).verification.respecte


def test_limite_C_C_sur_la_section_effective():
    # 191 mm - 110 mm = 81 mm : 50 × 81 mm = 4 050 mm. À 4 050 mm, C_C = 50 est permis ; à 4 060 mm, refusé,
    # même si la section d'origine a C_C = 4 060 / 191 = 21,3.
    def poteau(L):
        return b6.verifier_compression_au_feu(191.0, 191.0, L, L, L, 12.2, 10500.0, 60, 2, 2)

    assert poteau(4050.0).etape("C_{C(b)}").valeur == pytest.approx(50.0)
    with pytest.raises(ValueError, match="50"):
        poteau(4060.0)


def test_refus():
    with pytest.raises(ValueError, match="Aucune face"):
        b6.verifier_compression_au_feu(241.0, 292.0, 4000.0, 4000.0, 4000.0, 12.2, 10500.0, 60, 0, 0)
    # 140 mm - 110 mm = 30 mm < 70 mm entre deux faces exposées (note du tableau B.2)
    with pytest.raises(ValueError, match="70 mm"):
        b6.verifier_compression_au_feu(140.0, 292.0, 1000.0, 1000.0, 1000.0, 12.2, 10500.0, 60, 2, 2)


def test_dans_le_catalogue():
    assert "B.6.3-compression" in {calcul.identifiant for calcul in calculs("csa_o86_19")}
