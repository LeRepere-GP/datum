"""
Tests de la vérification avec trace de 12.6.5 : plaque d'acier fixée par des tire-fond à un élément en bois
(CSA O86:19, p. 209 à 215).

Valeurs attendues calculées à la main à partir des formules de la norme, puis comparées au tableau de sélection du
manuel CWC 2021 (vol. 1, p. 503).
"""

import pytest

from moteur.commun import registre
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_6_tire_fond import art_12_6_5_resistance_laterale as art

from .test_art_12_6_validation_manuel_cwc import ACIER, D_F, G, _concorde, _penetration

# 4 tire-fond de 1/2 po x 4 po (12.7 x 101.6 mm, pointe de 7.9 mm), plaque A36 de 6.35 mm, É-P-S de 140 x 184 mm
ENTREES = {
    "d_F": 12.7, "longueur_du_tire_fond": 101.6, "longueur_de_la_pointe": 7.9, "epaisseur_de_la_plaque": 6.35,
    "f_u": 400, "epaisseur_de_l_element_principal": 140, "hauteur_de_l_element_principal": 184, "G": 0.42,
    "theta": 0, "nombre_d_attaches_par_file": 2, "nombre_de_files": 2, "distance_d_extremite": 100, "S_P": 80,
    "S_Q": 40,
}

# Valeur f) de 12.6.5.1.2, la plus faible : f_1 d_F² racine(2/3 x f_2 / (f_1 + f_2) x 310 / f_1), 1600 x 161.29 = 258 064 N
# 0° : racine(2/3 x 18.333 / 1618.333 x 0.19375) = 0.038252, donc 9871.6 N
# 90° : racine(2/3 x 8.06652 / 1608.0665 x 0.19375) = 0.025455, donc 6568.9 N
P_U, Q_U = 9871.55, 6568.92


def _verifier(**changements):
    return art.verifier_plaque_d_acier_sur_bois(**{**ENTREES, **changements})


def _valeur(r, symbole):
    return r.etape(symbole).valeur


def _donnee(r, symbole):
    return [d.valeur for d in r.donnees if d.symbole == symbole]


def test_charge_parallele_au_fil():
    # t_2 = 101.6 - 7.9 - 6.35 = 87.35 mm = 6.878 d_F ; J_PL = 0.625 + 0.375 x 1.878 / 3 = 0.8597
    # f_1 = 3 x (0.8 / 0.6) x 400 = 1600 MPa ; f_2 = 50 x 0.42 x (1 - 0.127) = 18.333 MPa
    r = _verifier(N_f=10)
    assert _valeur(r, "t_2") == pytest.approx(87.35)
    assert _valeur(r, "J_{PL}") == pytest.approx(0.85974, abs=1e-5)
    assert _valeur(r, "f_1") == pytest.approx(1600)
    assert _valeur(r, "f_2") == pytest.approx(18.333)
    assert _valeur(r, "J_G") == 1.0
    assert _valeur(r, "p_u") == pytest.approx(P_U, abs=0.1)
    # P_r = 0.6 x p_u x 4 x 0.85974
    assert _valeur(r, "P_r") == pytest.approx(0.6 * P_U * 4 * 0.85974, abs=1)
    assert (r.verification.symbole_charge, r.verification.symbole_resistance) == ("N_f", "P_r")
    assert r.verification.ratio == pytest.approx(10 / (0.6 * P_U * 4 * 0.85974 / 1000), rel=1e-4)
    # Section nette : 140 x 184 - 2 x 12.7 x (101.6 - 6.35) = 25 760 - 2419.35 = 23 340.65 mm²
    assert _valeur(r, "A_n") == pytest.approx(23340.65)


def test_charge_perpendiculaire_au_fil():
    r = _verifier(theta=90, N_f=10)
    assert _valeur(r, "f_2") == pytest.approx(8.06652)  # 22 x 0.42 x 0.873
    assert _valeur(r, "q_u") == pytest.approx(Q_U, abs=0.1)
    assert _valeur(r, "Q_r") == pytest.approx(0.6 * Q_U * 4 * 0.85974, abs=1)
    assert r.verification.symbole_resistance == "Q_r"
    assert not [e for e in r.etapes if e.symbole in ("P_r", "N_r")]
    # Ni traction ni compression, extrémité non chargée
    assert not [d for d in r.donnees if d.description == "Sens de la charge"]
    assert _donnee(r, "a") == [100] and not _donnee(r, "a_L")


