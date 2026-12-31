"""
CSA O86:19 - 12.6.5 Résistance latérale des tire-fond (p. 213 à 215).

    12.6.5.1.1 Généralités : P_r = phi P_u n_F J_G J_PL, Q_r = phi Q_u n_F J_G J_PL, phi = 0,6, puis N_r à un
               angle theta par rapport au fil
    12.6.5.1.2 Résistance latérale unitaire : p_u ou q_u = la plus faible des valeurs a) à f)
    12.6.5.2   Bout : au plus 2/3 (plaques en bois) ou 1/2 (plaques en acier) de Q_r
    12.6.5.3   Rive d'un panneau en bois lamellé-croisé : mêmes fractions
    12.6.5.4   Déformation des assemblages : renvoie à A.12.6.5.4 (annexe A, art_A_12_6_5_4_...py)

Fonctions simples, puis la vérification avec trace d'une plaque d'acier fixée à un élément en bois
(verifier_plaque_d_acier_sur_bois(), à la fin). P_r() et Q_r() reçoivent J_G en chiffre (12.2.2.3.4, tableaux 12.2
et 12.3, art_12_2_exigences_generales.py), sans valeur par défaut, pour qu'il ne soit pas oublié. Les exigences de
12.6.2 à 12.6.4 (espacements, pénétration, épaisseur) sont dans leurs propres fichiers, appelés par la vérification.

Ce qui est pareil à d'autres articles (formules comparées une à une) est importé, pas recopié :
    - les valeurs a) à f) de 12.6.5.1.2 (p. 214) sont les modes a), b), d), e), f) et g) de 12.9.3.2 (p. 257 et
      258), avec f_2 au lieu de f_3 ;
    - f_1 et f_2 du bois (p. 214) : f_iP et f_iQ de 12.4.4.3.3.1 (p. 203) ;
    - K_sp et phi_acier (p. 215) : valeurs de 12.4.4.3.3.2 (p. 203 et 204).

Ce qui diffère : phi = 0,6 et phi_bois = 0,6 (0,8 pour les clous et les boulons) ; f_y = 310 MPa ;
K_D, K_SF et K_T multiplient p_u et q_u, pas la résistance à l'enfoncement comme pour les boulons.
"""

import math

