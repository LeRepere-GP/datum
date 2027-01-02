"""
CSA O86:19 - 12.6.6 Résistance à l'arrachement des tire-fond (p. 216).

    12.6.6.1 Généralités : P_rw = phi Y_w L_t n_F J_E, phi = 0,6, Y_w = y_w (K_D K_SF K_T),
             y_w = 59 d_F^0,82 G^1,77 J_X
    12.6.6.2 Résistance à la traction du tire-fond : « à la section nette ne doit pas être dépassée » ;
             f_u >= 410 MPa. La norme ne donne pas de formule : rien n'est calculé ici.

y_w et Y_w ont les mêmes formules qu'en 12.11.4.2 (vis à bois, p. 265 et 266) : elles sont importées. K_SF n'est
**pas** celui des vis à bois : voir K_SF_a_l_arrachement(). J_E est
propre aux tire-fond : l'arrachement en bout est permis (0,75), alors qu'il est interdit pour les vis (12.11.4.4).

Symboles : L_t = profondeur de pénétration de la partie filetée de la tige dans l'élément principal (12.6.3) ;
J_E = coefficient relatif aux tire-fond dans le bois de bout.
"""

from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_2_exigences_generales import (
    K_SF_boulons_goujons_et_tire_fond,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_11_vis_a_bois.art_12_11_4_resistance_a_l_arrachement import (
    J_x,  # 0,9 pour le bois lamellé-croisé, 1,0 sinon : mêmes valeurs que J_X de 12.6.6.1
    Y_w as _Y_w_12_11_4_2,
    y_w,
)

PHI = 0.6  # 12.6.6.1 (p. 216)
F_U_MINIMALE = 410.0  # MPa, 12.6.6.2 (p. 216) : résistance à la traction prescrite minimale du tire-fond

# 12.6.6.1 (p. 216) : position des tire-fond et J_E
BOIS_DE_BOUT = "Bois de bout"
RIVE_DU_CLT = "Rive d'un panneau en bois lamellé-croisé"
AUTRES_CAS = "Tous les autres cas"
_J_E = {BOIS_DE_BOUT: 0.75, RIVE_DU_CLT: 0.67, AUTRES_CAS: 1.00}

__all__ = [
    "AUTRES_CAS", "BOIS_DE_BOUT", "F_U_MINIMALE", "J_E", "J_x", "K_SF_a_l_arrachement", "PHI", "P_rw", "RIVE_DU_CLT",
    "Y_w", "y_w",
]


def J_E(position: str = AUTRES_CAS) -> float:
    """
    12.6.6.1 Coefficient relatif aux tire-fond dans le bois de bout, J_E (p. 216).

    0,75 pour le bois de bout ; 0,67 pour la rive d'un panneau en bois lamellé-croisé ; 1,00 pour tous les
    autres cas. Note : « L'utilisation des tire-fond dans le bois de bout devrait être évitée. »

    Args:
        position (str, optional): BOIS_DE_BOUT, RIVE_DU_CLT ou AUTRES_CAS. Default to AUTRES_CAS.

    Returns:
        float: J_E.

    Raises:
        ValueError: Si la position est inconnue.
    """
    if position not in _J_E:
        raise ValueError(f"12.6.6.1 : position des tire-fond inconnue ({position!r}).")
    return _J_E[position]


def K_SF_a_l_arrachement(detail_d_assemblage: str, position: str = AUTRES_CAS,
                         bois_vert_a_la_fabrication: bool = False, milieu_humide: bool = False) -> float:
    """
    12.6.6.1 K_SF d'un tire-fond à l'arrachement : tableau 12.1 (p. 174 et 175), selon le **détail réel** (A, B ou C).

    Le tableau 12.1 a une seule série de lignes pour les tire-fond (« Boulons, goujons, goujons forcés, tire-fond »).
    La ligne « Charges d'arrachement » est celle des clous et des vis à bois : pour du bois vert en milieu humide, elle
    donne 0,40 au lieu de 0,27 (non conservateur). Décision de Gabriel (1er janv. 2027, issue #61) : le détail A, B
    ou C est celui de l'assemblage, comme pour la charge latérale. Le manuel CWC 2021 prend aussi le même
    coefficient pour les deux charges (vol. 1, p. 493, 494 et 497).

    Ligne du tableau : l'arrachement tire le long du tire-fond. Dans la face, c'est perpendiculaire au fil (90°) ;
    dans le bois de bout, parallèle au fil (0°).

    Args:
        detail_d_assemblage (str): DETAIL_A, DETAIL_B ou DETAIL_C (légende du tableau 12.1).
        position (str, optional): AUTRES_CAS (tire-fond dans la face) ou BOIS_DE_BOUT. Default to AUTRES_CAS.
        bois_vert_a_la_fabrication (bool, optional): Teneur en humidité de plus de 19 % à la fabrication.
            Default to False.
        milieu_humide (bool, optional): Assemblage utilisé en milieu humide. Default to False.

    Returns:
        float: K_SF.

    Raises:
        ValueError: Si le détail ou la position est inconnu, ou pour la rive d'un panneau en bois lamellé-croisé : ses
            couches ont des fils croisés, donc ni 0° ni 90° (non couvert).
    """
    if position not in (AUTRES_CAS, BOIS_DE_BOUT):
        raise ValueError(f"12.6.6.1 : K_SF à l'arrachement non couvert pour cette position ({position!r}).")
    theta = 0 if position == BOIS_DE_BOUT else 90
    return K_SF_boulons_goujons_et_tire_fond(detail_d_assemblage, theta, bois_vert_a_la_fabrication, milieu_humide)


def Y_w(y_w: float, K_D: float = 1, K_SF: float = 1, K_T: float = 1) -> float:
    """
    12.6.6.1 Résistance à l'arrachement par millimètre de pénétration, corrigée, Y_w (p. 216).

    Y_w = y_w (K_D K_SF K_T)

    K_SF vient de K_SF_a_l_arrachement(), selon le détail réel de l'assemblage.

    Args:
        y_w (float): Résistance prévue par millimètre de pénétration, N/mm (fonction y_w()).
        K_D (float, optional): Coefficient de durée d'application de la charge (12.2.1.7.1). Default to 1.
        K_SF (float, optional): Coefficient de conditions d'utilisation, K_SF_a_l_arrachement(). Default to 1.
        K_T (float, optional): Coefficient de traitement (12.2.1.7.3). Default to 1.

    Returns:
        float: Y_w, N/mm.
    """
    return _Y_w_12_11_4_2(y_w, K_D=K_D, K_T=K_T, K_SF=K_SF)


def P_rw(Y_w: float, L_t: float, n_F: int, J_E: float = 1) -> float:
    """
    12.6.6.1 Résistance pondérée à l'arrachement, P_rw (p. 216).

    P_rw = phi Y_w L_t n_F J_E, phi = 0,6

    Args:
        Y_w (float): Résistance à l'arrachement par millimètre de pénétration, N/mm (fonction Y_w()).
        L_t (float): Profondeur de pénétration de la partie filetée dans l'élément principal, mm, limitée à la
            profondeur maximale de 12.6.3.2 si la traction du tire-fond n'est pas vérifiée (12.6.6.2).
        n_F (int): Nombre d'attaches dans l'assemblage.
        J_E (float, optional): Coefficient de bois de bout (fonction J_E()). Default to 1.

    Returns:
        float: P_rw, N.

    Raises:
        ValueError: Si une valeur est nulle ou négative.
    """
    for nom, valeur in {"Y_w": Y_w, "L_t": L_t, "n_F": n_F, "J_E": J_E}.items():
        if not valeur > 0:
            raise ValueError(f"12.6.6 : {nom} doit être plus grand que 0 (valeur reçue : {valeur:g}).")
    return PHI * Y_w * L_t * n_F * J_E