def test_charge_a_30_degres():
    P, Q = 0.6 * P_U * 4 * 0.85974, 0.6 * Q_U * 4 * 0.85974
    r = _verifier(theta=30, N_f=10)
    # sin² 30° = 0.25 ; cos² 30° = 0.75
    assert _valeur(r, "N_r") == pytest.approx(P * Q / (0.25 * P + 0.75 * Q), rel=1e-4)
    assert r.verification.symbole_resistance == "N_r"
    articles = {e.article for e in r.etapes}
    assert {"12.6.2.1", "12.6.2.2"} <= articles  # les deux composantes, les deux tableaux


@pytest.mark.parametrize("ligne", ACIER["lignes"], ids=lambda ligne: "-".join(map(str, ligne[:2])))
def test_manuel_cwc_p_503(ligne):
    """Un tire-fond, plaque A36 de 4 mm : P'_r et Q'_r du manuel, par la vérification complète."""
    diametre, L_p, *valeurs = ligne
    d_F = D_F[diametre]
    t_2 = _penetration(d_F, L_p)
    for i, essence in enumerate(ACIER["essences"]):
        for theta, symbole, imprime in zip((0, 90), ("P_r", "Q_r"), valeurs[2 * i:2 * i + 2], strict=True):
            r = art.verifier_plaque_d_acier_sur_bois(
                d_F, t_2 + 4 + 10, 10, 4, 400, 241, 292, G[essence], theta, 1, 1, 150)
            assert _concorde(_valeur(r, symbole) / 1000, imprime), (essence, theta)


def test_action_de_groupe():
    # 4 par file, A_m = 140 x 184 = 25 760 mm² ; A_s = 6.35 x 400 = 2540 mm² : rapport 10.1, « 2 à 12 »,
    # « 16 000 à 26 000 » : J_G = 0.87 (tableau 12.3, p. 179)
    r = _verifier(nombre_d_attaches_par_file=4, largeur_de_la_plaque=400)
    assert _valeur(r, "J_G") == 0.87
    assert _valeur(r, "P_r") == pytest.approx(0.6 * P_U * 8 * 0.87 * 0.85974, abs=2)
    with pytest.raises(ValueError, match="largeur de la plaque"):
        _verifier(nombre_d_attaches_par_file=3)
    # 38 x 140 = 5320 mm² : hors du tableau 12.3
    with pytest.raises(ValueError, match="Tableau 12.3"):
        art.verifier_plaque_d_acier_sur_bois(6.35, 50, 4.8, 4, 400, 38, 140, 0.42, 0, 3, 1, 60, S_P=40,
                                             largeur_de_la_plaque=100)
    # À 90°, 4 par file ne sont pas alignés avec la charge : J_G = 1.00, aucune largeur exigée
    assert _valeur(_verifier(theta=90, nombre_d_attaches_par_file=4), "J_G") == 1.0


def test_plaque_plus_etroite_que_le_groupe():
    # Files à 40 mm : au moins 40 + 12.7 = 52.7 mm, même quand A_s ne sert pas au calcul (2 par file)
    _verifier(largeur_de_la_plaque=52.7)
    for largeur in (52.6, 0, -50):
        with pytest.raises(ValueError, match="assez large"):
            _verifier(largeur_de_la_plaque=largeur)


