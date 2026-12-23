"""
CSA O86:19 - 12.4.4.3 Résistance à la rupture ductile des boulons et des goujons (p. 202 à 204).

    12.4.4.3.1   Généralités : N_r = phi_y n_u n_s n_F, phi_y = 0,8
    12.4.4.3.2   Résistance latérale ductile unitaire : n_u = la moindre des valeurs a) à g)
    12.4.4.3.3   Résistance à l'enfoncement
        12.4.4.3.3.1 Éléments en bois : f_iP, f_iQ et f_i_theta (avec K_D, K_SF et K_T)
        12.4.4.3.3.2 Matériaux autres que le bois : acier, béton ou maçonnerie
        12.4.4.3.3.3 Limite d'élasticité des goujons et des boulons, f_y

Fonctions simples seulement. La rupture ductile n'est qu'une des exigences de 12.4.4.2 : le cisaillement de
file (12.4.4.4), le déchirement de groupe (12.4.4.5), la traction nette (12.4.4.6) et le fendage (12.4.4.7)
sont dans leurs propres fichiers. N_r seul ne suffit donc pas pour accepter un assemblage.

Ce qui est pareil aux clous : les formules a) à g) de 12.4.4.3.2 (p. 202) ont été comparées une à une à
celles de 12.9.3.2 (p. 257 et 258). La seule différence : les modes d), e) et g) prennent f_2 (enfoncement
de l'élément 2) là où 12.9.3.2 prend f_3. Les formules sont donc importées de 12.9.3 avec f_3 = f_2.

Ce qui diffère des clous :
    - K_D, K_SF et K_T sont dans la résistance à l'enfoncement du bois (f_i_theta), pas sur n_u : ils ne
      touchent ni l'acier ni le béton et ils n'ont pas un effet proportionnel sur les modes d), e) et g) ;
    - la résistance à l'enfoncement du bois dépend de l'angle entre l'effort et le fil ;
    - acier formé à froid : K_sp = 2,25 et phi_acier = 0,5 (2,7 et 0,4 pour les clous).

Hors de la portée actuelle : attaches posées dans la rive d'un panneau en bois lamellé-croisé (dernier
alinéa de 12.4.4.3.3.1) et assemblages à quatre éléments et plus (série d'assemblages à trois éléments).
"""

import math

from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_9_clous_et_pointes.art_12_9_3_resistance_laterale import (  # noqa: E501
    ACIER_DOUX_CSA_S16,
    ACIER_FORME_A_FROID_CSA_S136,
    modes_de_rupture as _modes_de_rupture_12_9_3_2,
)

PHI_Y = 0.8  # 12.4.4.3.1 (p. 202) : coefficient de résistance à la rupture ductile

# 12.4.4.3.3.2 a) (p. 203 et 204) : valeurs propres aux boulons et aux goujons (différentes de 12.9.3.2
# pour l'acier formé à froid)
_K_SP = {ACIER_DOUX_CSA_S16: 3.0, ACIER_FORME_A_FROID_CSA_S136: 2.25}
_PHI_ACIER = {ACIER_DOUX_CSA_S16: 0.8, ACIER_FORME_A_FROID_CSA_S136: 0.5}

F_I_BETON_OU_MACONNERIE = 125.0  # MPa, 12.4.4.3.3.2 b) (p. 204)
F_Y_ASTM_A307_ET_SAE_J429_NUANCE_2 = 310.0  # MPa, 12.4.4.3.3.3 a) (p. 204)


def _verifier_positif(**valeurs: float) -> None:
    """Refuse une valeur nulle ou négative (calculs de base : valeurs positives seulement)."""
    for nom, valeur in valeurs.items():
        if not valeur > 0:
            raise ValueError(f"12.4.4.3 : {nom} doit être plus grand que 0 (valeur reçue : {valeur:g}).")


# --- 12.4.4.3.1 Généralités

def N_r(n_u: float, n_s: int, n_F: int) -> float:
    """
    12.4.4.3.1 Résistance latérale ductile pondérée d'un groupe d'attaches, N_r (p. 202).

    N_r = phi_y n_u n_s n_F, phi_y = 0,8

    K_D, K_SF et K_T sont déjà dans n_u, par la résistance à l'enfoncement du bois (f_i_theta()).

    Args:
        n_u (float): Résistance latérale ductile unitaire, par plan de cisaillement, N (fonction n_u()).
        n_s (int): Nombre de plans de cisaillement dans l'assemblage (1 à deux éléments, 2 à trois).
        n_F (int): Nombre d'attaches dans l'assemblage.

    Returns:
        float: N_r, N.
    """
    _verifier_positif(n_u=n_u, n_s=n_s, n_F=n_F)
    return PHI_Y * n_u * n_s * n_F


