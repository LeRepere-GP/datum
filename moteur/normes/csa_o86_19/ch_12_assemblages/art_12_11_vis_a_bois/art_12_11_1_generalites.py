"""
CSA O86:19 - 12.11.1 Généralités (p. 261 et 262).

« Les exigences de calcul précisées à l'article 12.11 visent les assemblages réalisés au moyen de vis à
bois conformes à ASME B18.6.1. Les diamètres nominaux et les limites d'élasticité minimales de calcul
sont présentés au tableau 12.27. »

Symboles : d_F = diamètre nominal de l'attache (tableau 12.27, « diamètre extérieur des filets ») ;
f_y = limite d'élasticité de l'attache en flexion (12.11.3.2). Le calibre d'une vis (6, 8, 10 ou 12) n'a
pas de symbole dans la norme.

Dimensions courantes des vis (longueurs, partie filetée, tête) : la norme ne les donne pas. Elles viennent du
manuel de calcul des charpentes en bois 2021 (CWC), vol. 1, p. 399 et 401, et servent seulement de valeurs
proposées dans l'interface.
"""

import math
from collections.abc import Callable

from moteur.normes.csa_o86_19.ch_5_conception_generale.art_5_1_calculs_aux_etats_limites import (
    verifier_etat_limite_ultime,
)

# Tableau 12.27 (p. 262) : calibre de la vis -> (d_F en mm, f_y en MPa)
_TABLEAU_12_27 = {
    6: (3.50, 690.0),
    8: (4.16, 620.0),
    10: (4.82, 550.0),
    12: (5.48, 550.0),
}

# Calibres offerts, dans l'ordre du tableau 12.27
CALIBRES = tuple(_TABLEAU_12_27)

# Longueurs courantes, po (manuel CWC 2021, vol. 1, p. 399) : de 1 à 2 3/4 po par 1/4 po, puis par 1/2 po à partir
# de 3 po. Le manuel ne donne pas de longueur maximale : la liste s'arrête à 6 po.
LONGUEURS_COURANTES_PO = (1.0, 1.25, 1.5, 1.75, 2.0, 2.25, 2.5, 2.75, 3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0)

# Diamètre de la tête d_w selon le calibre, mm (manuel CWC 2021, vol. 1, p. 401, tableau 7.5)
D_W_COURANTS = {6: 6.2, 8: 7.42, 10: 8.64, 12: 9.88}

# Source de n_F dans la note de calcul quand Datum propose le nombre de vis
SOURCE_N_F_PROPOSE = "Proposé : le plus petit n_F dont la résistance pondérée suffit"
# La même, quand une vis de plus est nécessaire pour centrer le groupe sur l'axe des éléments
SOURCE_N_F_CENTREE = "Proposé : résistance pondérée suffisante, avec une vis de plus pour centrer le groupe"


def longueur_filetee_courante(longueur_de_la_vis: float) -> float:
    """
    Longueur courante de la partie filetée : « approximativement aux 2/3 de la longueur de la vis » (manuel CWC
    2021, vol. 1, p. 399). La norme n'en donne pas : valeur proposée, à remplacer par celle de la vis choisie.

    Args:
        longueur_de_la_vis (float): Longueur de la vis, mm.

    Returns:
        float: Longueur de la partie filetée, mm.
    """
    return longueur_de_la_vis * 2 / 3


def nombre_de_vis_requis(charge: float, resistance: Callable[[int], float]) -> int:
    """
    Plus petit nombre de vis n_F dont la résistance pondérée est au moins égale à la charge pondérée. Commun à la
    charge latérale (12.11.3.1) et à l'arrachement (12.11.4.1), dont les résistances sont proportionnelles à n_F.

    Args:
        charge (float): Charge pondérée sur l'assemblage (N_f ou P_fw), kN (> 0).
        resistance (Callable[[int], float]): Résistance pondérée de l'assemblage, N, pour un nombre de vis donné.

    Returns:
        int: Nombre de vis (au moins 1 : la norme ne donne pas de nombre minimal).

    Raises:
        ValueError: Si la charge n'est pas positive.
    """
    if not charge > 0:
        raise ValueError(f"La charge pondérée doit être positive (reçu : {charge}).")

    def respecte(n_F: int) -> bool:
        # Même comparaison que la vérification de la trace (kN), avant tout arrondi
        return verifier_etat_limite_ultime(charge, resistance(n_F) / 1000).respecte

    n_F = max(1, math.ceil(charge * 1000 / resistance(1)))  # 1 kN = 1000 N
    # L'arrondi des nombres à virgule peut décaler le plafond d'une vis quand le ratio est exactement 1.00
    if n_F > 1 and respecte(n_F - 1):
        n_F -= 1
    elif not respecte(n_F):
        n_F += 1
    return n_F


def _ligne_du_tableau_12_27(calibre: int) -> tuple[float, float]:
    """d_F (mm) et f_y (MPa) d'un calibre ; refuse un calibre absent du tableau 12.27."""
    if calibre not in _TABLEAU_12_27:
        # Note * du tableau 12.27 : « Pour les vis à bois de calibre supérieur à 12, effectuer les calculs
        # selon les exigences relatives aux tire-fond, énoncées à l'article 12.6. »
        renvoi = " Au-delà du calibre 12, la norme renvoie aux tire-fond (12.6)." if calibre > 12 else ""
        raise ValueError(
            f"Tableau 12.27 : calibre de vis à bois {calibre} absent du tableau "
            f"(calibres offerts : {', '.join(str(c) for c in CALIBRES)}).{renvoi}"
        )
    return _TABLEAU_12_27[calibre]


def d_F(calibre: int) -> float:
    """
    Tableau 12.27 Diamètres et limites d'élasticité minimales des vis à bois : diamètre nominal, d_F
    (p. 262).

    Args:
        calibre (int): Calibre de la vis à bois : 6, 8, 10 ou 12.

    Returns:
        float: d_F, diamètre extérieur des filets, mm.

    Raises:
        ValueError: Si le calibre n'est pas au tableau 12.27.
    """
    return _ligne_du_tableau_12_27(calibre)[0]


def f_y(d_F: float) -> float:
    """
    Tableau 12.27 Diamètres et limites d'élasticité minimales des vis à bois : limite d'élasticité
    minimale, f_y (p. 262).

    Note ‡ du tableau : « Les limites d'élasticité intermédiaires peuvent être calculées par
    interpolation linéaire. » La formule des clous, f_y = 50 (16 - d_F) (12.9.3.2), ne vaut pas pour les
    vis à bois.

    Args:
        d_F (float): Diamètre nominal de la vis, mm (de 3,50 à 5,48 mm).

    Returns:
        float: f_y, MPa.

    Raises:
        ValueError: Si d_F est hors du tableau 12.27 (aucune extrapolation).
    """
    lignes = list(_TABLEAU_12_27.values())  # en ordre croissant de d_F
    plus_petit, plus_grand = lignes[0][0], lignes[-1][0]
    if not plus_petit <= d_F <= plus_grand:
        raise ValueError(
            f"Tableau 12.27 : d_F = {d_F:g} mm est hors du tableau (de {plus_petit:g} à {plus_grand:g} mm) : "
            f"calcul refusé."
        )
    # Interpolation linéaire entre les deux colonnes voisines ; à un diamètre du tableau, elle donne
    # exactement la valeur du tableau.
    for (d_F_avant, f_y_avant), (d_F_apres, f_y_apres) in zip(lignes, lignes[1:]):
        if d_F <= d_F_apres:
            break
    return f_y_avant + (f_y_apres - f_y_avant) * (d_F - d_F_avant) / (d_F_apres - d_F_avant)
