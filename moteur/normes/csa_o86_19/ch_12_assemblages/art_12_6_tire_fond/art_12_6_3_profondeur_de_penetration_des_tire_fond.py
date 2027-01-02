"""
CSA O86:19 - 12.6.3 Profondeur de pénétration des tire-fond (p. 212 et 213) et 12.6.4.1 Éléments latéraux en
bois (p. 213).

    12.6.3.1 Profondeur de pénétration : « la longueur de la pointe effilée de la tige filetée ne doit pas
             être prise en compte »
    12.6.3.2 Profondeur maximale de pénétration de la tige filetée, pour l'arrachement
    12.6.3.3 Profondeur minimale de pénétration, pour une charge latérale : 5 d_F
    12.6.4.1 Épaisseur minimale d'un élément latéral en bois : 2 d_F

12.6.4.2 (plaques de jonction en acier) n'a pas de formule : la résistance de l'acier se vérifie selon les
normes de l'acier.

Exception à 12.6.4.1 (décision de Gabriel, 1er janv. 2027, issue #61) : 38 mm accepté pour un tire-fond de 3/4 po,
voir trois_quarts_de_po_dans_38_mm().

Deux profondeurs différentes, comme pour les vis à bois :
    - t_2 (12.6.5.1.2) = « profondeur de pénétration dans l'élément principal », filet ou non ;
    - L_t (12.6.6.1) = « profondeur de pénétration de la partie filetée de la tige dans l'élément principal ».
"""

# 12.6.3.2 (p. 213) : essences avec une profondeur maximale, en multiples de d_F
SAPIN_DE_DOUGLAS_MELEZE = "Sapin de Douglas-mélèze"
PRUCHE_SAPIN = "Pruche-sapin"
EPINETTE_PIN_SAPIN = "Épinette-pin-sapin"
ESSENCES_NORDIQUES = "Essences nordiques"
_PENETRATION_MAXIMALE = {
    SAPIN_DE_DOUGLAS_MELEZE: 9,
    PRUCHE_SAPIN: 10,
    EPINETTE_PIN_SAPIN: 11,
    ESSENCES_NORDIQUES: 11,
}

# Exception à 12.6.4.1 : tire-fond de 3/4 po (19,05 mm) dans un élément latéral de 38 mm (2 d_F = 38,1 mm)
TROIS_QUARTS_DE_PO = 19.05  # mm
EPAISSEUR_ACCEPTEE_TROIS_QUARTS_DE_PO = 38.0  # mm

# Dimensions courantes des tire-fond (ASME B18.2.1), manuel CWC 2021, vol. 1, tableau 7.16 (p. 499) : la norme n'en donne
# pas. Diamètre nominal (po) -> longueur de la pointe effilée (mm)
POINTES_COURANTES = {0.25: 4.8, 0.375: 6.4, 0.5: 7.9, 0.625: 9.5, 0.75: 11.1}
DIAMETRES_COURANTS_PO = tuple(POINTES_COURANTES)
LONGUEURS_COURANTES_PO = (3, 4, 5, 6, 7, 8, 9, 10, 11, 12)
MM_PAR_PO = 25.4


def _verifier_positif(**valeurs: float) -> None:
    """Refuse une valeur nulle ou négative (calculs de base : valeurs positives seulement)."""
    for nom, valeur in valeurs.items():
        if not valeur > 0:
            raise ValueError(f"12.6.3 : {nom} doit être plus grand que 0 (valeur reçue : {valeur:g} mm).")


def _penetration(debut_sur_la_tige: float, longueur_du_tire_fond: float, longueur_de_la_pointe: float,
                 epaisseur_laterale: float, epaisseur_principale: float) -> float:
    """
    Longueur de tige, à partir de debut_sur_la_tige, située dans l'élément principal, sans la pointe
    effilée (mm). Positions mesurées à partir du dessous de la tête.
    """
    debut = max(debut_sur_la_tige, epaisseur_laterale)
    fin = min(longueur_du_tire_fond - longueur_de_la_pointe, epaisseur_laterale + epaisseur_principale)
    return max(fin - debut, 0)


def t_2(longueur_du_tire_fond: float, longueur_de_la_pointe: float, epaisseur_laterale: float,
        epaisseur_principale: float) -> float:
    """
    12.6.3.1 Profondeur de pénétration dans l'élément principal, t_2 (p. 212 ; symbole de 12.6.5.1.2).

    La norme la définit sans formule : la partie de la tige située dans l'élément principal, sans la pointe
    effilée. Une tige qui ressort de l'élément principal ne compte que sur l'épaisseur de celui-ci.

    Args:
        longueur_du_tire_fond (float): Longueur sous la tête, pointe comprise, mm.
        longueur_de_la_pointe (float): Longueur de la pointe effilée, mm. La norme n'en donne pas.
        epaisseur_laterale (float): Épaisseur traversée avant l'élément principal, mm : l'élément latéral et
            la rondelle, s'il y en a une (12.2.2.4).
        epaisseur_principale (float): Épaisseur de l'élément principal, mm.

    Returns:
        float: t_2, mm (0 si le tire-fond n'atteint pas l'élément principal).

    Raises:
        ValueError: Si une valeur est nulle ou négative ou si la pointe est aussi longue que le tire-fond.
    """
    _verifier_positif(longueur_du_tire_fond=longueur_du_tire_fond, longueur_de_la_pointe=longueur_de_la_pointe,
                      epaisseur_laterale=epaisseur_laterale, epaisseur_principale=epaisseur_principale)
    if longueur_de_la_pointe >= longueur_du_tire_fond:
        raise ValueError("12.6.3.1 : la pointe effilée doit être plus courte que le tire-fond.")
    return _penetration(0, longueur_du_tire_fond, longueur_de_la_pointe, epaisseur_laterale, epaisseur_principale)


