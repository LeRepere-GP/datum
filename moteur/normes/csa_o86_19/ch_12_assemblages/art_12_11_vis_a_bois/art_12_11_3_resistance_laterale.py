"""
CSA O86:19 - 12.11.3 Résistance latérale (p. 263 à 265).

    12.11.3.1 Résistance latérale pondérée : N_r = phi N_u n_F n_s J_A J_E, phi = 0,8,
              N_u = n_u (K_D K_SF K_T)
    12.11.3.2 Résistance latérale unitaire : n_u = la valeur moindre des modes de rupture a) à g)
    12.11.3.3 Déformation des assemblages : renvoie à A.12.9.3.3 (annexe A), sans formule ici

Fonctions simples seulement ; la vérification d'un assemblage (trace, note de calcul et figure) viendra
avec l'interface.

Ce qui est pareil aux clous : les formules de 12.11.3.2 (modes a) à g), f_1, f_2 et f_3 du bois, des
panneaux structuraux et de l'acier, J_x, K_sp, phi_acier et phi_bois) ont été comparées une à une à celles
de 12.9.3.2 (p. 257 à 259) : elles sont identiques. Elles sont donc importées de 12.9.3, sans être
recopiées. N_u, J_A et J_E aussi (mêmes formules et mêmes valeurs en 12.9.3.1).

Ce qui diffère des clous :
    - f_y vient du tableau 12.27 (art_12_11_1_generalites.f_y()), pas de 50 (16 - d_F) ;
    - N_r a seulement J_A et J_E : ni J_B (rivetage) ni J_D (diaphragmes et murs de refend).

Symboles : n_s = nombre de plans de cisaillement par attache (s minuscule en 12.11.3.1 ; n_S en 12.9.3.1).
"""

from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_9_clous_et_pointes.art_12_9_3_resistance_laterale import (  # noqa: E501
    J_A,
    J_E,
    J_x,
    K_sp,
    N_u,
    f_1_acier,
    f_1_bois,
    f_1_panneau_structural,
    f_3,
    modes_de_rupture as _modes_de_rupture_12_9_3_2,
    phi_acier,
)

PHI = 0.8  # 12.11.3.1 (p. 263)

__all__ = [
    "PHI", "J_A", "J_E", "J_x", "K_sp", "N_r", "N_u", "f_1_acier", "f_1_bois", "f_1_panneau_structural",
    "f_3", "modes_de_rupture", "n_u", "phi_acier",
]


def _verifier_positif(**valeurs: float) -> None:
    """Refuse une valeur nulle ou négative (calculs de base : valeurs positives seulement)."""
    for nom, valeur in valeurs.items():
        if not valeur > 0:
            raise ValueError(f"12.11.3 : {nom} doit être plus grand que 0 (valeur reçue : {valeur:g}).")


# --- 12.11.3.1 Résistance latérale pondérée

def N_r(N_u: float, n_F: int, n_s: int, J_A: float = 1, J_E: float = 1) -> float:
    """
    12.11.3.1 Résistance latérale pondérée d'un assemblage réalisé au moyen de vis à bois, N_r (p. 263).

    N_r = phi N_u n_F n_s J_A J_E, phi = 0,8

    Args:
        N_u (float): Résistance latérale de l'assemblage, N : n_u (K_D K_SF K_T), fonction N_u().
        n_F (int): Nombre d'attaches dans l'assemblage.
        n_s (int): Nombre de plans de cisaillement par attache.
        J_A (float, optional): Coefficient relatif au vissage en biais : 0,83 pour les vis amorcées au
            tiers environ de leur longueur et vissées à 30° environ par rapport au fil, 1,0 sinon
            (fonction J_A()). Default to 1.
        J_E (float, optional): Coefficient relatif à l'attache en bout : 0,67 pour le bois de bout, 1,0
            sinon (fonction J_E()). Default to 1.

    Returns:
        float: N_r, N.
    """
    _verifier_positif(N_u=N_u, n_F=n_F, n_s=n_s)
    return PHI * N_u * n_F * n_s * J_A * J_E


# --- 12.11.3.2 Résistance latérale unitaire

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
    12.11.3.2 Résistance latérale unitaire : valeurs des modes de rupture à considérer (p. 263 et 264).

    « Pour les assemblages à deux éléments, seuls les alinéas a), b) et d) à f) et g) sont valides. Pour
    les assemblages à trois éléments, seules les formules a), c), d) et g) sont valides. »

    Mêmes formules et même sens de t_1, t_2, f_2 et f_3 qu'en 12.9.3.2 : voir modes_de_rupture() de
    art_12_9_3_resistance_laterale.py.

    Args:
        nombre_d_elements (int): 2 ou 3 (pas de symbole dans la norme).
        d_F (float): Diamètre nominal de la vis, mm (tableau 12.27).
        t_1 (float): Épaisseur de l'élément côté tête, mm ; à trois éléments, la moindre de cette
            épaisseur et de la profondeur de pénétration dans l'élément côté pointe.
        t_2 (float): Profondeur de pénétration dans l'élément côté pointe (deux éléments) ou épaisseur
            de l'élément central (trois éléments), mm.
        f_1, f_2, f_3 (float): Résistances à l'enfoncement, MPa.
        f_y (float): Limite d'élasticité de la vis en flexion, MPa (tableau 12.27,
            art_12_11_1_generalites.f_y()).

    Returns:
        dict[str, float]: Lettre du mode (« a » à « g ») -> valeur, N, dans l'ordre de la norme.

    Raises:
        ValueError: Si nombre_d_elements n'est pas 2 ou 3, ou si une valeur est nulle ou négative.
    """
    # Vérifié ici aussi, pour que le message cite l'article des vis à bois et non celui des clous
    if nombre_d_elements not in (2, 3):
        raise ValueError(
            f"12.11.3.2 : la norme donne les modes de rupture des assemblages à deux ou à trois éléments "
            f"seulement (valeur reçue : {nombre_d_elements})."
        )
    _verifier_positif(d_F=d_F, t_1=t_1, t_2=t_2, f_1=f_1, f_2=f_2, f_3=f_3, f_y=f_y)
    return _modes_de_rupture_12_9_3_2(nombre_d_elements, d_F, t_1, t_2, f_1, f_2, f_3, f_y)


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
    12.11.3.2 Résistance latérale unitaire, n_u, par plan de cisaillement (p. 263).

    « La résistance latérale unitaire, n_u par plan de cisaillement, doit être la valeur moindre calculée
    à l'aide des alinéas a) à g). »

    Args:
        nombre_d_elements, d_F, t_1, t_2, f_1, f_2, f_3, f_y: Voir modes_de_rupture() (mm et MPa).

    Returns:
        float: n_u, N.
    """
    return min(modes_de_rupture(nombre_d_elements, d_F, t_1, t_2, f_1, f_2, f_3, f_y).values())
