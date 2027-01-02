"""
CSA O86:19 - 12.9.2 Configuration des assemblages (p. 253 à 256).

    12.9.2.1 Disposition des clous et des pointes sur la face : espacements minimaux du tableau 12.25
    12.9.2.2 Profondeur de pénétration et épaisseur des éléments : minimums de la figure 12.17
    12.9.2.3 Disposition des clous et des pointes dans la rive des panneaux en bois lamellé-croisé :
             espacements minimaux du tableau 12.26

Fonctions simples seulement (un tableau ou une cote de figure chacune). La vérification d'un
assemblage (trace, note de calcul et figure) viendra dans une PR suivante, avec 12.9.3.

Symboles : d_F = diamètre de l'attache (3.2) ; S_P, S_Q, a et e sont définis au tableau 12.25 ;
S_R, S_C, a, a_L, e_P et e_Q au tableau 12.26 (le « a » des deux tableaux n'a pas le même sens). Les
épaisseurs et les pénétrations minimales de la figure 12.17 n'ont pas de symbole.

disposition_des_clous() propose une disposition des clous sur la face (rangées et longueur de chevauchement)
qui respecte les minimums du tableau 12.25, puis vérifie si le nombre de clous entre dans les éléments.
disposition_des_clous_a_angle() fait de même pour des pièces qui se croisent à un angle (figure 12.16).
"""

import math
from dataclasses import dataclass, field

# --- Les deux catégories d'essences du tableau 12.25 (p. 253), une par colonne
# Décision de Gabriel (PR #186, 17 déc. 2026) : l'espacement minimum des clous dépend de la densité du
# bois (un bois plus dur demande de plus grands espacements), pas des groupes d'essences des propriétés
# du bois (tableau 6.1). Le calcul des clous offre donc ces deux catégories seulement, avec le nom exact
# des colonnes du tableau (ex. le thuya géant prend la 1re colonne, même s'il a les propriétés des
# essences nordiques dans un calcul de bois).
ESSENCES_DOUGLAS_PRUCHE_ET_THUYA = "Sapin de Douglas-mélèze, pruche-sapin et thuya géant"
ESSENCES_EPS_ET_NORDIQUES = "Épinette-pin-sapin et essences nordiques"
CATEGORIES_D_ESSENCES = (ESSENCES_DOUGLAS_PRUCHE_ET_THUYA, ESSENCES_EPS_ET_NORDIQUES)  # ordre des colonnes

# Tableau 12.25 (p. 253) : espacement minimum = multiple de d_F, selon la colonne
_TABLEAU_12_25 = {
    # dimension : (sapin de Douglas-mélèze, pruche-sapin et thuya géant ; É-P-S et essences nordiques)
    "S_P": (20, 16),  # espacement parallèle au fil
    "S_Q": (10, 8),  # espacement perpendiculaire au fil
    "a": (15, 12),  # distance d'extrémité parallèle au fil
    "e": (5, 4),  # distance de rive perpendiculaire au fil
}

# 12.9.2.1 (p. 253) : le tableau 12.25 s'applique « lorsque la teneur en humidité d'éléments assemblés
# est égale ou supérieure à 10 % lors du clouage ».
TENEUR_EN_HUMIDITE_MINIMALE_AU_CLOUAGE = 10  # %

# Figure 12.17 (p. 256), assemblage acier sur bois : épaisseur minimale de la plaque d'acier côté tête (la
# seule position de l'acier dans la figure ; le bois côté pointe garde la pénétration de 5 d_F)
EPAISSEUR_MINIMALE_PLAQUE_D_ACIER = 0.9  # mm

# Tableau 12.26 (p. 255) : espacement minimum = multiple de d_F
_TABLEAU_12_26 = {
    "S_R": 10,  # espacement parallèle à la direction de la charge
    "S_C": 4,  # espacement perpendiculaire à la direction de la charge
    "a": 7,  # distance de l'extrémité non chargée
    "a_L": 12,  # distance de l'extrémité chargée
    "e_P": 3,  # distance de rive non chargée
    "e_Q": 6,  # distance de rive chargée
}


def _verifier_d_F(d_F: float) -> None:
    """Refuse un diamètre nul ou négatif (calculs de base : valeurs positives seulement)."""
    if not d_F > 0:
        raise ValueError(f"12.9.2 : d_F doit être plus grand que 0 (valeur reçue : {d_F:g} mm).")


# FONCTIONS SIMPLES (dans l'ordre de la norme)

# --- 12.9.2.1 Disposition des clous et des pointes sur la face