# --- 12.4.4.3.2 Résistance latérale ductile unitaire

def modes_de_rupture(
    nombre_d_elements: int,
    d_F: float,
    t_1: float,
    t_2: float,
    f_1: float,
    f_2: float,
    f_y: float,
) -> dict[str, float]:
    """
    12.4.4.3.2 Résistance latérale ductile unitaire : valeurs des formules à considérer (p. 202).

    « Pour les assemblages à deux éléments, seuls les alinéas a), b) et d) à g) doivent être considérés.
    Pour les assemblages à trois éléments, seules les formules a), c), d) et g) doivent être considérées. »

    a) f_1 d_F t_1 ; b) f_2 d_F t_2 ; c) 1/2 f_2 d_F t_2 ;
    d) f_1 d_F² ( racine( 1/6 x f_2 / (f_1 + f_2) x f_y / f_1 ) + 1/5 x t_1 / d_F ) ;
    e) comme d), avec t_2 au lieu de t_1 ;
    f) f_1 d_F² x 1/5 x ( t_1 / d_F + f_2 / f_1 x t_2 / d_F ) ;
    g) f_1 d_F² racine( 2/3 x f_2 / (f_1 + f_2) x f_y / f_1 )

    Args:
        nombre_d_elements (int): 2 ou 3 (pas de symbole dans la norme).
        d_F (float): Diamètre nominal de l'attache, mm.
        t_1 (float): Longueur d'appui de l'attache dans l'élément 1 (élément latéral), mm. À trois
            éléments : la plus petite des deux éléments latéraux (12.4.2.1 et figure 12.4, p. 194 et 195).
        t_2 (float): Longueur d'appui de l'attache dans l'élément 2, mm (l'élément central à trois
            éléments).
        f_1, f_2 (float): Résistances à l'enfoncement des éléments 1 et 2, « l'élément 1 étant l'élément
            latéral », MPa (f_i_theta() pour le bois, f_i_acier() ou F_I_BETON_OU_MACONNERIE).
        f_y (float): Limite d'élasticité de l'attache en flexion, MPa (12.4.4.3.3.3).

    Returns:
        dict[str, float]: Lettre de la formule (« a » à « g ») -> valeur, N, dans l'ordre de la norme.

    Raises:
        ValueError: Si nombre_d_elements n'est pas 2 ou 3, ou si une valeur est nulle ou négative.
    """
    # Vérifié ici aussi, pour que le message cite l'article des boulons et non celui des clous
    if nombre_d_elements not in (2, 3):
        raise ValueError(
            f"12.4.4.3.2 : seuls les assemblages à deux ou à trois éléments sont calculés "
            f"(valeur reçue : {nombre_d_elements})."
        )
    _verifier_positif(d_F=d_F, t_1=t_1, t_2=t_2, f_1=f_1, f_2=f_2, f_y=f_y)
    # f_3 = f_2 : 12.4.4.3.2 n'a pas de f_3, les modes d), e) et g) prennent f_2
    return _modes_de_rupture_12_9_3_2(nombre_d_elements, d_F, t_1, t_2, f_1, f_2, f_3=f_2, f_y=f_y)


def n_u(
    nombre_d_elements: int,
    d_F: float,
    t_1: float,
    t_2: float,
    f_1: float,
    f_2: float,
    f_y: float,
) -> float:
    """
    12.4.4.3.2 Résistance latérale ductile unitaire par plan de cisaillement, n_u (p. 202).

    n_u « doit être la moindre des valeurs calculées à l'aide des formules a) à g) ».

    Args:
        nombre_d_elements, d_F, t_1, t_2, f_1, f_2, f_y: Voir modes_de_rupture() (mm et MPa).

    Returns:
        float: n_u, N.
    """
    return min(modes_de_rupture(nombre_d_elements, d_F, t_1, t_2, f_1, f_2, f_y).values())


# --- 12.4.4.3.3.1 Résistance à l'enfoncement : éléments en bois

