"""
CSA O86:19 - 12.11.4 Résistance à l'arrachement (p. 265 et 266).

    12.11.4.1 Généralités : la moindre de P_rw (12.11.4.2) et de P_pt (12.11.4.3)
    12.11.4.2 Résistance à l'arrachement de l'élément côté pointe des vis : P_rw = phi Y_w L_pt n_F,
              phi = 0,6, Y_w = y_w (K_D K_T K_SF), y_w = 59 d_F^0,82 G^1,77 J_x
    12.11.4.3 Résistance au poinçonnement de la tête à travers l'élément côté tête des vis, phi = 0,4 :
              a) plaque de jonction en acier : P_pt = 1,5 phi t_1 d_w f_u n_F
              b) bois ou panneau structural : P_pt = 65 phi t_1 n_F K_D
    12.11.4.4 Arrachement de fil de bout : vis posées dans le fil de bout, jamais aptes à supporter les
              charges d'arrachement

Fonctions simples seulement ; la vérification d'un assemblage viendra avec l'interface.

Différences avec les clous (12.9.4) : l'arrachement des vis n'est pas limité aux charges de durée
d'application courte et Y_w contient K_D.

Symboles : L_pt = profondeur de pénétration de la tige filetée dans l'élément côté pointe des vis ;
d_w = diamètre de la tête des vis ; f_u = résistance ultime en traction de l'acier.
"""

from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_9_clous_et_pointes.art_12_9_3_resistance_laterale import (  # noqa: E501
    J_x,  # 0,9 pour le bois lamellé-croisé, 1,0 sinon : mêmes valeurs en 12.9.3.2 et en 12.11.4.2
)

PHI_ARRACHEMENT = 0.6  # 12.11.4.2 (p. 265)
PHI_POINCONNEMENT = 0.4  # 12.11.4.3 (p. 266)

__all__ = [
    "PHI_ARRACHEMENT", "PHI_POINCONNEMENT", "J_x", "P_pt_acier", "P_pt_bois", "P_rw", "Y_w",
    "resistance_ponderee_a_l_arrachement", "verifier_arrachement_permis", "y_w",
]


def _verifier_positif(**valeurs: float) -> None:
    """Refuse une valeur nulle ou négative (calculs de base : valeurs positives seulement)."""
    for nom, valeur in valeurs.items():
        if not valeur > 0:
            raise ValueError(f"12.11.4 : {nom} doit être plus grand que 0 (valeur reçue : {valeur:g}).")


# --- 12.11.4.1 Généralités

def resistance_ponderee_a_l_arrachement(P_rw: float, P_pt: float) -> float:
    """
    12.11.4.1 Généralités : résistance pondérée à l'arrachement d'un assemblage à vis à bois (p. 265).

    Elle « doit être la moindre des valeurs entre la résistance pondérée à l'arrachement des vis dans
    l'élément côté pointe des vis (voir l'article 12.11.4.2) et la résistance pondérée au poinçonnement
    de la tête de vis à travers l'élément côté tête des vis (voir l'article 12.11.4.3) ». La norme ne
    lui donne pas de symbole.

    Args:
        P_rw (float): Résistance pondérée à l'arrachement de l'élément côté pointe, N (fonction P_rw()).
        P_pt (float): Résistance pondérée au poinçonnement de la tête, N (fonction P_pt_acier() ou
            P_pt_bois()).

    Returns:
        float: min(P_rw ; P_pt), N.
    """
    return min(P_rw, P_pt)


# --- 12.11.4.2 Résistance à l'arrachement de l'élément côté pointe des vis

def y_w(d_F: float, G: float, J_x: float = 1) -> float:
    """
    12.11.4.2 Résistance prévue à l'arrachement par millimètre de pénétration de la tige filetée dans
    l'élément côté pointe des vis, y_w (p. 265 et 266).

    y_w = 59 d_F^0,82 G^1,77 J_x

    Args:
        d_F (float): Diamètre nominal de la vis, mm (tableau 12.27).
        G (float): Densité relative moyenne de l'élément côté pointe des vis (tableau A.11).
        J_x (float, optional): 0,9 dans le bois lamellé-croisé, 1,0 sinon (fonction J_x()).
            Default to 1.

    Returns:
        float: y_w, N/mm.
    """
    _verifier_positif(d_F=d_F, G=G)
    return 59 * d_F**0.82 * G**1.77 * J_x