def espacements_minimaux_sur_la_face(d_F: float, categorie_d_essences: str) -> dict[str, float]:
    """
    12.9.2.1 Disposition des clous et des pointes sur la face : tableau 12.25 (p. 253).

    « Lorsque la teneur en humidité d'éléments assemblés est égale ou supérieure à 10 % lors du clouage,
    les espacements minimaux des attaches dans les plaques de jonction et dans les éléments principaux, y
    compris ceux posés dans un panneau en bois lamellé-croisé, doivent être conformes au tableau 12.25. »
    Le texte anglais précise « in sawn lumber side plates and main members ».

    Tableau 12.25 (d_F = diamètre nominal de l'attache) :

    - S_P (espacement parallèle au fil) : 20 d_F ; 16 d_F
    - S_Q (espacement perpendiculaire au fil) : 10 d_F ; 8 d_F
    - a (distance d'extrémité parallèle au fil) : 15 d_F ; 12 d_F
    - e (distance de rive perpendiculaire au fil) : 5 d_F ; 4 d_F

    La première valeur est celle du sapin de Douglas-mélèze, de la pruche-sapin et du thuya géant ; la
    deuxième, celle de l'épinette-pin-sapin et des essences nordiques.

    Note sur e : le texte français dit « Distance d'extrémité perpendiculaire au fil » ; le texte anglais
    dit « Edge distance perpendicular to grain », c'est-à-dire la distance de rive (définie en 3.1), comme
    le montre la figure 12.16. La figure 12.16 écrit S_C pour l'espacement que le tableau nomme S_Q.

    La note de 12.9.2.1 (teneur en humidité de moins de 10 % : espacement augmenté et trous pré-percés)
    n'est pas une exigence : elle n'est pas calculée ici.

    Args:
        d_F (float): Diamètre nominal de l'attache, mm.
        categorie_d_essences (str): Colonne du tableau : ESSENCES_DOUGLAS_PRUCHE_ET_THUYA ou
            ESSENCES_EPS_ET_NORDIQUES (deux catégories seulement, voir CATEGORIES_D_ESSENCES).

    Returns:
        dict[str, float]: "S_P", "S_Q", "a" et "e" -> espacement ou distance minimum, mm.

    Raises:
        ValueError: Si d_F est nul ou négatif, ou si la catégorie d'essences est inconnue.
    """
    _verifier_d_F(d_F)
    if categorie_d_essences not in CATEGORIES_D_ESSENCES:
        raise ValueError(
            f"Tableau 12.25 : catégorie d'essences inconnue ({categorie_d_essences!r}) ; valeurs permises : "
            f"« {ESSENCES_DOUGLAS_PRUCHE_ET_THUYA} » ou « {ESSENCES_EPS_ET_NORDIQUES} »."
        )
    colonne = CATEGORIES_D_ESSENCES.index(categorie_d_essences)
    return {dimension: multiples[colonne] * d_F for dimension, multiples in _TABLEAU_12_25.items()}


# --- 12.9.2.2 Profondeur de pénétration et épaisseur des éléments (figure 12.17)

def epaisseur_minimale_element_cote_tete(d_F: float, contreplaque_ou_osb: bool) -> float:
    """
    12.9.2.2 Profondeur de pénétration et épaisseur des éléments : figure 12.17 (p. 256).

    Épaisseur minimale de l'élément en bois côté tête, dans un assemblage bois sur bois à deux ou à trois
    éléments : « >= 2,5 d_F et au moins 7,5 mm pour le contreplaqué et les panneaux OSB, ou >= 3 d_F pour
    les autres produits en bois ».

    Élément côté tête en acier : cette fonction ne s'applique pas. La figure 12.17 (assemblage acier sur
    bois, au centre) demande alors une plaque d'acier d'au moins 0.9 mm, sans lien avec d_F (voir
    EPAISSEUR_MINIMALE_PLAQUE_D_ACIER), et la même pénétration de 5 d_F dans le bois côté pointe (voir
    penetration_minimale_element_cote_pointe()).

    Args:
        d_F (float): Diamètre nominal de l'attache, mm.
        contreplaque_ou_osb (bool): L'élément est en contreplaqué ou en panneau OSB.

    Returns:
        float: Épaisseur minimale, mm.
    """
    _verifier_d_F(d_F)
    if contreplaque_ou_osb:
        # « >= 2,5 d_F et au moins 7,5 mm » : les deux conditions à la fois, donc la plus grande
        return max(2.5 * d_F, 7.5)
    return 3 * d_F


def epaisseur_minimale_element_central(d_F: float, contreplaque_ou_osb: bool) -> float:
    """
    12.9.2.2 Profondeur de pénétration et épaisseur des éléments : figure 12.17 (p. 256).

    Épaisseur minimale de l'élément central d'un assemblage bois sur bois à trois éléments : « >= 2,5 d_F
    et au moins 9,5 mm pour le contreplaqué et les panneaux OSB, ou >= 8 d_F pour les autres produits en
    bois ».

    Args:
        d_F (float): Diamètre nominal de l'attache, mm.
        contreplaque_ou_osb (bool): L'élément est en contreplaqué ou en panneau OSB.

    Returns:
        float: Épaisseur minimale, mm.
    """
    _verifier_d_F(d_F)
    if contreplaque_ou_osb:
        # « >= 2,5 d_F et au moins 9,5 mm » : les deux conditions à la fois, donc la plus grande
        return max(2.5 * d_F, 9.5)
    return 8 * d_F


def penetration_minimale_element_cote_pointe(d_F: float) -> float:
    """
    12.9.2.2 Profondeur de pénétration et épaisseur des éléments : figure 12.17 (p. 256).

    Profondeur de pénétration minimale de la pointe dans l'élément en bois côté pointe : « >= 5 d_F »,
    dans les trois assemblages de la figure (bois sur bois à deux éléments, acier sur bois et bois sur
    bois à trois éléments).

    Args:
        d_F (float): Diamètre nominal de l'attache, mm.

    Returns:
        float: Profondeur de pénétration minimale, mm.
    """
    _verifier_d_F(d_F)
    return 5 * d_F


