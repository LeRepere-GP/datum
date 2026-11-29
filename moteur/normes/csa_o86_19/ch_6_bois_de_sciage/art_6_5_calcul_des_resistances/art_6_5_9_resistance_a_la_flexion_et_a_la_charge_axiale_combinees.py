"""
CSA O86:19 - 6.5.9 Résistance à la flexion et à la charge axiale combinées (p. 74 et 75).

« Les éléments sollicités à la fois en flexion et à des charges axiales de compression ou de traction
doivent être calculés de manière à satisfaire l'équation d'interaction appropriée suivante : »

    (P_f / P_r)² + (M_f / M_r) [1 / (1 - P_f / P_E)] <= 1        (compression)

ou

    T_f / T_r + M_f / M_r <= 1                                   (traction)

où
    P_f = charge axiale pondérée en compression
    P_r = résistance pondérée à la compression parallèle au fil calculée selon l'article 6.5.5
    M_f = moment de flexion pondéré
    M_r = résistance pondérée au moment de flexion calculée selon l'article 6.5.3
    P_E = charge critique (de flambage) d'Euler dans le plan du moment appliqué
        = π² E_05 K_SE K_T I / L_e²
          où
          E_05 = module d'élasticité pour le calcul des éléments en compression, MPa
          I    = moment d'inertie dans le plan du moment appliqué, mm⁴
          L_e  = longueur effective dans le plan du moment appliqué, mm
               = K_e L (K_e : coefficient de longueur effective précisé à l'article A.6.5.5.1)
    T_f = charge axiale pondérée en traction
    T_r = résistance pondérée à la traction parallèle au fil calculée selon l'article 6.5.8

Texte anglais (version anglaise, p. 69 et 70) : « Members subject to combined bending and compressive
or tensile axial loads shall be designed to satisfy the following appropriate interaction equation
[...] P_E = Euler buckling load in the plane of the applied moment [...] ».

Note de 6.5.9 : « L'article A.6.5.9 présente une équation d'interaction plus détaillée pour la flexion
et la compression combinées. » (non codé ici)

Pour l'instant, seules les fonctions simples sont écrites (P_E et les deux équations d'interaction).
La vérification complète (axe du moment, K_T à utiliser dans P_E, cas P_f >= P_E, flexion selon les
deux axes) attend les réponses de l'utilisateur : voir l'issue #124.
"""

import math

EDITION = "csa_o86_19"


# FONCTIONS SIMPLES (dans l'ordre de la norme : équation en compression, P_E, équation en traction)
def equation_d_interaction_en_compression(P_f: float, P_r: float, M_f: float, M_r: float, P_E: float) -> float:
    """
    6.5.9 Équation d'interaction, flexion et compression combinées (p. 74).

    (P_f / P_r)² + (M_f / M_r) [1 / (1 - P_f / P_E)] <= 1

    Retourne le membre de gauche de l'équation : l'élément est conforme si la valeur est <= 1.
    Le terme 1 / (1 - P_f / P_E) amplifie le moment pour tenir compte de la flèche latérale
    (effet P-delta) : il tend vers l'infini quand P_f s'approche de P_E.

    Args:
        P_f (float): Charge axiale pondérée en compression, N.
        P_r (float): Résistance pondérée à la compression parallèle au fil (6.5.5), N.
        M_f (float): Moment de flexion pondéré, N·mm.
        M_r (float): Résistance pondérée au moment de flexion (6.5.3), N·mm.
        P_E (float): Charge critique (de flambage) d'Euler dans le plan du moment appliqué, N
            (voir P_E()).

    Returns:
        float: Valeur du membre de gauche, sans unité (conforme si <= 1).

    Raises:
        ValueError: Si P_f ou M_f est négative, si P_r, M_r ou P_E n'est pas positive, ou si
            P_f >= P_E.
    """
    # Calculs de base : valeurs positives seulement (CLAUDE.md). Une charge nulle est permise
    # (ex. P_f = 0 N : flexion seule ; M_f = 0 N·mm : compression seule).
    if P_f < 0 or M_f < 0:
        raise ValueError("P_f et M_f ne doivent pas être négatives (6.5.9).")
    # Les résistances et P_E sont aux dénominateurs : elles doivent être positives
    if P_r <= 0 or M_r <= 0 or P_E <= 0:
        raise ValueError("P_r, M_r et P_E doivent être positives (6.5.9).")
    # Si P_f >= P_E, 1 - P_f / P_E est nul ou négatif : l'équation n'a plus de sens (division par
    # zéro ou amplification négative, qui rendrait le résultat faussement favorable). L'élément
    # flambe avant même d'atteindre P_f : on refuse le calcul au lieu de retourner une valeur.
    if P_f >= P_E:
        raise ValueError("P_f doit être inférieure à P_E, sinon l'élément flambe (6.5.9).")

    terme_de_compression = (P_f / P_r) ** 2
    coefficient_d_amplification_du_moment = 1 / (1 - P_f / P_E)
    terme_de_flexion = (M_f / M_r) * coefficient_d_amplification_du_moment
    return terme_de_compression + terme_de_flexion


