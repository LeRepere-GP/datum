"""Tests de 6.5.7 Résistance à la compression oblique par rapport au fil (CSA O86:19, p. 73)."""

import pytest

from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances.art_6_5_7_resistance_a_la_compression_oblique_par_rapport_au_fil import (  # noqa: E501
    N_r,
)

# Valeurs calculées à la main avec P_r = 100 000 N et Q_r = 20 000 N
P_R = 100_000  # N
Q_R = 20_000  # N


def test_N_r_charge_parallele_au_fil():
    # θ = 0° : sin²θ = 0, cos²θ = 1 -> N_r = P_r Q_r / Q_r = P_r = 100 000 N
    assert N_r(P_R, Q_R, 0) == pytest.approx(100_000)


def test_N_r_charge_perpendiculaire_au_fil():
    # θ = 90° : sin²θ = 1, cos²θ = 0 -> N_r = P_r Q_r / P_r = Q_r = 20 000 N
    assert N_r(P_R, Q_R, 90) == pytest.approx(20_000)


@pytest.mark.parametrize(
    "theta, attendu",
    [
        # θ = 30° : sin²θ = 0.25, cos²θ = 0.75
        # 100 000 N x 20 000 N / (100 000 N x 0.25 + 20 000 N x 0.75) = 2e9 N² / 40 000 N = 50 000 N
        (30, 50_000),
        # θ = 45° : sin²θ = cos²θ = 0.5
        # 2e9 N² / (50 000 N + 10 000 N) = 33 333.33 N
        (45, 33_333.333),
        # θ = 60° : sin²θ = 0.75, cos²θ = 0.25
        # 2e9 N² / (75 000 N + 5 000 N) = 25 000 N
        (60, 25_000),
    ],
)
def test_N_r_angles_intermediaires(theta, attendu):
    assert N_r(P_R, Q_R, theta) == pytest.approx(attendu)


def test_N_r_cas_deplace_de_l_ancien_module():
    # Cas déplacé de l'ancien sawn_lumber._tests() (comp_angle, retirée à l'étape 7).
    # P_r = 10 000 N, Q_r = 1000 N, θ = 10° : sin²θ = 0.030154, cos²θ = 0.969846
    # N_r = 10 000 N x 1000 N / (10 000 N x 0.030154 + 1000 N x 0.969846)
    #     = 1e7 N² / (301.54 N + 969.85 N) = 1e7 N² / 1271.38 N = 7865.45 N
    assert N_r(10_000, 1000, 10) == pytest.approx(7865.45, rel=1e-6)


def test_N_r_resistances_egales():
    # P_r = Q_r = 10 000 N : sin²θ + cos²θ = 1 -> N_r = 10 000 N, peu importe θ
    for theta in (0, 17, 45, 72.5, 90):
        assert N_r(10_000, 10_000, theta) == pytest.approx(10_000)


def test_N_r_decroit_de_P_r_a_Q_r():
    # Avec P_r > Q_r, N_r diminue quand θ augmente, de P_r (0°) à Q_r (90°)
    valeurs = [N_r(P_R, Q_R, theta) for theta in range(0, 91, 5)]
    assert all(a > b for a, b in zip(valeurs, valeurs[1:]))


@pytest.mark.parametrize("theta", [-1, 90.5, 180])
def test_N_r_angle_hors_limites(theta):
    with pytest.raises(ValueError):
        N_r(P_R, Q_R, theta)


@pytest.mark.parametrize("P_r, Q_r", [(0, Q_R), (P_R, 0), (-100_000, Q_R), (P_R, -20_000)])
def test_N_r_resistances_non_positives(P_r, Q_r):
    with pytest.raises(ValueError):
        N_r(P_r, Q_r, 45)


# ---------------------------------------------------------------------------------------------------
# Vérification d'un embrèvement (issue #122) : verifier_compression_oblique_embrevement()
# Modèle de l'utilisateur : P_r sur b × profondeur totale de l'entaille (K_C = 1.00), Q_r sur
# A_b = b L_b, θ = angle entre les pièces, charge axiale de la pièce secondaire au complet.
# Valeurs attendues calculées à la main (calculatrice), pas recopiées de la sortie du code.
# ---------------------------------------------------------------------------------------------------
from moteur.commun.figures import figure  # noqa: E402
from moteur.commun.registre import calculs  # noqa: E402
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances.art_6_5_7_resistance_a_la_compression_oblique_par_rapport_au_fil import (  # noqa: E402,E501
    NOTE_DES_PLIS,
    verifier_compression_oblique_embrevement,
)

# Cas typique : entrait 140 × 241 mm de 6000 mm, entaille de 50 mm de profondeur, L_b = 333 mm,
# arbalétrier à θ = 35°, D. Fir-L n° 1 (f_c = 19.0 MPa, f_cp = 7.0 MPa), coefficients = 1.00
CAS = dict(b=140, d=241, L=6000, profondeur_de_l_entaille=50, L_b=333, theta=35, f_c=19.0, f_cp=7.0)


def _valeur(resultat, symbole):
    return resultat.etape(symbole).valeur


