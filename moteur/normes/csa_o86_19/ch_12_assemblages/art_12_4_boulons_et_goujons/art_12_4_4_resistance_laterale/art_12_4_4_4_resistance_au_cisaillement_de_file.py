"""
CSA O86:19 - 12.4.4.4 Résistance au cisaillement de file des boulons et des goujons (p. 204 et 205).

    PR_rT = somme des PR_ri des éléments en bois qui résistent à la charge
    PR_ri = phi_w PR_ij_min n_R, phi_w = 0,7
    PR_ij = 1,2 f_v (K_D K_Sv K_T) K_ls t n_c a_cri

« La résistance au cisaillement de file de chaque élément doit être vérifiée individuellement. Pour le bois
lamellé-croisé, il n'est pas nécessaire de tenir compte de la résistance au cisaillement de file. »

Le coefficient de conditions d'utilisation est K_Sv (tableau 6.10), pas K_SF (note † du tableau 12.1).
"""

PHI_W = 0.7  # 12.4.4.4 (p. 204) : coefficient de résistance à la rupture fragile


def K_ls(element_interieur: bool) -> float:
    """
    12.4.4.4 Coefficient relatif aux faces chargées de l'élément, K_ls (p. 205, figure 12.9).

    Args:
        element_interieur (bool): True pour un élément intérieur (chargé par ses deux faces), False pour
            un élément latéral.

    Returns:
        float: 0,65 pour l'élément latéral ; 1,0 pour l'élément intérieur.
    """
    return 1.0 if element_interieur else 0.65


def a_cri(a_L: float, S_P: float | None = None) -> float:
    """
    12.4.4.4 a_cri : « moindre des valeurs de a_L et de S_P pour la file j de l'élément i » (p. 205).

    Élément en **compression** : il n'a pas d'extrémité chargée (figure 12.5 b), p. 197) et la norme ne le
    dispense pas du cisaillement de file. Interprétation de Gabriel (issue #61, 24 déc. 2026) : a_cri = la
    moindre de S_P et de la distance d'extrémité a, le choix prudent. Passer alors a à la place de a_L.

    Args:
        a_L (float): Distance de l'extrémité chargée parallèle au fil, mm (figure 12.5 a)) ; pour un élément
            en compression, distance de l'extrémité non chargée a, mm (figure 12.5 b)).
        S_P (float | None, optional): Espacement parallèle au fil, mm. None pour une file d'une seule
            attache, qui n'a pas d'espacement. Default to None.

    Returns:
        float: a_cri, mm.
    """
    valeurs = [a_L] if S_P is None else [a_L, S_P]
    if not all(valeur > 0 for valeur in valeurs):
        raise ValueError("12.4.4.4 : a_L et S_P doivent être plus grands que 0 mm.")
    return min(valeurs)


def PR_ij(
    f_v: float,
    K_ls: float,
    t: float,
    n_c: int,
    a_cri: float,
    K_D: float = 1,
    K_Sv: float = 1,
    K_T: float = 1,
) -> float:
    """
    12.4.4.4 Résistance au cisaillement de la file d'attaches j dans l'élément i, PR_ij (p. 204).

    PR_ij = 1,2 f_v (K_D K_Sv K_T) K_ls t n_c a_cri (sans phi_w, appliqué dans PR_ri())

    Args:
        f_v (float): Résistance en cisaillement longitudinal prévue de l'élément, MPa : valeur des tableaux
            6.4, 6.6, 6.7 ou 7.2, ou « 0,6 × la valeur précisée au tableau 6.5 » (charpente légère) : ce
            0,6 est à appliquer avant d'appeler la fonction.
        K_ls (float): Coefficient relatif aux faces chargées (fonction K_ls()).
        t (float): Épaisseur de l'élément, mm.
        n_c (int): Nombre d'attaches dans la file j.
        a_cri (float): Moindre de a_L et de S_P, mm (fonction a_cri()).
        K_D (float, optional): Durée d'application de la charge (5.3.2). Default to 1.
        K_Sv (float, optional): Conditions d'utilisation, cisaillement longitudinal (tableau 6.10).
            Default to 1.
        K_T (float, optional): Coefficient de traitement (12.2.1.7.3). Default to 1.

    Returns:
        float: PR_ij, N.
    """
    if not all(valeur > 0 for valeur in (f_v, K_ls, t, n_c, a_cri, K_D, K_Sv, K_T)):
        raise ValueError("12.4.4.4 : toutes les valeurs doivent être plus grandes que 0.")
    return 1.2 * f_v * (K_D * K_Sv * K_T) * K_ls * t * n_c * a_cri


def PR_ri(PR_ij_des_files: list[float]) -> float:
    """
    12.4.4.4 Résistance pondérée au cisaillement des files d'attaches dans un élément, PR_ri (p. 204).

    PR_ri = phi_w PR_ij_min n_R, phi_w = 0,7. La file la plus faible vaut pour toutes les files.

    Args:
        PR_ij_des_files (list[float]): PR_ij de chaque file, de 1 à n_R, N (fonction PR_ij()).

    Returns:
        float: PR_ri, N.
    """
    if not PR_ij_des_files:
        raise ValueError("12.4.4.4 : il faut au moins une file d'attaches.")
    return PHI_W * min(PR_ij_des_files) * len(PR_ij_des_files)