def L_t(longueur_du_tire_fond: float, longueur_filetee: float, longueur_de_la_pointe: float,
        epaisseur_laterale: float, epaisseur_principale: float) -> float:
    """
    12.6.3.1 Profondeur de pénétration de la partie filetée de la tige dans l'élément principal, L_t (p. 212 ;
    symbole de 12.6.6.1).

    Comme t_2(), mais pour la partie filetée seulement. La limite de 12.6.3.2 n'est pas appliquée ici :
    voir profondeur_maximale_de_penetration().

    Args:
        longueur_du_tire_fond (float): Longueur sous la tête, pointe comprise, mm.
        longueur_filetee (float): Longueur de la partie filetée, mesurée à partir du bout, pointe comprise, mm.
        longueur_de_la_pointe (float): Longueur de la pointe effilée, mm.
        epaisseur_laterale (float): Épaisseur de l'élément latéral et de la rondelle, mm.
        epaisseur_principale (float): Épaisseur de l'élément principal, mm.

    Returns:
        float: L_t, mm (0 si aucun filet n'est dans l'élément principal).

    Raises:
        ValueError: Si une valeur est nulle ou négative ou si les trois longueurs ne concordent pas
            (pointe < partie filetée <= tire-fond).
    """
    _verifier_positif(longueur_du_tire_fond=longueur_du_tire_fond, longueur_filetee=longueur_filetee,
                      longueur_de_la_pointe=longueur_de_la_pointe, epaisseur_laterale=epaisseur_laterale,
                      epaisseur_principale=epaisseur_principale)
    if not longueur_de_la_pointe < longueur_filetee <= longueur_du_tire_fond:
        raise ValueError(
            "12.6.3.1 : la partie filetée doit être plus longue que la pointe effilée et au plus aussi longue que "
            "le tire-fond."
        )
    return _penetration(longueur_du_tire_fond - longueur_filetee, longueur_du_tire_fond, longueur_de_la_pointe,
                        epaisseur_laterale, epaisseur_principale)


def profondeur_maximale_de_penetration(d_F: float, essence: str) -> float:
    """
    12.6.3.2 Profondeur maximale de pénétration (p. 213).

    Valeur maximale de L_t « utilisée pour déterminer la résistance à l'arrachement », « à moins de vérifier
    la résistance à la traction du tire-fond à la section nette (voir l'article 12.6.6.2) » : a) sapin de
    Douglas-mélèze, 9 d_F ; b) pruche-sapin, 10 d_F ; c) épinette-pin-sapin et essences nordiques, 11 d_F.
    Un filet plus long est permis, mais le surplus n'est pas compté.

    Charge latérale (note de l'article) : les mêmes limites « peuvent » servir pour t_2.

    Args:
        d_F (float): Diamètre nominal du tire-fond, mm.
        essence (str): SAPIN_DE_DOUGLAS_MELEZE, PRUCHE_SAPIN, EPINETTE_PIN_SAPIN ou ESSENCES_NORDIQUES.

    Returns:
        float: Profondeur maximale, mm.

    Raises:
        ValueError: Si d_F est nul ou négatif, ou pour toute autre essence : d) « essences plus denses : en se
            basant sur la résistance à la traction des attaches », sans valeur dans la norme.
    """
    _verifier_positif(d_F=d_F)
    if essence not in _PENETRATION_MAXIMALE:
        raise ValueError(
            f"12.6.3.2 : aucune profondeur maximale pour cette essence ({essence!r}) ; pour une essence plus dense, "
            f"vérifier la résistance à la traction du tire-fond (12.6.6.2)."
        )
    return _PENETRATION_MAXIMALE[essence] * d_F


def profondeur_minimale_de_penetration(d_F: float) -> float:
    """
    12.6.3.3 Profondeur minimale de pénétration, t_2, sous une charge latérale (p. 213) : 5 d_F.

    Args:
        d_F (float): Diamètre nominal du tire-fond, mm.

    Returns:
        float: Profondeur minimale, mm.
    """
    _verifier_positif(d_F=d_F)
    return 5 * d_F


def epaisseur_minimale_element_lateral_en_bois(d_F: float) -> float:
    """
    12.6.4.1 Éléments latéraux en bois (p. 213) : épaisseur « au moins égale à 2 d_F ».

    Une seule exception, à vérifier à part : trois_quarts_de_po_dans_38_mm().

    Args:
        d_F (float): Diamètre nominal du tire-fond, mm.

    Returns:
        float: Épaisseur minimale, mm.
    """
    _verifier_positif(d_F=d_F)
    return 2 * d_F


