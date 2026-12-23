"""
Reliefs doux de la calculatrice de bureau (style « doux » approuvé par Gabriel, maquette « Clous en style
doux ») : ombres floues autour ou à l'intérieur d'un rectangle arrondi et petites icônes lissées. Aucune
fenêtre ici : ce module calcule seulement les octets des images (testé seul, sans Tkinter).

Tkinter n'a ni ombre floue ni dessin lissé. Une bibliothèque d'images (Pillow) grossirait l'exécutable et
ralentirait son ouverture : les images sont donc calculées ici avec Python seulement, en deux étapes.

1. Un masque (un octet par pixel) dit ce que contient chaque pixel, sans couleur : éclairé, ombragé,
   contour ou plat. Il est calculé une seule fois par forme et gardé en mémoire. Seuls les coins sont
   calculés : les côtés et le centre sont répétés, donc une grande carte ne coûte pas plus qu'une petite.
2. Une table de 256 couleurs (le thème et l'état) colore le masque avec bytes.translate(), très rapide.
   Un fondu (survol, clair ou sombre) ne change que la table, jamais le masque.

Valeurs du masque :
- 0 à 120 : ombre (0 : la plus sombre ; 60 : aucune ; 120 : la plus éclairée) ;
- 121 à 240 : contour, avec 8 degrés d'opacité (bord lissé) par-dessus 15 degrés d'ombre ;
- 241 : intérieur plat de la forme (couleur du fond, opaque dans une image transparente).
"""

import math
import struct
import zlib
from collections.abc import Callable, Sequence
from functools import lru_cache

from bureau.animation import composantes, melanger

PLAT = 60  # aucune ombre
INTERIEUR = 241
_PREMIER_CONTOUR = 121
_DEGRES_DE_CONTOUR = 8
_DEGRES_D_OMBRE = 7  # sous un contour : -7 (sombre) à +7 (éclairé)


def _valeur_du_contour(opacite: float, ombre: int) -> int | None:
    """
    Valeur du masque d'un pixel de contour.

    Args:
        opacite (float): Part du pixel couverte par le contour, de 0 à 1.
        ombre (int): Ombre sous le contour, de -60 (sombre) à +60 (éclairée).

    Returns:
        int | None: Valeur de 121 à 240 ; None si le contour ne couvre pas ce pixel.
    """
    degre = round(opacite * _DEGRES_DE_CONTOUR)
    if degre <= 0:
        return None
    dessous = round(ombre / PLAT * _DEGRES_D_OMBRE)
    return _PREMIER_CONTOUR + (min(degre, _DEGRES_DE_CONTOUR) - 1) * 15 + dessous + _DEGRES_D_OMBRE


