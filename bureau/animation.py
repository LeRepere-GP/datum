"""
Calculs des animations de la calculatrice de bureau, sans fenêtre (testés seuls, sans Tkinter).

Une animation fait passer une valeur (une couleur, une position) d'un état à un autre en quelques images.
L'avancement t va de 0 (début) à 1 (fin) ; la courbe d'adoucissement le ralentit à la fin, ce qui rend le
mouvement naturel et discret. Aucun calcul de la norme ici : seulement de l'affichage.
"""

import math

# Une image toutes les 16 ms : environ 60 images par seconde, la fréquence habituelle d'un écran
INTERVALLE_MS = 16


def adoucir(t: float) -> float:
    """
    Courbe d'adoucissement « ease-out » cubique : départ rapide, arrivée en douceur.

    Args:
        t (float): Avancement de l'animation, de 0 à 1 (borné à cet intervalle).

    Returns:
        float: Avancement adouci, de 0 à 1 (ex. t = 0.5 donne 0.875 : la plus grande partie du mouvement
            est faite au début).
    """
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


def secousse(t: float, amplitude: float, oscillations: int = 3) -> float:
    """
    Déplacement d'une petite secousse horizontale qui s'amortit (champ de saisie après une erreur).

    Args:
        t (float): Avancement de l'animation, de 0 à 1 (borné à cet intervalle).
        amplitude (float): Déplacement maximal, en pixels.
        oscillations (int, optional): Nombre d'allers-retours. Default to 3.

    Returns:
        float: Déplacement en pixels ; 0 au début et à la fin.
    """
    t = min(max(t, 0.0), 1.0)
    return amplitude * (1 - t) * math.sin(2 * math.pi * oscillations * t)


def composantes(couleur: str) -> tuple[int, int, int]:
    """Rouge, vert et bleu (0 à 255) d'une couleur « #RRGGBB »."""
    texte = couleur.lstrip("#")
    if len(texte) != 6:
        raise ValueError(f"couleur invalide : {couleur} (format #RRGGBB attendu)")
    return int(texte[0:2], 16), int(texte[2:4], 16), int(texte[4:6], 16)


def melanger(depart: str, arrivee: str, t: float) -> str:
    """
    Couleur entre deux couleurs, pour les fondus (ex. survol d'un bouton, apparition du résultat).

    Args:
        depart (str): Couleur au début, « #RRGGBB ».
        arrivee (str): Couleur à la fin, « #RRGGBB ».
        t (float): Avancement, de 0 (couleur de départ) à 1 (couleur d'arrivée), borné à cet intervalle.

    Returns:
        str: Couleur « #rrggbb ».
    """
    t = min(max(t, 0.0), 1.0)
    a, b = composantes(depart), composantes(arrivee)
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))


def avancement(ecoule_ms: float, duree_ms: float) -> float:
    """
    Avancement d'une animation selon le temps écoulé. Il suit l'horloge et non le nombre d'images : sur un
    ordinateur occupé, l'animation montre moins d'images mais ne dure pas plus longtemps.

    Args:
        ecoule_ms (float): Temps depuis le début, en millisecondes.
        duree_ms (float): Durée de l'animation, en millisecondes.

    Returns:
        float: Avancement, de 0 à 1 ; 1 (état final) dès que la durée est écoulée ou si elle est nulle.
    """
    if duree_ms <= 0:
        return 1.0
    return min(max(ecoule_ms / duree_ms, 0.0), 1.0)
