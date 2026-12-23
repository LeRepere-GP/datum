"""
CSA O86:19 - 12.4.4.7 Résistance au fendage des boulons et des goujons (p. 206 et 207).

    QS_rT = somme des QS_ri des éléments en bois qui résistent à la charge
    QS_ri = phi_w QS_i (K_D K_SF K_T), phi_w = 0,7
    QS_i = 14 t racine( d_e / (1 - d_e / d) ), d_e = d - e_P

La traction nette (12.4.4.6) n'a pas de fichier : TN_ri est T_r de 6.5.8 (bois de sciage).

« Il n'est pas nécessaire de tenir compte de la résistance au fendage dans le cas des attaches posées dans la
face d'un panneau en bois lamellé-croisé ».
"""

import math

from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_4_boulons_et_goujons.art_12_4_4_resistance_laterale.art_12_4_4_4_resistance_au_cisaillement_de_file import (  # noqa: E501
    PHI_W,
)


def d_e(d: float, e_P: float) -> float:
    """
    12.4.4.7 Hauteur effective de l'élément, d_e (p. 207).

    d_e = d - e_P

    Args:
        d (float): Hauteur de l'élément, mm.
        e_P (float): Distance de la rive non chargée, mm (figure 12.6).

    Returns:
        float: d_e, mm.
    """
    if not 0 < e_P < d:
        raise ValueError(f"12.4.4.7 : e_P doit être entre 0 mm et d = {d:g} mm (valeur reçue : {e_P:g} mm).")
    return d - e_P


def QS_i(t: float, d_e: float, d: float) -> float:
    """
    12.4.4.7 Résistance au fendage de l'élément i, QS_i (p. 207).

    QS_i = 14 t racine( d_e / (1 - d_e / d) )

    Args:
        t (float): Épaisseur de l'élément, mm.
        d_e (float): Hauteur effective de l'élément, mm (fonction d_e()).
        d (float): Hauteur de l'élément, mm.

    Returns:
        float: QS_i, N.
    """
    if not (t > 0 and 0 < d_e < d):
        raise ValueError("12.4.4.7 : il faut t > 0 mm et 0 mm < d_e < d.")
    return 14 * t * math.sqrt(d_e / (1 - d_e / d))


def QS_ri(QS_i: float, K_D: float = 1, K_SF: float = 1, K_T: float = 1) -> float:
    """
    12.4.4.7 Résistance pondérée au fendage de l'élément i, QS_ri (p. 206).

    QS_ri = phi_w QS_i (K_D K_SF K_T), phi_w = 0,7

    Args:
        QS_i (float): Résistance au fendage de l'élément, N (fonction QS_i()).
        K_D (float, optional): Durée d'application de la charge (5.3.2). Default to 1.
        K_SF (float, optional): Conditions d'utilisation (tableau 12.1), ligne à 90° : le fendage est
            perpendiculaire au fil (note † du tableau). Default to 1.
        K_T (float, optional): Coefficient de traitement (12.2.1.7.3). Default to 1.

    Returns:
        float: QS_ri, N.
    """
    if not all(valeur > 0 for valeur in (QS_i, K_D, K_SF, K_T)):
        raise ValueError("12.4.4.7 : toutes les valeurs doivent être plus grandes que 0.")
    return PHI_W * QS_i * (K_D * K_SF * K_T)
