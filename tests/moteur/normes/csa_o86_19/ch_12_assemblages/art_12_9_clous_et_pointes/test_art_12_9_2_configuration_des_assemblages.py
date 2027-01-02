"""Tests de 12.9.2 Configuration des assemblages cloués (CSA O86:19, p. 253 à 256).

Les valeurs attendues sont calculées à la main à partir du tableau 12.25, de la figure 12.17 et du
tableau 12.26 (écrites en clair dans chaque commentaire), sans appeler les fonctions testées.
"""

import pytest

from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_9_clous_et_pointes.art_12_9_2_configuration_des_assemblages import (
    CATEGORIES_D_ESSENCES,
    EPAISSEUR_MINIMALE_PLAQUE_D_ACIER,
    ESSENCES_DOUGLAS_PRUCHE_ET_THUYA,
    ESSENCES_EPS_ET_NORDIQUES,
    categorie_d_essences_par_defaut,
    TENEUR_EN_HUMIDITE_MINIMALE_AU_CLOUAGE,
    epaisseur_minimale_element_central,
    epaisseur_minimale_element_cote_tete,
    espacements_minimaux_dans_la_rive_bois_lamelle_croise,
    espacements_minimaux_sur_la_face,
    penetration_minimale_element_cote_pointe,
)

# Clou de 3 po ordinaire : d_F = 3.66 mm (tableau A.21)
D_F = 3.66


# --- 12.9.2.1, tableau 12.25 (p. 253)

def test_tableau_12_25_douglas_pruche_et_thuya():
    # Première colonne : S_P = 20 x 3.66 mm = 73.2 mm ; S_Q = 10 x 3.66 mm = 36.6 mm ;
    # a = 15 x 3.66 mm = 54.9 mm ; e = 5 x 3.66 mm = 18.3 mm
    resultat = espacements_minimaux_sur_la_face(D_F, ESSENCES_DOUGLAS_PRUCHE_ET_THUYA)
    assert resultat == pytest.approx({"S_P": 73.2, "S_Q": 36.6, "a": 54.9, "e": 18.3})


def test_tableau_12_25_eps_et_essences_nordiques():
    # Deuxième colonne : S_P = 16 x 3.66 mm = 58.56 mm ; S_Q = 8 x 3.66 mm = 29.28 mm ;
    # a = 12 x 3.66 mm = 43.92 mm ; e = 4 x 3.66 mm = 14.64 mm
    resultat = espacements_minimaux_sur_la_face(D_F, ESSENCES_EPS_ET_NORDIQUES)
    assert resultat == pytest.approx({"S_P": 58.56, "S_Q": 29.28, "a": 43.92, "e": 14.64})


def test_tableau_12_25_dans_l_ordre_du_tableau():
    assert list(espacements_minimaux_sur_la_face(D_F, ESSENCES_EPS_ET_NORDIQUES)) == ["S_P", "S_Q", "a", "e"]


def test_tableau_12_25_deux_categories_seulement():
    # Décision de Gabriel (PR #186) : deux catégories, dans l'ordre des colonnes du tableau
    assert CATEGORIES_D_ESSENCES == (
        "Sapin de Douglas-mélèze, pruche-sapin et thuya géant",
        "Épinette-pin-sapin et essences nordiques",
    )


@pytest.mark.parametrize("categorie", ["df", "spf", "ns", "thuya_geant"])
def test_tableau_12_25_groupe_du_tableau_6_1_refuse(categorie):
    # Les groupes d'essences des propriétés du bois (tableau 6.1) ne servent pas ici
    with pytest.raises(ValueError, match="catégorie d'essences inconnue"):
        espacements_minimaux_sur_la_face(D_F, categorie)


def test_teneur_en_humidite_minimale():
    # 12.9.2.1 : « égale ou supérieure à 10 % lors du clouage »
    assert TENEUR_EN_HUMIDITE_MINIMALE_AU_CLOUAGE == 10