def test_embrevement_cas_typique():
    r = verifier_compression_oblique_embrevement(**CAS)
    # F_c = 19.0 MPa x 1.00 = 19.0 MPa
    assert _valeur(r, "F_c") == pytest.approx(19.0)
    # K_Zc avec la plus grande dimension (d = 241 mm) : 6.3 x (241 mm x 6000 mm)^-0.13
    # = 6.3 x 1 446 000^-0.13 = 6.3 x 0.158190 = 0.99659
    assert _valeur(r, "K_{Zc}") == pytest.approx(0.99659, rel=1e-5)
    # A = 140 mm x 50 mm = 7000 mm²
    assert _valeur(r, "A") == pytest.approx(7000)
    # P_r = 0.8 x 19.0 MPa x 7000 mm² x 0.99659 x 1.00 = 106 038 N
    assert _valeur(r, "P_r") == pytest.approx(106_038, rel=1e-5)
    # F_cp = 7.0 MPa ; L_b = 333 mm >= 150 mm -> K_B = 1.00 ; 140 mm / 241 mm = 0.58 <= 1 -> K_Zcp = 1.00
    assert _valeur(r, "F_{cp}") == pytest.approx(7.0)
    assert _valeur(r, "K_B") == pytest.approx(1.0)
    assert _valeur(r, "K_{Zcp}") == pytest.approx(1.0)
    # A_b = 140 mm x 333 mm = 46 620 mm² ; Q_r = 0.8 x 7.0 MPa x 46 620 mm² = 261 072 N
    assert _valeur(r, "A_b") == pytest.approx(46_620)
    assert _valeur(r, "Q_r") == pytest.approx(261_072)
    # sin²35° = 0.328990, cos²35° = 0.671010
    # N_r = 106 038 N x 261 072 N / (106 038 N x 0.328990 + 261 072 N x 0.671010)
    #     = 2.768356e10 N² / (34 885 N + 175 182 N) = 2.768356e10 N² / 210 067 N = 131 784 N
    assert _valeur(r, "N_r") == pytest.approx(131_784, rel=1e-5)
    # Sans charge, pas de vérification ; les notes (modèle et vérifications hors 6.5.7) sont là
    assert r.verification is None
    assert len(r.notes) == 3


def test_embrevement_verification_respectee_et_depassee():
    # 60 kN / 131.784 kN = 45.53 %
    r = verifier_compression_oblique_embrevement(**CAS, charge_axiale=60)
    assert r.verification.ratio == pytest.approx(0.45529, rel=1e-4)
    assert r.verification.respecte
    assert r.verification.symbole_resistance == "N_r"
    # Charge axiale de la pièce secondaire = P_f (3.2 ; décision de l'utilisateur, 11 déc. 2026)
    assert r.verification.symbole_charge == "P_f"
    # 140 kN > 131.784 kN : dépassé
    assert not verifier_compression_oblique_embrevement(**CAS, charge_axiale=140).verification.respecte


def test_embrevement_ratio_egal_a_1():
    # Charge exactement égale à N_r : état limite respecté (5.1.2, charge <= résistance)
    n_r = _valeur(verifier_compression_oblique_embrevement(**CAS), "N_r")
    r = verifier_compression_oblique_embrevement(**CAS, charge_axiale=n_r / 1000)
    assert r.verification.ratio == pytest.approx(1.0)
    assert r.verification.respecte


def test_embrevement_theta_90_donne_Q_r():
    # θ = 90° : sin²θ = 1, cos²θ = 0 -> N_r = Q_r = 261 072 N
    r = verifier_compression_oblique_embrevement(**{**CAS, "theta": 90})
    assert _valeur(r, "N_r") == pytest.approx(261_072)


def test_embrevement_K_B_selon_les_conditions_de_6_5_6_5():
    # L_b = 100 mm < 150 mm, conditions a) et b) respectées : K_B = (100 + 9.525) / 100 = 1.09525
    cas = {**CAS, "L_b": 100}
    r = verifier_compression_oblique_embrevement(
        **cas, loin_de_l_extremite=True, hors_fortes_contraintes_de_flexion=True
    )
    assert _valeur(r, "K_B") == pytest.approx(1.09525)
    # Q_r = 0.8 x 7.0 MPa x (140 mm x 100 mm) x 1.09525 = 85 868 N
    assert _valeur(r, "Q_r") == pytest.approx(85_867.6)
    # Une seule condition respectée : K_B = 1.00
    r = verifier_compression_oblique_embrevement(**cas, loin_de_l_extremite=True)
    assert _valeur(r, "K_B") == pytest.approx(1.0)