# Même pixel vu de l'autre côté du centre de la forme : la lumière y devient ombre et l'ombre, lumière
_INVERSION = bytes([2 * PLAT - v for v in range(_PREMIER_CONTOUR)]
                   + [_PREMIER_CONTOUR + v // 15 * 15 + 14 - v % 15 for v in range(120)]
                   + list(range(INTERIEUR, 256)))


@lru_cache(maxsize=64)
def _coins(largeur: int, hauteur: int, marge: int, rayon: float, decalage: int, flou: float, creux: bool,
           epaisseur: float) -> tuple[bytes, ...]:
    """
    Lignes du masque d'une petite forme (les coins et le milieu des côtés), que masque_arrondi() étire.
    Deux boutons de même hauteur ont les mêmes coins : ils ne sont calculés qu'une fois.

    Args:
        Comme masque_arrondi() ; largeur et hauteur sont déjà réduites et le rayon, déjà borné.

    Returns:
        tuple[bytes, ...]: Une suite de `largeur` octets par ligne.
    """
    # Distance signée au bord de la forme (négative à l'intérieur) du centre de chaque pixel. L'image est
    # élargie de `decalage` de chaque côté pour lire aussi les distances de la forme décalée. La forme est
    # symétrique : le quart en haut à gauche suffit.
    largeur_elargie, hauteur_elargie = largeur + 2 * decalage, hauteur + 2 * decalage
    bord = marge + decalage

    def ecarts(taille: int) -> list[float]:
        """Distance de chaque pixel au centre du coin, le long d'un axe (positive vers l'extérieur)."""
        return [bord + rayon - (i + 0.5) for i in range((taille + 1) // 2)]

    colonnes, lignes = ecarts(largeur_elargie), ecarts(hauteur_elargie)
    hypotenuse = math.hypot
    distances = []
    for dy in lignes:
        if dy <= 0:  # à côté du coin : seule la distance au côté le plus proche compte
            quart = [(dx if dx > dy else dy) - rayon for dx in colonnes]
        else:
            quart = [(hypotenuse(dx, dy) if dx > 0 else dy) - rayon for dx in colonnes]
        distances.append(quart + quart[:largeur_elargie // 2][::-1])
    distances += distances[:hauteur_elargie // 2][::-1]

    # Ombre d'une forme floutée, par quart de pixel de distance : 60 bien à l'intérieur, 0 bien à
    # l'extérieur, demi-valeur au bord
    ecart_type = flou / 2 * math.sqrt(2)
    portee = math.ceil(flou * 1.5)  # au-delà, l'ombre est négligeable (moins de 1 niveau sur 60)
    table = [round(PLAT * 0.5 * math.erfc((i / 4 - portee) / ecart_type)) for i in range(8 * portee + 1)]
    # Les lignes utiles seulement : la moitié du haut et la forme décalée vers le bas
    ombres = [[PLAT if d <= -portee else 0 if d >= portee else table[int((d + portee) * 4)] for d in ligne]
              for ligne in distances[:(hauteur + 1) // 2 + 2 * decalage]]

    signe = -1 if creux else 1
    demi = epaisseur / 2
    rangees = []
    # Le bas de la forme est le haut tourné d'un demi-tour, lumière et ombre inversées
    for y in range((hauteur + 1) // 2):
        # Forme décalée vers le haut à gauche (lumière) et vers le bas à droite (ombre)
        lumiere = ombres[y + 2 * decalage][2 * decalage:]
        proches = distances[y + decalage][decalage:decalage + largeur]
        rangee = bytearray()
        for d, clair, sombre in zip(proches, lumiere, ombres[y]):
            interieur = d < -demi
            niveau = signe * (clair - sombre) if interieur == creux else 0
            valeur = None
            if -epaisseur - 1 < d < 1:
                # Contour centré à une demi-épaisseur à l'intérieur du bord, lissé sur un pixel
                opacite = min(max(0.5 + demi - abs(d + demi), 0.0), 1.0)
                valeur = _valeur_du_contour(opacite, niveau)
            if valeur is None:
                valeur = PLAT + niveau if niveau or not interieur else INTERIEUR
            rangee.append(valeur)
        rangees.append(bytes(rangee))
    return tuple(rangees + [r.translate(_INVERSION)[::-1] for r in rangees[:hauteur // 2][::-1]])


def masque_arrondi(largeur: int, hauteur: int, marge: int, rayon: float, decalage: int, flou: float,
                   creux: bool, epaisseur: float = 1.0) -> bytes:
    """
    Masque d'un rectangle arrondi en relief ou en creux, éclairé par le coin en haut à gauche.

    En relief, l'ombre est autour de la forme (sombre en bas à droite, claire en haut à gauche). En creux,
    elle est à l'intérieur et inversée. Même principe que box-shadow en CSS : la forme est décalée, puis
    floutée ; le flou est approché par la distance au bord de la forme.

    Args:
        largeur, hauteur (int): Taille de l'image, en pixels.
        marge (int): Espace entre le bord de l'image et la forme, en pixels (place de l'ombre en relief).
        rayon (float): Rayon des coins, en pixels (borné à la moitié de la forme : pilule ou cercle).
        decalage (int): Décalage des ombres, en pixels.
        flou (float): Largeur du flou, en pixels.
        creux (bool): True : en creux ; False : en relief.
        epaisseur (float, optional): Épaisseur du contour, en pixels. Default to 1.0.

    Returns:
        bytes: Masque de largeur x hauteur octets, ligne par ligne.
    """
    rayon = min(rayon, (largeur - 2 * marge) / 2, (hauteur - 2 * marge) / 2)
    # Au-delà de cette distance du bord, tout est uniforme le long d'un côté : on calcule une forme
    # réduite (2 coins et un pixel au milieu), puis on répète ce pixel du milieu
    coin = math.ceil(marge + rayon + decalage + flou) + 1
    petite_largeur, petite_hauteur = min(largeur, 2 * coin + 1), min(hauteur, 2 * coin + 1)
    coins = _coins(petite_largeur, petite_hauteur, marge, rayon, decalage, flou, creux, epaisseur)
    milieu, ajout = petite_largeur // 2, largeur - petite_largeur
    rangees = [r[:milieu] + r[milieu:milieu + 1] * ajout + r[milieu:] for r in coins]
    milieu = petite_hauteur // 2
    return b"".join(rangees[:milieu] + [rangees[milieu]] * (hauteur - petite_hauteur) + rangees[milieu:])


# ---- icônes : traits lissés, dessinés dans un carré de 24 unités (comme les icônes de la maquette) ----
def _distance_au_segment(x: float, y: float, segment: Sequence[float]) -> float:
    """Distance du point (x, y) au segment (x1, y1, x2, y2)."""
    x1, y1, x2, y2 = segment
    dx, dy = x2 - x1, y2 - y1
    t = min(max(((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy), 0.0), 1.0)
    return math.hypot(x - x1 - t * dx, y - y1 - t * dy)


def distance_au_crochet(x: float, y: float) -> float:
    """Distance au trait d'un crochet (bas à gauche, puis haut à droite)."""
    return min(_distance_au_segment(x, y, (5, 13, 10, 18)), _distance_au_segment(x, y, (10, 18, 19, 7)))


# 8 rayons du soleil, de 7.5 à 10 unités du centre (12, 12)
_RAYONS = [(12 + 7.5 * math.cos(a), 12 + 7.5 * math.sin(a), 12 + 10 * math.cos(a), 12 + 10 * math.sin(a))
           for a in (i * math.pi / 4 for i in range(8))]


def distance_au_soleil(x: float, y: float) -> float:
    """Distance au trait d'un soleil : un cercle et 8 rayons."""
    cercle = abs(math.hypot(x - 12, y - 12) - 4)
    return min(cercle, *(_distance_au_segment(x, y, rayon) for rayon in _RAYONS))


def distance_a_la_lune(x: float, y: float) -> float:
    """Distance au trait d'un croissant de lune : un disque moins un disque décalé en haut à droite."""
    return abs(max(math.hypot(x - 11.5, y - 12.5) - 8.5, 7.5 - math.hypot(x - 17, y - 7)))


@lru_cache(maxsize=16)
def masque_d_icone(cote: int, distance: Callable[[float, float], float], epaisseur: float) -> bytes:
    """
    Masque d'une icône au trait lissé, dans une image carrée.

    Args:
        cote (int): Côté de l'image, en pixels.
        distance (Callable[[float, float], float]): Distance d'un point au trait, dans un carré de
            24 unités (ex. distance_au_crochet()).
        epaisseur (float): Épaisseur du trait, dans les mêmes unités.

    Returns:
        bytes: Masque de cote x cote octets (contour où passe le trait, plat ailleurs).
    """
    unite = 24 / cote  # taille d'un pixel, en unités de l'icône
    masque = bytearray()
    for ligne in range(cote):
        for colonne in range(cote):
            d = distance((colonne + 0.5) * unite, (ligne + 0.5) * unite)
            opacite = min(max((epaisseur / 2 - d) / unite + 0.5, 0.0), 1.0)
            masque.append(_valeur_du_contour(opacite, 0) or PLAT)
    return bytes(masque)


# ---- couleurs ----
@lru_cache(maxsize=32)
def table_des_couleurs(fond: str, clair: str, sombre: str, contour: str,
                       force: float = 1.0) -> tuple[str, ...]:
    """
    Couleur de chaque valeur du masque (0 à 241). Gardée en mémoire : la plupart des éléments de la fenêtre
    partagent les mêmes couleurs.

    Args:
        fond (str): Couleur de la fenêtre et de la forme, « #RRGGBB ».
        clair (str): Couleur du côté éclairé.
        sombre (str): Couleur du côté ombragé.
        contour (str): Couleur du contour ou du trait.
        force (float, optional): Force du relief, de 0 (plat) à 1. Default to 1.0.

    Returns:
        tuple[str, ...]: 242 couleurs « #rrggbb ».
    """
    def ombre(niveau: float) -> str:
        """Couleur d'une ombre de -1 (la plus sombre) à +1 (la plus éclairée)."""
        return melanger(fond, clair if niveau > 0 else sombre, abs(niveau) * force)

    couleurs = [ombre((valeur - PLAT) / PLAT) for valeur in range(_PREMIER_CONTOUR)]
    dessous = [ombre(degre / _DEGRES_D_OMBRE) for degre in range(-_DEGRES_D_OMBRE, _DEGRES_D_OMBRE + 1)]
    for degre in range(1, _DEGRES_DE_CONTOUR + 1):
        couleurs += [melanger(couleur, contour, degre / _DEGRES_DE_CONTOUR) for couleur in dessous]
    return (*couleurs, fond)


@lru_cache(maxsize=32)
def _canaux(couleurs: tuple[str, ...]) -> tuple[bytes, ...]:
    """Tables rouge, verte et bleue de bytes.translate() (256 valeurs chacune) pour ces couleurs."""
    triplets = [composantes(couleur) for couleur in couleurs]
    return tuple(bytes(t[canal] for t in triplets) + bytes(256 - len(triplets)) for canal in range(3))


def image_opaque(masque: bytes, largeur: int, hauteur: int, couleurs: tuple[str, ...]) -> bytes:
    """
    Colore un masque en image PPM, le format que Tkinter lit le plus vite.

    Args:
        masque (bytes): Masque de largeur x hauteur octets.
        largeur, hauteur (int): Taille de l'image, en pixels.
        couleurs (tuple[str, ...]): Couleurs de table_des_couleurs().

    Returns:
        bytes: Image PPM (P6).
    """
    pixels = bytearray(3 * len(masque))
    for canal, table in enumerate(_canaux(couleurs)):  # rouge, vert, bleu
        pixels[canal::3] = masque.translate(table)
    return b"P6 %d %d 255\n" % (largeur, hauteur) + pixels


def image_transparente(masque: bytes, largeur: int, hauteur: int, fond: str, clair: str, sombre: str,
                       contour: str) -> bytes:
    """
    Colore un masque en image PNG transparente, pour un petit élément posé sur un autre (pastille, icône).

    Args:
        masque (bytes): Masque de largeur x hauteur octets.
        largeur, hauteur (int): Taille de l'image, en pixels.
        fond, clair, sombre, contour (str): Couleurs, comme dans table_des_couleurs().

    Returns:
        bytes: Image PNG à palette (chaque couleur de la palette a son opacité).
    """
    palette, opacites = bytearray(), bytearray()
    for valeur in range(_PREMIER_CONTOUR):
        palette += bytes(composantes(clair if valeur > PLAT else sombre))
        opacites.append(round(255 * abs(valeur - PLAT) / PLAT))
    for degre in range(1, _DEGRES_DE_CONTOUR + 1):
        palette += bytes(composantes(contour)) * 15
        opacites += bytes([round(255 * degre / _DEGRES_DE_CONTOUR)]) * 15
    palette += bytes(composantes(fond))
    opacites.append(255)

    def bloc(nom: bytes, contenu: bytes) -> bytes:
        """Bloc PNG : longueur, nom, contenu et somme de contrôle."""
        return struct.pack(">I", len(contenu)) + nom + contenu + struct.pack(">I", zlib.crc32(nom + contenu))

    # Chaque ligne commence par un octet 0 (aucun filtre)
    lignes = b"".join(b"\0" + masque[y * largeur:(y + 1) * largeur] for y in range(hauteur))
    return (b"\x89PNG\r\n\x1a\n" + bloc(b"IHDR", struct.pack(">IIBBBBB", largeur, hauteur, 8, 3, 0, 0, 0))
            + bloc(b"PLTE", bytes(palette)) + bloc(b"tRNS", bytes(opacites))
            + bloc(b"IDAT", zlib.compress(lignes, 1)) + bloc(b"IEND", b""))
