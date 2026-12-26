"""
CSA O86:19 - 12.4.4.5 Résistance au déchirement de groupe des boulons et des goujons (p. 205 et 206).

    PG_rT = somme des PG_ri des éléments en bois qui résistent à la charge
    PG_ri = phi_w [ (PR_i1 + PR_inR) / 2 + f_ti (K_D K_St K_T) A_PGi ], phi_w = 0,7

« Il n'est pas nécessaire de tenir compte de la résistance au déchirement de groupe si la charge est
appliquée de sorte que l'élément soit en compression » ; pas nécessaire non plus pour le bois lamellé-croisé.
"""

from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_4_boulons_et_goujons.art_12_4_4_resistance_laterale.art_12_4_4_4_resistance_au_cisaillement_de_file import (  # noqa: E501
    PHI_W,
)


def PG_ri(
    PR_i1: float,
    PR_inR: float,
    f_ti: float,
    A_PGi: float,
    K_D: float = 1,
    K_St: float = 1,
    K_T: float = 1,
) -> float:
    """
    12.4.4.5 Résistance pondérée au déchirement de groupe de l'élément i, PG_ri (p. 205 et 206).

    PG_ri = phi_w [ (PR_i1 + PR_inR) / 2 + f_ti (K_D K_St K_T) A_PGi ], phi_w = 0,7

    Ni K_Zt ni K_H dans cette formule, contrairement à la traction de 6.5.8.

    Args:
        PR_i1, PR_inR (float): Résistances au cisaillement le long des files 1 et n_R, qui bordent le
            groupe, N (fonction PR_ij() de 12.4.4.4, donc sans phi_w).
        f_ti (float): Résistance prévue en traction parallèle au fil, MPa : valeur des tableaux 6.4, 6.6 ou
            6.7, valeur pour la section nette du tableau 7.2, ou « 0,65 × les valeurs précisées au tableau
            6.5 » (charpente légère) : ce 0,65 est à appliquer avant d'appeler la fonction. Bois MSR et MEL :
            tableaux 6.8 et 6.9, sans facteur ; l'article ne les nomme pas, c'est le choix de Gabriel (26 déc.
            2026, issue #61).
        A_PGi (float): Aire nette critique perpendiculaire entre les files 1 et n_R, mm² (trous déduits).
            Nulle s'il n'y a qu'une file : il n'y a alors pas de groupe à déchirer entre deux files.
        K_D (float, optional): Durée d'application de la charge (5.3.2). Default to 1.
        K_St (float, optional): Conditions d'utilisation, traction parallèle au fil (tableau 6.10).
            Default to 1.
        K_T (float, optional): Coefficient de traitement (12.2.1.7.3). Default to 1.

    Returns:
        float: PG_ri, N.
    """
    if not all(valeur > 0 for valeur in (PR_i1, PR_inR, f_ti, K_D, K_St, K_T)) or A_PGi < 0:
        raise ValueError("12.4.4.5 : les valeurs doivent être plus grandes que 0 (A_PGi : 0 mm² ou plus).")
    return PHI_W * ((PR_i1 + PR_inR) / 2 + f_ti * (K_D * K_St * K_T) * A_PGi)