# --- 12.9.2.2, figure 12.17 (p. 256)

def test_element_cote_tete_bois():
    # Autres produits en bois : 3 x 3.66 mm = 10.98 mm
    assert epaisseur_minimale_element_cote_tete(D_F, contreplaque_ou_osb=False) == pytest.approx(10.98)


def test_element_cote_tete_panneau_minimum_de_7_5_mm_gouverne():
    # Contreplaqué ou OSB : 2.5 x 2.84 mm = 7.10 mm < 7.5 mm, donc 7.5 mm
    assert epaisseur_minimale_element_cote_tete(2.84, contreplaque_ou_osb=True) == pytest.approx(7.5)


def test_element_cote_tete_panneau_2_5_d_F_gouverne():
    # Contreplaqué ou OSB : 2.5 x 3.66 mm = 9.15 mm > 7.5 mm
    assert epaisseur_minimale_element_cote_tete(D_F, contreplaque_ou_osb=True) == pytest.approx(9.15)


def test_element_cote_tete_panneau_au_seuil():
    # 2.5 x 3.0 mm = 7.5 mm, égal au minimum de 7.5 mm
    assert epaisseur_minimale_element_cote_tete(3.0, contreplaque_ou_osb=True) == pytest.approx(7.5)


def test_element_central_bois():
    # Autres produits en bois : 8 x 3.66 mm = 29.28 mm
    assert epaisseur_minimale_element_central(D_F, contreplaque_ou_osb=False) == pytest.approx(29.28)


def test_element_central_panneau_minimum_de_9_5_mm_gouverne():
    # Contreplaqué ou OSB : 2.5 x 3.66 mm = 9.15 mm < 9.5 mm, donc 9.5 mm
    assert epaisseur_minimale_element_central(D_F, contreplaque_ou_osb=True) == pytest.approx(9.5)


def test_element_central_panneau_2_5_d_F_gouverne():
    # Contreplaqué ou OSB : 2.5 x 4.88 mm = 12.2 mm > 9.5 mm
    assert epaisseur_minimale_element_central(4.88, contreplaque_ou_osb=True) == pytest.approx(12.2)


def test_penetration_minimale():
    # 5 x 3.66 mm = 18.3 mm
    assert penetration_minimale_element_cote_pointe(D_F) == pytest.approx(18.3)


def test_plaque_d_acier():
    # Figure 12.17 : acier >= 0.9 mm
    assert EPAISSEUR_MINIMALE_PLAQUE_D_ACIER == 0.9


# --- 12.9.2.3, tableau 12.26 (p. 255)

def test_tableau_12_26():
    # S_R = 10 x 3.66 mm = 36.6 mm ; S_C = 4 x 3.66 mm = 14.64 mm ; a = 7 x 3.66 mm = 25.62 mm ;
    # a_L = 12 x 3.66 mm = 43.92 mm ; e_P = 3 x 3.66 mm = 10.98 mm ; e_Q = 6 x 3.66 mm = 21.96 mm
    resultat = espacements_minimaux_dans_la_rive_bois_lamelle_croise(D_F)
    assert resultat == pytest.approx(
        {"S_R": 36.6, "S_C": 14.64, "a": 25.62, "a_L": 43.92, "e_P": 10.98, "e_Q": 21.96}
    )
    assert list(resultat) == ["S_R", "S_C", "a", "a_L", "e_P", "e_Q"]


# --- Valeurs refusées

@pytest.mark.parametrize("d_F", [0, -3.66])
@pytest.mark.parametrize(
    "fonction",
    [
        lambda d: espacements_minimaux_sur_la_face(d, ESSENCES_DOUGLAS_PRUCHE_ET_THUYA),
        lambda d: epaisseur_minimale_element_cote_tete(d, False),
        lambda d: epaisseur_minimale_element_central(d, True),
        penetration_minimale_element_cote_pointe,
        espacements_minimaux_dans_la_rive_bois_lamelle_croise,
    ],
)
def test_d_F_nul_ou_negatif_refuse(fonction, d_F):
    with pytest.raises(ValueError, match="d_F doit être plus grand que 0"):
        fonction(d_F)