def J_X(bois_lamelle_croise: bool = False) -> float:
    """
    12.4.4.3.3.1 Coefficient de correction pour les assemblages en bois lamellé-croisé, J_X (p. 203).

    Args:
        bois_lamelle_croise (bool, optional): L'élément est en bois lamellé-croisé. Default to False.

    Returns:
        float: 0,9 pour le bois lamellé-croisé ; 1,0 pour tous les autres cas.
    """
    return 0.9 if bois_lamelle_croise else 1.0


def _verifier_diametre(d_F: float) -> None:
    """Refuse d_F >= 100 mm : (1 - 0,01 d_F) serait nul ou négatif, sans sens physique."""
    if d_F >= 100:
        raise ValueError(f"12.4.4.3.3.1 : 1 - 0,01 d_F est nul ou négatif avec d_F = {d_F:g} mm.")


def f_iP(G: float, d_F: float, J_X: float = 1) -> float:
    """
    12.4.4.3.3.1 Résistance à l'enfoncement parallèle au fil (theta = 0°), f_iP (p. 203).

    f_iP = 50 G (1 - 0,01 d_F) J_X

    Args:
        G (float): Densité relative moyenne de l'élément (tableau A.11).
        d_F (float): Diamètre nominal de l'attache, mm.
        J_X (float, optional): 0,9 pour le bois lamellé-croisé, 1,0 sinon (fonction J_X()). Default to 1.

    Returns:
        float: f_iP, MPa.
    """
    _verifier_positif(G=G, d_F=d_F, J_X=J_X)
    _verifier_diametre(d_F)
    return 50 * G * (1 - 0.01 * d_F) * J_X


def f_iQ(G: float, d_F: float) -> float:
    """
    12.4.4.3.3.1 Résistance à l'enfoncement perpendiculaire au fil (theta = 90°), f_iQ (p. 203).

    f_iQ = 22 G (1 - 0,01 d_F) (sans J_X, contrairement à f_iP)

    Args:
        G (float): Densité relative moyenne de l'élément (tableau A.11).
        d_F (float): Diamètre nominal de l'attache, mm.

    Returns:
        float: f_iQ, MPa.
    """
    _verifier_positif(G=G, d_F=d_F)
    _verifier_diametre(d_F)
    return 22 * G * (1 - 0.01 * d_F)


def f_i_theta(
    f_iP: float,
    f_iQ: float,
    theta: float,
    K_D: float = 1,
    K_SF_parallele: float = 1,
    K_SF_perpendiculaire: float = 1,
    K_T: float = 1,
) -> float:
    """
    12.4.4.3.3.1 Résistance à l'enfoncement d'un élément en bois à un angle theta, f_i_theta (p. 203).

    f_i_theta = f_iP f_iQ / (f_iP sin² theta + f_iQ cos² theta) x (K_D K_SF K_T)

    Pour « des attaches posées dans la face des éléments ». Chaque élément a son propre angle : dans un
    assemblage poteau-poutre, l'effort peut être parallèle au fil de l'un et perpendiculaire à l'autre.

    K_SF : la formule de la norme n'a qu'un K_SF, mais le tableau 12.1 (détail B, bois vert) en donne un
    différent à 0° et à 90° et rien entre les deux. Interprétation validée avec Gabriel (23 déc. 2026,
    issue #61) : f_iP est multipliée par le K_SF à 0° et f_iQ par le K_SF à 90°, puis Hankinson combine les
    deux. Elle redonne exactement le tableau à 0° et à 90° et, quand les deux K_SF sont égaux, exactement
    la formule de la norme.

    Args:
        f_iP (float): Résistance à l'enfoncement parallèle au fil, MPa (fonction f_iP()).
        f_iQ (float): Résistance à l'enfoncement perpendiculaire au fil, MPa (fonction f_iQ()).
        theta (float): Angle d'effort par rapport au fil de l'élément, degrés (0 à 90).
        K_D (float, optional): Coefficient de durée d'application de la charge (5.3.2). Default to 1.
        K_SF_parallele (float, optional): Coefficient de conditions d'utilisation à 0° (12.2.1.7.2,
            K_SF_boulons_goujons_et_tire_fond(detail, 0)). Default to 1.
        K_SF_perpendiculaire (float, optional): Le même coefficient à 90°. Default to 1.
        K_T (float, optional): Coefficient de traitement (12.2.1.7.3). Default to 1.

    Returns:
        float: f_i_theta, MPa.

    Raises:
        ValueError: Si theta n'est pas entre 0° et 90° ou si une autre valeur est nulle ou négative.
    """
    _verifier_positif(
        f_iP=f_iP,
        f_iQ=f_iQ,
        K_D=K_D,
        K_SF_parallele=K_SF_parallele,
        K_SF_perpendiculaire=K_SF_perpendiculaire,
        K_T=K_T,
    )
    if not 0 <= theta <= 90:
        raise ValueError(f"12.4.4.3.3.1 : theta doit être entre 0° et 90° (valeur reçue : {theta:g}°).")
    parallele = f_iP * K_SF_parallele
    perpendiculaire = f_iQ * K_SF_perpendiculaire
    angle = math.radians(theta)
    hankinson = (
        parallele
        * perpendiculaire
        / (parallele * math.sin(angle) ** 2 + perpendiculaire * math.cos(angle) ** 2)
    )
    return hankinson * (K_D * K_T)


