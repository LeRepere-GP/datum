"""
Tests de 6.5.6 Résistance à la compression perpendiculaire au fil.

Cas calculé à la main : 2x6 S-P-F n° 1/n° 2 sec (f_cp = 5,3 MPa), b = 38 mm, d = 140 mm.
"""

import pytest

from moteur.commun import registre
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances import (
    art_6_5_6_resistance_a_la_compression_perpendiculaire_au_fil as art,
)


def test_F_cp():
    assert art.F_cp(5.3) == 5.3  # MPa
    assert art.F_cp(5.3, K_Scp=0.67, K_T=0.85) == pytest.approx(3.01835)  # 5,3 MPa x 0,67 x 0,85


# largeur (mm), hauteur (mm), K_Zcp attendu (ex. 140 mm / 89 mm = 1,573 -> 1 + 0,15 x 0,573)
@pytest.mark.parametrize(
    "largeur, hauteur, attendu",
    [(38, 140, 1.0), (89, 89, 1.0), (140, 89, 1.08596), (133.5, 89, 1.075), (178, 89, 1.15),
     (286, 38, 1.15)],
)
def test_K_Zcp(largeur, hauteur, attendu):
    assert art.K_Zcp(largeur, hauteur) == pytest.approx(attendu, rel=1e-5)


@pytest.mark.parametrize(
    "L_b, attendu",
    [(150, 1.0), (200, 1.0), (100, 1.09525), (89, 1.10702), (38, 1.25066), (25, 1.381),
     (12.5, 1.75), (5, 1.75)],  # L_b en mm ; (L_b + 9,525 mm) / L_b, plafonnée à 1,75
)
def test_K_B(L_b, attendu):
    assert art.K_B(L_b, True, True) == pytest.approx(attendu, rel=1e-5)


def test_K_B_conditions():
    assert art.K_B(38) == 1  # L_b = 38 mm
    assert art.K_B(38, loin_de_l_extremite=True) == 1  # condition b) manquante
    assert art.K_B(38, hors_fortes_contraintes_de_flexion=True) == 1  # condition a) manquante


def test_A_b_prime():
    assert art.A_b_prime(38, 89, 140) == pytest.approx(4351)  # 38 mm x 114,5 mm = 4351 mm²
    assert art.A_b_prime(38, 140, 89) == pytest.approx(4351)  # ordre indifférent
    assert art.A_b_prime(38, 38, 140) == pytest.approx(2166)  # limité à 1,5 x 38 mm x 38 mm = 2166 mm²


def test_Q_r_et_Q_r_prime():
    assert art.Q_r(5.3, 38 * 89) == pytest.approx(14339.68)  # 0,8 x 5,3 MPa x 3382 mm² = 14 339,68 N
    assert art.Q_r(5.3, 38 * 89, K_B=1.10702) == pytest.approx(15874.4, rel=1e-5)  # N
    # (2/3) x 0,8 x 5,3 MPa x 4351 mm² = 12 298,83 N
    assert art.Q_r_prime(5.3, 4351) == pytest.approx(12298.83, rel=1e-5)


@pytest.mark.parametrize(
    "fonction, args",
    [(art.K_Zcp, (0, 89)), (art.K_B, (0,)), (art.A_b_prime, (38, 0, 89))],
)
def test_valeurs_invalides(fonction, args):
    with pytest.raises(ValueError):
        fonction(*args)


def test_verification_appui():
    r = art.verifier_compression_perpendiculaire_au_fil(38, 140, 89, 5.3, R_f=10.0)
    assert r.etape("Q_r").valeur == pytest.approx(14339.68)
    assert r.verification.message() == "État limite respecté : 69.74%"  # 10 kN / 14,34 kN


def test_verification_appui_avec_K_B():
    r = art.verifier_compression_perpendiculaire_au_fil(38, 140, 89, 5.3, loin_de_l_extremite=True,
                                                        hors_fortes_contraintes_de_flexion=True)
    assert r.etape("Q_r").valeur == pytest.approx(15874.4, rel=1e-5)