# --- 12.9.2.3 Disposition des clous et des pointes dans la rive des panneaux en bois lamellé-croisé

def espacements_minimaux_dans_la_rive_bois_lamelle_croise(d_F: float) -> dict[str, float]:
    """
    12.9.2.3 Disposition des clous et des pointes dans la rive des panneaux en bois lamellé-croisé :
    tableau 12.26 (p. 255).

    « Dans un groupe d'attaches installées dans la rive d'un panneau en bois lamellé-croisé, les
    espacements minimaux des attaches doivent être conformes aux valeurs précisées au tableau 12.26 (voir
    la figure 12.7). »

    Tableau 12.26 (d_F = diamètre nominal de l'attache) : S_R (parallèle à la direction de la charge)
    = 10 d_F ; S_C (perpendiculaire à la direction de la charge) = 4 d_F ; a (extrémité non chargée)
    = 7 d_F ; a_L (extrémité chargée) = 12 d_F ; e_P (rive non chargée) = 3 d_F ; e_Q (rive chargée)
    = 6 d_F.

    Args:
        d_F (float): Diamètre nominal de l'attache, mm.

    Returns:
        dict[str, float]: "S_R", "S_C", "a", "a_L", "e_P" et "e_Q" -> espacement ou distance minimum, mm.
    """
    _verifier_d_F(d_F)
    return {dimension: multiple * d_F for dimension, multiple in _TABLEAU_12_26.items()}


def categorie_d_essences_par_defaut(groupe_d_essences: str) -> str:
    """
    Tableau 12.25 (p. 253) : colonne proposée par défaut selon le groupe d'essences du bois de sciage
    (6.3, codes de la page : "df", "hf", "spf", "ns" ; MSR et MEL : "courant", "normal", "rare").

    L'utilisateur peut toujours choisir l'autre colonne (décision de Gabriel, PR #186 : l'espacement
    dépend de la densité du bois, pas des groupes d'essences du tableau 6.1). Proposition :

    - "df" (sapin de Douglas-mélèze) et "hf" (pruche-sapin) : 1re colonne (nommés dans son titre) ;
    - "spf" (épinette-pin-sapin), le MSR et le MEL (S-P-F dans la page) : 2e colonne ;
    - "ns" (essences nordiques) : 2e colonne, qui les nomme dans son titre (décision de Gabriel, 23 déc.
      2026). Exception à choisir à la main : le thuya géant, qui peut être vendu dans ce groupe d'essences
      (tableau 6.1, p. 47 : « Toute essence canadienne classée selon les règles NLGA »), est nommé dans la
      1re colonne du tableau 12.25.

    Args:
        groupe_d_essences (str): Code du groupe d'essences.

    Returns:
        str: ESSENCES_DOUGLAS_PRUCHE_ET_THUYA ou ESSENCES_EPS_ET_NORDIQUES.
    """
    if groupe_d_essences in ("df", "hf"):
        return ESSENCES_DOUGLAS_PRUCHE_ET_THUYA
    return ESSENCES_EPS_ET_NORDIQUES


# --- Disposition proposée sur la face (12.9.2.1, tableau 12.25 et figure 12.16)


@dataclass(frozen=True)
class Disposition:
    """
    Disposition des clous sur la face d'un assemblage bois sur bois (figure 12.16, p. 254), proposée par
    disposition_des_clous(). Une rangée est une file de clous parallèle au fil ; les rangées sont
    espacées de S_Q (perpendiculaire au fil) et les clous d'une rangée, de S_P (parallèle au fil).

    Attributes:
        rangees (int): Nombre de rangées (0 si la face est trop étroite pour une seule rangée).
        clous_par_rangee (int): Nombre de clous de la rangée la plus longue, sans les clous décalés.
        clous_decales (int): Clous supplémentaires, décalés entre les files (12.9.2.1). 0 : aucun.
        rangees_maximales (int): Nombre de rangées qui entrent dans la largeur de la face.
        distance_de_rive (float): Distance de la rangée extérieure à la rive, mm (rangées centrées sur
            la face, espacées de S_Q ; au moins e).
        longueur_minimale (float): Longueur de chevauchement minimale des éléments, mm : a à chaque
            extrémité, plus les espacements S_P (2 a + (clous par rangée - 1) S_P).
        longueur_de_chevauchement (float | None): Longueur entrée par l'utilisateur, mm (None : aucune).
        nombre_maximal (int | None): Nombre de clous qui entrent dans la longueur entrée, clous décalés
            compris (None : aucune longueur entrée).
        possible (bool): True si les n_F clous entrent dans la face (et dans la longueur entrée).
        centree (bool): True si la disposition, centrée sur l'axe des éléments, entre dans la longueur entrée.
            False avec possible=True : les n_F clous entrent, mais pas centrés ; un clou de plus règle le cas.
        espacements (dict): Espacements et distances de la disposition, mm : "S_P", "S_Q", "a" et "e" (distance de
            rive réelle). Vide si aucune rangée n'entre.
    """

    rangees: int
    clous_par_rangee: int
    clous_decales: int
    rangees_maximales: int
    distance_de_rive: float
    longueur_minimale: float
    longueur_de_chevauchement: float | None
    nombre_maximal: int | None
    possible: bool
    centree: bool
    espacements: dict[str, float] = field(default_factory=dict, compare=False)


