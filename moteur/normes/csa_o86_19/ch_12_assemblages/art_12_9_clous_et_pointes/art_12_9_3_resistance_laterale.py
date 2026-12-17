"""
CSA O86:19 - 12.9.3 Résistance latérale (p. 256 à 259).

    12.9.3.1 Généralités : N_r = phi N_u n_F n_S J_F, N_u = n_u (K_D K_SF K_T), J_F = J_E J_A J_B J_D
    12.9.3.2 Résistance latérale unitaire : n_u = la valeur moindre des modes de rupture a) à g), avec
             f_1, f_2, f_3 (bois, panneaux structuraux, acier) et f_y
    12.9.3.3 Déformation des assemblages : renvoie à A.12.9.3.3 (annexe A, fichier
             annexe_A_.../art_A_12_assemblages/art_A_12_9_3_3_...py), sans formule ici

Fonctions simples seulement (une équation ou un coefficient chacune). La vérification d'un assemblage
(trace, note de calcul et figure) viendra dans une PR suivante : t_1 et t_2 de 12.9.3.2 renvoient à
12.9.2.2 (épaisseurs et pénétrations minimales, dans art_12_9_2_configuration_des_assemblages.py).

Symboles de 3.2 (p. 35 à 38) : d_F = diamètre de l'attache ; N_r = « résistance latérale pondérée de
l'assemblage » (3.2 donne aussi N_r de 6.5.7, la compression oblique : même symbole, autre article) ;
N_u = « résistance latérale de l'assemblage » ; n_F = « nombre d'attaches dans un assemblage » ;
J = « coefficients de correction de la résistance d'un assemblage utilisés avec les indices ». Les
autres symboles (n_u, n_S, J_E, J_A, J_B, J_D, J_F, J_x, f_1, f_2, f_3, f_y, G, K_sp, f_u) sont définis à
12.9.3.1 et 12.9.3.2.
"""

import math

PHI = 0.8  # 12.9.3.1 (p. 256)

# 12.9.3.2 (p. 257) : « Pour les assemblages à deux éléments, seuls les alinéas a), b) et d) à g)
# doivent être considérés. Pour les assemblages à trois éléments, seules les formules a), c), d) et g)
# doivent être considérées. »
MODES_DEUX_ELEMENTS = ("a", "b", "d", "e", "f", "g")
MODES_TROIS_ELEMENTS = ("a", "c", "d", "g")

# 12.9.3.2 (p. 258) : densité relative G des panneaux structuraux
G_CONTREPLAQUE_SAPIN_DE_DOUGLAS = 0.49
G_CONTREPLAQUE_RESINEUX_CANADIENS_ET_OSB = 0.42

# 12.9.3.2 (p. 259) : deux sortes d'acier, avec leur K_sp et leur phi_acier
ACIER_DOUX_CSA_S16 = "acier doux visé par CSA S16"
ACIER_FORME_A_FROID_CSA_S136 = "acier de faible épaisseur formé à froid visé par CSA S136"
_K_SP = {ACIER_DOUX_CSA_S16: 3.0, ACIER_FORME_A_FROID_CSA_S136: 2.7}
_PHI_ACIER = {ACIER_DOUX_CSA_S16: 0.80, ACIER_FORME_A_FROID_CSA_S136: 0.4}
PHI_BOIS = 0.8  # 12.9.3.2 (p. 259) : phi_bois des éléments en bois d'assemblages par clous et pointes


def _verifier_positif(**valeurs: float) -> None:
    """Refuse une valeur nulle ou négative (calculs de base : valeurs positives seulement)."""
    for nom, valeur in valeurs.items():
        if not valeur > 0:
            raise ValueError(f"12.9.3 : {nom} doit être plus grand que 0 (valeur reçue : {valeur:g}).")


# FONCTIONS SIMPLES (dans l'ordre de la norme)

# --- 12.9.3.1 Généralités

