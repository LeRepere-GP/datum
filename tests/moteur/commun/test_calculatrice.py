"""
Tests de moteur/commun/calculatrice.py : calculatrice d'unités (issue #100).

Valeurs attendues calculées à la main avec les facteurs exacts : 1 po = 25.4 mm ; 1 pi = 304.8 mm ;
1 lb = 4.448 221 615 260 5 N.
"""

import pytest

from moteur.commun.calculatrice import calculer

LB = 4.4482216152605  # N


# (texte, unité de sortie, valeur attendue dans cette unité)
@pytest.mark.parametrize(
    "texte, unite, attendu",
    [
        # Exemples de l'utilisateur (issue #100)
        # 8 po x 600 mm = 203.2 mm x 600 mm = 121 920 mm² = 0.12192 m²
        ('8" x 600 mm en m²', None, 0.12192),
        ('8" x 600 mm en m2?', None, 0.12192),
        # 400 lb = 1779.289 N ; 3 po x 3.25 po = 9.75 po² = 6290.31 mm² ;
        # 1779.289 N / 6290.31 mm² = 0.282 862 MPa = 282.862 kPa (vérif. : 41.026 psi x 6.894 76 kPa/psi)
        ('400 lb sur 3 po x 3 1/4" en kPa', None, 282.862),
        # 2 mm x 685.8 mm = 1371.6 mm² ; 1371.6 mm² / 92 903.04 mm²/pi² = 0.014 763 78 pi²
        ("2 mm * 27 po en pi²", None, 0.01476378),  # = 54 mm·po / (144 po²/pi² x 25.4 mm/po)
        # Analyse dimensionnelle
        ("3 pi * 4 pi", "pi²", 12.0),
        ("3 pi * 4 pi", "m²", 1.1148364),  # 914.4 mm x 1219.2 mm = 1 114 836 mm² = 1.114 836 m²
        ("5 kN * 2 m", "kN·m", 10.0),  # 5000 N x 2000 mm = 1e7 N·mm = 10 kN·m
        ("5 kN-m", "kN·m", 5.0),
        ("5 kn.m", "N·mm", 5e6),
        ("1 kip·pi", "kN·m", 1.3558179),  # 4448.22 N x 304.8 mm = 1 355 818 N·mm = 1.355 818 kN·m
        ("3 kN/m", "lb/pi", 205.5652),  # 3 N/mm x 304.8 mm/pi / 4.448 22 N/lb = 205.565 lb/pi
        ("100 psf x 12 pi", "plf", 1200.0),
        ("2.4 kPa * 3 m", "kN/m", 7.2),  # 0.0024 N/mm² x 3000 mm = 7.2 N/mm = 7.2 kN/m
        ("12 kN / (3 m * 2 m)", "kPa", 2.0),  # 12 000 N / 6e6 mm² = 0.002 MPa = 2 kPa
        ("(38 mm)^2 * 235 mm / 6", "mm³", 56556.67),  # 1444 x 235 / 6 = 339 340 / 6 = 56 556.67 mm³
        ("38 mm * (235 mm)^2 / 6", "mm³", 349758.33),  # b d² / 6 = 38 x 235² / 6 = 349 758.33 mm³
        ("38 mm x 235 mm^2", "mm³", 8930.0),  # « mm^2 » est l'unité mm² : 38 mm x 235 mm²
        ("1 m^3", "pi³", 35.314667),  # 1e9 mm³ / 28 316 846.6 mm³/pi³ = 35.314 667 pi³
        ("1 po^4", "mm⁴", 416231.43),  # 25.4⁴ = 416 231.43 mm⁴
        # Unités de pression, de charge répartie et de poids volumique
        ("1 psf", "Pa", 47.880259),  # 4.448 22 N / 92 903.04 mm² = 4.788 03e-5 MPa = 47.880 Pa
        ("1 psi", "kPa", 6.8947573),  # 4.448 22 N / 645.16 mm² = 0.006 894 76 MPa
        ("1 ksi", "MPa", 6.8947573),
        ("1 ksf", "kPa", 47.880259),
        ("12 GPa", "MPa", 12000.0),
        ("1 plf", "N/m", 14.593903),  # 4.448 22 N / 304.8 mm = 0.014 594 N/mm = 14.594 N/m
        ("1 klf", "kN/m", 14.593903),
        ("1 pcf", "kN/m³", 0.15708746),  # 4.448 22 N / 28 316 846.6 mm³ = 1.5709e-7 N/mm³
        # Kilogrammes et tonnes : poids avec g = 9.806 65 m/s² (datum-retours #26). La livre
        # internationale est 0.453 592 37 kg exactement : 1 lb = 0.453 592 37 kg x 9.806 65 m/s² = 4.448 22 N.
        ("2000 lb en kg", None, 907.18474),  # 2000 x 0.453 592 37 kg = 907.184 74 kg
        ("1 lb", "kgf", 0.45359237),
        ("1 kip", "kg", 453.59237),  # 1000 lb x 0.453 592 37 kg/lb
        ("1 t", "kN", 9.80665),  # 1000 kg x 9.806 65 m/s² = 9806.65 N
        ("3 tonnes", "kN", 29.41995),  # 3 x 9.806 65 kN
        ("1 tonne", "lb", 2204.6226),  # 1000 kg / 0.453 592 37 kg/lb = 2204.623 lb
        ("5 kN en t", None, 0.50985811),  # 5000 N / 9806.65 N/t = 0.509 858 t
        ("50 kg/m²", "kPa", 0.4903325),  # 490.3325 N / 1e6 mm² = 4.903e-4 MPa = 0.490 kPa
        ("100 kg x 2 m", "kN·m", 1.96133),  # 980.665 N x 2000 mm = 1 961 330 N·mm
        # Mêmes règles que les champs (lire_grandeur)
        ("8'2\"", "po", 98.0),  # le 2 après ' est des pouces, pas un exposant
        ("8 pi 6", "po", 102.0),
        ("3 pi 2 1/4 po", "mm", 971.55),  # 914.4 mm + 57.15 mm
        ("2 + 3 po", "po", 5.0),
        ("(2+3)/2 po", "po", 2.5),
        ("(2+3)/2 kN/m", "kN/m", 2.5),
        ("50% de 4 kn", "kN", 2.0),
        ("1,5 m -> mm", None, 1500.0),
        ("40 000 lb en kN", None, 177.92886),  # 40 000 x 4.448 22 N = 177 928.86 N
        # « / » de gauche à droite (pas comme « sur ») : 400 lb / 3 po x 3 po = 400 lb
        ("400 lb / 3 po x 3 po", "lb", 400.0),
    ],
)
def test_calculer(texte, unite, attendu):
    calcul = calculer(texte)
    assert calcul.dans(unite or calcul.unite_demandee) == pytest.approx(attendu, rel=1e-6)


