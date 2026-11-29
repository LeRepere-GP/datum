"""
CSA O86:19 - 6.5.7 Résistance à la compression oblique par rapport au fil (p. 73 et 74).

    N_r = P_r Q_r / (P_r sin²θ + Q_r cos²θ)

où
    P_r = résistance pondérée à la compression parallèle au fil, N (voir l'article 6.5.5.2.4, en
          supposant que K_C = 1,00)
    Q_r = résistance pondérée à la compression perpendiculaire au fil, N (voir l'article 6.5.6.2)
    θ   = angle entre la direction du fil et la direction de la charge, degrés

Texte anglais (version anglaise, p. 69) : « The factored compressive resistance at an angle to grain,
N_r, shall be calculated as follows [...] where P_r = factored compressive resistance parallel to grain,
N (see Clause 6.5.5.2.4, assuming K_C = 1.00); Q_r = factored compressive resistance perpendicular to
grain, N (see Clause 6.5.6.2); θ = angle between direction of grain and direction of load, degrees ».

Pour l'instant, seule la fonction simple N_r() est écrite. La vérification complète (calcul de P_r et
de Q_r à partir de l'élément) attend la réponse de l'utilisateur sur l'aire A à utiliser dans P_r
(section de l'élément ou surface d'appui) et sur K_Zc : voir l'issue #122.
"""

import math

EDITION = "csa_o86_19"


# FONCTIONS SIMPLES (dans l'ordre de la norme)
def N_r(P_r: float, Q_r: float, theta: float) -> float:
    """
    6.5.7 Résistance pondérée à la compression oblique par rapport au fil, N_r (p. 73).

    N_r = P_r Q_r / (P_r sin²θ + Q_r cos²θ)

    À θ = 0°, la charge est parallèle au fil et N_r = P_r ; à θ = 90°, elle est perpendiculaire au fil
    et N_r = Q_r. Entre les deux, N_r passe graduellement de P_r à Q_r.

    Args:
        P_r (float): Résistance pondérée à la compression parallèle au fil, N (6.5.5.2.4, avec
            K_C = 1,00).
        Q_r (float): Résistance pondérée à la compression perpendiculaire au fil, N (6.5.6.2).
        theta (float): θ, angle entre la direction du fil et la direction de la charge, degrés
            (de 0° à 90°).

    Returns:
        float: N_r, N.

    Raises:
        ValueError: Si P_r ou Q_r n'est pas positive, ou si θ n'est pas entre 0° et 90°.
    """
    # Calculs de base : valeurs positives seulement (CLAUDE.md). Une résistance nulle donnerait aussi
    # une division par zéro à θ = 0° ou 90°.
    if P_r <= 0 or Q_r <= 0:
        raise ValueError("P_r et Q_r doivent être positives (6.5.7).")
    # θ est l'angle entre deux directions (fil et charge) : il est toujours entre 0° et 90°. Un angle
    # hors de cet intervalle est une erreur d'entrée, pas un autre cas de la norme.
    if not 0 <= theta <= 90:
        raise ValueError("θ doit être entre 0° et 90° (angle entre le fil et la charge, 6.5.7).")
    # La norme donne θ en degrés ; math.sin() et math.cos() demandent des radians
    theta_en_radians = math.radians(theta)
    return (P_r * Q_r) / (P_r * math.sin(theta_en_radians) ** 2 + Q_r * math.cos(theta_en_radians) ** 2)
