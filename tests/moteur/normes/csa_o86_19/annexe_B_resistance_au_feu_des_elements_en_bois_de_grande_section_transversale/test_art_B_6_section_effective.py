"""Tests de B.6.2 et de la note du tableau B.2 (annexe B, CSA O86:19, p. 349 à 351) : calculés à la main."""

import pytest

from moteur.normes.csa_o86_19.annexe_B_resistance_au_feu_des_elements_en_bois_de_grande_section_transversale import (  # noqa: E501
    art_B_6_resistance_de_la_section_effective as b6,
)


def test_perte_par_face_exposee():
    # Bois de sciage, 60 min : x_c,n = 0,80 mm/min × 60 min = 48 mm ; x_t = 7 mm (t >= 20 min)
    assert b6.perte_par_face_exposee(48.0, 7.0) == pytest.approx(55.0)  # 48 mm + 7 mm = 55 mm


@pytest.mark.parametrize(
    "faces, attendu",
    [
        (0, 241.0),  # aucune face exposée : 241 mm
        (1, 186.0),  # 241 mm - 55 mm = 186 mm
        (2, 131.0),  # 241 mm - 2 × 55 mm = 131 mm
    ],
)
def test_dimension_effective_241_mm_60_min(faces, attendu):
    assert b6.dimension_effective(241.0, faces, 48.0, 7.0) == pytest.approx(attendu)


def test_dimension_effective_lamelle_colle_45_min():
    # Bois lamellé-collé, 45 min : x_c,n = 0,70 mm/min × 45 min = 31,5 mm ; x_t = 7 mm
    # 175 mm - 2 × (31,5 mm + 7 mm) = 175 mm - 77 mm = 98 mm
    assert b6.dimension_effective(175.0, 2, 31.5, 7.0) == pytest.approx(98.0)


def test_dimension_effective_x_t_reduite_t_10_min():
    # t = 10 min < 20 min : x_t = 10 / 20 × 7 = 3,5 mm ; x_c,n = 0,80 mm/min × 10 min = 8 mm
    # 89 mm - 1 × (8 mm + 3,5 mm) = 77,5 mm
    assert b6.dimension_effective(89.0, 1, 8.0, 3.5) == pytest.approx(77.5)


def test_section_effective_qui_disparait():
    # 89 mm - 2 × 55 mm = -21 mm : aucune section effective
    with pytest.raises(ValueError, match="Aucune section effective"):
        b6.dimension_effective(89.0, 2, 48.0, 7.0)
    # Exactement nulle : 110 mm - 2 × 55 mm = 0 mm, refusée aussi
    with pytest.raises(ValueError, match="Aucune section effective"):
        b6.dimension_effective(110.0, 2, 48.0, 7.0)


@pytest.mark.parametrize("faces", [-1, 3, 1.5, "2"])
def test_nombre_de_faces_invalide(faces):
    with pytest.raises(ValueError, match="0, 1 ou 2"):
        b6.dimension_effective(241.0, faces, 48.0, 7.0)


@pytest.mark.parametrize(
    "dimension, x_c, x_t, message",
    [
        (0.0, 48.0, 7.0, "dimension initiale"),
        (-241.0, 48.0, 7.0, "dimension initiale"),
        (241.0, 0.0, 7.0, "x_c"),
        (241.0, -48.0, 7.0, "x_c"),
        (241.0, 48.0, 0.0, "x_t"),
        (241.0, 48.0, -7.0, "x_t"),
    ],
)
def test_valeurs_non_positives_refusees(dimension, x_c, x_t, message):
    with pytest.raises(ValueError, match=message):
        b6.dimension_effective(dimension, 1, x_c, x_t)


@pytest.mark.parametrize(
    "largeur, faces_largeur, hauteur, faces_hauteur, attendu",
    [
        (69.9, 2, 186.0, 1, True),  # deux côtés exposés, 69,9 mm < 70 mm
        (70.0, 2, 186.0, 1, False),  # exactement 70 mm : « inférieure à » 70 mm seulement
        (131.0, 2, 186.0, 1, False),
        # Poutre exposée sur 3 faces : largeur 120 mm (2 faces), hauteur 60 mm (1 face).
        # L'élément est chauffé sur des faces parallèles (les côtés) et sa plus petite dimension
        # effective est 60 mm < 70 mm, même si elle est dans l'autre direction.
        (120.0, 2, 60.0, 1, True),
        (120.0, 1, 60.0, 2, True),  # dessus et dessous exposés
        (50.0, 1, 60.0, 1, False),  # aucune paire de faces parallèles exposée
        (50.0, 0, 60.0, 0, False),
    ],
)
def test_note_du_tableau_B_2(largeur, faces_largeur, hauteur, faces_hauteur, attendu):
    resultat = b6.analyse_de_transfert_de_chaleur_possiblement_necessaire(
        largeur, faces_largeur, hauteur, faces_hauteur
    )
    assert resultat is attendu


# B.6.2, note du tableau B.2 : refus du calcul (décision de l'utilisateur, PR #176)
def test_refus_sous_70_mm_avec_faces_paralleles():
    # 69 mm entre les deux faces latérales exposées : refusé
    with pytest.raises(ValueError, match="70 mm"):
        b6.verifier_la_dimension_effective_minimale(69.0, 2, 200.0, 1)


def test_pas_de_refus_a_70_mm_ou_avec_une_seule_face():
    b6.verifier_la_dimension_effective_minimale(70.0, 2, 200.0, 1)  # exactement 70 mm : « inférieure à »
    b6.verifier_la_dimension_effective_minimale(60.0, 1, 200.0, 1)  # aucune paire de faces opposées


# B.4.1 : choix de x_c selon les coins exposés (décision de l'utilisateur, PR #176)
@pytest.mark.parametrize(
    "faces_largeur, faces_hauteur, attendu",
    [(0, 1, False), (0, 2, False), (2, 0, False), (1, 1, True), (2, 1, True), (2, 2, True)],
)
def test_coin_expose(faces_largeur, faces_hauteur, attendu):
    assert b6.coin_expose(faces_largeur, faces_hauteur) is attendu


def test_x_c_selon_les_coins():
    # Bois de sciage, 60 min : x_c,0 = 0,65 mm/min × 60 min = 39 mm ; x_c,n = 0,80 mm/min × 60 min = 48 mm
    assert b6.x_c_selon_les_coins(b6.B3.BOIS_ET_PLATELAGE, 60, False) == pytest.approx(39.0)
    assert b6.x_c_selon_les_coins(b6.B3.BOIS_ET_PLATELAGE, 60, True) == pytest.approx(48.0)


def test_resistance_prevue_moyenne():
    # f_b = 9,8 MPa × K_fi = 1,5 (bois de sciage) = 14,7 MPa
    assert b6.resistance_prevue_moyenne(9.8, 1.5) == pytest.approx(14.7)