def nombre_maximal_de_clous_decales(rangees: int, clous_par_rangee: int) -> int:
    """
    12.9.2.1 (p. 253) et figure 12.16 (p. 254) : nombre maximal de clous supplémentaires, décalés.

    « Des attaches supplémentaires, décalées, peuvent être installées à l'intersection des diagonales tirées
    entre les files de clous (voir la figure 12.16). » Quatre clous voisins (deux files et deux clous de
    suite) ont une seule intersection de diagonales, donc (rangées - 1) x (clous par rangée - 1) clous.
    Ex. figure 12.16, éléments alignés : 3 files de 3 clous, donc 2 x 2 = 4 clous décalés.

    Args:
        rangees (int): Nombre de rangées (files) de clous.
        clous_par_rangee (int): Nombre de clous de chaque rangée.

    Returns:
        int: Nombre maximal de clous décalés (0 s'il y a moins de 2 rangées ou de 2 clous par rangée).
    """
    return max(rangees - 1, 0) * max(clous_par_rangee - 1, 0)


def _minimums_par_piece(d_F: float, categorie_d_essences: str) -> dict[str, float]:
    """Minimums du tableau 12.25, avec « e_continu » : la distance de rive e, dans l'élément continu (même minimum)."""
    minimums = espacements_minimaux_sur_la_face(d_F, categorie_d_essences)
    return minimums | {"e_continu": minimums["e"]}


def espacements_retenus(
    d_F: float, categorie_d_essences: str, espacements_choisis: dict[str, float] | None = None,
) -> dict[str, float]:
    """
    12.9.2.1, tableau 12.25 (p. 253) : espacements de la disposition, c'est-à-dire ceux choisis par l'utilisateur et,
    pour les autres, les minimums du tableau.

    Un espacement choisi sert à concevoir un assemblage réalisable avec les pièces disponibles (Gabriel, 2 janv. 2027) :
    il n'entre jamais dans la résistance (12.9.3, 12.11.3). Un espacement plus petit que le minimum n'est pas refusé
    ici : voir espacements_trop_petits().

    Args:
        d_F (float): Diamètre nominal de l'attache, mm.
        categorie_d_essences (str): Colonne du tableau 12.25.
        espacements_choisis (dict[str, float] | None, optional): "S_P", "S_Q", "a" ou "e" -> valeur, mm. Pièces à un
            angle : "e" est la distance de rive dans l'élément incliné et "e_continu", celle dans l'élément continu.
            Default to None (minimums du tableau).

    Returns:
        dict[str, float]: "S_P", "S_Q", "a", "e" et "e_continu" (même minimum que e), mm.

    Raises:
        ValueError: Si un symbole est inconnu ou si une valeur est nulle ou négative.
    """
    retenus = _minimums_par_piece(d_F, categorie_d_essences)
    for symbole, valeur in (espacements_choisis or {}).items():
        if symbole not in retenus:
            raise ValueError(f"Tableau 12.25 : espacement inconnu ({symbole!r}).")
        if not valeur > 0:
            raise ValueError(f"12.9.2.1 : {symbole} doit être plus grand que 0 (valeur reçue : {valeur:g} mm).")
        retenus[symbole] = valeur
    return retenus


def espacements_trop_petits(
    d_F: float, categorie_d_essences: str, espacements_choisis: dict[str, float] | None,
) -> dict[str, float]:
    """
    12.9.2.1, tableau 12.25 (p. 253) : espacements choisis plus petits que le minimum « conformes au tableau 12.25 ».

    Args:
        d_F (float): Diamètre nominal de l'attache, mm.
        categorie_d_essences (str): Colonne du tableau 12.25.
        espacements_choisis (dict[str, float] | None): Voir espacements_retenus().

    Returns:
        dict[str, float]: Symbole -> minimum exigé, mm, pour chaque espacement trop petit (vide : tous permis).
    """
    minimums = _minimums_par_piece(d_F, categorie_d_essences)
    return {symbole: minimums[symbole] for symbole, valeur in (espacements_choisis or {}).items()
            if valeur < minimums[symbole] - 1e-9}


def _repartir(longueur: float, lignes: int, bord: float, espacement: float) -> float:
    """
    Espacement (mm) qui place les lignes extérieures exactement à « bord » des deux rives : (longueur - 2 bord) /
    (lignes - 1). Sert quand l'utilisateur choisit la distance au bord, pas l'espacement. Une seule ligne, ou des
    lignes qui n'entrent pas : l'espacement reçu, sans changement.
    """
    if lignes < 2:
        return espacement
    return max((longueur - 2 * bord) / (lignes - 1), espacement)


def _nombre_de_lignes(largeur: float, rive: float, espacement: float) -> int:
    """
    Nombre de lignes de clous espacées d'au moins « espacement », avec au moins « rive » de chaque côté, dans
    une largeur (mm) : plancher((largeur - 2 rive) / espacement) + 1, ou 0 si la largeur est trop petite.

    Tolérance de 1e-9 : une largeur d'exactement 2 e (ou 2 e + S_Q) garde sa ligne malgré l'arrondi des
    nombres à virgule.
    """
    if largeur < 2 * rive - 1e-9:
        return 0
    return math.floor((largeur - 2 * rive) / espacement + 1e-9) + 1