@pytest.mark.parametrize(
    ("groupe", "attendu"),
    [
        ("df", ESSENCES_DOUGLAS_PRUCHE_ET_THUYA),  # sapin de Douglas-mélèze : 1re colonne
        ("hf", ESSENCES_DOUGLAS_PRUCHE_ET_THUYA),  # pruche-sapin : 1re colonne
        ("ns", ESSENCES_EPS_ET_NORDIQUES),  # essences nordiques : 2e colonne, qui les nomme (Gabriel, 23 déc. 2026)
        ("spf", ESSENCES_EPS_ET_NORDIQUES),
        ("courant", ESSENCES_EPS_ET_NORDIQUES),  # MSR (S-P-F dans la page)
        ("normal", ESSENCES_EPS_ET_NORDIQUES),  # MEL
    ],
)
def test_categorie_d_essences_par_defaut(groupe, attendu):
    assert categorie_d_essences_par_defaut(groupe) == attendu


# --- disposition_des_clous() : disposition proposée sur la face (tableau 12.25, figure 12.16)
# Valeurs calculées à la main. Clou de 3 po calibre 9 : d_F = 3.66 mm.
# É-P-S : S_P = 16 x 3.66 = 58.56 mm ; S_Q = 8 x 3.66 = 29.28 mm ; a = 12 x 3.66 = 43.92 mm ;
# e = 4 x 3.66 = 14.64 mm.
# Douglas : S_P = 20 x 3.66 = 73.2 mm ; S_Q = 36.6 mm ; a = 54.9 mm ; e = 18.3 mm.
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_9_clous_et_pointes.art_12_9_2_configuration_des_assemblages import (  # noqa: E402
    disposition_des_clous,
    ESSENCES_DOUGLAS_PRUCHE_ET_THUYA as DOUGLAS,
    ESSENCES_EPS_ET_NORDIQUES as EPS,
)


def test_disposition_face_de_140_mm_quatre_rangees():
    # Rangées maximales = plancher((140 - 2 x 14.64) / 29.28) + 1 = plancher(3.78) + 1 = 4
    # 4 clous : 1 clou par rangée, 4 rangées ; rive = (140 - 3 x 29.28) / 2 = 26.08 mm ; L = 2 x 43.92 = 87.84 mm
    d = disposition_des_clous(4, 140, 3.66, EPS)
    assert (d.rangees, d.clous_par_rangee, d.rangees_maximales) == (4, 1, 4)
    assert d.distance_de_rive == pytest.approx(26.08)
    assert d.longueur_minimale == pytest.approx(87.84)
    assert d.possible and d.nombre_maximal is None


def test_disposition_rangees_reduites_au_minimum():
    # 5 clous, 4 rangées possibles : plafond(5 / 4) = 2 clous par rangée, plafond(5 / 2) = 3 rangées
    # rive = (140 - 2 x 29.28) / 2 = 40.72 mm ; L = 2 x 43.92 + 1 x 58.56 = 146.4 mm
    d = disposition_des_clous(5, 140, 3.66, EPS)
    assert (d.rangees, d.clous_par_rangee) == (3, 2)
    assert d.distance_de_rive == pytest.approx(40.72)
    assert d.longueur_minimale == pytest.approx(146.4)