@pytest.mark.parametrize(
    "texte, nom",
    [
        ("3 po", "longueur"),
        ("3 po * 4 po", "aire"),
        ("3 po^3", "volume ou module de section"),
        ("3 po^4", "moment d'inertie"),
        ("3 lb", "force"),
        ("3 lb·pi", "moment"),
        ("3 plf", "charge répartie"),
        ("3 psf", "pression ou contrainte"),
        ("3 pcf", "poids volumique"),
        ("2x10", "nombre"),
        ("3 kN / po^4", "N/mm⁴"),  # dimension sans nom : unité de base
    ],
)
def test_nom_de_la_dimension(texte, nom):
    assert calculer(texte).nom == nom


def test_valeur_de_base_et_unites_proposees():
    calcul = calculer("3 kN/m")
    assert calcul.valeur == pytest.approx(3.0)  # N/mm
    assert calcul.dimension == (-1, 1)
    assert calcul.unite_demandee is None
    assert "lb/pi" in calcul.unites_proposees
    for unite in calcul.unites_proposees:  # chaque unité proposée se lit et convient
        calcul.dans(unite)
    assert calculer("3 kN / po^4").unites_proposees == ()


@pytest.mark.parametrize(
    "texte, message",
    [
        ("3 po + 2 kN", "addition d'unités incompatibles"),
        ('8" x 600 mm en pi', "mm² ne peut pas être affiché en pi"),
        ("3 po en kN", "mm ne peut pas être affiché en kN"),
        ("5 en truc", "unité inconnue : truc"),
        ("", "valeur vide"),
        ("   ?", "valeur vide"),
        ("3 po / 0", "division par zéro"),
        ("3 truc", "texte illisible"),
        ("2 ^ 1.5", "exposant invalide"),
        ("2 ^ (3 po)", "exposant invalide"),
        ("(3 po", "texte illisible"),
    ],
)
def test_refus(texte, message):
    with pytest.raises(ValueError, match=message):
        calculer(texte)


def test_dans_une_unite_inconnue_ou_incompatible():
    calcul = calculer("3 kN")
    assert calcul.dans("lb") == pytest.approx(3000 / LB)  # 674.43 lb
    with pytest.raises(ValueError, match="unité inconnue"):
        calcul.dans("truc")
    with pytest.raises(ValueError, match="N ne peut pas être affiché en m"):
        calcul.dans("m")


# ---- Textes du résultat (partagés par la page Streamlit et l'application de bureau) ----
# Déplacés de pages/2_Calculatrice d unites.py vers le moteur pour que la calculatrice de bureau
# (bureau/calculatrice_unites.py) affiche exactement le même résultat. 3 chiffres significatifs par défaut.


