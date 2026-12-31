"""
CSA O86:19 - A.12.6.5.4 Déformation latérale des assemblages à tire-fond (annexe A, informative, p. 330 et 331).

    12.6.5.4 Déformation des assemblages (p. 215) : « Quand il est nécessaire, lors du calcul, d'estimer la
             déformation latérale d'un assemblage à tire-fond, elle peut être evaluée conformément à l'article
             A.12.6.5.4. »
    A.12.6.5.4 : Delta = P / (k d_F t_2 n_F), avec k selon la direction de la charge
    Tableau A.12 : coefficient J_Q relatif à la charge perpendiculaire au fil

L'article 12.6.5.4 ne contient pas de formule : il renvoie à cette annexe, d'où ce fichier dans l'annexe A.

Note de l'article : « Les tire-fond soumis à une charge latérale ont tendance à atteindre un point de déformation
permanente entre environ 0,8 et 1,0 mm. Cette limite ne devrait pas être atteinte pour éviter la déformation
permanente. » C'est une recommandation : Delta() ne refuse pas une déformation plus grande ; la vérification qui
l'utilisera affichera la note.

Symboles (A.12.6.5.4) : Delta = déformation latérale ; P = charge spécifiée sur l'assemblage ; k = résistance
latérale au glissement du tire-fond (k_P à 0°, k_Q à 90°) ; J_Y = coefficient relatif aux plaques de jonction ;
J_Q = coefficient relatif à la charge perpendiculaire au fil.
"""

import math
from fractions import Fraction
from functools import cache

from moteur.normes.csa_o86_19.base_de_donnees import lire

J_Y_PLAQUES_EN_ACIER = 1.5  # A.12.6.5.4 (p. 331)
# La norme ne donne que la valeur de l'acier. Plaques en bois : 1,0, donc aucune augmentation de k_P (décision de
# Gabriel, 30 déc. 2026, issue #61) ; la déformation calculée est plus grande qu'avec 1,5.
J_Y_PLAQUES_EN_BOIS = 1.0

_ECART_ACCEPTE = 0.1  # mm : d_F entré arrondi (ex. 9.5 mm pour 3/8 po = 9.525 mm)


def _verifier_positif(**valeurs: float) -> None:
    """Refuse une valeur nulle ou négative (calculs de base : valeurs positives seulement)."""
    for nom, valeur in valeurs.items():
        if not valeur > 0:
            raise ValueError(f"A.12.6.5.4 : {nom} doit être plus grand que 0 (valeur reçue : {valeur:g}).")


@cache
def _tableau_A_12() -> tuple[tuple[float, float], ...]:
    """Tableau A.12, lu une seule fois : (diamètre nominal, mm ; J_Q). 1 po = 25,4 mm."""
    return tuple(
        (float(Fraction(ligne["diametre_nominal_du_tire_fond_po"]) * Fraction("25.4")), ligne["J_Q"])
        for ligne in lire("SELECT * FROM tableau_A_12_coefficient_J_Q_des_tire_fond ORDER BY rowid")
    )


def J_Q(d_F: float) -> float:
    """
    Tableau A.12 Coefficient J_Q relatif à la charge perpendiculaire au fil exercée sur les tire-fond (p. 331).

    De 1,00 (3/16 po) à 0,50 (1 po). La norme ne parle pas d'interpolation : un diamètre qui n'est pas au
    tableau est refusé.

    Args:
        d_F (float): Diamètre nominal du tire-fond, mm (à 0,1 mm près d'un diamètre du tableau).

    Returns:
        float: J_Q.

    Raises:
        ValueError: Si le diamètre n'est pas au tableau.
    """
    for diametre, valeur in _tableau_A_12():
        if abs(d_F - diametre) <= _ECART_ACCEPTE:
            return valeur
    raise ValueError(f"Tableau A.12 : pas de J_Q pour un tire-fond de {d_F:g} mm de diamètre.")


def _k(G: float, coefficient: float, J_G: float, K_SF: float) -> float:
    """(5,04 G - 0,29) x J_Y ou J_Q x J_G K_SF : même forme pour k_P et k_Q."""
    _verifier_positif(G=G, J_G=J_G, K_SF=K_SF)
    if not 5.04 * G - 0.29 > 0:  # G <= 0,058 : impossible pour du bois, mais k serait nul ou négatif
        raise ValueError(f"A.12.6.5.4 : densité trop faible pour la formule (G = {G:g}).")
    return (5.04 * G - 0.29) * coefficient * J_G * K_SF