def test_embrevement_K_B_formule_de_la_branche_appliquee():
    # La trace de K_B suit la branche de 6.5.6.5 et du tableau 6.16 (revue de fin de phase 1, #180) :
    # jamais « (333 + 9.525) / 333 = 1.00 », qui serait une égalité fausse.
    # Conditions a) et b) non remplies (par défaut) : K_B = 1.00, la formule le dit
    r = verifier_compression_oblique_embrevement(**CAS)
    assert "non remplies" in r.etape("K_B").formule
    assert r.etape("K_B").substitution == "1.00"
    # Conditions remplies, L_b = 333 mm >= 150 mm : K_B = 1.00 par la note du tableau 6.16
    r = verifier_compression_oblique_embrevement(
        **CAS, loin_de_l_extremite=True, hors_fortes_contraintes_de_flexion=True
    )
    assert r"\geq 150" in r.etape("K_B").formule
    assert "9.525" not in r.etape("K_B").substitution
    # Conditions remplies, L_b = 100 mm < 150 mm : formule de la note du tableau 6.16
    r = verifier_compression_oblique_embrevement(
        **{**CAS, "L_b": 100}, loin_de_l_extremite=True, hors_fortes_contraintes_de_flexion=True
    )
    assert "9.525" in r.etape("K_B").substitution
    assert _valeur(r, "K_B") == pytest.approx(1.09525)  # (100 mm + 9.525 mm) / 100 mm


def test_embrevement_K_Zcp_piece_plus_large_que_haute():
    # Pièce principale à plat : b = 241 mm, d = 140 mm -> 241 / 140 = 1.7214
    # K_Zcp = 1 + 0.15 x (1.7214 - 1) = 1.10821 (interpolation du tableau 6.15)
    r = verifier_compression_oblique_embrevement(**{**CAS, "b": 241, "d": 140})
    assert _valeur(r, "K_{Zcp}") == pytest.approx(1.10821, rel=1e-5)


def test_embrevement_K_Zc_plafonne_a_1_3():
    # Petite pièce 38 × 89 mm de 600 mm : 6.3 x (89 mm x 600 mm)^-0.13 = 6.3 x 0.24290 = 1.530 > 1.3
    r = verifier_compression_oblique_embrevement(
        **{**CAS, "b": 38, "d": 89, "L": 600, "profondeur_de_l_entaille": 20, "L_b": 60}
    )
    assert _valeur(r, "K_{Zc}") == pytest.approx(1.3)


def test_embrevement_K_Zc_prend_la_plus_grande_dimension():
    # b = 241 mm > d = 140 mm : K_Zc avec 241 mm, comme le cas typique (0.99659)
    r = verifier_compression_oblique_embrevement(**{**CAS, "b": 241, "d": 140})
    assert _valeur(r, "K_{Zc}") == pytest.approx(0.99659, rel=1e-5)


@pytest.mark.parametrize(
    "changement",
    [
        {"profondeur_de_l_entaille": 241},  # profondeur = d : l'entaille traverse la pièce
        {"profondeur_de_l_entaille": 0},
        {"L_b": 0},
        {"b": -140},
        {"theta": 0},  # pièces parallèles : pas d'embrèvement
        {"theta": 91},
    ],
)
def test_embrevement_entrees_invalides(changement):
    with pytest.raises(ValueError):
        verifier_compression_oblique_embrevement(**{**CAS, **changement})


def test_embrevement_inscrit_au_registre_avec_une_figure():
    articles = [c.article for c in calculs("csa_o86_19")]
    assert "6.5.7" in articles
    svg = figure(verifier_compression_oblique_embrevement(**CAS))
    assert svg.startswith("<svg") and "L" in svg and "profondeur" in svg



def test_embrevement_piece_principale_de_plusieurs_plis():
    # Plusieurs plis (PR #144) : même calcul (b = largeur totale reçue), seule une note s'ajoute
    seul = verifier_compression_oblique_embrevement(**CAS)
    plis = verifier_compression_oblique_embrevement(**CAS, piece_principale_de_plusieurs_plis=True)
    assert _valeur(plis, "N_r") == pytest.approx(_valeur(seul, "N_r"))
    assert len(plis.notes) == 4
    assert plis.notes[-1] == NOTE_DES_PLIS
    assert NOTE_DES_PLIS not in seul.notes


def test_source_de_f_cp_differente_de_celle_de_f_c():
    # MSR ou MEL dont f_cp vient du tableau 6.4 selon l'essence (note † du tableau 6.8, issue #180)
    entrees = dict(b=38, d=140, L=3000, profondeur_de_l_entaille=30, L_b=60, theta=45, f_c=18.7, f_cp=3.5,
                   source_resistances="Tableau 6.8")

    def sources(resultat):
        return {d.symbole: d.source for d in resultat.donnees if d.symbole in ("f_c", "f_{cp}")}

    avec = verifier_compression_oblique_embrevement(**entrees, source_f_cp="Tableau 6.4 (Essences nordiques)")
    assert sources(avec) == {"f_c": "Tableau 6.8", "f_{cp}": "Tableau 6.4 (Essences nordiques)"}
    sans = verifier_compression_oblique_embrevement(**entrees)  # une seule source : la même pour les deux
    assert sources(sans) == {"f_c": "Tableau 6.8", "f_{cp}": "Tableau 6.8"}


@pytest.mark.parametrize("nom", ["b", "d", "L", "profondeur_de_l_entaille", "L_b"])
def test_embrevement_dimension_nulle_refusee(nom):
    with pytest.raises(ValueError, match=r"doivent être positives \(6\.5\.7\)"):
        verifier_compression_oblique_embrevement(**{**CAS, nom: 0})
