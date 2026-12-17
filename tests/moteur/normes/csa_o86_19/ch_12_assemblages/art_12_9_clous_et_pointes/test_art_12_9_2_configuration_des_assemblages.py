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
        ("ns", ESSENCES_DOUGLAS_PRUCHE_ET_THUYA),  # essences nordiques : 1re colonne, la plus prudente
        ("spf", ESSENCES_EPS_ET_NORDIQUES),
        ("courant", ESSENCES_EPS_ET_NORDIQUES),  # MSR (S-P-F dans la page)
        ("normal", ESSENCES_EPS_ET_NORDIQUES),  # MEL
    ],
)
def test_categorie_d_essences_par_defaut(groupe, attendu):
    assert categorie_d_essences_par_defaut(groupe) == attendu