def test_action_de_groupe_charge_perpendiculaire_au_fil():
    """A_m et A_s avec la même largeur, celle du groupe (Gabriel, 1er janv. 2027) : le rapport est celui des épaisseurs."""
    # 3 par file à 80 mm : largeur du groupe = 160 mm, A_m = 140 x 160 = 22 400 mm² ; plaque de 12.7 mm :
    # A_s = 12.7 x 160 = 2032 mm², rapport 11.02 : « 2 à 12 », « 16 000 à 26 000 », 3 attaches : J_G = 0.94 (p. 179)
    groupe = {"theta": 90, "nombre_d_attaches_par_file": 3, "nombre_de_files": 3, "hauteur_de_l_element_principal": 292,
              "epaisseur_de_la_plaque": 12.7}
    r = _verifier(**groupe)
    assert _valeur(r, "A_s") == pytest.approx(2032)
    assert _valeur(r, "J_G") == 0.94
    # Pénétration : 101.6 - 7.9 - 12.7 = 81 mm, J_PL = 0.625 + 0.375 x (81 / 12.7 - 5) / 3 = 0.79724
    assert _valeur(r, "Q_r") == pytest.approx(0.6 * Q_U * 9 * 0.94 * 0.79724, abs=2)
    assert art.NOTE_AIRES_CHARGE_PERPENDICULAIRE in r.notes
    # La largeur de la plaque, perpendiculaire au fil, ne sert pas dans cette direction
    assert _valeur(_verifier(**groupe, largeur_de_la_plaque=250), "J_G") == 0.94
    # 5 par file, plaque de 6.35 mm : A_m = 140 x 320 = 44 800 mm², rapport 22.05 : « 18 à 24 »,
    # « 42 001 à 76 000 », 4 files : J_G = 0.97 (p. 179)
    r = _verifier(**{**groupe, "nombre_d_attaches_par_file": 5, "nombre_de_files": 4, "epaisseur_de_la_plaque": 6.35})
    assert _valeur(r, "J_G") == 0.97
    # Hors du tableau 12.3, calcul refusé (Gabriel, 1er janv. 2027) : 2 par file, A_m = 140 x 80 = 11 200 mm² ;
    # 1 par file, largeur = S_P minimum = 5 d_F = 63.5 mm, A_m = 8890 mm² (rapport 11.02 dans les deux cas)
    for par_file in (1, 2):
        with pytest.raises(ValueError, match="Tableau 12.3"):
            _verifier(**{**groupe, "nombre_d_attaches_par_file": par_file})
    # 2 files : J_G = 1.00 sans calculer les aires, donc sans note
    r = _verifier(**{**groupe, "nombre_de_files": 2})
    assert _valeur(r, "J_G") == 1.0 and art.NOTE_AIRES_CHARGE_PERPENDICULAIRE not in r.notes


def test_trois_files_charge_parallele_au_fil():
    assert _donnee(_verifier(nombre_de_files=3), "n_F") == [6]  # parallèle au fil : aucune limite


@pytest.mark.parametrize(
    ("files", "vert", "humide", "attendu"),
    [(1, False, False, 1.00), (1, True, False, 1.00), (1, True, True, 0.67),  # détail A
     (2, False, True, 0.67), (2, True, False, 0.40), (2, True, True, 0.27)],  # détail C
)
def test_K_SF_et_K_D(files, vert, humide, attendu):
    r = _verifier(nombre_de_files=files, bois_vert_a_la_fabrication=vert, milieu_humide=humide, K_D=1.15)
    assert _donnee(r, "K_{SF}") == [attendu]
    assert _valeur(r, "P_u") == pytest.approx(P_U * 1.15 * attendu, abs=0.2)


@pytest.mark.parametrize(
    ("changements", "limite", "article"),
    [
        # Parallèle au fil (tableau 12.18), d_F = 12.7 mm
        ({}, ("S_P", 50.8), "12.6.2.1"),  # 4 d_F
        ({}, ("S_Q", 25.4), "12.6.2.1"),  # 2 d_F
        ({}, ("distance_d_extremite", 88.9), "12.6.2.1"),  # 7 d_F
        ({"element_en_traction": False}, ("distance_d_extremite", 50.8), "12.6.2.1"),  # 4 d_F
        # e = 1/2 S_Q : (hauteur - 60) / 2 = 30 mm, donc hauteur = 120 mm
        ({"S_Q": 60}, ("hauteur_de_l_element_principal", 120), "12.6.2.1"),
        # Perpendiculaire (tableau 12.19), t_2 = 87.35 mm > 6 d_F = 76.2 mm : S_P = 5 d_F = 63.5 mm
        ({"theta": 90}, ("S_P", 63.5), "12.6.2.2"),
        ({"theta": 90}, ("S_Q", 38.1), "12.6.2.2"),  # 3 d_F
        ({"theta": 90}, ("distance_d_extremite", 50.8), "12.6.2.2"),  # 4 d_F
        # e_Q = 4 d_F = 50.8 mm : hauteur = 2 x 50.8 + 40 = 141.6 mm
        ({"theta": 90}, ("hauteur_de_l_element_principal", 141.6), "12.6.2.2"),
        # Pénétration de 5 d_F = 63.5 mm : longueur = 63.5 + 7.9 + 6.35 = 77.75 mm
        ({}, ("longueur_du_tire_fond", 77.75), "12.6.3.3"),
    ],
)
def test_minimums_a_la_limite(changements, limite, article):
    """Exactement au minimum : accepté ; 0.1 mm de moins : refusé, avec l'article."""
    nom, minimum = limite
    _verifier(**changements, **{nom: minimum})
    with pytest.raises(ValueError, match=article.replace(".", r"\.")):
        _verifier(**changements, **{nom: minimum - 0.1})