def N_u(n_u: float, K_D: float = 1, K_SF: float = 1, K_T: float = 1) -> float:
    """
    12.9.3.1 Généralités : résistance latérale de l'assemblage, N_u (p. 256).

    N_u = n_u (K_D K_SF K_T)

    Args:
        n_u (float): Résistance latérale unitaire de l'assemblage, par plan de cisaillement, N
            (12.9.3.2).
        K_D (float, optional): Coefficient de durée d'application de la charge (12.2.1.7.1, qui renvoie
            à 5.3.2). Default to 1.
        K_SF (float, optional): Coefficient de conditions d'utilisation (12.2.1.7.2).
            Default to 1.
        K_T (float, optional): Coefficient de traitement (12.2.1.7.3). Default to 1.

    Returns:
        float: N_u, N.
    """
    return n_u * (K_D * K_SF * K_T)


def J_E(clouage_en_fil_de_bout: bool = False) -> float:
    """
    12.9.3.1 Généralités : coefficient relatif au clouage en fil de bout, J_E (p. 256).

    J_E = 0,67 pour le clouage en fil de bout ; 1,0 pour tous les autres cas.

    Args:
        clouage_en_fil_de_bout (bool, optional): Les clous sont enfoncés dans le bout de l'élément
            (fil de bout). Default to False.

    Returns:
        float: J_E.
    """
    return 0.67 if clouage_en_fil_de_bout else 1.0


def J_A(clouage_en_biais: bool = False) -> float:
    """
    12.9.3.1 Généralités : coefficient relatif au clouage en biais, J_A (p. 257).

    J_A = 0,83 « pour le clouage en biais où les clous sont amorcés au tiers environ de leur longueur
    depuis l'extrémité d'un élément et enfoncés à un angle de 30° environ par rapport au fil de
    l'élément » ; 1,00 pour les cas autres que le clouage en biais.

    Args:
        clouage_en_biais (bool, optional): Clouage en biais tel que décrit ci-dessus. Default to False.

    Returns:
        float: J_A.
    """
    return 0.83 if clouage_en_biais else 1.00


def J_B(clous_rivetes: bool = False, nombre_d_elements: int = 2) -> float:
    """
    12.9.3.1 Généralités : coefficient relatif au rivetage des clous, J_B (p. 257).

    J_B = 1,6 « pour les clous rivetés du côté éloigné d'un assemblage à deux éléments » ;
    1,0 « pour les clous non rivetés ou dans le cas d'un assemblage à trois éléments ou plus ».

    Args:
        clous_rivetes (bool, optional): Clous rivetés (repliés) du côté éloigné. Default to False.
        nombre_d_elements (int, optional): Nombre d'éléments assemblés (2, 3 ou plus ; pas de symbole
            dans la norme). Default to 2.

    Returns:
        float: J_B.
    """
    _verifier_positif(nombre_d_elements=nombre_d_elements)
    # Le gain de 1,6 ne vaut que pour un assemblage à deux éléments : à trois éléments ou plus, les
    # clous rivetés prennent 1,0, comme les clous non rivetés.
    return 1.6 if clous_rivetes and nombre_d_elements == 2 else 1.0


def J_D(diaphragme_ou_mur_de_refend: bool = False) -> float:
    """
    12.9.3.1 Généralités : coefficient relatif aux diaphragmes et murs de refend, J_D (p. 257).

    J_D = 1,3 « pour les attaches utilisées dans un diaphragme ou un mur de refend » ; 1,0 pour tous
    les autres cas.

    Args:
        diaphragme_ou_mur_de_refend (bool, optional): Attaches d'un diaphragme ou d'un mur de refend.
            Default to False.

    Returns:
        float: J_D.
    """
    return 1.3 if diaphragme_ou_mur_de_refend else 1.0


