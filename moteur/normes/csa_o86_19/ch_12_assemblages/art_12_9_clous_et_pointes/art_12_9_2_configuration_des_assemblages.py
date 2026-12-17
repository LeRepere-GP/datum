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
"""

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
    - "ns" (essences nordiques) : 1re colonne, la plus prudente (espacements plus grands), parce que le
      thuya géant peut être dans ce groupe d'essences (tableau 6.1, p. 47 : « Toute essence canadienne
      classée selon les règles NLGA ») mais il est dans la 1re colonne du tableau 12.25.

    Args:
        groupe_d_essences (str): Code du groupe d'essences.

    Returns:
        str: ESSENCES_DOUGLAS_PRUCHE_ET_THUYA ou ESSENCES_EPS_ET_NORDIQUES.
    """
    if groupe_d_essences in ("df", "hf", "ns"):
        return ESSENCES_DOUGLAS_PRUCHE_ET_THUYA
    return ESSENCES_EPS_ET_NORDIQUES