def test_verification_largeur_d_appui_plus_petite():
    # Plaque de 20 mm sous un élément de 76 mm (2 plis) : A_b = 20 mm x 89 mm = 1780 mm²,
    # K_Zcp selon 76 mm / 140 mm < 1 -> 1,00
    r = art.verifier_compression_perpendiculaire_au_fil(20, 140, 89, 5.3, largeur_element=76)
    assert r.etape("Q_r").valeur == pytest.approx(7547.2)  # 0,8 x 5,3 MPa x 1780 mm² = 7547,2 N


def test_verification_pres_d_un_appui():
    r = art.verifier_compression_perpendiculaire_pres_d_un_appui(
        38, 140, 89, 140, 5.3,
        appui_loin_de_l_extremite=True, appui_hors_fortes_contraintes_de_flexion=True,
        charge_loin_de_l_extremite=True, charge_hors_fortes_contraintes_de_flexion=True, P_f=5.0,
    )
    # L_b1 = 89 mm (appui), L_b2 = 140 mm (charge) :
    # A'_b = min(38 mm x (89 mm + 140 mm) / 2 = 4351 mm² ; 1.5 x 38 mm x 89 mm = 5073 mm²) = 4351 mm²
    # Longueur d'appui moyenne = 4351 mm² / 38 mm = 114.5 mm
    # K_B = (114.5 mm + 9.525 mm) / 114.5 mm = 1.083188 (conditions de L_b1, l'appui : remplies)
    # Q'_r = 2/3 x 0.8 x 5.3 MPa x 4351 mm² x 1.083188 x 1.00 = 12 298.8 N x 1.083188 = 13 321.9 N
    assert r.etape("A'_b").valeur == pytest.approx(4351)
    assert r.etape("K_B").valeur == pytest.approx(124.025 / 114.5)  # (114.5 mm + 9.525 mm) / 114.5 mm
    assert r.etape("Q'_r").valeur == pytest.approx(2 / 3 * 0.8 * 5.3 * 4351 * 124.025 / 114.5)
    assert r.etape("Q'_r").valeur == pytest.approx(13321.9, abs=0.1)
    assert r.verification.respecte  # 5 kN < 13.3 kN (avant : 13.1 kN avec le plus petit des deux K_B)


def _K_B_pres_d_un_appui(L_b_appui, L_b_charge, appui_rempli, charge_rempli):
    """K_B de Q'_r pour une pièce de 38 x 140 mm, f_cp = 5.3 MPa ; conditions a) et b) par surface."""
    r = art.verifier_compression_perpendiculaire_pres_d_un_appui(
        38, 140, L_b_appui, L_b_charge, 5.3,  # mm, mm, mm, mm, MPa
        appui_loin_de_l_extremite=appui_rempli, appui_hors_fortes_contraintes_de_flexion=appui_rempli,
        charge_loin_de_l_extremite=charge_rempli, charge_hors_fortes_contraintes_de_flexion=charge_rempli,
    )
    return r.etape("K_B").valeur


def test_K_B_pres_d_un_appui_conditions_de_L_b1():
    # Décision (2), PR #160 : les conditions a) et b) de 6.5.6.5 sont celles de la surface de L_b1
    # (la plus petite longueur d'appui), peu importe celles de l'autre surface.
    # Charge de 38 mm (L_b1), appui de 89 mm (L_b2) :
    # A'_b = min(38 mm x (38 mm + 89 mm) / 2 = 2413 mm² ; 1.5 x 38 mm x 38 mm = 2166 mm²) = 2166 mm² ;
    # longueur d'appui moyenne = 2166 mm² / 38 mm = 57 mm
    K_B_57_mm = (57 + 9.525) / 57  # (57 mm + 9.525 mm) / 57 mm = 1.166930
    assert _K_B_pres_d_un_appui(89, 38, appui_rempli=False, charge_rempli=True) == pytest.approx(K_B_57_mm)
    assert _K_B_pres_d_un_appui(89, 38, appui_rempli=True, charge_rempli=False) == 1.0
    # Appui de 38 mm (L_b1), charge de 89 mm (L_b2) : ce sont les conditions de l'appui qui comptent
    assert _K_B_pres_d_un_appui(38, 89, appui_rempli=True, charge_rempli=False) == pytest.approx(K_B_57_mm)
    assert _K_B_pres_d_un_appui(38, 89, appui_rempli=False, charge_rempli=True) == 1.0
    # Longueurs égales : L_b1 est la charge (sur le dessus, figure 6.2)
    assert _K_B_pres_d_un_appui(89, 89, appui_rempli=False, charge_rempli=True) == pytest.approx(98.525 / 89)  # (89 mm + 9.525 mm) / 89 mm
    assert _K_B_pres_d_un_appui(89, 89, appui_rempli=True, charge_rempli=False) == 1.0