def test_files_exterieures_a_125_mm_au_plus():
    _verifier(S_Q=125, hauteur_de_l_element_principal=292)
    with pytest.raises(ValueError, match="12.6.2.4"):
        _verifier(S_Q=125.1, hauteur_de_l_element_principal=292)


def test_section_nette_sous_75_pour_cent():
    # Bois de 100 mm traversé, 3 files de 19.05 mm dans 190 mm : 1 - 3 x 19.05 / 190 = 0.699
    with pytest.raises(ValueError, match="5.3.8.2"):
        _verifier(d_F=19.05, longueur_du_tire_fond=152, epaisseur_de_l_element_principal=100.0,
                  hauteur_de_l_element_principal=190, nombre_de_files=3, distance_d_extremite=140)


def test_rondelle_et_tire_fond_qui_traverse():
    # Rondelle de 3 mm : t_2 = 87.35 - 3 = 84.35 mm
    assert _valeur(_verifier(epaisseur_de_la_rondelle=3), "t_2") == pytest.approx(84.35)
    # Bois de 80 mm : la partie qui ressort ne compte pas
    assert _valeur(_verifier(epaisseur_de_l_element_principal=80), "t_2") == pytest.approx(80)


def test_acier_forme_a_froid():
    # 2.25 x (0.5 / 0.6) x 310 = 581.25 MPa
    r = _verifier(acier=art.ACIER_FORME_A_FROID_CSA_S136, f_u=310, epaisseur_de_la_plaque=1.5)
    assert _valeur(r, "f_1") == pytest.approx(581.25)


def test_espacements_sans_objet_ou_manquants():
    r = _verifier(nombre_d_attaches_par_file=1, nombre_de_files=1)  # S_P et S_Q reçus sont ignorés
    assert not _donnee(r, "S_P") and not _donnee(r, "S_Q")
    for manquant in ("S_P", "S_Q"):
        with pytest.raises(ValueError, match=f"entrer {manquant}"):
            _verifier(**{manquant: None})


@pytest.mark.parametrize("nom", [
    "d_F", "longueur_du_tire_fond", "longueur_de_la_pointe", "epaisseur_de_la_plaque", "f_u", "G",
    "epaisseur_de_l_element_principal", "hauteur_de_l_element_principal", "distance_d_extremite", "f_y", "K_D",
    "nombre_d_attaches_par_file", "nombre_de_files",
])
@pytest.mark.parametrize("valeur", [0, -1])
def test_valeurs_nulles_ou_negatives_refusees(nom, valeur):
    with pytest.raises(ValueError):
        _verifier(**{nom: valeur})


def test_autres_refus():
    for changements in ({"theta": -1}, {"theta": 91}, {"epaisseur_de_la_rondelle": -1},
                        {"nombre_d_attaches_par_file": 1.5}, {"acier": "aluminium"},
                        {"nombre_d_attaches_par_file": 3, "largeur_de_la_plaque": 0}):
        with pytest.raises(ValueError):
            _verifier(**changements)


def test_registre_et_ratio_de_1():
    assert registre.calcul("csa_o86_19", "12.6.5").fonction is art.verifier_plaque_d_acier_sur_bois
    resistance = _valeur(_verifier(), "P_r") / 1000
    assert _verifier(N_f=resistance).verification.respecte
    assert not _verifier(N_f=resistance * 1.0001).verification.respecte
    assert _verifier().verification is None