def _disposition_alignee(n_F: int, rangees_maximales: int) -> tuple[int, int]:
    """
    Rangées et clous par rangée des n_F clous alignés et centrés sur l'axe des éléments : le moins de clous par
    rangée, puis le moins de rangées. Un nombre impair de clous demande un nombre impair de rangées (voir
    clous_de_chaque_rangee()).

    Ex. 4 rangées au plus : 5 clous, 3 rangées de 2, 1 et 2 ; 7 clous, 3 rangées de 2, 3 et 2 (4 rangées de 2 ne
    peuvent pas être symétriques avec 7 clous).
    """
    rangees = min(rangees_maximales, n_F)  # au moins un clou par rangée
    if n_F % 2 and rangees % 2 == 0:
        rangees -= 1
    clous_par_rangee = math.ceil(n_F / rangees)
    rangees = math.ceil(n_F / clous_par_rangee)
    if n_F % 2 and rangees % 2 == 0:
        rangees += 1
    return rangees, clous_par_rangee


def _disposition_decalee(n_F: int, rangees_maximales: int, limite: int) -> tuple[int, int, int] | None:
    """
    Rangées, clous par rangée et clous décalés, centrés sur l'axe des éléments, avec moins de « limite » clous
    par rangée : le moins de clous par rangée, puis le plus de rangées (donc le moins de clous décalés).

    Les clous alignés forment une grille pleine, donc symétrique. Les clous décalés sont entre les rangées
    (rangées - 1 files) : un nombre impair de clous décalés demande une file sur l'axe, donc des rangées en nombre
    pair. Ex. 10 clous, 4 rangées de 2 : 2 clous décalés, de part et d'autre de l'axe.

    Returns:
        tuple[int, int, int] | None: None si aucune disposition n'a moins de « limite » clous par rangée.
    """
    if rangees_maximales < 2:
        return None
    # Moins de clous par rangée que ce plafond : même avec tous les clous décalés, les n_F clous n'entrent pas
    # (rangées x c + (rangées - 1) (c - 1) >= n_F)
    minimum = math.ceil((n_F + rangees_maximales - 1) / (2 * rangees_maximales - 1))
    for clous_par_rangee in range(minimum, limite):
        for rangees in range(rangees_maximales, 1, -1):
            decales = n_F - rangees * clous_par_rangee
            if (0 <= decales <= nombre_maximal_de_clous_decales(rangees, clous_par_rangee)
                    and (decales % 2 == 0 or rangees % 2 == 0)):
                return rangees, clous_par_rangee, decales
    return None