def test_K_B_pres_d_un_appui_longueur_moyenne_de_150_mm_ou_plus():
    # Charge de 140 mm et appui de 200 mm :
    # A'_b / b = min((140 mm + 200 mm) / 2 = 170 mm ; 1.5 x 140 mm = 210 mm) = 170 mm
    # 170 mm >= 150 mm, donc K_B = 1.00 (tableau 6.16), même si K_B(140 mm) dépasserait 1.00
    assert _K_B_pres_d_un_appui(200, 140, appui_rempli=True, charge_rempli=True) == 1.0
    # Charge de 140 mm et appui de 150 mm : moyenne de (140 mm + 150 mm) / 2 = 145 mm < 150 mm
    # -> K_B = (145 mm + 9.525 mm) / 145 mm = 1.065690
    assert _K_B_pres_d_un_appui(150, 140, appui_rempli=True, charge_rempli=True) == pytest.approx(154.525 / 145)


def test_longueur_d_appui_moyenne_dans_la_trace():
    r = art.verifier_compression_perpendiculaire_pres_d_un_appui(b=38, d=184, L_b_appui=89, L_b_charge=38,
                                                                 f_cp=5.3)  # mm ; MPa
    etape = next(e for e in r.etapes if e.description == "Longueur d'appui moyenne")
    assert etape.symbole == ""  # pas de symbole dans la norme (CLAUDE.md, PR #87)
    assert etape.valeur == pytest.approx(57)  # 2166 mm² / 38 mm = 57 mm
    assert etape.unite == "mm"


def _etape_K_B_de_Q_r(L_b, conditions):
    """Étape K_B de Q_r (6.5.6.2) pour 38 x 140 mm, f_cp = 5.3 MPa ; conditions a) et b) remplies ou non."""
    r = art.verifier_compression_perpendiculaire_au_fil(
        38, 140, L_b, 5.3,  # mm, mm, mm, MPa
        loin_de_l_extremite=conditions, hors_fortes_contraintes_de_flexion=conditions,
    )
    return r.etape("K_B")


def test_trace_K_B_conditions_non_remplies():
    # Revue de la PR #162 : la trace ne montre plus (L + 9.525 mm) / L quand K_B = 1.00
    etape = _etape_K_B_de_Q_r(89, conditions=False)  # mm
    assert etape.valeur == 1.0
    assert "non remplies" in etape.formule
    assert "9.525" not in etape.formule and etape.substitution == "1.00"


def test_trace_K_B_longueur_de_150_mm_ou_plus():
    # Note du tableau 6.16 : K_B = 1.00 lorsque L_b >= 150 mm (150 mm exactement compris)
    etape = _etape_K_B_de_Q_r(150, conditions=True)  # mm
    assert etape.valeur == 1.0
    assert r"\geq 150" in etape.formule and etape.substitution == r"150 \geq 150"
    assert "9.525" not in etape.formule