def J_F(J_E: float = 1, J_A: float = 1, J_B: float = 1, J_D: float = 1) -> float:
    """
    12.9.3.1 Généralités : produit des coefficients J, J_F (p. 256).

    J_F = J_E J_A J_B J_D

    Args:
        J_E, J_A, J_B, J_D (float, optional): Coefficients de 12.9.3.1 (fonctions J_E(), J_A(),
            J_B() et J_D()). Default to 1.

    Returns:
        float: J_F.
    """
    return J_E * J_A * J_B * J_D


def N_r(N_u: float, n_F: int, n_S: int, J_F: float = 1) -> float:
    """
    12.9.3.1 Généralités : résistance latérale pondérée de l'assemblage, N_r (p. 256).

    N_r = phi N_u n_F n_S J_F, phi = 0,8

    Args:
        N_u (float): Résistance latérale de l'assemblage, N (fonction N_u()).
        n_F (int): Nombre d'attaches dans l'assemblage.
        n_S (int): Nombre de plans de cisaillement par attache.
        J_F (float, optional): Produit des coefficients J (fonction J_F()). Default to 1.

    Returns:
        float: N_r, N.
    """
    _verifier_positif(n_F=n_F, n_S=n_S)
    return PHI * N_u * n_F * n_S * J_F


# --- 12.9.3.2 Résistance latérale unitaire : résistances à l'enfoncement f_1, f_2, f_3 et f_y

def J_x(bois_lamelle_croise: bool = False) -> float:
    """
    12.9.3.2 Résistance latérale unitaire : coefficient J_x des résistances à l'enfoncement (p. 258).

    J_x = 0,9 pour le bois lamellé-croisé ; 1,0 pour tous les autres cas.

    Args:
        bois_lamelle_croise (bool, optional): L'élément est en bois lamellé-croisé. Default to False.

    Returns:
        float: J_x.
    """
    return 0.9 if bois_lamelle_croise else 1.0


def f_1_bois(G: float, d_F: float, J_x: float = 1) -> float:
    """
    12.9.3.2 Résistance latérale unitaire : résistance à l'enfoncement d'un élément en bois, f_1 ou
    f_2 (p. 258).

    « Pour les éléments en bois : f_1 = f_2 = 50 G (1 - 0,01 d_F) J_x »

    La même formule donne f_1 (élément latéral) et f_2 (élément côté pointe, ou élément central d'un
    assemblage à trois éléments) : chacun avec le G de son élément.

    Args:
        G (float): Densité relative moyenne de l'élément (tableau A.11).
        d_F (float): Diamètre nominal de l'attache, mm.
        J_x (float, optional): 0,9 pour le bois lamellé-croisé, 1,0 sinon (fonction J_x()).
            Default to 1.

    Returns:
        float: f_1 (ou f_2), MPa.
    """
    _verifier_positif(G=G, d_F=d_F)
    return 50 * G * (1 - 0.01 * d_F) * J_x


def f_3(G: float, d_F: float, J_x: float = 1) -> float:
    """
    12.9.3.2 Résistance latérale unitaire : résistance à l'enfoncement de l'élément en bois côté
    pointe (deux éléments) ou de l'élément central (trois éléments), f_3 (p. 258).

    f_3 = 110 G^1,8 (1 - 0,01 d_F) J_x

    Seule la formule pour le bois est donnée : f_3 vise toujours un élément en bois (modes d), e) et g)).

    Args:
        G (float): Densité relative moyenne de l'élément (tableau A.11).
        d_F (float): Diamètre nominal de l'attache, mm.
        J_x (float, optional): 0,9 pour le bois lamellé-croisé, 1,0 sinon (fonction J_x()).
            Default to 1.

    Returns:
        float: f_3, MPa.
    """
    _verifier_positif(G=G, d_F=d_F)
    return 110 * G**1.8 * (1 - 0.01 * d_F) * J_x