def P_E(E_05: float, K_SE: float, K_T: float, I: float, L_e: float) -> float:
    """
    6.5.9 Charge critique (de flambage) d'Euler dans le plan du moment appliqué, P_E (p. 74).

    P_E = π² E_05 K_SE K_T I / L_e²

    L_e est reçu en chiffre (L_e = K_e L, voir L_e() de 6.5.5.1 ; K_e : article A.6.5.5.1).

    Args:
        E_05 (float): Module d'élasticité pour le calcul des éléments en compression, MPa.
        K_SE (float): Coefficient de conditions d'utilisation relatif au module d'élasticité.
        K_T (float): Coefficient de traitement (tableau 6.11).
        I (float): Moment d'inertie dans le plan du moment appliqué, mm⁴.
        L_e (float): Longueur effective dans le plan du moment appliqué, mm.

    Returns:
        float: P_E, N (MPa x mm⁴ / mm² = N/mm² x mm² = N).

    Raises:
        ValueError: Si une valeur n'est pas positive.
    """
    # Toutes les grandeurs sont des propriétés physiques positives ; L_e est au dénominateur
    if E_05 <= 0 or K_SE <= 0 or K_T <= 0 or I <= 0 or L_e <= 0:
        raise ValueError("E_05, K_SE, K_T, I et L_e doivent être positifs (6.5.9).")

    return math.pi**2 * E_05 * K_SE * K_T * I / L_e**2


def equation_d_interaction_en_traction(T_f: float, T_r: float, M_f: float, M_r: float) -> float:
    """
    6.5.9 Équation d'interaction, flexion et traction combinées (p. 74).

    T_f / T_r + M_f / M_r <= 1

    Retourne le membre de gauche de l'équation : l'élément est conforme si la valeur est <= 1.

    Args:
        T_f (float): Charge axiale pondérée en traction, N.
        T_r (float): Résistance pondérée à la traction parallèle au fil (6.5.8), N.
        M_f (float): Moment de flexion pondéré, N·mm.
        M_r (float): Résistance pondérée au moment de flexion (6.5.3), N·mm.

    Returns:
        float: Valeur du membre de gauche, sans unité (conforme si <= 1).

    Raises:
        ValueError: Si T_f ou M_f est négative, ou si T_r ou M_r n'est pas positive.
    """
    # Calculs de base : valeurs positives seulement (CLAUDE.md) ; une charge nulle est permise
    if T_f < 0 or M_f < 0:
        raise ValueError("T_f et M_f ne doivent pas être négatives (6.5.9).")
    # Les résistances sont aux dénominateurs : elles doivent être positives
    if T_r <= 0 or M_r <= 0:
        raise ValueError("T_r et M_r doivent être positives (6.5.9).")

    return T_f / T_r + M_f / M_r