def test_trace_K_B_formule_de_la_note_du_tableau_6_16():
    # L_b = 89 mm : K_B = min((89 mm + 9.525 mm) / 89 mm ; 1.75) = 1.107022
    etape = _etape_K_B_de_Q_r(89, conditions=True)  # mm
    assert etape.valeur == pytest.approx(98.525 / 89)
    assert etape.substitution == r"\min((89 + 9.525) / 89 \, ; \, 1.75)"
    # L_b = 10 mm : (10 mm + 9.525 mm) / 10 mm = 1.9525 > 1.75 -> K_B = 1.75 ; le min() le montre
    assert _etape_K_B_de_Q_r(10, conditions=True).valeur == 1.75


def test_trace_K_B_de_Q_r_prime_garde_les_decimales_de_la_longueur_moyenne():
    # Longueur d'appui moyenne = 4351 mm² / 38 mm = 114.5 mm : affichée « 114.5 », pas « 114 »
    r = art.verifier_compression_perpendiculaire_pres_d_un_appui(
        38, 140, 89, 140, 5.3,  # mm, mm, mm, mm, MPa
        appui_loin_de_l_extremite=True, appui_hors_fortes_contraintes_de_flexion=True,
    )
    assert r.etape("K_B").substitution == r"\min((114.5 + 9.525) / 114.5 \, ; \, 1.75)"


def test_note_des_conditions_de_L_b2_ignorees():
    # Revue de la PR #162 : la trace dit que seules les conditions de la surface de L_b1 comptent
    r = art.verifier_compression_perpendiculaire_pres_d_un_appui(38, 140, 89, 38, 5.3)  # mm ; MPa
    assert any("L_b1 (charge" in note and "L_b2 (appui)" in note for note in r.notes)


def test_registre():
    # Ordre de la norme (les autres articles peuvent s'intercaler selon les modules importés)
    identifiants = [c.identifiant for c in registre.calculs("csa_o86_19")]
    assert identifiants.index("6.5.5") < identifiants.index("6.5.6.2") < identifiants.index("6.5.6.3")


def test_sources_des_donnees():
    # Références à la norme dans les données, pour la note de calcul (PR #55)
    r = art.verifier_compression_perpendiculaire_au_fil(
        38, 140, 89, 5.3, largeur_element=38, source_resistances="Tableau 6.4"
    )
    sources = {d.symbole: d.source for d in r.donnees}
    assert sources["f_{cp}"] == "Tableau 6.4"
    assert sources["K_D"] == "Tableau 5.1"
    assert sources["K_{Scp}"] == "Tableau 6.10"
    assert sources["K_T"] == "Tableau 6.11"
    # 0.8 x 5.3 MPa x (38 mm x 89 mm = 3382 mm²) x K_B 1.00 x K_Zcp 1.00 = 14 339.68 N
    assert r.etape("Q_r").valeur == pytest.approx(14339.68)


def test_a_b_prime_montre_la_limite_de_6_5_6_3_2():
    """La substitution de A'_b montre les deux termes du min : la limite 1.5 b L_b1 peut gouverner."""
    r = art.verifier_compression_perpendiculaire_pres_d_un_appui(
        b=38, d=184, L_b_appui=89, L_b_charge=38, f_cp=5.3  # mm ; MPa
    )
    etape = r.etape("A'_b")
    # 38 mm x (38 mm + 89 mm) / 2 = 2413 mm² ; 1.5 x 38 mm x 38 mm = 2166 mm² -> 2166 mm²
    assert r"1.5 \times 38.0 \times 38.0" in etape.substitution
    assert r"(38.0 + 89.0) / 2" in etape.substitution
    assert etape.valeur == 2166