def disposition_des_clous(
    n_F: int,
    largeur_de_la_face: float,
    d_F: float,
    categorie_d_essences: str,
    longueur_de_chevauchement: float | None = None,
    espacements_choisis: dict[str, float] | None = None,
) -> Disposition:
    """
    12.9.2.1, tableau 12.25 et figure 12.16 (p. 253-254) : disposition proposée des n_F clous sur la face
    d'un assemblage bois sur bois, puis vérification qu'ils entrent dans les éléments.

    La norme donne les minimums (tableau 12.25) mais pas de disposition : celle-ci est une proposition
    qui les respecte tous, comme la figure 12.16 (clous alignés en rangées parallèles au fil) :

    - rangées : autant que la largeur de la face en permet, sans dépasser le nombre de clous. Une rangée
      a e de chaque côté ; deux rangées voisines sont espacées de S_Q, donc
      rangées maximales = plancher((largeur - 2 e) / S_Q) + 1 ;
    - clous par rangée : le moins possible, puis le moins de rangées qui contiennent les n_F clous ;
    - groupe centré (règle de Gabriel, 24 déc. 2026) : les clous sont toujours symétriques de part et d'autre de
      l'axe des éléments (clous_de_chaque_rangee()). Un nombre impair de clous demande donc un nombre impair de
      rangées, celle du milieu sur l'axe. Ex. 5 clous et 4 rangées possibles : 3 rangées de 2, 1 et 2 clous ;
    - longueur de chevauchement minimale = 2 a + (clous par rangée - 1) S_P : la distance d'extrémité a
      vaut pour l'extrémité de chaque élément, aux deux bouts du chevauchement (figure 12.16).

    Le plus de rangées possible donne le chevauchement le plus court.

    Clous décalés (décision de Gabriel, 23 déc. 2026) : si les n_F clous n'entrent pas, alignés et centrés, dans
    la longueur de chevauchement entrée, des clous décalés aux intersections des diagonales (12.9.2.1, figure
    12.16) sont proposés d'office : rangées x clous par rangée clous alignés, et le reste décalé, toujours
    symétrique (_disposition_decalee()).

    Clous qui entrent, mais pas centrés (ex. 7 clous dans une longueur de 2 clous par rangée, 4 rangées au plus) :
    centree=False et la disposition retournée est celle qui demande un chevauchement plus long. Un clou de plus
    est toujours possible et centré.

    Args:
        n_F (int): Nombre de clous de l'assemblage.
        largeur_de_la_face (float): Largeur de la face clouée (perpendiculaire au fil), la plus petite des
            éléments, mm.
        d_F (float): Diamètre de l'attache, mm.
        categorie_d_essences (str): Colonne du tableau 12.25 (voir espacements_minimaux_sur_la_face()).
        longueur_de_chevauchement (float | None, optional): Longueur où les éléments se chevauchent, mm.
            Default to None (aucune : seule la longueur minimale est proposée).
        espacements_choisis (dict[str, float] | None, optional): Espacements voulus par l'utilisateur, au lieu des
            minimums (espacements_retenus()). e choisie sans S_Q : les rangées extérieures sont à e des rives et S_Q
            s'ajuste ; de même pour a sans S_P si la longueur de chevauchement est donnée. Default to None.

    Returns:
        Disposition: Disposition proposée et vérification.

    Raises:
        ValueError: Si n_F < 1, si la largeur est nulle ou négative, ou si la longueur entrée est négative.
    """
    if n_F < 1:
        raise ValueError(f"12.9.2.1 : il faut au moins un clou (n_F = {n_F}).")
    if largeur_de_la_face <= 0:
        raise ValueError(f"12.9.2.1 : la largeur de la face doit être positive ({largeur_de_la_face:g} mm).")
    if longueur_de_chevauchement is not None and longueur_de_chevauchement < 0:
        raise ValueError(
            f"12.9.2.1 : la longueur de chevauchement ne peut pas être négative ({longueur_de_chevauchement:g} mm)."
        )
    choisis = espacements_choisis or {}
    retenus = espacements_retenus(d_F, categorie_d_essences, choisis)
    S_P, S_Q, a, e = retenus["S_P"], retenus["S_Q"], retenus["a"], retenus["e"]
    rangees_maximales = _nombre_de_lignes(largeur_de_la_face, e, S_Q)
    if rangees_maximales == 0:
        # Face trop étroite pour une seule rangée (largeur < 2 e) : aucun clou ne peut être posé
        return Disposition(0, 0, 0, 0, 0.0, 0.0, longueur_de_chevauchement,
                           0 if longueur_de_chevauchement is not None else None, False, False)

    rangees, clous_par_rangee = _disposition_alignee(n_F, rangees_maximales)
    clous_decales = 0
    nombre_maximal = None
    possible = centree = True
    if longueur_de_chevauchement is not None:
        # Clous par rangée qui entrent dans la longueur : a à chaque bout, puis un clou tous les S_P
        clous_par_rangee_maximal = _nombre_de_lignes(longueur_de_chevauchement, a, S_P)
        nombre_maximal = (rangees_maximales * clous_par_rangee_maximal
                          + nombre_maximal_de_clous_decales(rangees_maximales, clous_par_rangee_maximal))
        possible = n_F <= nombre_maximal
        if clous_par_rangee > clous_par_rangee_maximal:
            # Alignés, les clous n'entrent pas : clous décalés d'office, si le chevauchement devient plus court
            decalee = _disposition_decalee(n_F, rangees_maximales, clous_par_rangee)
            if decalee is not None:
                rangees, clous_par_rangee, clous_decales = decalee
        centree = clous_par_rangee <= clous_par_rangee_maximal
    if "e" in choisis and "S_Q" not in choisis:
        S_Q = _repartir(largeur_de_la_face, rangees, e, S_Q)
    if "a" in choisis and "S_P" not in choisis and longueur_de_chevauchement is not None and centree:
        S_P = _repartir(longueur_de_chevauchement, clous_par_rangee, a, S_P)
    # Rangées centrées sur la face, espacées de S_Q : il reste au moins e de chaque côté
    distance_de_rive = (largeur_de_la_face - (rangees - 1) * S_Q) / 2
    longueur_minimale = 2 * a + (clous_par_rangee - 1) * S_P
    # Chevauchement plus long que nécessaire : le groupe y est centré, donc a est plus grande que demandé
    a_reelle = (max(longueur_de_chevauchement or 0, longueur_minimale) - (clous_par_rangee - 1) * S_P) / 2
    return Disposition(rangees, clous_par_rangee, clous_decales, rangees_maximales, distance_de_rive, longueur_minimale,
                       longueur_de_chevauchement, nombre_maximal, possible, centree,
                       {"S_P": S_P, "S_Q": S_Q, "a": a_reelle, "e": distance_de_rive})


# --- Pièces qui se croisent à un angle (figure 12.16, p. 254)

ANGLE_LIMITE = 30  # degrés : figure 12.16, « > 30° » et « <= 30° »


@dataclass(frozen=True)
class DispositionAAngle:
    """
    Disposition des clous de deux pièces qui se croisent à un angle (figure 12.16, p. 254), proposée par
    disposition_des_clous_a_angle(). Une rangée est une file de clous parallèle au fil de l'élément incliné ;
    ses clous sont au croisement de lignes parallèles au fil de l'élément continu.

    Attributes:
        rangees (int): Nombre de rangées (0 si une des deux faces est trop étroite).
        clous_par_rangee (int): Nombre de clous de la rangée la plus longue, sans les clous décalés.
        clous_decales (int): Clous supplémentaires, décalés entre les files (12.9.2.1). 0 : aucun.
        rangees_maximales (int): Nombre de rangées qui entrent dans la largeur de l'élément incliné.
        clous_par_rangee_maximal (int): Nombre de lignes qui entrent dans la largeur de l'élément continu.
        symbole_dans_l_element_continu (str): "S_P" (angle > 30°) ou "S_Q" (angle <= 30°) : espacement
            minimum des lignes, perpendiculaire au fil de l'élément continu.
        depassement (float): Longueur minimale de l'élément incliné au-delà de la rive de l'élément continu,
            le long de son fil, pour garder la distance d'extrémité a, mm (0 : aucune).
        nombre_maximal (int): Nombre de clous qui entrent, clous décalés compris.
        possible (bool): True si les n_F clous entrent.
        centree (bool): True si la disposition est celle des n_F clous, centrée sur l'axe des deux pièces. False
            avec possible=True : les n_F clous entrent, mais pas centrés ; la disposition est alors celle
            de n_F + 1 clous, qui l'est.
        espacements (dict): Espacements et distances de la disposition, mm : "S_Q" et "e" (distance de rive réelle)
            dans l'élément incliné, "lignes" (S_P ou S_Q, selon l'angle) et "e_continu" dans l'élément continu, "a"
            (distance d'extrémité réelle, le long du fil de l'élément incliné). Vide si aucun clou n'entre.
    """

    rangees: int
    clous_par_rangee: int
    clous_decales: int
    rangees_maximales: int
    clous_par_rangee_maximal: int
    symbole_dans_l_element_continu: str
    depassement: float
    nombre_maximal: int
    possible: bool
    centree: bool
    espacements: dict[str, float] = field(default_factory=dict, compare=False)


