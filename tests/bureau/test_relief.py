"""
Tests de bureau/relief.py : images des reliefs et des icônes de la calculatrice de bureau (sans fenêtre).

Valeurs attendues déduites à la main de la définition du masque (0 : ombre ; 60 : aucune ombre ;
120 : lumière ; 121 à 240 : contour ; 241 : intérieur plat).
"""

import struct
import zlib

import pytest

from bureau.relief import (
    INTERIEUR,
    PLAT,
    distance_a_la_lune,
    distance_au_crochet,
    distance_au_soleil,
    image_opaque,
    image_transparente,
    masque_arrondi,
    masque_d_icone,
    table_des_couleurs,
)

FOND, CLAIR, SOMBRE, CONTOUR = "#808080", "#FFFFFF", "#000000", "#FF0000"


def pixel(masque: bytes, largeur: int, x: int, y: int) -> int:
    return masque[y * largeur + x]


def test_relief_lumiere_en_haut_a_gauche_et_ombre_en_bas_a_droite():
    # Forme de 80 x 40 px au milieu d'une image de 100 x 60 px (marge de 10 px)
    masque = masque_arrondi(100, 60, 10, 12, 3, 6, creux=False)
    assert len(masque) == 100 * 60
    assert pixel(masque, 100, 50, 30) == INTERIEUR  # centre : plat
    assert PLAT < pixel(masque, 100, 50, 8) <= 120  # juste au-dessus de la forme : lumière
    assert PLAT < pixel(masque, 100, 8, 30) <= 120  # juste à gauche : lumière
    assert 0 <= pixel(masque, 100, 50, 51) < PLAT  # juste en dessous : ombre
    assert 0 <= pixel(masque, 100, 91, 30) < PLAT  # juste à droite : ombre
    # Bord en haut (y = 10) : contour plein (degré 8), donc de 121 + 7 x 15 = 226 à 240
    assert 226 <= pixel(masque, 100, 50, 10) <= 240


def test_creux_ombre_a_l_interieur_et_inversee():
    masque = masque_arrondi(100, 60, 0, 12, 3, 6, creux=True)
    assert pixel(masque, 100, 50, 30) == INTERIEUR
    assert 0 <= pixel(masque, 100, 50, 2) < PLAT  # sous le bord du haut : ombre
    assert PLAT < pixel(masque, 100, 50, 57) <= 120  # au-dessus du bord du bas : lumière
    assert pixel(masque, 100, 0, 0) == PLAT  # hors de la forme (coin arrondi) : couleur de la fenêtre


@pytest.mark.parametrize("creux", [False, True])
@pytest.mark.parametrize("largeur, hauteur", [(100, 60), (101, 61), (45, 45), (46, 27)])
def test_lumiere_et_ombre_symetriques(largeur, hauteur, creux):
    """Un pixel et son opposé (demi-tour) ont des ombres contraires : leur moyenne est 60, donc aucune."""
    masque = masque_arrondi(largeur, hauteur, 7, 99, 2, 5, creux)
    for valeur, opposee in zip(masque, reversed(masque)):
        if valeur < 121:
            assert valeur + opposee == 2 * PLAT
        else:
            assert opposee >= 121  # contour et intérieur : les mêmes des deux côtés


def test_etirement_sans_effet_sur_les_coins():
    """Une forme plus grande a exactement les mêmes coins : seuls le milieu et les côtés s'allongent."""
    petite, grande = (masque_arrondi(largeur, hauteur, 14, 20, 4, 9, creux=False)
                      for largeur, hauteur in ((120, 110), (478, 162)))
    for y in range(40):
        assert petite[y * 120:y * 120 + 40] == grande[y * 478:y * 478 + 40]  # haut à gauche
        assert petite[-(y * 120 + 40):][:40] == grande[-(y * 478 + 40):][:40]  # bas à droite


def test_icones():
    masque = masque_d_icone(24, distance_au_crochet, 3)
    # Le crochet passe par (10, 18) : pixel opaque (degré 8, sans ombre : 121 + 105 + 7 = 233)
    assert pixel(masque, 24, 9, 17) == 233
    assert pixel(masque, 24, 0, 0) == PLAT  # loin du trait : rien
    assert distance_au_soleil(16, 12) == pytest.approx(0)  # cercle de rayon 4 centré à (12, 12)
    assert distance_au_soleil(12, 12) == pytest.approx(4)
    assert distance_a_la_lune(3, 12.5) == pytest.approx(0)  # bord gauche : 11.5 - 8.5 = 3


def test_table_des_couleurs():
    couleurs = table_des_couleurs(FOND, CLAIR, SOMBRE, CONTOUR)
    assert len(couleurs) == 242
    assert couleurs[0] == "#000000"  # ombre complète
    assert couleurs[PLAT] == couleurs[INTERIEUR].lower() == "#808080"  # plat : couleur du fond
    assert couleurs[120] == "#ffffff"  # lumière complète
    assert couleurs[233] == "#ff0000"  # contour plein
    # Demi-force : à mi-chemin entre le fond (128) et le noir, 128 / 2 = 64 = 0x40
    assert table_des_couleurs(FOND, CLAIR, SOMBRE, CONTOUR, 0.5)[0] == "#404040"


def test_image_opaque():
    couleurs = table_des_couleurs(FOND, CLAIR, SOMBRE, CONTOUR)
    assert image_opaque(bytes([0, 60, 120, 233]), 2, 2, couleurs) == (
        b"P6 2 2 255\n" + bytes([0, 0, 0, 128, 128, 128, 255, 255, 255, 255, 0, 0]))


def test_image_transparente():
    image = image_transparente(bytes([0, 60, 233, 241]), 2, 2, FOND, CLAIR, SOMBRE, CONTOUR)
    assert image.startswith(b"\x89PNG\r\n\x1a\n")
    blocs, position = {}, 8
    while position < len(image):
        longueur, nom = struct.unpack(">I4s", image[position:position + 8])
        contenu = image[position + 8:position + 8 + longueur]
        assert struct.unpack(">I", image[position + 8 + longueur:][:4])[0] == zlib.crc32(nom + contenu)
        blocs[nom] = contenu
        position += longueur + 12
    assert zlib.decompress(blocs[b"IDAT"]) == bytes([0, 0, 60, 0, 233, 241])  # un 0 au début des lignes
    # Opacités : ombre complète, rien, contour plein et intérieur
    assert [blocs[b"tRNS"][v] for v in (0, 60, 233, 241)] == [255, 0, 255, 255]
    assert blocs[b"PLTE"][3 * 233:3 * 234] == bytes([255, 0, 0])