def Y_w(y_w: float, K_D: float = 1, K_T: float = 1, K_SF: float = 1) -> float:
    """
    12.11.4.2 Résistance à l'arrachement par millimètre de pénétration, corrigée, Y_w (p. 265).

    Y_w = y_w (K_D K_T K_SF)

    Args:
        y_w (float): Résistance prévue par millimètre de pénétration, N/mm (fonction y_w()).
        K_D (float, optional): Coefficient de durée d'application de la charge (12.2.1.7.1).
            Default to 1.
        K_T (float, optional): Coefficient de traitement (12.2.1.7.3). Default to 1.
        K_SF (float, optional): Coefficient de conditions d'utilisation, ligne « Charges
            d'arrachement » du tableau 12.1 (12.2.1.7.2). Default to 1.

    Returns:
        float: Y_w, N/mm.
    """
    _verifier_positif(y_w=y_w)
    return y_w * (K_D * K_T * K_SF)


def P_rw(Y_w: float, L_pt: float, n_F: int) -> float:
    """
    12.11.4.2 Résistance pondérée à l'arrachement de l'élément côté pointe des vis, P_rw (p. 265).

    P_rw = phi Y_w L_pt n_F, phi = 0,6

    Args:
        Y_w (float): Résistance à l'arrachement par millimètre de pénétration, N/mm (fonction Y_w()).
        L_pt (float): Profondeur de pénétration de la tige FILETÉE dans l'élément côté pointe, mm.
            Assemblage à trois éléments : « la plus grande longueur de pénétration dans un élément
            quelconque autre que celui côté tête des vis » (p. 266).
        n_F (int): Nombre d'attaches dans l'assemblage.

    Returns:
        float: P_rw, N.
    """
    _verifier_positif(Y_w=Y_w, L_pt=L_pt, n_F=n_F)
    return PHI_ARRACHEMENT * Y_w * L_pt * n_F


# --- 12.11.4.3 Résistance au poinçonnement de la tête à travers l'élément côté tête des vis

def P_pt_acier(t_1: float, d_w: float, f_u: float, n_F: int) -> float:
    """
    12.11.4.3 a) Résistance pondérée au poinçonnement de la tête, P_pt, « pour les assemblages avec
    plaques de jonction en acier » (p. 266).

    P_pt = 1,5 phi t_1 d_w f_u n_F, phi = 0,4

    K_D n'est pas dans cette formule : la rupture est dans l'acier.

    Args:
        t_1 (float): Épaisseur de l'élément côté tête des vis (plaque d'acier), mm.
        d_w (float): Diamètre de la tête des vis, mm.
        f_u (float): Résistance ultime en traction de l'acier, MPa (note de 12.11.4.3 : ex. 400 MPa pour
            l'ASTM A36/A36M, 450 MPa pour les nuances 300W et 350W de CSA G40.21, 310 MPa pour l'acier
            formé à froid de nuance SS 230).
        n_F (int): Nombre d'attaches dans l'assemblage.

    Returns:
        float: P_pt, N.
    """
    _verifier_positif(t_1=t_1, d_w=d_w, f_u=f_u, n_F=n_F)
    return 1.5 * PHI_POINCONNEMENT * t_1 * d_w * f_u * n_F


def P_pt_bois(t_1: float, n_F: int, K_D: float = 1) -> float:
    """
    12.11.4.3 b) Résistance pondérée au poinçonnement de la tête, P_pt, « pour les assemblages constitués
    d'éléments côté tête des vis en bois d'œuvre, en bois lamellé-collé, en bois lamellé-croisé ou en
    panneau structural » (p. 266).

    P_pt = 65 phi t_1 n_F K_D, phi = 0,4

    Args:
        t_1 (float): Épaisseur de l'élément côté tête des vis, mm.
        n_F (int): Nombre d'attaches dans l'assemblage.
        K_D (float, optional): Coefficient de durée d'application de la charge (12.2.1.7.1).
            Default to 1.

    Returns:
        float: P_pt, N.
    """
    _verifier_positif(t_1=t_1, n_F=n_F, K_D=K_D)
    return 65 * PHI_POINCONNEMENT * t_1 * n_F * K_D


# --- 12.11.4.4 Arrachement de fil de bout

def verifier_arrachement_permis(vis_posees_dans_le_fil_de_bout: bool) -> None:
    """
    12.11.4.4 Arrachement de fil de bout : refuse un calcul que la norme ne permet pas (p. 266).

    « Les vis à bois posées dans le fil de bout ne doivent pas être considérées comme étant aptes à
    supporter les charges d'arrachement. »

    Args:
        vis_posees_dans_le_fil_de_bout (bool): Les vis sont posées dans le fil de bout.

    Raises:
        ValueError: Si les vis sont posées dans le fil de bout.
    """
    if vis_posees_dans_le_fil_de_bout:
        raise ValueError(
            "12.11.4.4 : les vis à bois posées dans le fil de bout ne résistent pas à l'arrachement."
        )