def _grille_centree(nombre: int, rangees_maximales: int, par_rangee_maximal: int) -> tuple[int, int, int] | None:
    """
    Rangées, clous par rangée et clous décalés de « nombre » clous centrés sur le croisement des deux pièces.

    Clous alignés si possible (le moins de places vides, puis la grille la plus carrée) ; sinon, une grille
    pleine et des clous décalés (le moins de clous décalés, puis la grille la plus carrée).

    Returns:
        tuple[int, int, int] | None: None si aucune disposition centrée n'existe pour ce nombre de clous.
    """
    grilles = [(rangees, par_rangee) for rangees in range(1, rangees_maximales + 1)
               for par_rangee in range(1, par_rangee_maximal + 1)]

    def au_centre(nombre_de_clous: int, lignes: int, colonnes: int) -> bool:
        """Un nombre pair va par paires opposées ; un nombre impair demande une place au centre de la grille."""
        return nombre_de_clous % 2 == 0 or (lignes % 2 == 1 and colonnes % 2 == 1)

    alignees = [(r, c) for r, c in grilles if r * c >= nombre and au_centre(nombre, r, c)]
    if alignees:
        rangees, par_rangee = min(alignees, key=lambda g: (g[0] * g[1], abs(g[0] - g[1])))
        return rangees, par_rangee, 0
    decalees = [
        (nombre - r * c, abs(r - c), r, c) for r, c in grilles
        if 0 < nombre - r * c <= nombre_maximal_de_clous_decales(r, c)
        # Grille pleine : toujours centrée. Clous décalés : (rangées - 1) x (clous par rangée - 1) places
        and au_centre(nombre - r * c, r - 1, c - 1)
    ]
    if not decalees:
        return None
    clous_decales, _, rangees, par_rangee = min(decalees)
    return rangees, par_rangee, clous_decales


