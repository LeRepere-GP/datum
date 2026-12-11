"""
CSA O86:19 - B.5 Épaisseur de la couche de résistance nulle (annexe B, informative, p. 350).

« Afin de tenir compte de la réduction de la résistance du bois chauffé au-delà de la couche
carbonisée, une couche de résistance nulle doit être retirée pour réduire la section transversale
au-delà de la profondeur de la couche carbonisée déterminée à l'article B.4.3 ou B.4.4. »

    x_t = (t / 20) × 7   (pour t < 20)
    x_t = 7              (pour t >= 20)

Symboles de l'annexe B (absents de 3.2) : x_t (mm) et t, durée d'exposition au feu (min).
"""

DUREE_DE_TRANSITION = 20  # min, B.5 : x_t atteint 7 mm à t = 20 min
X_T_MAXIMALE = 7.0  # mm, B.5 : x_t = 7 mm pour t >= 20 min


def x_t(t: float) -> float:
    """
    B.5 Épaisseur (profondeur) de la couche de résistance nulle, x_t.

    x_t = (t / 20) × 7 pour t < 20 min ; x_t = 7 mm pour t >= 20 min.

    Args:
        t (float): Durée d'exposition au feu, min.

    Returns:
        float: x_t, mm.

    Raises:
        ValueError: Si t n'est pas positive.
    """
    if t <= 0:
        raise ValueError(f"La durée d'exposition au feu t doit être positive : t = {t:g} min (B.5).")
    if t < DUREE_DE_TRANSITION:
        return t / DUREE_DE_TRANSITION * X_T_MAXIMALE
    return X_T_MAXIMALE