def test_disposition_trop_de_clous_pour_la_longueur_entree():
    # Face de 89 mm, Douglas : plancher((89 - 36.6) / 36.6) + 1 = plancher(1.43) + 1 = 2 rangées
    # 10 clous : 5 par rangée ; L min = 2 x 54.9 + 4 x 73.2 = 402.6 mm
    # Longueur de 300 mm : plancher((300 - 109.8) / 73.2) + 1 = plancher(2.60) + 1 = 3 clous par rangée,
    # donc 2 x 3 = 6 clous alignés et 1 x 2 = 2 clous décalés, 8 au maximum : 10 clous n'entrent pas.
    # Avec des clous décalés : plafond((10 + 1) / 3) = 4 par rangée, 2 x 4 + 2 décalés ;
    # L min = 109.8 + 3 x 73.2 = 329.4 mm
    d = disposition_des_clous(10, 89, 3.66, DOUGLAS, longueur_de_chevauchement=300)
    assert (d.rangees, d.clous_par_rangee, d.clous_decales) == (2, 4, 2)
    assert d.longueur_minimale == pytest.approx(329.4)
    assert d.nombre_maximal == 8
    assert not d.possible


def test_disposition_longueur_exactement_au_minimum():
    # L = 402.6 mm exactement : 5 clous par rangée entrent (seuil inclus), 2 x 5 = 10 clous
    # alignés, sans clou décalé ; au maximum 10 + 1 x 4 = 14 clous
    d = disposition_des_clous(10, 89, 3.66, DOUGLAS, longueur_de_chevauchement=402.6)
    assert (d.rangees, d.clous_par_rangee, d.clous_decales) == (2, 5, 0)
    assert d.nombre_maximal == 14
    assert d.possible


def test_disposition_longueur_plus_courte_que_deux_a():
    # L = 100 mm < 2 a = 109.8 mm : aucun clou n'entre
    d = disposition_des_clous(1, 89, 3.66, DOUGLAS, longueur_de_chevauchement=100)
    assert d.nombre_maximal == 0
    assert not d.possible


def test_disposition_face_exactement_2_e():
    # Face de 2 x 14.64 = 29.28 mm : une rangée, au centre (rive = 14.64 mm)
    d = disposition_des_clous(3, 29.28, 3.66, EPS)
    assert (d.rangees, d.clous_par_rangee, d.rangees_maximales) == (1, 3, 1)
    assert d.distance_de_rive == pytest.approx(14.64)


def test_disposition_face_trop_etroite():
    # Face de 29 mm < 2 e = 29.28 mm : aucune rangée possible
    d = disposition_des_clous(3, 29, 3.66, EPS, longueur_de_chevauchement=500)
    assert (d.rangees, d.rangees_maximales, d.nombre_maximal) == (0, 0, 0)
    assert not d.possible


@pytest.mark.parametrize("n_F, largeur, longueur", [(0, 140, None), (4, 0, None), (4, 140, -1)])
def test_disposition_entrees_refusees(n_F, largeur, longueur):
    with pytest.raises(ValueError):
        disposition_des_clous(n_F, largeur, 3.66, EPS, longueur)


# --- Clous décalés et pièces à un angle (12.9.2.1, figure 12.16), É-P-S, d_F = 3.66 mm
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_9_clous_et_pointes.art_12_9_2_configuration_des_assemblages import (  # noqa: E402,E501
    disposition_des_clous_a_angle,
    nombre_maximal_de_clous_decales,
)


@pytest.mark.parametrize("rangees, par_rangee, attendu", [(3, 3, 4), (2, 2, 1), (1, 5, 0), (4, 1, 0), (0, 0, 0)])
def test_nombre_maximal_de_clous_decales(rangees, par_rangee, attendu):
    # Figure 12.16 : 3 files de 3 clous -> 4 clous décalés ; 2 files de 2 clous -> 1
    assert nombre_maximal_de_clous_decales(rangees, par_rangee) == attendu