def test_textes_du_resultat_unite_demandee_en_premier():
    from moteur.commun.calculatrice import textes_du_resultat

    # 8 po x 600 mm = 203.2 mm x 600 mm = 121 920 mm² = 0.121 92 m² = 189.0 po² = 1.312 pi²
    # (121 920 mm² / 645.16 mm²/po² = 188.98 po² ; / 92 903.04 mm²/pi² = 1.3123 pi²)
    principal, conversions = textes_du_resultat(calculer('8" x 600 mm en m²'))
    assert principal == "0.122 m²"
    assert conversions == ["122000 mm²", "189 po²", "1.31 pi²"]  # m² n'est pas répété


def test_textes_du_resultat_sans_unite_demandee_et_chiffres():
    from moteur.commun.calculatrice import textes_du_resultat

    # 5 kN x 2 m = 10 kN·m = 10 000 000 N·mm ; 10 000 000 N·mm / (4.448 22 N x 25.4 mm = 112.985 N·mm/lb·po)
    # = 88 507 lb·po = 7375.6 lb·pi = 7.3756 kip·pi ; avec 5 chiffres : 88 507 lb·po (88 507.46)
    principal, conversions = textes_du_resultat(calculer("5 kN * 2 m"))
    assert principal == "10.0 kN·m"  # première unité proposée (métrique)
    assert conversions == ["10000000 N·mm", "88500 lb·po", "7380 lb·pi", "7.38 kip·pi"]
    assert textes_du_resultat(calculer("5 kN * 2 m"), 5)[1][1] == "88507 lb·po"
    # Nombre sans unité : le nombre seul, sans conversion (3 x 4 = 12)
    assert textes_du_resultat(calculer("3*4")) == ("12.0", [])


def test_symboles_de_pouce_et_de_pied_colles_au_x():
    # Retour de Gabriel (16 déc.) : « 30 lb sur 3"x3" en kpa » était refusé, alors que « 3" x 3" »
    # fonctionnait. Les symboles " et ' acceptent maintenant une lettre collée (le « x »).
    # 3 po x 3 po = 76.2 mm x 76.2 mm = 5806.44 mm²
    assert calculer('3"x3"').dans("mm²") == pytest.approx(5806.44)
    # 30 lb / 9 po² = 133.447 N / 5806.44 mm² = 0.022 982 MPa = 22.98 kPa
    assert calculer('30 lb sur 3"x3" en kpa').dans("kPa") == pytest.approx(30 * LB / 5806.44 * 1000)
    # 8 pi x 10 pi = 2438.4 mm x 3048 mm = 7 432 243 mm² = 80 pi²
    assert calculer("8'x10'").dans("pi²") == pytest.approx(80)
    # 8 pi 2 po x 1 pi = 2489.2 mm x 304.8 mm = 758 708 mm² (pieds et pouces juxtaposés gardés)
    assert calculer("8'2\"x1'").dans("mm²") == pytest.approx(2489.2 * 304.8)
    # 3 po x 3 po x 2 po = 18 po³
    assert calculer('3"x3"x2"').dans("po³") == pytest.approx(18)