def disposition_des_clous_a_angle(
    n_F: int,
    largeur_de_l_element_incline: float,
    largeur_de_l_element_continu: float,
    angle: float,
    d_F: float,
    categorie_d_essences: str,
    espacements_choisis: dict[str, float] | None = None,
    sans_depassement: bool = False,
) -> DispositionAAngle:
    """
    12.9.2.1, tableau 12.25 et figure 12.16 (p. 253-254) : disposition proposée des n_F clous de pièces qui se
    croisent à un angle, puis vérification qu'ils entrent. L'élément incliné est chargé dans son fil (double
    flèche de la figure) et se termine à l'assemblage ; l'élément continu passe tout droit.

    La figure 12.16 donne les espacements selon l'angle entre les fils des deux pièces :

    - dans l'élément incliné, à tout angle : e à chaque rive et S_Q (noté S_C dans la figure) entre les
      rangées, perpendiculairement à son fil ;
    - dans l'élément continu, perpendiculairement à son fil : e à chaque rive, puis S_P entre les lignes de
      clous si l'angle est de plus de 30° (jusqu'à 90°) ou S_Q (S_C) s'il est de 30° ou moins ;
    - a entre le dernier clou de chaque rangée et le bout de l'élément incliné, le long de son fil.

    Les clous sont aux croisements des deux familles de lignes. L'espacement le long du fil de l'élément
    incliné est alors S_P / sin(angle) >= S_P (plus de 30°) ou S_Q / sin(angle) >= 2 S_Q = S_P (30° ou moins,
    parce que sin 30° = 1/2 et que S_P = 2 S_Q dans les deux colonnes du tableau 12.25) : S_P est donc
    toujours respecté dans l'élément incliné.

    Proposition : la grille qui a le moins de places vides, puis la plus carrée. Si les clous n'entrent pas,
    des clous décalés sont ajoutés aux intersections des diagonales, comme pour des pièces alignées.

    Le groupe est toujours centré sur l'axe des deux pièces, donc sur leur croisement (règle de Gabriel, 24 déc.
    2026) : chaque clou a son opposé par rapport au centre (places_centrees()). Un nombre impair de clous
    demande donc un clou au centre : rangées et clous par rangée tous deux impairs (clou aligné) ou tous deux
    pairs (clou décalé).

    Bout de l'élément incliné (demande de Gabriel, 2 janv. 2027) : il dépasse l'élément continu de ce qu'il faut pour
    garder a (par défaut), ou il s'arrête à sa rive (sans_depassement). Dans ce deuxième cas, la même longueur est la
    distance d'extrémité de l'un et la distance de rive de l'autre : la rive de l'élément continu doit respecter le
    plus grand des deux minimums, e et a sin(angle) (a est mesurée le long du fil de l'élément incliné, e
    perpendiculairement à la rive). Le groupe étant centré, l'autre rive a la même distance.

    N_r ne change pas avec l'angle : f_1, f_2 et f_3 de 12.9.3.2 n'en dépendent pas (p. 258).

    Args:
        n_F (int): Nombre de clous de l'assemblage.
        largeur_de_l_element_incline (float): Largeur de sa face, perpendiculaire à son fil, mm.
        largeur_de_l_element_continu (float): Largeur de sa face, perpendiculaire à son fil, mm.
        angle (float): Angle entre les fils des deux pièces, degrés (plus de 0, jusqu'à 90).
        d_F (float): Diamètre de l'attache, mm.
        categorie_d_essences (str): Colonne du tableau 12.25 (voir espacements_minimaux_sur_la_face()).
        espacements_choisis (dict[str, float] | None, optional): Espacements voulus par l'utilisateur, au lieu des
            minimums (espacements_retenus()). "e" (élément incliné) ou "e_continu" choisie : les lignes extérieures
            sont à cette distance des rives de la pièce et l'espacement entre elles s'ajuste, s'il n'est pas choisi. De
            même pour "a" avec sans_depassement. Default to None.
        sans_depassement (bool, optional): True : l'élément incliné s'arrête à la rive de l'élément continu. Default
            to False.

    Returns:
        DispositionAAngle: Disposition proposée et vérification.

    Raises:
        ValueError: Si n_F < 1, si une largeur est nulle ou négative, ou si l'angle n'est pas entre 0 et 90°.
    """
    if n_F < 1:
        raise ValueError(f"12.9.2.1 : il faut au moins un clou (n_F = {n_F}).")
    for largeur in (largeur_de_l_element_incline, largeur_de_l_element_continu):
        if not largeur > 0:
            raise ValueError(f"12.9.2.1 : la largeur de la face doit être positive ({largeur:g} mm).")
    if not 0 < angle <= 90:
        raise ValueError(f"12.9.2.1 : l'angle entre les pièces doit être de plus de 0° à 90° ({angle:g}°).")
    choisis = espacements_choisis or {}
    retenus = espacements_retenus(d_F, categorie_d_essences, choisis)
    a, e, e_continu = retenus["a"], retenus["e"], retenus["e_continu"]
    sinus = math.sin(math.radians(angle))
    if sans_depassement:
        e_continu = max(e_continu, a * sinus)  # une seule longueur, deux exigences : la plus grande
    symbole = "S_P" if angle > ANGLE_LIMITE else "S_Q"
    espacement, S_Q = retenus[symbole], retenus["S_Q"]
    rangees_maximales = _nombre_de_lignes(largeur_de_l_element_incline, e, S_Q)
    par_rangee_maximal = _nombre_de_lignes(largeur_de_l_element_continu, e_continu, espacement)
    nombre_aligne = rangees_maximales * par_rangee_maximal
    if nombre_aligne == 0:
        return DispositionAAngle(0, 0, 0, rangees_maximales, par_rangee_maximal, symbole, 0.0, 0, False, False)
    nombre_maximal = nombre_aligne + nombre_maximal_de_clous_decales(rangees_maximales, par_rangee_maximal)

    possible = n_F <= nombre_maximal
    grille = _grille_centree(n_F, rangees_maximales, par_rangee_maximal) if possible else None
    centree = grille is not None
    if grille is None:
        # Les n_F clous entrent, mais pas centrés : un clou de plus. Trop de clous : la grille pleine et tous
        # les clous décalés (le nombre maximal), pour la figure
        grille = _grille_centree(n_F + 1 if possible else nombre_maximal, rangees_maximales, par_rangee_maximal)
    rangees, par_rangee, clous_decales = grille
    if "e" in choisis and "S_Q" not in choisis:
        S_Q = _repartir(largeur_de_l_element_incline, rangees, e, S_Q)
    if ("e_continu" in choisis or (sans_depassement and "a" in choisis)) and symbole not in choisis:
        espacement = _repartir(largeur_de_l_element_continu, par_rangee, e_continu, espacement)

    # Lignes centrées dans l'élément continu : distance du dernier clou à la rive, perpendiculaire au fil de
    # l'élément continu, puis le long du fil de l'élément incliné
    rive = (largeur_de_l_element_continu - (par_rangee - 1) * espacement) / 2
    rive_dans_le_fil = rive / sinus
    # Sans dépassement : la rive suffit déjà (e_continu), sauf l'arrondi du calcul
    depassement = 0.0 if sans_depassement else max(a - rive_dans_le_fil, 0.0)
    return DispositionAAngle(rangees, par_rangee, clous_decales, rangees_maximales, par_rangee_maximal, symbole,
                             depassement, nombre_maximal, possible, centree,
                             {"S_Q": S_Q, "e": (largeur_de_l_element_incline - (rangees - 1) * S_Q) / 2,
                              "lignes": espacement, "e_continu": rive, "a": rive_dans_le_fil + depassement})