from moteur.commun.nombres import cs
from moteur.commun.registre import enregistrer
from moteur.commun.resultat import Donnee, Etape, Resultat
from moteur.commun.unites import dimension_sans_arrondi_au_mm
from moteur.normes.csa_o86_19 import NORME
from moteur.normes.csa_o86_19.ch_5_conception_generale.art_5_1_calculs_aux_etats_limites import (
    verifier_etat_limite_ultime,
)
from moteur.normes.csa_o86_19.ch_5_conception_generale.art_5_3_conditions_et_coefficients_influant_sur_la_resistance import (  # noqa: E501
    verifier_section_nette,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_2_exigences_generales import (
    DETAIL_A,
    DETAIL_C,
    J_G_plaques_en_acier,
    K_SF_boulons_goujons_et_tire_fond,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_4_boulons_et_goujons.art_12_4_3_disposition_des_boulons_et_des_goujons import (  # noqa: E501
    ESPACEMENT_MAXIMAL_DES_FILES_EXTERIEURES,  # 125 mm : même limite en 12.6.2.4 (p. 211)
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_4_boulons_et_goujons.art_12_4_4_resistance_laterale.art_12_4_4_2_exigences import (  # noqa: E501
    _FORMULES_DES_MODES as _FORMULES_DE_12_4_4_3_2,
    _substitution_du_mode as _substitution_de_12_4_4_3_2,
)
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
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_6_tire_fond import (
    art_12_6_2_disposition_des_tire_fond_dans_les_assemblages as art_12_6_2,
    art_12_6_3_profondeur_de_penetration_des_tire_fond as art_12_6_3,
)

EDITION = "csa_o86_19"

PHI = 0.6  # 12.6.5.1.1 (p. 213)
PHI_BOIS = 0.6  # 12.6.5.1.2 (p. 215) : phi_bois d'un assemblage à tire-fond
F_Y_SAE_J429_NUANCE_1 = 310.0  # MPa, 12.6.5.1.2 (p. 215)

__all__ = [
    "ACIER_DOUX_CSA_S16", "ACIER_FORME_A_FROID_CSA_S136", "F_Y_SAE_J429_NUANCE_1", "J_PL", "J_x", "K_sp", "N_r",
    "PHI", "PHI_BOIS", "P_r", "P_u", "Q_r", "Q_u", "f_1_acier", "f_i_parallele", "f_i_perpendiculaire",
    "modes_de_rupture", "phi_acier", "resistance_laterale_maximale_en_bout_ou_en_rive",
    "resistance_laterale_unitaire", "verifier_plaque_d_acier_sur_bois",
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


# --- Vérification : plaque d'acier fixée à un élément en bois de sciage

# Lettre de 12.6.5.1.2 (p. 214) -> lettre de la même formule en 12.4.4.3.2 (p. 202), dont le mode c) ne vaut qu'à trois
# éléments. Les formules de la trace (LaTeX) viennent de là, sans être recopiées.
_LETTRE_EN_12_4_4_3_2 = {"a": "a", "b": "b", "c": "d", "d": "e", "e": "f", "f": "g"}

NOTE_PLAQUE_D_ACIER_NON_VERIFIEE = (
    "12.6.4.2 : la plaque d'acier n'est pas vérifiée. Ses contraintes et celles aux points d'appui des attaches ne "
    "doivent pas dépasser la résistance de l'acier (CSA S16 ou CSA S136)."
)


def _verifier_un_minimum(r: Resultat, article: str, description: str, valeur: float, minimum: float, formule: str,
                         substitution: str) -> None:
    """Refuse une distance sous son minimum (« doivent être conformes »), sinon ajoute le minimum à la trace."""
    if valeur < minimum - 1e-9:  # 1e-9 mm : une distance égale au minimum est acceptée malgré l'arrondi
        raise ValueError(
            f"{article} : {description} doit être d'au moins {minimum:.1f} mm (valeur : {valeur:.1f} mm)."
        )
    r.ajouter_etape(Etape(article, f"Minimum pour {description}, respecté", "", formule, substitution, minimum, "mm",
                          "dimension"))


def _etapes_de_la_disposition(
    r: Resultat, d_F: float, t_2: float, parallele: bool, perpendiculaire: bool, en_traction: bool,
    S_P: float | None, S_Q: float | None, distance_d_extremite: float, distance_de_rive: float,
) -> None:
    """
    12.6.2.1 et 12.6.2.2 (p. 210 et 211) Espacements et distances minimums dans l'élément en bois.

    Une charge oblique a les deux composantes : les minimums des deux tableaux s'appliquent, comme pour les
    boulons (même texte qu'en 12.4.3.1 et 12.4.3.2, issue #61, 25 déc. 2026). S_P ou S_Q à None : sans objet.
    """
    d = cs(d_F)
    exigences = []  # (article, description, distance réelle, minimum, formule, formule avec les valeurs)
    if parallele:
        minimums = art_12_6_2.espacements_minimaux_charge_parallele(d_F, S_Q)
        exigences += [
            ("12.6.2.1", "l'espacement parallèle au fil (S_P)", S_P, minimums["S_P"], r"4 \, d_F", rf"4 \times {d}"),
            ("12.6.2.1", "l'espacement perpendiculaire au fil (S_Q)", S_Q, minimums["S_Q"], r"2 \, d_F",
             rf"2 \times {d}"),
            ("12.6.2.1", "la distance de l'extrémité chargée (a_L)", distance_d_extremite, minimums["a_L"],
             r"\max(7 \, d_F ; 50)", rf"\max(7 \times {d} ; 50)")
            if en_traction else
            ("12.6.2.1", "la distance de l'extrémité non chargée (a)", distance_d_extremite, minimums["a"],
             r"\max(4 \, d_F ; 50)", rf"\max(4 \times {d} ; 50)"),
            ("12.6.2.1", "la distance de rive (e)", distance_de_rive, minimums["e"],
             r"\max(1.5 \, d_F ; S_Q / 2)" if S_Q else r"1.5 \, d_F",
             rf"\max(1.5 \times {d} ; {cs(S_Q)} / 2)" if S_Q else rf"1.5 \times {d}"),
        ]
    if perpendiculaire:
        # t = t_2 pour l'élément principal (Gabriel, 29 déc. 2026) ; plaque d'acier : pas de « S_P de l'élément attaché »
        minimums = art_12_6_2.espacements_minimaux_charge_perpendiculaire(d_F, t_2)
        exigences += [
            ("12.6.2.2", "l'espacement parallèle au fil (S_P)", S_P, minimums["S_P"],
             r"\min\left( 2.5 \, d_F + \frac{2.5}{4} (t_2 - 2 \, d_F) ; 5 \, d_F \right)",
             rf"\min\left( 2.5 \times {d} + \frac{{2.5}}{{4}} ({cs(t_2)} - 2 \times {d}) ; 5 \times {d} \right)"),
            ("12.6.2.2", "l'espacement perpendiculaire au fil (S_Q)", S_Q, minimums["S_Q"], r"3 \, d_F",
             rf"3 \times {d}"),
            ("12.6.2.2", "la distance de l'extrémité non chargée (a)", distance_d_extremite, minimums["a"],
             r"\max(4 \, d_F ; 50)", rf"\max(4 \times {d} ; 50)"),
            ("12.6.2.2", "la distance de la rive non chargée (e_P)", distance_de_rive, minimums["e_P"],
             r"1.5 \, d_F", rf"1.5 \times {d}"),
            ("12.6.2.2", "la distance de la rive chargée (e_Q)", distance_de_rive, minimums["e_Q"], r"4 \, d_F",
             rf"4 \times {d}"),
        ]
    for article, description, valeur, minimum, formule, substitution in exigences:
        if valeur is not None:
            _verifier_un_minimum(r, article, description, valeur, minimum, formule, substitution)


def _etapes_d_une_direction(
    r: Resultat, parallele: bool, d_F: float, t_1: float, t_2: float, f_1: float, G: float, f_y: float, K_D: float,
    K_SF: float, n_F: int, J_G: float, J_PL: float,
) -> float:
    """12.6.5.1.1 et 12.6.5.1.2 (p. 213 à 215) De f_2 à P_r (parallèle au fil) ou à Q_r (perpendiculaire), N."""
    direction = "parallèle au fil" if parallele else "perpendiculaire au fil"
    x, X = ("p", "P") if parallele else ("q", "Q")
    f_2 = r.ajouter_etape(Etape(
        "12.6.5.1.2", f"Résistance à l'enfoncement de l'élément principal, charge {direction}", "f_2",
        r"f_2 = 50 \, G \, (1 - 0.01 \, d_F) \, J_X" if parallele else r"f_2 = 22 \, G \, (1 - 0.01 \, d_F)",
        rf"{50 if parallele else 22} \times {cs(G)} \times (1 - 0.01 \times {cs(d_F)})"
        + (r" \times 1.0" if parallele else ""),
        f_i_parallele(G, d_F) if parallele else f_i_perpendiculaire(G, d_F), "MPa", "contrainte",
    ))
    modes = modes_de_rupture(d_F, t_1, t_2, f_1, f_2, f_y)
    for lettre, valeur in modes.items():
        ailleurs = _LETTRE_EN_12_4_4_3_2[lettre]
        r.ajouter_etape(Etape(
            f"12.6.5.1.2 {lettre})", f"Valeur {lettre}), charge {direction}", "", _FORMULES_DE_12_4_4_3_2[ailleurs],
            _substitution_de_12_4_4_3_2(ailleurs, d_F, t_1, t_2, f_1, f_2, f_y), valeur, "N",
        ))
    lettres = " ; ".join(f"{lettre})" for lettre in modes)
    unitaire = r.ajouter_etape(Etape(
        "12.6.5.1.2", f"Résistance latérale unitaire, charge {direction} (valeur la plus faible)", f"{x}_u",
        rf"{x}_u = \min(\text{{{lettres}}})", rf"\min({' ; '.join(cs(v) for v in modes.values())})",
        min(modes.values()), "N",
    ))
    d_un_tire_fond = r.ajouter_etape(Etape(
        "12.6.5.1.1", f"Résistance latérale d'un tire-fond, charge {direction}", f"{X}_u",
        rf"{X}_u = {x}_u \, (K_D \, K_{{SF}} \, K_T)", rf"{cs(unitaire)} \times ({cs(K_D)} \times {cs(K_SF)} \times 1.00)",
        (P_u if parallele else Q_u)(unitaire, K_D, K_SF, 1.0), "N",
    ))
    return r.ajouter_etape(Etape(
        "12.6.5.1.1", f"Résistance latérale pondérée, charge {direction}", f"{X}_r",
        rf"{X}_r = \phi \, {X}_u \, n_F \, J_G \, J_{{PL}}",
        rf"{cs(PHI)} \times {cs(d_un_tire_fond)} \times {n_F} \times {cs(J_G)} \times {cs(J_PL)}",
        (P_r if parallele else Q_r)(d_un_tire_fond, n_F, J_G, J_PL), "N",
    ))


@enregistrer(EDITION, "12.6.5", "Résistance latérale des tire-fond (plaque d'acier sur bois)")
def verifier_plaque_d_acier_sur_bois(
    d_F: float,
    longueur_du_tire_fond: float,
    longueur_de_la_pointe: float,
    epaisseur_de_la_plaque: float,
    f_u: float,
    epaisseur_de_l_element_principal: float,
    hauteur_de_l_element_principal: float,
    G: float,
    theta: float,
    nombre_d_attaches_par_file: int,
    nombre_de_files: int,
    distance_d_extremite: float,
    S_P: float | None = None,
    S_Q: float | None = None,
    element_en_traction: bool = True,
    largeur_de_la_plaque: float | None = None,
    epaisseur_de_la_rondelle: float = 0,
    acier: str = ACIER_DOUX_CSA_S16,
    f_y: float = F_Y_SAE_J429_NUANCE_1,
    bois_vert_a_la_fabrication: bool = False,
    milieu_humide: bool = False,
    K_D: float = 1,
    N_f: float | None = None,
    source_G: str = "Tableau A.11",
    source_K_D: str = "Tableau 5.1",
) -> Resultat:
    """
    12.6.5.1 Résistance latérale d'une plaque d'acier fixée par des tire-fond à la face d'un élément en bois de
    sciage (deux éléments, 12.6.1.1), avec les exigences de 12.6.1.4 à 12.6.4.

    Étapes :

    1. Pénétration t_2 (12.6.3.1), au moins 5 d_F (12.6.3.3), et J_PL.
    2. Disposition (12.6.2.1, 12.6.2.2 et 12.6.2.4) : une distance hors des limites **refuse le calcul**.
    3. Section nette d'au moins 75 % de la section brute (12.6.1.4 et 5.3.8).
    4. J_G (12.2.2.3.4, tableau 12.3).
    5. P_r (theta < 90°), Q_r (theta > 0°) et N_r (theta entre les deux).
    6. Vérification : N_f comparée à P_r à 0°, à Q_r à 90° et à N_r entre les deux. 12.6.5.1.1 ne donne pas de
       symbole à la charge : N_f = « charge pondérée sur l'assemblage » (12.4.4.2, p. 201), comme pour les clous.

    Les **files** sont les rangées de tire-fond parallèles au fil. Le groupe est rectangulaire (files non décalées)
    et centré dans la hauteur de l'élément.

    **J_G** : une file est « alignée dans la direction de la charge » (12.2.2.3.2). P_r est la résistance à une charge
    parallèle au fil, donc ses files sont celles parallèles au fil ; pour Q_r, ce sont les rangées perpendiculaires au
    fil. Au-delà de 2 tire-fond dans une telle rangée, le calcul est **refusé** : la norme ne dit pas quelle aire A_m
    prendre sous une charge perpendiculaire au fil (question posée à Gabriel, issue #61). Hors du tableau 12.3, le
    calcul est aussi refusé.

    Non couvert : bois de bout (12.6.5.2), bois lamellé-croisé, plaque distincte pour chaque file, éléments
    composés, files décalées, éléments latéraux en bois.

    Args:
        d_F (float): Diamètre nominal du tire-fond, mm.
        longueur_du_tire_fond (float): Longueur sous la tête, pointe comprise, mm.
        longueur_de_la_pointe (float): Longueur de la pointe effilée, mm (la norme n'en donne pas).
        epaisseur_de_la_plaque (float): Épaisseur de la plaque d'acier (t_1), mm.
        f_u (float): Résistance ultime en traction de l'acier, MPa.
        epaisseur_de_l_element_principal (float): Dimension de l'élément en bois parallèle aux tire-fond, mm.
        hauteur_de_l_element_principal (float): Dimension perpendiculaire au fil et aux tire-fond, mm.
        G (float): Densité relative moyenne de l'élément en bois (tableau A.11).
        theta (float): Angle entre la charge et le fil, degrés (0 à 90).
        nombre_d_attaches_par_file (int): Tire-fond dans une file parallèle au fil.
        nombre_de_files (int): Files parallèles au fil.
        distance_d_extremite (float): Distance d'extrémité parallèle au fil, mm : a_L si la composante parallèle met
            l'élément en traction, a sinon.
        S_P (float | None, optional): Espacement parallèle au fil, mm. Exigé à partir de 2 tire-fond par file.
        S_Q (float | None, optional): Espacement perpendiculaire au fil, mm. Exigé à partir de 2 files.
        element_en_traction (bool, optional): La composante parallèle met l'élément en traction. Default to True.
        largeur_de_la_plaque (float | None, optional): Largeur de la plaque, perpendiculaire au fil, mm : A_s =
            épaisseur x largeur. Exigée à partir de 3 tire-fond par file (J_G < 1,00 possible). Default to None.
        epaisseur_de_la_rondelle (float, optional): Rondelle sous la tête, mm ; elle peut être omise sur une plaque
            d'acier (12.2.2.4.2). Default to 0.
        acier (str, optional): ACIER_DOUX_CSA_S16 ou ACIER_FORME_A_FROID_CSA_S136. Default to l'acier doux.
        f_y (float, optional): Limite d'élasticité de l'attache en flexion, MPa. Default to 310 MPa.
        bois_vert_a_la_fabrication, milieu_humide (bool, optional): Colonne du tableau 12.1 (K_SF). Default to False.
        K_D (float, optional): Coefficient de durée d'application de la charge (12.2.1.7.1). Default to 1.
        N_f (float | None, optional): Charge pondérée sur l'assemblage, kN. Default to None (pas de vérification).
        source_G, source_K_D (str, optional): Sources pour la note de calcul.

    Returns:
        Resultat: Trace du calcul. Forces en N ; vérification en kN.

    Raises:
        ValueError: Si une entrée est manquante, nulle, négative ou hors de la portée, ou si une exigence de 12.6.1.4 à
            12.6.4 n'est pas respectée.
    """
    # --- Entrées
    _verifier_positif(
        d_F=d_F, epaisseur_de_la_plaque=epaisseur_de_la_plaque, f_u=f_u, G=G, f_y=f_y, K_D=K_D,
        epaisseur_de_l_element_principal=epaisseur_de_l_element_principal,
        hauteur_de_l_element_principal=hauteur_de_l_element_principal, distance_d_extremite=distance_d_extremite,
    )
    if epaisseur_de_la_rondelle < 0:
        raise ValueError("12.2.2.4 : l'épaisseur de la rondelle ne peut pas être négative.")
    if not 0 <= theta <= 90:
        raise ValueError(f"12.6.5.1.1 : theta doit être entre 0° et 90° (valeur reçue : {theta:g}°).")
    for nom, nombre in (("de tire-fond par file", nombre_d_attaches_par_file), ("de files", nombre_de_files)):
        if nombre < 1 or nombre != int(nombre):
            raise ValueError(f"12.6.5 : le nombre {nom} doit être un entier de 1 ou plus (valeur reçue : {nombre:g}).")
    par_file, files = int(nombre_d_attaches_par_file), int(nombre_de_files)
    # Un tire-fond par file n'a pas de S_P et une file unique n'a pas de S_Q : une valeur reçue est ignorée
    if par_file == 1:
        S_P = None
    elif S_P is None:
        raise ValueError("12.6.2 : entrer S_P (plus d'un tire-fond par file).")
    if files == 1:
        S_Q = None
    elif S_Q is None:
        raise ValueError("12.6.2 : entrer S_Q (plus d'une file).")
    parallele, perpendiculaire = theta < 90, theta > 0
    en_traction = element_en_traction and parallele  # à 90°, aucune extrémité n'est chargée
    if perpendiculaire and files > 2:
        raise ValueError(
            "12.2.2.3.4 : avec une charge perpendiculaire au fil, J_G est calculé pour 2 files au plus. La norme ne "
            f"donne pas l'aire A_m à prendre dans cette direction ({files} files demandées)."
        )
    if parallele and par_file > 2 and largeur_de_la_plaque is None:
        raise ValueError("12.2.2.3.4 : entrer la largeur de la plaque d'acier (A_s, plus de 2 tire-fond par file).")
    n_F = par_file * files

    # K_SF (tableau 12.1, légende, p. 175) : une seule file avec plaque d'acier = détail A ; plusieurs files dans une
    # plaque commune = détail C (« tout autre agencement »)
    detail = DETAIL_A if files == 1 else DETAIL_C
    K_SF_parallele, K_SF_perpendiculaire = (
        K_SF_boulons_goujons_et_tire_fond(detail, ligne, bois_vert_a_la_fabrication, milieu_humide)
        for ligne in (0, 90)
    )
    # Groupe centré dans la hauteur (règle de Gabriel, 24 déc. 2026) : les deux distances de rive sont égales
    entre_les_files_exterieures = (files - 1) * (S_Q or 0)
    distance_de_rive = (hauteur_de_l_element_principal - entre_les_files_exterieures) / 2
    # Plaque plus étroite que le groupe : impossible, et une A_s trop petite pourrait donner un J_G trop grand (tableau 12.3)
    if largeur_de_la_plaque is not None and largeur_de_la_plaque < entre_les_files_exterieures + d_F - 1e-9:
        raise ValueError(
            f"12.6.5 : la plaque d'acier doit être assez large pour toutes les files, soit au moins "
            f"{entre_les_files_exterieures + d_F:.1f} mm (largeur : {largeur_de_la_plaque:.1f} mm)."
        )

    r = Resultat(NORME, "12.6.5", "Résistance latérale des tire-fond")
    for donnee in (
        Donnee("d_F", "Diamètre nominal du tire-fond", dimension_sans_arrondi_au_mm(d_F)),
        Donnee("f_y", "Limite d'élasticité de l'attache en flexion", f_y, "MPa", "contrainte", "12.6.5.1.2"),
        Donnee("", "Longueur du tire-fond, pointe comprise", longueur_du_tire_fond, "mm", "dimension"),
        Donnee("", "Longueur de la pointe effilée", dimension_sans_arrondi_au_mm(longueur_de_la_pointe)),
        Donnee("", "Élément latéral", f"Plaque en {acier}"),
        Donnee("", "Épaisseur de la plaque d'acier", dimension_sans_arrondi_au_mm(epaisseur_de_la_plaque)),
        *([Donnee("", "Largeur de la plaque d'acier", largeur_de_la_plaque, "mm", "dimension")]
          if largeur_de_la_plaque is not None else []),
        *([Donnee("", "Épaisseur de la rondelle", dimension_sans_arrondi_au_mm(epaisseur_de_la_rondelle))]
          if epaisseur_de_la_rondelle else []),
        Donnee("f_u", "Résistance ultime en traction de l'acier", f_u, "MPa", "contrainte"),
        Donnee("", "Épaisseur de l'élément principal en bois", epaisseur_de_l_element_principal, "mm", "dimension"),
        Donnee("", "Hauteur de l'élément principal en bois", hauteur_de_l_element_principal, "mm", "dimension"),
        Donnee("G", "Densité relative moyenne de l'élément principal", G, source=source_G),
        Donnee(r"\theta", "Angle entre la charge et le fil, degrés", theta),
        # À 90°, aucune composante parallèle au fil : ni traction ni compression
        *([Donnee("", "Sens de la charge", "Traction" if element_en_traction else "Compression")] if parallele else []),
        Donnee("n_F", "Nombre d'attaches dans l'assemblage", n_F),
        Donnee("", "Nombre de tire-fond par file (files parallèles au fil)", par_file),
        Donnee("", "Nombre de files", files),
        *([Donnee("S_P", "Espacement parallèle au fil", S_P, "mm", "dimension")] if S_P else []),
        *([Donnee("S_Q", "Espacement perpendiculaire au fil", S_Q, "mm", "dimension")] if S_Q else []),
        Donnee("a_L" if en_traction else "a",
               f"Distance de l'extrémité {'' if en_traction else 'non '}chargée", distance_d_extremite, "mm",
               "dimension"),
        Donnee("", "Distance de rive, de chaque côté (groupe centré)", distance_de_rive, "mm", "dimension"),
        Donnee("K_D", "Coefficient de durée d'application de la charge", K_D, source=source_K_D),
        Donnee("", "Détail d'assemblage", detail, source="Tableau 12.1"),
        *([Donnee("K_{SF}", "Coefficient de conditions d'utilisation, à 0°", K_SF_parallele, source="Tableau 12.1")]
          if parallele else []),
        *([Donnee("K_{SF}", "Coefficient de conditions d'utilisation, à 90°", K_SF_perpendiculaire,
                  source="Tableau 12.1")] if perpendiculaire else []),
        Donnee("K_T", "Coefficient de traitement", 1.0, source="12.2.1.7.3"),
    ):
        r.ajouter_donnee(donnee)

    # --- 1. 12.6.3 : pénétration
    epaisseur_traversee = epaisseur_de_la_plaque + epaisseur_de_la_rondelle
    t_1 = epaisseur_de_la_plaque
    t_2 = r.ajouter_etape(Etape(
        "12.6.3.1", "Profondeur de pénétration dans l'élément principal, sans la pointe effilée", "t_2",
        r"t_2 = \min(\text{longueur} - \text{pointe} - \text{épaisseur traversée} ; \text{épaisseur du bois})",
        rf"\min({cs(longueur_du_tire_fond)} - {cs(longueur_de_la_pointe)} - {cs(epaisseur_traversee)} ; "
        rf"{cs(epaisseur_de_l_element_principal)})",
        art_12_6_3.t_2(longueur_du_tire_fond, longueur_de_la_pointe, epaisseur_traversee,
                       epaisseur_de_l_element_principal), "mm", "dimension",
    ))
    _verifier_un_minimum(
        r, "12.6.3.3", "la pénétration dans l'élément principal (t_2)", t_2,
        art_12_6_3.profondeur_minimale_de_penetration(d_F), r"5 \, d_F", rf"5 \times {cs(d_F)}",
    )
    valeur_J_PL = r.ajouter_etape(Etape(
        "12.6.5.1.1", "Coefficient de pénétration réduite", "J_{PL}",
        r"J_{PL} = \min\left( 0.625 + 0.375 \, \frac{t_2 / d_F - 5}{8 - 5} ; 1.0 \right)",
        rf"\min\left( 0.625 + 0.375 \times \frac{{{cs(t_2)} / {cs(d_F)} - 5}}{{3}} ; 1.0 \right)", J_PL(t_2, d_F),
    ))

    # --- 2. 12.6.2 : disposition
    _etapes_de_la_disposition(r, d_F, t_2, parallele, perpendiculaire, en_traction, S_P, S_Q, distance_d_extremite,
                              distance_de_rive)
    if not art_12_6_2.une_seule_plaque_d_acier_permise(round(entre_les_files_exterieures, 9)):
        raise ValueError(
            f"12.6.2.4 : une même plaque d'acier ne peut pas recevoir des files extérieures espacées de plus de "
            f"{ESPACEMENT_MAXIMAL_DES_FILES_EXTERIEURES:g} mm (espacement : {entre_les_files_exterieures:.1f} mm)."
        )

    # --- 3. 12.6.1.4 et 5.3.8 : section nette. La norme ne dit pas quel trou déduire : le diamètre d_F est pris sur toute
    # la longueur dans le bois, pointe comprise, donc un peu plus que l'avant-trou de la partie filetée (conservateur).
    A_m = r.ajouter_etape(Etape(
        "12.2.2.3.4", "Aire de la section transversale brute de l'élément principal", "A_m",
        r"A_m = \text{épaisseur} \times \text{hauteur}",
        rf"{cs(epaisseur_de_l_element_principal)} \times {cs(hauteur_de_l_element_principal)}",
        epaisseur_de_l_element_principal * hauteur_de_l_element_principal, "mm²", "aire",
    ))
    profondeur_du_trou = min(longueur_du_tire_fond - epaisseur_traversee, epaisseur_de_l_element_principal)
    A_n = A_m - files * d_F * profondeur_du_trou
    verifier_section_nette(A_n, A_m)
    r.ajouter_etape(Etape(
        "5.3.8.1", "Aire de la section transversale nette", "A_n",
        r"A_n = A_m - \text{nombre de files} \times d_F \times \text{profondeur du trou}",
        rf"{cs(A_m)} - {files} \times {cs(d_F)} \times {cs(profondeur_du_trou)}", A_n, "mm²", "aire",
    ))
    r.ajouter_etape(Etape(
        "5.3.8.2", "Section nette par rapport à la section brute (au moins 0.75)", "", r"\frac{A_n}{A_m} \geq 0.75",
        rf"\frac{{{cs(A_n)}}}{{{cs(A_m)}}}", A_n / A_m,
    ))

    # --- 4. et 5. 12.6.5.1 : f_1 de la plaque, puis chaque direction avec son J_G
    k_sp, phi_a = K_sp(acier), phi_acier(acier)
    f_1 = r.ajouter_etape(Etape(
        "12.6.5.1.2", "Résistance à l'enfoncement de la plaque d'acier", "f_1",
        r"f_1 = K_{sp} \, (\phi_{acier} / \phi_{bois}) \, f_u",
        rf"{k_sp:g} \times ({phi_a:g} / {PHI_BOIS:g}) \times {cs(f_u)}", f_1_acier(k_sp, phi_a, f_u), "MPa",
        "contrainte",
    ))
    r.ajouter_etape(Etape(
        "12.6.5.1.2", "Épaisseur de l'élément latéral (plaque d'acier)", "t_1", r"t_1 = \text{épaisseur}", cs(t_1), t_1,
        "mm", "dimension",
    ))
    valeur_P_r = valeur_Q_r = None
    if parallele:
        if par_file > 2:
            A_s = r.ajouter_etape(Etape(
                "12.2.2.3.4", "Aire de la section transversale brute de la plaque d'acier", "A_s",
                r"A_s = \text{épaisseur} \times \text{largeur}",
                rf"{cs(epaisseur_de_la_plaque)} \times {cs(largeur_de_la_plaque)}",
                epaisseur_de_la_plaque * largeur_de_la_plaque, "mm²", "aire",
            ))
            J_G = J_G_plaques_en_acier(par_file, A_m, A_s)
            valeurs = rf"\text{{{par_file} attaches ; }} A_m / A_s = {cs(A_m / A_s)}"
        else:
            J_G, valeurs = 1.0, rf"\text{{{par_file} par file (2 au plus)}}"
        r.ajouter_etape(Etape(
            "12.2.2.3.4", "Coefficient d'action de groupe, charge parallèle au fil", "J_G",
            r"J_G = \text{tableau 12.3}", valeurs, J_G,
        ))
        valeur_P_r = _etapes_d_une_direction(r, True, d_F, t_1, t_2, f_1, G, f_y, K_D, K_SF_parallele, n_F, J_G,
                                             valeur_J_PL)
    if perpendiculaire:
        # 1 ou 2 tire-fond dans la direction de la charge (voir les entrées) : J_G = 1,00 dans tout le tableau 12.3
        r.ajouter_etape(Etape(
            "12.2.2.3.4", "Coefficient d'action de groupe, charge perpendiculaire au fil", "J_G",
            r"J_G = \text{tableau 12.3}", rf"\text{{{files} dans la direction de la charge (2 au plus)}}", 1.0,
        ))
        valeur_Q_r = _etapes_d_une_direction(r, False, d_F, t_1, t_2, f_1, G, f_y, K_D, K_SF_perpendiculaire, n_F, 1.0,
                                             valeur_J_PL)
    if valeur_P_r is None:
        symbole, resistance = "Q_r", valeur_Q_r
    elif valeur_Q_r is None:
        symbole, resistance = "P_r", valeur_P_r
    else:
        P, Q = cs(valeur_P_r), cs(valeur_Q_r)
        symbole, resistance = "N_r", r.ajouter_etape(Etape(
            "12.6.5.1.1", "Résistance latérale pondérée à l'angle de la charge", "N_r",
            r"N_r = \frac{P_r \, Q_r}{P_r \sin^2 \theta + Q_r \cos^2 \theta}",
            rf"\frac{{{P} \times {Q}}}{{{P} \sin^2 {theta:g}° + {Q} \cos^2 {theta:g}°}}",
            N_r(valeur_P_r, valeur_Q_r, theta), "N",
        ))

    # --- Notes de la norme, sans valeur calculée
    r.ajouter_note(NOTE_PLAQUE_D_ACIER_NON_VERIFIEE)
    r.ajouter_note(
        "Élément en bois : seule la limite de 75 % de la section nette est vérifiée (12.6.1.4). Sa résistance à la "
        "traction dans la section nette et au cisaillement près de l'assemblage (12.2.1.6) n'est pas vérifiée."
    )
    r.ajouter_note(
        "12.6.2.5 : trou de dégagement de diamètre d_F pour la partie non filetée ; avant-trou de la partie filetée de "
        "0.65 à 0.85 d_F (feuillus denses), 0.60 à 0.75 d_F (sapin de Douglas-mélèze) ou 0.40 à 0.70 d_F (essences "
        "moins denses). 12.6.1.2 : visser le tire-fond, ne jamais le planter ni trop le serrer."
    )
    r.ajouter_note(
        "12.6.1.1 : tire-fond conformes à ASME B18.2.1, en acier conforme ou supérieur à ASTM A307 nuance A ou à "
        "SAE J429 nuance 1. Posés dans la face de l'élément en bois, pas en bout (12.6.5.2)."
    )
    r.ajouter_note(
        "12.2.1.7.3 : K_T = 1.00. Les assemblages d'éléments traités par ignifugation ou avec d'autres produits "
        "chimiques qui réduisent la résistance doivent être calculés à partir de résultats d'essais documentés "
        "(4.3.2) : ce calcul ne les couvre pas."
    )
    if N_f is not None:
        r.verification = verifier_etat_limite_ultime(N_f, resistance / 1000, "N_f", symbole, "kN", "force")
    return r