def k_P(G: float, J_Y: float = J_Y_PLAQUES_EN_BOIS, J_G: float = 1, K_SF: float = 1) -> float:
    """
    A.12.6.5.4 Résistance latérale au glissement du tire-fond, charge parallèle au fil, k_P (p. 331).

    k_P = (5,04 G - 0,29) J_Y J_G K_SF

    Args:
        G (float): Densité relative moyenne (tableau A.11).
        J_Y (float, optional): Coefficient relatif aux plaques de jonction : J_Y_PLAQUES_EN_ACIER = 1,5 ou
            J_Y_PLAQUES_EN_BOIS = 1,0. Default to J_Y_PLAQUES_EN_BOIS.
        J_G (float, optional): Coefficient d'action de groupe (tableaux 12.2 et 12.3). Default to 1.
        K_SF (float, optional): Coefficient de conditions d'utilisation (tableau 12.1). Default to 1.

    Returns:
        float: k_P, MPa.
    """
    _verifier_positif(J_Y=J_Y)
    return _k(G, J_Y, J_G, K_SF)


def k_Q(G: float, J_Q: float, J_G: float = 1, K_SF: float = 1) -> float:
    """
    A.12.6.5.4 Résistance latérale au glissement du tire-fond, charge perpendiculaire au fil, k_Q (p. 331).

    k_Q = (5,04 G - 0,29) J_Q J_G K_SF (sans J_Y)

    Args:
        G (float): Densité relative moyenne (tableau A.11).
        J_Q (float): Coefficient relatif à la charge perpendiculaire au fil (fonction J_Q(), tableau A.12).
        J_G, K_SF (float, optional): Voir k_P(). Default to 1.

    Returns:
        float: k_Q, MPa.
    """
    _verifier_positif(J_Q=J_Q)
    return _k(G, J_Q, J_G, K_SF)


def k_theta(k_P: float, k_Q: float, theta: float) -> float:
    """
    A.12.6.5.4 Résistance latérale au glissement du tire-fond, charge oblique par rapport au fil, k (p. 331).

    k = k_P k_Q / (k_P sin² theta + k_Q cos² theta)

    Args:
        k_P (float): Résistance au glissement à 0°, MPa (fonction k_P()).
        k_Q (float): Résistance au glissement à 90°, MPa (fonction k_Q()).
        theta (float): Angle de la charge par rapport au fil, degrés (0 à 90).

    Returns:
        float: k, MPa (k_P à 0°, k_Q à 90°).

    Raises:
        ValueError: Si theta n'est pas entre 0° et 90° ou si une valeur est nulle ou négative.
    """
    _verifier_positif(k_P=k_P, k_Q=k_Q)
    if not 0 <= theta <= 90:
        raise ValueError(f"A.12.6.5.4 : theta doit être entre 0° et 90° (valeur reçue : {theta:g}°).")
    angle = math.radians(theta)
    return k_P * k_Q / (k_P * math.sin(angle) ** 2 + k_Q * math.cos(angle) ** 2)


def Delta(P: float, k: float, d_F: float, t_2: float, n_F: int) -> float:
    """
    A.12.6.5.4 Déformation latérale des assemblages à tire-fond, Delta (p. 330).

    Delta = P / (k d_F t_2 n_F)

    Args:
        P (float): Charge **spécifiée** (non pondérée) s'exerçant sur l'assemblage au complet, N.
        k (float): Résistance latérale au glissement du tire-fond, MPa (k_P(), k_Q() ou k_theta()).
        d_F (float): Diamètre nominal du tire-fond, mm.
        t_2 (float): Profondeur de pénétration dans l'élément principal, mm (12.6.3).
        n_F (int): Nombre d'attaches dans l'assemblage.

    Returns:
        float: Delta, mm.
    """
    _verifier_positif(P=P, k=k, d_F=d_F, t_2=t_2, n_F=n_F)
    return P / (k * d_F * t_2 * n_F)
