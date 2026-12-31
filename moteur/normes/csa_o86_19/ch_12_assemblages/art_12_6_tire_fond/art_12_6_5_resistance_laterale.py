"""
CSA O86:19 - 12.6.5 Résistance latérale des tire-fond (p. 213 à 215).

    12.6.5.1.1 Généralités : P_r = phi P_u n_F J_G J_PL, Q_r = phi Q_u n_F J_G J_PL, phi = 0,6, puis N_r à un
               angle theta par rapport au fil
    12.6.5.1.2 Résistance latérale unitaire : p_u ou q_u = la plus faible des valeurs a) à f)
    12.6.5.2   Bout : au plus 2/3 (plaques en bois) ou 1/2 (plaques en acier) de Q_r
    12.6.5.3   Rive d'un panneau en bois lamellé-croisé : mêmes fractions
    12.6.5.4   Déformation des assemblages : renvoie à A.12.6.5.4 (annexe A, art_A_12_6_5_4_...py)

Fonctions simples seulement. P_r() et Q_r() reçoivent J_G en chiffre (12.2.2.3.4, tableaux 12.2 et 12.3,
art_12_2_exigences_generales.py), sans valeur par défaut, pour qu'il ne soit pas oublié. Les exigences de 12.6.2 à 12.6.4
(espacements, pénétration, épaisseur) sont dans leurs propres fichiers.

Ce qui est pareil à d'autres articles (formules comparées une à une) est importé, pas recopié :
    - les valeurs a) à f) de 12.6.5.1.2 (p. 214) sont les modes a), b), d), e), f) et g) de 12.9.3.2 (p. 257 et
      258), avec f_2 au lieu de f_3 ;
    - f_1 et f_2 du bois (p. 214) : f_iP et f_iQ de 12.4.4.3.3.1 (p. 203) ;
    - K_sp et phi_acier (p. 215) : valeurs de 12.4.4.3.3.2 (p. 203 et 204).

Ce qui diffère : phi = 0,6 et phi_bois = 0,6 (0,8 pour les clous et les boulons) ; f_y = 310 MPa ;
K_D, K_SF et K_T multiplient p_u et q_u, pas la résistance à l'enfoncement comme pour les boulons.
"""

import math