def f_1_panneau_structural(G: float, d_F: float) -> float:
    """
    12.9.3.2 Résistance latérale unitaire : résistance à l'enfoncement d'un panneau structural, f_1 ou
    f_2 (p. 258).

    « Pour les panneaux structuraux : f_1 = f_2 = 104 G (1 - 0,1 d_F) »

    Args:
        G (float): 0,49 pour le contreplaqué en sapin de Douglas ; 0,42 pour le contreplaqué de
            résineux canadiens et OSB (constantes G_CONTREPLAQUE_...).
        d_F (float): Diamètre nominal de l'attache, mm.

    Returns:
        float: f_1 (ou f_2), MPa.

    Raises:
        ValueError: Si (1 - 0,1 d_F) <= 0 (d_F >= 10 mm) : la formule ne donne plus de résistance.
    """
    _verifier_positif(G=G, d_F=d_F)
    # Le terme (1 - 0,1 d_F) devient nul à d_F = 10 mm : la formule ne s'applique plus au-delà.
    if 1 - 0.1 * d_F <= 0:
        raise ValueError(
            f"12.9.3.2 : f_1 = 104 G (1 - 0,1 d_F) d'un panneau structural est nulle ou négative avec "
            f"d_F = {d_F:g} mm (10 mm ou plus) : calcul refusé."
        )
    return 104 * G * (1 - 0.1 * d_F)


def K_sp(acier: str) -> float:
    """
    12.9.3.2 Résistance latérale unitaire : coefficient K_sp de l'acier (p. 259).

    K_sp = 3,0 pour l'acier doux visé par CSA S16 ; 2,7 pour l'acier de faible épaisseur formé à froid
    visé par CSA S136.

    Args:
        acier (str): ACIER_DOUX_CSA_S16 ou ACIER_FORME_A_FROID_CSA_S136.

    Returns:
        float: K_sp.
    """
    if acier not in _K_SP:
        raise ValueError(f"12.9.3.2 : acier inconnu ({acier!r}).")
    return _K_SP[acier]


def phi_acier(acier: str) -> float:
    """
    12.9.3.2 Résistance latérale unitaire : coefficient de résistance des éléments en acier
    d'assemblages par clous et pointes, phi_acier (p. 259).

    phi_acier = 0,80 pour l'acier doux visé par CSA S16 ; 0,4 pour l'acier de faible épaisseur formé à
    froid visé par CSA S136.

    Args:
        acier (str): ACIER_DOUX_CSA_S16 ou ACIER_FORME_A_FROID_CSA_S136.

    Returns:
        float: phi_acier.
    """
    if acier not in _PHI_ACIER:
        raise ValueError(f"12.9.3.2 : acier inconnu ({acier!r}).")
    return _PHI_ACIER[acier]


def f_1_acier(K_sp: float, phi_acier: float, f_u: float, phi_bois: float = PHI_BOIS) -> float:
    """
    12.9.3.2 Résistance latérale unitaire : résistance à l'enfoncement d'un élément en acier, f_1 ou
    f_2 (p. 259).

    « Pour l'acier : f_1 = f_2 = K_sp (phi_acier / phi_bois) f_u », phi_bois = 0,8

    Args:
        K_sp (float): Coefficient de l'acier (fonction K_sp()).
        phi_acier (float): Coefficient de résistance de l'acier (fonction phi_acier()).
        f_u (float): Résistance ultime en traction de l'acier, MPa (note de 12.9.3.2 : ex. 400 MPa
            pour l'ASTM A36/A36M, 450 MPa pour les nuances 300W et 350W de CSA G40.21, 310 MPa pour
            l'acier formé à froid de nuance SS 230).
        phi_bois (float, optional): Coefficient de résistance des éléments en bois. Default to 0,8.

    Returns:
        float: f_1 (ou f_2), MPa.
    """
    _verifier_positif(K_sp=K_sp, phi_acier=phi_acier, f_u=f_u, phi_bois=phi_bois)
    return K_sp * (phi_acier / phi_bois) * f_u