@pytest.mark.parametrize("n_F, decales, possible", [(8, 0, True), (9, 1, True), (11, 3, True), (12, None, False)])
def test_clous_decales_seulement_s_ils_n_entrent_pas_alignes(n_F, decales, possible):
    # Face de 140 mm (4 rangées), chevauchement de 150 mm (2 clous par rangée) : 4 x 2 = 8 alignés, plus
    # 3 x 1 = 3 décalés, 11 au maximum
    d = disposition_des_clous(n_F, 140, 3.66, EPS, 150)
    assert d.nombre_maximal == 11 and d.possible is possible
    if possible:
        assert (d.rangees, d.clous_par_rangee, d.clous_decales) == (4, 2, decales)
        assert d.longueur_minimale == pytest.approx(146.4)  # 2 x 43.92 + 58.56 mm


@pytest.mark.parametrize(
    "angle, symbole, par_rangee_maximal, maximum",
    [
        (90, "S_P", 2, 11),  # plancher((140 - 29.28) / 58.56) + 1 = 2 ; 4 x 2 + 3 x 1 = 11
        (31, "S_P", 2, 11),
        (30, "S_Q", 4, 25),  # « <= 30° » : plancher((140 - 29.28) / 29.28) + 1 = 4 ; 4 x 4 + 3 x 3 = 25
        (1, "S_Q", 4, 25),
    ],
)
def test_angle_espacement_dans_l_element_continu(angle, symbole, par_rangee_maximal, maximum):
    d = disposition_des_clous_a_angle(4, 140, 140, angle, 3.66, EPS)
    assert d.symbole_dans_l_element_continu == symbole
    assert (d.rangees_maximales, d.clous_par_rangee_maximal, d.nombre_maximal) == (4, par_rangee_maximal, maximum)
    assert (d.rangees, d.clous_par_rangee, d.clous_decales) == (2, 2, 0)  # la grille la plus carrée


def test_angle_depassement_de_l_element_incline():
    # 90° : 2 lignes, rive = (140 - 58.56) / 2 = 40.72 mm ; a - rive = 43.92 - 40.72 = 3.20 mm
    assert disposition_des_clous_a_angle(4, 140, 140, 90, 3.66, EPS).depassement == pytest.approx(3.20)
    # 45° : 40.72 / sin 45° = 57.59 mm > a : aucun dépassement
    assert disposition_des_clous_a_angle(4, 140, 140, 45, 3.66, EPS).depassement == 0


@pytest.mark.parametrize("n_F, decales, possible", [(8, 0, True), (11, 3, True), (12, 3, False)])
def test_angle_clous_decales(n_F, decales, possible):
    d = disposition_des_clous_a_angle(n_F, 140, 140, 45, 3.66, EPS)
    assert (d.rangees, d.clous_par_rangee, d.clous_decales, d.possible) == (4, 2, decales, possible)


def test_angle_largeurs_differentes_et_face_trop_etroite():
    # Incliné de 38 mm : plancher((38 - 29.28) / 29.28) + 1 = 1 rangée ; continu de 235 mm :
    # plancher((235 - 29.28) / 58.56) + 1 = 4 clous
    d = disposition_des_clous_a_angle(3, 38, 235, 60, 3.66, EPS)
    assert (d.rangees, d.clous_par_rangee, d.nombre_maximal) == (1, 3, 4)
    d = disposition_des_clous_a_angle(1, 140, 29, 60, 3.66, EPS)  # 29 mm < 2 e = 29.28 mm
    assert d.nombre_maximal == 0 and not d.possible


@pytest.mark.parametrize("n_F, incline, continu, angle", [(0, 140, 140, 45), (4, 0, 140, 45), (4, 140, 0, 45),
                                                          (4, 140, 140, 0), (4, 140, 140, 91)])
def test_angle_entrees_refusees(n_F, incline, continu, angle):
    with pytest.raises(ValueError, match="12.9.2.1"):
        disposition_des_clous_a_angle(n_F, incline, continu, angle, 3.66, EPS)


def test_longueur_de_chevauchement_nulle_acceptee():
    # 0 mm n'est pas négatif : pas d'erreur, mais aucun clou n'entre dans la longueur
    assert not disposition_des_clous(4, 140, 3.66, EPS, 0).possible