# Racine carrée (datum-retours #29) : racine(...), sqrt(...), √(...) et « racine de 8 »
# (écritures décidées par l'utilisateur le 17 déc. 2026). Les exposants des unités sont divisés par 2.
@pytest.mark.parametrize(
    "texte, unite, attendu",
    [
        # racine de 8 = 2.828 427 (sans unité)
        ("racine de 8", None, 2.8284271),
        ("√8", None, 2.8284271),
        ("sqrt(16)", None, 4),
        ("SQRT(16)", None, 4),  # majuscules acceptées
        # racine(2 m²) = 1.414 214 m = 1414.214 mm
        ("racine(2 m²)", "mm", 1414.2136),
        ("racine(2 m²) en m", None, 1.4142136),
        # √(144 po²) = 12 po = 304.8 mm
        ("√(144 po²)", "po", 12),
        ("sqrt(144 po²)", "mm", 304.8),
        # Sans parenthèses, l'unité appartient à la racine : racine de 144 po² = 12 po (pas 12 po²)
        ("racine de 144 po²", "po", 12),
        ("√144 po²", "po", 12),
        # √(9 mm⁴) = 3 mm²
        ("√(9 mm⁴)", "mm²", 3),
        # √(25 kPa x 4000 kPa) = √(100 000 kPa²) = 316.228 kPa
        ("√(25 kPa x 4 MPa)", "kPa", 316.22777),
        # Sans parenthèses, la racine ne porte que sur une valeur : (racine de 8) x 2 = 5.656 854
        ("racine de 8 x 2", None, 5.6568542),
        ("racine de 4 + 1", None, 3),
        # 2 x racine de 9 po² = 2 x 3 po = 6 po
        ("2 x racine de 9 po²", "po", 6),
        ("2 x √9", None, 6),
        # Parenthèses après « racine de » : racine de (2 + 2) = 2
        ("racine de (2+2)", None, 2),
        # La règle de l'unité à la toute fin reste valable avec des parenthèses : racine(2+2) po = 2 po
        ("racine(2+2) po", "po", 2),
        # Racine sans parenthèses à l'intérieur de parenthèses : la règle de l'unité à la fin s'applique
        # au résultat, comme pour « (2)/(2) po » : 2 / (√4) = 1 -> 1 po (revue de la PR #185)
        ("2/(√4) po", "po", 1),
        ("4/(racine de 4) po", "po", 2),
        # Racine, puis puissance et signe : (√4)² = 4 ; -√4 = -2
        ("√(4)^2", None, 4),
        ("-√4", None, -2),
        # Pourcentage : racine de 50 % = √0.5 = 0.707 107
        ("racine de 50%", None, 0.7071068),
    ],
)
def test_racine_carree(texte, unite, attendu):
    calcul = calculer(texte)
    unite = unite or calcul.unite_demandee  # unité du test, sinon celle écrite après « en »
    valeur = calcul.dans(unite) if unite else calcul.valeur  # sans unité : le nombre seul
    assert valeur == pytest.approx(attendu, rel=1e-6)


@pytest.mark.parametrize(
    "texte, message",
    [
        ("√(-4)", "racine d'un nombre négatif"),
        ("racine de 5 kN", "exposant impair"),  # √kN : pas d'unité connue
        ("√(8 m³)", "exposant impair"),
        ("racine(5 kN*m)", "exposant impair"),
        # Sans parenthèses, seule la première valeur est sous la racine : l'indice le dit
        ("racine de 2 pi x 10 po", "sans parenthèses"),
        ("racine 8", "illisible"),  # « racine » sans parenthèses exige « de »
        ("sqrt 8", "illisible"),  # « sqrt » exige des parenthèses
        ("racine de", "illisible"),
    ],
)
def test_racine_carree_refus(texte, message):
    with pytest.raises(ValueError, match=message):
        calculer(texte)


@pytest.mark.parametrize(
    ("texte", "unite", "attendu"),
    [
        # Unité gardée après un calcul, comme dans les champs (revue, issue #180, bloc 7)
        ("(2 po + 3 po) + 4", "po", 9.0),
        ("4 + (2 po + 3 po)", "po", 9.0),
        ("(5 lb + 2 lb) + 3", "lb", 10.0),
        ("5 po / (6 po / 2 pi) + 4", "po", 24.0),  # 5 po / (6/24) = 20 po, + 4 po
        # Espace de milliers devant une division
        ("40 000/2 N", "N", 20000.0),
        ("2 500/2 N", "N", 1250.0),
        ("40 000/2 000 kN", "kN", 20.0),
        ("2 500/2 N * 3 m", "kN·m", 3.75),  # 1250 N x 3 m = 3750 N·m
    ],
)
def test_unite_gardee_et_milliers(texte, unite, attendu):
    assert calculer(texte).dans(unite) == pytest.approx(attendu)


def test_milliers_ou_fraction_ambigu():
    with pytest.raises(ValueError, match="ambiguë"):
        calculer("2 500/800 kN")


@pytest.mark.parametrize(
    ("texte", "unite", "attendu"),
    [
        # Pourcentage ajouté à une valeur, comme dans les champs (décision de Gabriel, 31 déc. 2026)
        ("10 kN + 10%", "kN", 11.0),
        ("10 kN - 10%", "kN", 9.0),
        ("10 kN + 5 kN + 10%", "kN", 16.5),
        ("100 psf + 15% en psf", "psf", 115.0),
        ("3 pi * 4 pi + 50%", "pi²", 18.0),  # 12 pi² x 1.50
        ("400 lb sur 2 po² + 10%", "psi", 220.0),  # 200 psi x 1.10
        ("10 kN + 50% de 4 kN", "kN", 12.0),
    ],
)
def test_pourcentage_ajoute_a_une_valeur(texte, unite, attendu):
    assert calculer(texte).dans(unite) == pytest.approx(attendu)


def test_pourcentages_sans_unite():
    assert calculer("100 + 10%").valeur == pytest.approx(110.0)
    assert calculer("100% + 15%").valeur == pytest.approx(1.15)
    with pytest.raises(ValueError, match="pourcentage devant une valeur"):
        calculer("10% + 10 kN")