def f_y(d_F: float) -> float:
    """
    12.9.3.2 Résistance latérale unitaire : limite d'élasticité de l'attache en flexion, f_y (p. 259).

    f_y = 50 (16 - d_F)

    Args:
        d_F (float): Diamètre nominal de l'attache, mm.

    Returns:
        float: f_y, MPa.

    Raises:
        ValueError: Si d_F >= 16 mm : f_y serait nulle ou négative.
    """
    _verifier_positif(d_F=d_F)
    if d_F >= 16:
        raise ValueError(
            f"12.9.3.2 : f_y = 50 (16 - d_F) est nulle ou négative avec d_F = {d_F:g} mm (16 mm ou plus) : "
            f"calcul refusé."
        )
    return 50 * (16 - d_F)


# --- 12.9.3.2 Résistance latérale unitaire : modes de rupture a) à g) (p. 257-258)

def n_u_a(f_1: float, d_F: float, t_1: float) -> float:
    """
    12.9.3.2 a) Résistance latérale unitaire, mode de rupture a) (p. 257).

    a) f_1 d_F t_1

    Args:
        f_1 (float): Résistance à l'enfoncement de l'élément latéral, MPa.
        d_F (float): Diamètre nominal de l'attache, mm.
        t_1 (float): Épaisseur de l'élément côté tête (voir n_u()), mm.

    Returns:
        float: Valeur du mode a), N.
    """
    return f_1 * d_F * t_1


def n_u_b(f_2: float, d_F: float, t_2: float) -> float:
    """
    12.9.3.2 b) Résistance latérale unitaire, mode de rupture b) (p. 257). Deux éléments seulement.

    b) f_2 d_F t_2

    Args:
        f_2 (float): Résistance à l'enfoncement de l'élément côté pointe (élément principal), MPa.
        d_F (float): Diamètre nominal de l'attache, mm.
        t_2 (float): Profondeur de pénétration dans l'élément côté pointe, mm.

    Returns:
        float: Valeur du mode b), N.
    """
    return f_2 * d_F * t_2


def n_u_c(f_2: float, d_F: float, t_2: float) -> float:
    """
    12.9.3.2 c) Résistance latérale unitaire, mode de rupture c) (p. 257). Trois éléments seulement.

    c) 1/2 f_2 d_F t_2

    Args:
        f_2 (float): Résistance à l'enfoncement de l'élément central, MPa.
        d_F (float): Diamètre nominal de l'attache, mm.
        t_2 (float): Épaisseur de l'élément central, mm.

    Returns:
        float: Valeur du mode c), N.
    """
    return 0.5 * f_2 * d_F * t_2


def _racine_des_modes_d_e_g(coefficient: float, f_1: float, f_3: float, f_y: float) -> float:
    """Terme commun des modes d), e) et g) : racine de (coefficient x f_3 / (f_1 + f_3) x f_y / f_1)."""
    return math.sqrt(coefficient * f_3 / (f_1 + f_3) * f_y / f_1)


def n_u_d(f_1: float, f_3: float, f_y: float, d_F: float, t_1: float) -> float:
    """
    12.9.3.2 d) Résistance latérale unitaire, mode de rupture d) (p. 257).

    d) f_1 d_F² ( racine( 1/6 x f_3 / (f_1 + f_3) x f_y / f_1 ) + 1/5 x t_1 / d_F )

    Args:
        f_1 (float): Résistance à l'enfoncement de l'élément latéral, MPa.
        f_3 (float): Résistance à l'enfoncement de l'élément en bois côté pointe (deux éléments) ou de
            l'élément central (trois éléments), MPa.
        f_y (float): Limite d'élasticité de l'attache en flexion, MPa.
        d_F (float): Diamètre nominal de l'attache, mm.
        t_1 (float): Épaisseur de l'élément côté tête (voir n_u()), mm.

    Returns:
        float: Valeur du mode d), N.
    """
    return f_1 * d_F**2 * (_racine_des_modes_d_e_g(1 / 6, f_1, f_3, f_y) + 1 / 5 * t_1 / d_F)