def trois_quarts_de_po_dans_38_mm(d_F: float, epaisseur: float) -> bool:
    """
    Exception à 12.6.4.1 (p. 213) : tire-fond de 3/4 po dans un élément latéral en bois de 38 mm.

    2 d_F = 2 x 19,05 mm = 38,1 mm : il manque 0,1 mm à une pièce de 38 mm. Décision de Gabriel (1er janv. 2027,
    issue #61) : accepté, comme le manuel CWC 2021, qui donne des résistances pour ce cas (vol. 1, p. 501 et 502). Le
    reste de la limite ne change pas : sous 38 mm ou pour un autre diamètre, 2 d_F s'applique.

    Args:
        d_F (float): Diamètre nominal du tire-fond, mm.
        epaisseur (float): Épaisseur de l'élément latéral, mm.

    Returns:
        bool: True si l'épaisseur est sous 2 d_F, mais acceptée par cette exception.
    """
    _verifier_positif(d_F=d_F, epaisseur=epaisseur)
    return (
        abs(d_F - TROIS_QUARTS_DE_PO) < 1e-6  # égalité, malgré l'arrondi d'une conversion de po en mm
        and EPAISSEUR_ACCEPTEE_TROIS_QUARTS_DE_PO - 1e-9 <= epaisseur < 2 * d_F - 1e-9
    )


# --- Dimensions courantes, proposées par Datum tant que l'utilisateur n'entre pas celles de son tire-fond

def longueur_filetee_courante(longueur_du_tire_fond: float) -> float:
    """
    Longueur filetée courante, pointe comprise : la moindre de L / 2 + 12,7 mm et de 152 mm (manuel CWC 2021, vol. 1,
    tableau 7.16, p. 499, L = longueur du tire-fond). La norme n'en donne pas.

    Args:
        longueur_du_tire_fond (float): Longueur sous la tête, pointe comprise, mm.

    Returns:
        float: Longueur filetée, mm, jamais plus que le tire-fond lui-même.
    """
    _verifier_positif(longueur_du_tire_fond=longueur_du_tire_fond)
    return min(longueur_du_tire_fond / 2 + 12.7, 152.0, longueur_du_tire_fond)


def longueur_proposee(d_F: float, longueur_de_la_pointe: float, epaisseur_laterale: float,
                      epaisseur_principale: float) -> float:
    """
    Longueur courante proposée : la plus courte qui donne t_2 >= 8 d_F, où J_PL = 1,0 (12.6.5.1.1, p. 214), sans
    dépasser l'élément principal.

    Si aucune ne convient : la plus longue qui ne ressort pas de l'élément principal, si elle a au moins la pénétration
    minimale de 5 d_F (12.6.3.3) ; sinon, la plus courte qui a cette pénétration, même si sa pointe ressort.

    Pièce trop mince pour 5 d_F : la charge latérale sera refusée, mais l'arrachement (12.6.6) reste permis. La longueur
    est donc la plus longue qui ne ressort pas ou, à défaut, la plus courte qui atteint la pièce : beaucoup plus longue,
    sa partie filetée serait au-delà de la pièce.

    Args:
        d_F (float): Diamètre nominal, mm.
        longueur_de_la_pointe (float): Longueur de la pointe effilée, mm.
        epaisseur_laterale (float): Épaisseur traversée avant l'élément principal, rondelle comprise, mm.
        epaisseur_principale (float): Épaisseur de l'élément principal, mm.

    Returns:
        float: Longueur du tire-fond, mm.
    """
    longueurs = [po * MM_PAR_PO for po in LONGUEURS_COURANTES_PO]
    # Une pointe aussi longue que le tire-fond ne laisse aucune pénétration (12.6.3.1) : ces longueurs sont écartées. Si
    # aucune ne reste, la plus longue est donnée et c'est à la page de refuser la pointe entrée.
    longueurs = [l for l in longueurs if l > longueur_de_la_pointe] or longueurs[-1:]
    if longueurs[-1] <= longueur_de_la_pointe:
        return longueurs[-1]

    def penetration(longueur: float) -> float:
        return t_2(longueur, longueur_de_la_pointe, epaisseur_laterale, epaisseur_principale)

    dedans = [l for l in longueurs if l <= epaisseur_laterale + epaisseur_principale + 1e-9]
    minimum = profondeur_minimale_de_penetration(d_F)
    for l in dedans:
        if penetration(l) >= 8 * d_F - 1e-9:
            return l
    if dedans and penetration(dedans[-1]) >= minimum - 1e-9:
        return dedans[-1]
    suffisante = next((l for l in longueurs if penetration(l) >= minimum - 1e-9), None)
    if suffisante is not None:
        return suffisante
    if dedans:
        return dedans[-1]
    return next((l for l in longueurs if l - longueur_de_la_pointe > epaisseur_laterale), longueurs[-1])