def test_exemple_2_du_manuel_cwc_lisse_basse_Q_r_prime():
    # Manuel de calcul des charpentes en bois 2021 (CWC), vol. 1, p. 340, exemple 2 : lisse basse
    # Douglas-mélèze 38 x 140 mm posée à plat, montant de 38 x 140 mm au milieu du mur, lisse appuyée
    # sur toute sa face inférieure. Manuel : Q'_r = 2/3 x 0.784 kN/mm x 1.17 x 1.15 x 57 mm = 40.1 kN.
    #   L_b1 = 38 mm (montant, conditions a) et b) remplies) ; L_b2 = toute la lisse (ici 3000 mm,
    #   sans condition remplie, car elle touche les extrémités)
    #   A'_b = min(140 mm x (38 mm + 3000 mm) / 2 = 212 660 mm² ; 1.5 x 140 mm x 38 mm = 7980 mm²) = 7980 mm²
    #   Longueur d'appui moyenne = 7980 mm² / 140 mm = 57 mm ; K_B = (57 mm + 9.525 mm) / 57 mm = 1.166930
    #   K_Zcp = 1.15 (140 mm / 38 mm = 3.68 >= 2.0, tableau 6.15)
    #   Q'_r = 2/3 x 0.8 x 7.0 MPa x 7980 mm² x 1.166930 x 1.15 = 39 986 N = 40.0 kN
    # Le manuel arrondit K_B à 1.17 (40.1 kN) ; avec K_B = 1.166930, Q'_r = 40.0 kN (écart de 0.3 %).
    r = art.verifier_compression_perpendiculaire_pres_d_un_appui(
        b=140, d=38, L_b_appui=3000, L_b_charge=38, f_cp=7.0,  # mm ; MPa
        charge_loin_de_l_extremite=True, charge_hors_fortes_contraintes_de_flexion=True,
    )
    assert r.etape("A'_b").valeur == pytest.approx(7980)
    assert r.etape("K_B").valeur == pytest.approx(66.525 / 57)
    Q_r_prime = r.etape("Q'_r").valeur  # N
    assert Q_r_prime == pytest.approx(2 / 3 * 0.8 * 7.0 * 7980 * (66.525 / 57) * 1.15)
    # Avec le K_B arrondi du manuel (1.17), on retrouve ses 40.1 kN
    assert Q_r_prime / 1000 * 1.17 / (66.525 / 57) == pytest.approx(40.1, abs=0.05)


def test_nombre_de_plis_dans_les_donnees_seulement_s_il_y_en_a_plusieurs():
    # plis sert à la note et à la figure seulement : la donnée « Nombre de plis » (sans symbole) n'est
    # ajoutée que pour 2 plis ou plus, et le calcul ne change pas (largeur_element = largeur totale).
    def nombre_de_plis(r):
        return [d.valeur for d in r.donnees if d.description == "Nombre de plis"]

    seul = art.verifier_compression_perpendiculaire_au_fil(114, 140, 89, 5.3, largeur_element=114)
    trois = art.verifier_compression_perpendiculaire_au_fil(114, 140, 89, 5.3, largeur_element=114, plis=3)
    assert nombre_de_plis(seul) == []
    assert nombre_de_plis(trois) == [3]
    assert trois.etape("Q_r").valeur == pytest.approx(seul.etape("Q_r").valeur)
    pres_seul = art.verifier_compression_perpendiculaire_pres_d_un_appui(114, 140, 89, 38, 5.3)
    pres_trois = art.verifier_compression_perpendiculaire_pres_d_un_appui(114, 140, 89, 38, 5.3, plis=3)
    assert nombre_de_plis(pres_seul) == []
    assert nombre_de_plis(pres_trois) == [3]
    assert pres_trois.etape("Q'_r").valeur == pytest.approx(pres_seul.etape("Q'_r").valeur)


@pytest.mark.parametrize("b, L_b1, L_b2", [(0, 89, 140), (38, 0, 140), (38, 89, 0)])  # mm
def test_A_b_prime_dimension_nulle(b, L_b1, L_b2):
    with pytest.raises(ValueError, match="6.5.6.3.2"):
        art.A_b_prime(b, L_b1, L_b2)


@pytest.mark.parametrize("largeur, hauteur", [(0, 89), (89, 0)])  # mm
def test_K_Zcp_dimension_nulle(largeur, hauteur):
    with pytest.raises(ValueError, match="6.5.6.4"):
        art.K_Zcp(largeur, hauteur)
