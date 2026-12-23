"""
CSA O86:19 - 12.4.4.2 Exigences pour la résistance latérale des boulons et des goujons (p. 201 et 202).

    a) N_f <= N_r (rupture ductile, 12.4.4.3)
    b) P_f <= P_r = la moindre de PR_rT, PG_rT et TN_rT (12.4.4.4 à 12.4.4.6)
    c) Q_f <= Q_r = QS_rT (fendage, 12.4.4.7)
    d) chargement à un angle theta par rapport au fil : N_f <= P_r Q_r / (P_r sin² theta + Q_r cos² theta)

Fonctions simples seulement ; la vérification avec trace viendra ensuite.
"""

import math


def P_r(PR_rT: float, PG_rT: float | None, TN_rT: float | None) -> float:
    """
    12.4.4.2 b) Résistance pondérée parallèle au fil, P_r (p. 201).

    P_r = « moindre des valeurs entre PR_rT, PG_rT et TN_rT »

    Args:
        PR_rT (float): Résistance pondérée au cisaillement de file, N (12.4.4.4).
        PG_rT (float | None): Résistance pondérée au déchirement de groupe, N (12.4.4.5). None si elle ne
            s'applique pas (ex. élément en compression, 12.4.4.5, p. 206).
        TN_rT (float | None): Résistance pondérée à la traction nette, N (12.4.4.6.1). None si elle ne
            s'applique pas (aucun élément en traction).

    Returns:
        float: P_r, N.
    """
    resistances = [valeur for valeur in (PR_rT, PG_rT, TN_rT) if valeur is not None]
    if not all(valeur > 0 for valeur in resistances):
        raise ValueError("12.4.4.2 b) : les résistances doivent être plus grandes que 0 N.")
    return min(resistances)


def resistance_a_un_angle(P_r: float, Q_r: float, theta: float) -> float:
    """
    12.4.4.2 d) Résistance aux ruptures fragiles à un angle theta par rapport au fil (p. 201).

    N_f <= P_r Q_r / (P_r sin² theta + Q_r cos² theta)

    La norme ne donne pas de symbole à ce terme. Il s'ajoute à N_f <= N_r (alinéa a)), il ne le remplace pas.

    Args:
        P_r (float): Résistance pondérée parallèle au fil, N (fonction P_r()).
        Q_r (float): Résistance pondérée perpendiculaire au fil, N (Q_r = QS_rT, 12.4.4.7).
        theta (float): Angle entre la charge appliquée et la direction du fil, degrés (0 à 90).

    Returns:
        float: Charge pondérée maximale N_f, N.
    """
    if not (P_r > 0 and Q_r > 0):
        raise ValueError("12.4.4.2 d) : P_r et Q_r doivent être plus grandes que 0 N.")
    if not 0 <= theta <= 90:
        raise ValueError(f"12.4.4.2 d) : theta doit être entre 0° et 90° (valeur reçue : {theta:g}°).")
    angle = math.radians(theta)
    return P_r * Q_r / (P_r * math.sin(angle) ** 2 + Q_r * math.cos(angle) ** 2)