def n_u_e(f_1: float, f_3: float, f_y: float, d_F: float, t_2: float) -> float:
    """
    12.9.3.2 e) Résistance latérale unitaire, mode de rupture e) (p. 257). Deux éléments seulement.

    e) f_1 d_F² ( racine( 1/6 x f_3 / (f_1 + f_3) x f_y / f_1 ) + 1/5 x t_2 / d_F )

    Args:
        f_1 (float): Résistance à l'enfoncement de l'élément latéral, MPa.
        f_3 (float): Résistance à l'enfoncement de l'élément en bois côté pointe, MPa.
        f_y (float): Limite d'élasticité de l'attache en flexion, MPa.
        d_F (float): Diamètre nominal de l'attache, mm.
        t_2 (float): Profondeur de pénétration dans l'élément côté pointe, mm.

    Returns:
        float: Valeur du mode e), N.
    """
    return f_1 * d_F**2 * (_racine_des_modes_d_e_g(1 / 6, f_1, f_3, f_y) + 1 / 5 * t_2 / d_F)


def n_u_f(f_1: float, f_2: float, d_F: float, t_1: float, t_2: float) -> float:
    """
    12.9.3.2 f) Résistance latérale unitaire, mode de rupture f) (p. 258). Deux éléments seulement.

    f) f_1 d_F² x 1/5 x ( t_1 / d_F + f_2 / f_1 x t_2 / d_F )

    Args:
        f_1 (float): Résistance à l'enfoncement de l'élément latéral, MPa.
        f_2 (float): Résistance à l'enfoncement de l'élément côté pointe (élément principal), MPa.
        d_F (float): Diamètre nominal de l'attache, mm.
        t_1 (float): Épaisseur de l'élément côté tête, mm.
        t_2 (float): Profondeur de pénétration dans l'élément côté pointe, mm.

    Returns:
        float: Valeur du mode f), N.
    """
    return f_1 * d_F**2 * 1 / 5 * (t_1 / d_F + f_2 / f_1 * t_2 / d_F)


def n_u_g(f_1: float, f_3: float, f_y: float, d_F: float) -> float:
    """
    12.9.3.2 g) Résistance latérale unitaire, mode de rupture g) (p. 258).

    g) f_1 d_F² racine( 2/3 x f_3 / (f_1 + f_3) x f_y / f_1 )

    Args:
        f_1 (float): Résistance à l'enfoncement de l'élément latéral, MPa.
        f_3 (float): Résistance à l'enfoncement de l'élément en bois côté pointe (deux éléments) ou de
            l'élément central (trois éléments), MPa.
        f_y (float): Limite d'élasticité de l'attache en flexion, MPa.
        d_F (float): Diamètre nominal de l'attache, mm.

    Returns:
        float: Valeur du mode g), N.
    """
    return f_1 * d_F**2 * _racine_des_modes_d_e_g(2 / 3, f_1, f_3, f_y)