# --- 12.4.4.3.3.2 Résistance à l'enfoncement : matériaux autres que le bois

def K_sp(acier: str) -> float:
    """
    12.4.4.3.3.2 a) Coefficient K_sp de l'acier (p. 203).

    Args:
        acier (str): ACIER_DOUX_CSA_S16 ou ACIER_FORME_A_FROID_CSA_S136.

    Returns:
        float: 3,0 pour l'acier doux visé par CSA S16 ; 2,25 pour l'acier de faible épaisseur formé à
            froid visé par CSA S136.
    """
    if acier not in _K_SP:
        raise ValueError(f"12.4.4.3.3.2 : acier inconnu ({acier!r}).")
    return _K_SP[acier]


def phi_acier(acier: str) -> float:
    """
    12.4.4.3.3.2 a) Coefficient de résistance des plaques en acier, phi_acier (p. 204).

    Args:
        acier (str): ACIER_DOUX_CSA_S16 ou ACIER_FORME_A_FROID_CSA_S136.

    Returns:
        float: 0,8 pour l'acier doux visé par CSA S16 ; 0,5 pour l'acier de faible épaisseur formé à
            froid visé par CSA S136.
    """
    if acier not in _PHI_ACIER:
        raise ValueError(f"12.4.4.3.3.2 : acier inconnu ({acier!r}).")
    return _PHI_ACIER[acier]


def f_i_acier(K_sp: float, phi_acier: float, f_u: float) -> float:
    """
    12.4.4.3.3.2 a) Résistance à l'enfoncement d'un élément en acier, f_i (p. 203).

    f_i = K_sp (phi_acier / phi_y) f_u, phi_y = 0,8. Aucun K_D, K_SF ou K_T : ils visent le bois.

    Args:
        K_sp (float): Coefficient de l'acier (fonction K_sp()).
        phi_acier (float): Coefficient de résistance de la plaque (fonction phi_acier()).
        f_u (float): Résistance ultime en traction de l'acier, MPa (note de l'article : 400 MPa pour
            l'ASTM A36/A36M, 450 MPa pour les nuances 300W et 350W de CSA G40.21, 310 MPa pour l'acier
            formé à froid de nuance SS 230).

    Returns:
        float: f_i, MPa.
    """
    _verifier_positif(K_sp=K_sp, phi_acier=phi_acier, f_u=f_u)
    return K_sp * (phi_acier / PHI_Y) * f_u


# --- 12.4.4.3.3.3 Limite d'élasticité des goujons et des boulons

def f_y(f_ym: float, f_um: float) -> float:
    """
    12.4.4.3.3.3 b) Limite d'élasticité d'un goujon ou d'un boulon, f_y (p. 204).

    f_y = (f_ym + f_um) / 2, pour les attaches conformes à une norme CSA ou ASTM autres que celles de
    l'alinéa a). Pour les attaches ASTM A307 et SAE J429, nuance 2 (alinéa a)), prendre directement
    F_Y_ASTM_A307_ET_SAE_J429_NUANCE_2 = 310 MPa.

    Args:
        f_ym (float): Limite d'élasticité tirée de la norme sur le matériau, MPa.
        f_um (float): Contrainte de rupture tirée de la norme sur le matériau, MPa.

    Returns:
        float: f_y, MPa.
    """
    _verifier_positif(f_ym=f_ym, f_um=f_um)
    return (f_ym + f_um) / 2