from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_4_boulons_et_goujons.art_12_4_4_resistance_laterale.art_12_4_4_3_resistance_a_la_rupture_ductile import (  # noqa: E501
    ACIER_DOUX_CSA_S16,
    ACIER_FORME_A_FROID_CSA_S136,
    K_sp,
    f_iP,
    f_iQ,
    phi_acier,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_9_clous_et_pointes.art_12_9_3_resistance_laterale import (  # noqa: E501
    J_x,  # 0,90 pour le bois lamellé-croisé, 1,0 sinon : mêmes valeurs en 12.9.3.2 et en 12.6.5.1.2
    n_u_a,
    n_u_b,
    n_u_d,
    n_u_e,
    n_u_f,
    n_u_g,
)

PHI = 0.6  # 12.6.5.1.1 (p. 213)
PHI_BOIS = 0.6  # 12.6.5.1.2 (p. 215) : phi_bois d'un assemblage à tire-fond
F_Y_SAE_J429_NUANCE_1 = 310.0  # MPa, 12.6.5.1.2 (p. 215)

__all__ = [
    "ACIER_DOUX_CSA_S16", "ACIER_FORME_A_FROID_CSA_S136", "F_Y_SAE_J429_NUANCE_1", "J_PL", "J_x", "K_sp", "N_r",
    "PHI", "PHI_BOIS", "P_r", "P_u", "Q_r", "Q_u", "f_1_acier", "f_i_parallele", "f_i_perpendiculaire",
    "modes_de_rupture", "phi_acier", "resistance_laterale_maximale_en_bout_ou_en_rive",
    "resistance_laterale_unitaire",
]


def _verifier_positif(**valeurs: float) -> None:
    """Refuse une valeur nulle ou négative (calculs de base : valeurs positives seulement)."""
    for nom, valeur in valeurs.items():
        if not valeur > 0:
            raise ValueError(f"12.6.5 : {nom} doit être plus grand que 0 (valeur reçue : {valeur:g}).")


# --- 12.6.5.1.1 Généralités

def P_u(p_u: float, K_D: float = 1, K_SF: float = 1, K_T: float = 1) -> float:
    """
    12.6.5.1.1 Résistance latérale d'un tire-fond, charge parallèle au fil, P_u (p. 213).

    P_u = p_u (K_D K_SF K_T)

    Args:
        p_u (float): Résistance latérale unitaire parallèle au fil, N (resistance_laterale_unitaire()).
        K_D (float, optional): Coefficient de durée d'application de la charge (12.2.1.7.1). Default to 1.
        K_SF (float, optional): Coefficient de conditions d'utilisation à 0° (12.2.1.7.2,
            K_SF_boulons_goujons_et_tire_fond(detail, 0)). Default to 1.
        K_T (float, optional): Coefficient de traitement (12.2.1.7.3). Default to 1.

    Returns:
        float: P_u, N.
    """
    _verifier_positif(p_u=p_u, K_D=K_D, K_SF=K_SF, K_T=K_T)
    return p_u * (K_D * K_SF * K_T)


def Q_u(q_u: float, K_D: float = 1, K_SF: float = 1, K_T: float = 1) -> float:
    """
    12.6.5.1.1 Résistance latérale d'un tire-fond, charge perpendiculaire au fil, Q_u (p. 214).

    Q_u = q_u (K_D K_SF K_T)

    Args:
        q_u (float): Résistance latérale unitaire perpendiculaire au fil, N (resistance_laterale_unitaire()).
        K_D, K_T (float, optional): Voir P_u(). Default to 1.
        K_SF (float, optional): Coefficient de conditions d'utilisation à 90° (tableau 12.1). Default to 1.

    Returns:
        float: Q_u, N.
    """
    _verifier_positif(q_u=q_u, K_D=K_D, K_SF=K_SF, K_T=K_T)
    return q_u * (K_D * K_SF * K_T)


def J_PL(t_2: float, d_F: float) -> float:
    """
    12.6.5.1.1 Coefficient de pénétration réduite, J_PL (p. 214).

    « 0,625 pour pénétration de 5 d_F et 1,0 pour pénétration de 8 d_F (pour obtenir les valeurs
    intermédiaires, procéder par interpolation linéaire) ». Au-delà de 8 d_F : 1,0.

    Args:
        t_2 (float): Profondeur de pénétration dans l'élément principal, mm (12.6.3.1).
        d_F (float): Diamètre nominal du tire-fond, mm.

    Returns:
        float: J_PL.

    Raises:
        ValueError: Si une valeur est nulle ou négative ou si t_2 < 5 d_F (minimum de 12.6.3.3).
    """
    _verifier_positif(t_2=t_2, d_F=d_F)
    if t_2 < 5 * d_F - 1e-9:  # 1e-9 mm : t_2 = 5 d_F est accepté malgré l'arrondi des nombres à virgule
        raise ValueError(
            f"12.6.3.3 : le tire-fond doit pénétrer d'au moins 5 d_F = {5 * d_F:.1f} mm dans l'élément principal "
            f"(pénétration : {t_2:.1f} mm)."
        )
    return min(0.625 + (1.0 - 0.625) * (t_2 / d_F - 5) / (8 - 5), 1.0)


def _resistance_ponderee(resistance: float, n_F: int, J_G: float, J_PL: float) -> float:
    """phi x résistance d'un tire-fond x n_F J_G J_PL : même produit pour P_r et Q_r (12.6.5.1.1)."""
    _verifier_positif(n_F=n_F, J_G=J_G, J_PL=J_PL)
    return PHI * resistance * n_F * J_G * J_PL


def P_r(P_u: float, n_F: int, J_G: float, J_PL: float) -> float:
    """
    12.6.5.1.1 a) Résistance latérale pondérée parallèle au fil, P_r (p. 213).

    P_r = phi P_u n_F J_G J_PL, phi = 0,6

    Args:
        P_u (float): Résistance latérale d'un tire-fond, N (fonction P_u()).
        n_F (int): Nombre d'attaches dans l'assemblage.
        J_G (float): Coefficient d'action de groupe (tableaux 12.2 et 12.3 ; 1,00 jusqu'à 2 attaches par file).
        J_PL (float): Coefficient de pénétration réduite (fonction J_PL()).

    Returns:
        float: P_r, N.
    """
    _verifier_positif(P_u=P_u)
    return _resistance_ponderee(P_u, n_F, J_G, J_PL)


def Q_r(Q_u: float, n_F: int, J_G: float, J_PL: float) -> float:
    """
    12.6.5.1.1 b) Résistance latérale pondérée perpendiculaire au fil, Q_r (p. 213).

    Q_r = phi Q_u n_F J_G J_PL, phi = 0,6

    Args:
        Q_u (float): Résistance latérale d'un tire-fond, N (fonction Q_u()).
        n_F, J_G, J_PL: Voir P_r().

    Returns:
        float: Q_r, N.
    """
    _verifier_positif(Q_u=Q_u)
    return _resistance_ponderee(Q_u, n_F, J_G, J_PL)


def N_r(P_r: float, Q_r: float, theta: float) -> float:
    """
    12.6.5.1.1 c) Résistance latérale pondérée à un angle theta par rapport au fil, N_r (p. 213).

    N_r = P_r Q_r / (P_r sin² theta + Q_r cos² theta)

    Args:
        P_r (float): Résistance latérale pondérée parallèle au fil, N (fonction P_r()).
        Q_r (float): Résistance latérale pondérée perpendiculaire au fil, N (fonction Q_r()).
        theta (float): Angle de la charge par rapport au fil, degrés (0 à 90).

    Returns:
        float: N_r, N (P_r à 0°, Q_r à 90°).

    Raises:
        ValueError: Si theta n'est pas entre 0° et 90° ou si une résistance est nulle ou négative.
    """
    _verifier_positif(P_r=P_r, Q_r=Q_r)
    if not 0 <= theta <= 90:
        raise ValueError(f"12.6.5.1.1 : theta doit être entre 0° et 90° (valeur reçue : {theta:g}°).")
    angle = math.radians(theta)
    return P_r * Q_r / (P_r * math.sin(angle) ** 2 + Q_r * math.cos(angle) ** 2)


# --- 12.6.5.1.2 Résistance latérale unitaire

def f_i_parallele(G: float, d_F: float, J_x: float = 1) -> float:
    """
    12.6.5.1.2 Résistance à l'enfoncement du bois, charge parallèle au fil, f_1 ou f_2 (p. 214).

    f_1 = f_2 = 50 G (1 - 0,01 d_F) J_x

    Args:
        G (float): Densité relative moyenne de l'élément (tableau A.11).
        d_F (float): Diamètre nominal du tire-fond, mm.
        J_x (float, optional): 0,90 pour le bois lamellé-croisé, 1,0 sinon (fonction J_x()). Default to 1.

    Returns:
        float: f_1 (ou f_2), MPa.
    """
    _verifier_positif(G=G, d_F=d_F, J_x=J_x)
    return f_iP(G, d_F, J_x)


def f_i_perpendiculaire(G: float, d_F: float) -> float:
    """
    12.6.5.1.2 Résistance à l'enfoncement du bois, charge perpendiculaire au fil, f_1 ou f_2 (p. 214).

    f_1 = f_2 = 22 G (1 - 0,01 d_F), sans J_x

    Args:
        G (float): Densité relative moyenne de l'élément (tableau A.11).
        d_F (float): Diamètre nominal du tire-fond, mm.

    Returns:
        float: f_1 (ou f_2), MPa.
    """
    _verifier_positif(G=G, d_F=d_F)
    return f_iQ(G, d_F)


def f_1_acier(K_sp: float, phi_acier: float, f_u: float) -> float:
    """
    12.6.5.1.2 Résistance à l'enfoncement d'une plaque de jonction en acier, f_1 (p. 215).

    f_1 = K_sp (phi_acier / phi_bois) f_u, phi_bois = 0,6

    Args:
        K_sp (float): 3,0 (acier doux, CSA S16) ou 2,25 (acier formé à froid, CSA S136) ; fonction K_sp().
        phi_acier (float): 0,8 (acier doux) ou 0,5 (acier formé à froid) ; fonction phi_acier().
        f_u (float): Résistance ultime en traction de l'acier, MPa (note de l'article : 400 MPa pour
            l'ASTM A36/A36M, 450 MPa pour les nuances 300W et 350W de CSA G40.21, 310 MPa pour l'acier
            formé à froid de nuance SS 230).

    Returns:
        float: f_1, MPa.
    """
    _verifier_positif(K_sp=K_sp, phi_acier=phi_acier, f_u=f_u)
    return K_sp * (phi_acier / PHI_BOIS) * f_u


def modes_de_rupture(d_F: float, t_1: float, t_2: float, f_1: float, f_2: float,
                     f_y: float = F_Y_SAE_J429_NUANCE_1) -> dict[str, float]:
    """
    12.6.5.1.2 Résistance latérale unitaire : valeurs a) à f) (p. 214), assemblage à deux éléments.

    a) f_1 d_F t_1 ; b) f_2 d_F t_2 ;
    c) f_1 d_F² ( racine( 1/6 x f_2 / (f_1 + f_2) x f_y / f_1 ) + 1/5 x t_1 / d_F ) ;
    d) comme c), avec t_2 au lieu de t_1 ;
    e) f_1 d_F² x 1/5 x ( t_1 / d_F + f_2 / f_1 x t_2 / d_F ) ;
    f) f_1 d_F² racine( 2/3 x f_2 / (f_1 + f_2) x f_y / f_1 )

    Args:
        d_F (float): Diamètre nominal du tire-fond, mm.
        t_1 (float): Épaisseur de l'élément latéral, mm (12.6.4).
        t_2 (float): Profondeur de pénétration dans l'élément principal, mm (12.6.3).
        f_1 (float): Résistance à l'enfoncement de l'élément latéral, MPa.
        f_2 (float): Résistance à l'enfoncement de l'élément principal en bois, MPa.
        f_y (float, optional): Limite d'élasticité de l'attache en flexion, MPa. Default to 310 MPa
            (tire-fond conformes à SAE J429, nuance 1).

    Returns:
        dict[str, float]: Lettre de 12.6.5.1.2 (« a » à « f ») -> valeur, N, dans l'ordre de la norme.
    """
    _verifier_positif(d_F=d_F, t_1=t_1, t_2=t_2, f_1=f_1, f_2=f_2, f_y=f_y)
    # Les lettres des fonctions importées sont celles de 12.9.3.2, dont le mode c) ne vaut qu'à trois éléments
    return {
        "a": n_u_a(f_1, d_F, t_1),
        "b": n_u_b(f_2, d_F, t_2),
        "c": n_u_d(f_1, f_2, f_y, d_F, t_1),
        "d": n_u_e(f_1, f_2, f_y, d_F, t_2),
        "e": n_u_f(f_1, f_2, d_F, t_1, t_2),
        "f": n_u_g(f_1, f_2, f_y, d_F),
    }


def resistance_laterale_unitaire(d_F: float, t_1: float, t_2: float, f_1: float, f_2: float,
                                 f_y: float = F_Y_SAE_J429_NUANCE_1) -> float:
    """
    12.6.5.1.2 Résistance latérale unitaire, p_u ou q_u (p. 214) : la plus faible des valeurs a) à f).

    La même fonction donne p_u ou q_u : la direction de la charge n'entre que par f_1 et f_2. Chaque élément
    en bois prend la formule de sa propre direction (ex. élément latéral chargé parallèlement au fil et
    élément principal chargé perpendiculairement).

    Args:
        d_F, t_1, t_2, f_1, f_2, f_y: Voir modes_de_rupture() (mm et MPa).

    Returns:
        float: p_u ou q_u, N.
    """
    return min(modes_de_rupture(d_F, t_1, t_2, f_1, f_2, f_y).values())


# --- 12.6.5.2 Bout et 12.6.5.3 Rive d'un panneau en bois lamellé-croisé

def resistance_laterale_maximale_en_bout_ou_en_rive(Q_r: float, plaques_de_jonction_en_acier: bool) -> float:
    """
    12.6.5.2 Bout et 12.6.5.3 Rive d'un panneau en bois lamellé-croisé (p. 215) : résistance latérale maximale.

    12.6.5.2 : pour des tire-fond parallèles au fil, en bout de l'élément principal, « deux tiers de la
    résistance latérale des tire-fond installés dans la face pour résister aux charges perpendiculaires au
    fil » avec des plaques de jonction en bois ; « la moitié » avec des plaques en acier. 12.6.5.3 donne les
    mêmes fractions pour la rive d'un panneau en bois lamellé-croisé.

    Args:
        Q_r (float): Résistance latérale pondérée des mêmes tire-fond posés dans la face, charge
            perpendiculaire au fil, N (fonction Q_r()).
        plaques_de_jonction_en_acier (bool): True pour l'acier, False pour le bois.

    Returns:
        float: Résistance latérale maximale, N.
    """
    _verifier_positif(Q_r=Q_r)
    return Q_r / 2 if plaques_de_jonction_en_acier else Q_r * 2 / 3