def modes_de_rupture(
    nombre_d_elements: int,
    d_F: float,
    t_1: float,
    t_2: float,
    f_1: float,
    f_2: float,
    f_3: float,
    f_y: float,
) -> dict[str, float]:
    """
    12.9.3.2 Résistance latérale unitaire : valeurs des modes de rupture à considérer (p. 257).

    « Pour les assemblages à deux éléments, seuls les alinéas a), b) et d) à g) doivent être
    considérés. Pour les assemblages à trois éléments, seules les formules a), c), d) et g) doivent
    être considérées. »

    Le sens de t_1, t_2, f_2 et f_3 dépend du nombre d'éléments (p. 258) :
    - deux éléments : t_1 = épaisseur de l'élément côté tête ; t_2 = profondeur de pénétration dans
      l'élément côté pointe (élément principal) ; f_2 = résistance de l'élément côté pointe (modes b) et
      f)) ; f_3 = résistance de l'élément en bois côté pointe (modes d), e) et g)) ;
    - trois éléments : t_1 = épaisseur de l'élément côté tête ou profondeur de pénétration dans
      l'élément côté pointe, « le moindre des deux » (voir 12.9.2.2) ; t_2 = épaisseur de l'élément
      central ; f_2 et f_3 = résistances de l'élément central (mode c) pour f_2, modes d) et g) pour f_3).

    Args:
        nombre_d_elements (int): 2 ou 3 (pas de symbole dans la norme).
        d_F (float): Diamètre nominal de l'attache, mm.
        t_1, t_2 (float): Épaisseurs ou pénétrations décrites ci-dessus, mm.
        f_1, f_2, f_3 (float): Résistances à l'enfoncement décrites ci-dessus, MPa.
        f_y (float): Limite d'élasticité de l'attache en flexion, MPa.

    Returns:
        dict[str, float]: Lettre du mode (« a » à « g ») -> valeur, N, pour les modes à considérer
            seulement, dans l'ordre de la norme.

    Raises:
        ValueError: Si nombre_d_elements n'est pas 2 ou 3, ou si une valeur est nulle ou négative.
    """
    if nombre_d_elements not in (2, 3):
        raise ValueError(
            f"12.9.3.2 : la norme donne les modes de rupture des assemblages à deux ou à trois éléments "
            f"seulement (valeur reçue : {nombre_d_elements})."
        )
    _verifier_positif(d_F=d_F, t_1=t_1, t_2=t_2, f_1=f_1, f_2=f_2, f_3=f_3, f_y=f_y)
    toutes = {
        "a": lambda: n_u_a(f_1, d_F, t_1),
        "b": lambda: n_u_b(f_2, d_F, t_2),
        "c": lambda: n_u_c(f_2, d_F, t_2),
        "d": lambda: n_u_d(f_1, f_3, f_y, d_F, t_1),
        "e": lambda: n_u_e(f_1, f_3, f_y, d_F, t_2),
        "f": lambda: n_u_f(f_1, f_2, d_F, t_1, t_2),
        "g": lambda: n_u_g(f_1, f_3, f_y, d_F),
    }
    a_considerer = MODES_DEUX_ELEMENTS if nombre_d_elements == 2 else MODES_TROIS_ELEMENTS
    return {lettre: toutes[lettre]() for lettre in a_considerer}


def n_u(
    nombre_d_elements: int,
    d_F: float,
    t_1: float,
    t_2: float,
    f_1: float,
    f_2: float,
    f_3: float,
    f_y: float,
) -> float:
    """
    12.9.3.2 Résistance latérale unitaire, n_u, par plan de cisaillement (p. 257).

    « La résistance latérale unitaire, n_u par plan de cisaillement, doit être la valeur moindre
    calculée à l'aide des alinéas a) à g). » Seuls les modes à considérer selon le nombre d'éléments
    entrent dans le minimum (voir modes_de_rupture(), qui décrit le sens de t_1, t_2, f_2 et f_3 selon
    le nombre d'éléments).

    Args:
        nombre_d_elements (int): 2 ou 3 (pas de symbole dans la norme).
        d_F (float): Diamètre nominal de l'attache, mm.
        t_1, t_2 (float): Épaisseurs ou pénétrations (voir modes_de_rupture()), mm.
        f_1, f_2, f_3 (float): Résistances à l'enfoncement (voir modes_de_rupture()), MPa.
        f_y (float): Limite d'élasticité de l'attache en flexion, MPa.

    Returns:
        float: n_u, N.
    """
    return min(modes_de_rupture(nombre_d_elements, d_F, t_1, t_2, f_1, f_2, f_3, f_y).values())
