"""
CSA O86:19 - B.6 Résistance de la section effective (annexe B, informative, p. 350 et 351).

    B.6.2 Section transversale effective : section initiale moins x_c + x_t sur chaque surface exposée
    Note du tableau B.2 (p. 349) : plus petite dimension effective < 70 mm entre deux faces parallèles
    exposées

B.6.2 : « La section transversale effective doit être basée sur la section transversale initiale moins la
profondeur de la couche carbonisée (voir l'article B.4) et la profondeur de la couche de résistance nulle
(voir l'article B.5) sur chaque surface exposée (voir la figure B.2). Les propriétés de section doivent
être calculées en utilisant les équations normalisées pour l'aire, le module de section et le moment
d'inertie en utilisant les dimensions de la section transversale effective. »
(« The effective cross-section shall be based on the initial cross-section reduced by the char depth
(see Clause B.4) and the zero-strength layer depth (see Clause B.5) on each exposed surface [...] »)

Ce fichier couvre seulement les sections rectangulaires (bois de sciage, bois lamellé-collé, bois de
charpente composite). La section effective du bois lamellé-croisé (axe neutre à trouver, note de B.6.2)
viendra avec le chapitre 8.

Choix de la profondeur de la couche carbonisée (B.4.1, p. 348 et 349), décision de l'utilisateur
(PR #176, 16 déc. 2026) :
- aucun coin exposé (ex. dessous seulement, ou deux faces opposées seulement) : le transfert de chaleur
  est unidimensionnel, donc x_c,0 (B.4.3) ;
- au moins un coin exposé (deux faces voisines exposées) : x_c,n (B.4.4). La vitesse fictive β_n tient
  compte des arrondis de coins (note de B.4.1), que la section rectangulaire calculée ici ne retire pas.
Ce choix n'est pas fait ici : la fonction reçoit x_c en chiffre (comme K_e pour les poteaux).

Les dimensions effectives n'ont pas de symbole dans la norme (figure B.3 : « Section transversale
effective ») : noms en toutes lettres dans le code.
"""

# Note du tableau B.2 (p. 349) : sous 70 mm, une analyse de transfert de chaleur peut être nécessaire.
DIMENSION_EFFECTIVE_MINIMALE = 70.0  # mm

# Une dimension (largeur ou hauteur) est bornée par deux faces opposées : 0, 1 ou 2 peuvent être exposées.
NOMBRES_DE_FACES_EXPOSEES_PERMIS = (0, 1, 2)


def perte_par_face_exposee(x_c: float, x_t: float) -> float:
    """
    B.6.2 Épaisseur retirée sur chaque surface exposée (figure B.3, p. 351) : x_c + x_t.

    La couche carbonisée (B.4) et la couche de résistance nulle (B.5) « n'offrent aucune résistance ni
    rigidité » (B.6.1) : les deux sont retirées de chaque face exposée. Pas de symbole dans la norme.

    Args:
        x_c (float): Profondeur de la couche carbonisée, mm (B.4.1) : x_c,0 (B.4.3) si aucun coin de
            la section n'est exposé (transfert de chaleur unidimensionnel) ; x_c,n (B.4.4) dès qu'un coin
            est exposé. La section rectangulaire calculée ici ne retire pas les arrondis de coins de B.4.5 :
            x_c,0 avec un coin exposé serait non conservateur.
        x_t (float): Profondeur de la couche de résistance nulle (B.5), mm.

    Returns:
        float: Épaisseur retirée sur une face exposée, mm.

    Raises:
        ValueError: Si x_c ou x_t n'est pas positive.
    """
    # Valeurs positives seulement (CLAUDE.md) : une valeur nulle ou négative agrandirait la section
    # effective, ce qui serait non conservateur.
    if x_c <= 0:
        raise ValueError(f"La profondeur de la couche carbonisée x_c doit être positive : x_c = {x_c:g} mm (B.4).")
    if x_t <= 0:
        raise ValueError(
            f"La profondeur de la couche de résistance nulle x_t doit être positive : x_t = {x_t:g} mm (B.5)."
        )
    return x_c + x_t


def dimension_effective(dimension_initiale: float, nombre_de_faces_exposees: int, x_c: float, x_t: float) -> float:
    """
    B.6.2 Dimension (largeur ou hauteur) de la section transversale effective d'une section rectangulaire.

    dimension effective = dimension initiale - (nombre de faces exposées) × (x_c + x_t)

    La largeur b est bornée par les deux faces latérales ; la hauteur d, par le dessus et le dessous.
    Une face protégée pour toute la durée d'exposition (ex. le dessus d'une poutre sous un plancher
    ayant un degré de résistance au feu, note de B.6.1) n'est pas comptée.

    Args:
        dimension_initiale (float): Largeur ou hauteur de la section initiale, mm.
        nombre_de_faces_exposees (int): Faces exposées parmi les deux faces opposées qui bornent cette
            dimension : 0, 1 ou 2.
        x_c (float): Profondeur de la couche carbonisée, mm (B.4.1) : x_c,0 (B.4.3) si aucun coin de
            la section n'est exposé (transfert de chaleur unidimensionnel) ; x_c,n (B.4.4) dès qu'un coin
            est exposé. La section rectangulaire calculée ici ne retire pas les arrondis de coins de B.4.5 :
            x_c,0 avec un coin exposé serait non conservateur.
        x_t (float): Profondeur de la couche de résistance nulle (B.5), mm.

    Returns:
        float: Dimension effective, mm.

    Raises:
        ValueError: Si la dimension initiale n'est pas positive, si le nombre de faces n'est pas 0, 1 ou
            2, si x_c ou x_t n'est pas positive ou si la section effective disparaît (dimension effective
            nulle ou négative).
    """
    if dimension_initiale <= 0:
        raise ValueError(f"La dimension initiale doit être positive : {dimension_initiale:g} mm (B.6.2).")
    if nombre_de_faces_exposees not in NOMBRES_DE_FACES_EXPOSEES_PERMIS:
        raise ValueError(
            f"Nombre de faces exposées : 0, 1 ou 2 (deux faces opposées), pas {nombre_de_faces_exposees!r} (B.6.2)."
        )
    perte = perte_par_face_exposee(x_c, x_t)
    resultat = dimension_initiale - nombre_de_faces_exposees * perte
    if resultat <= 0:
        # Toute l'épaisseur est carbonisée ou sans résistance : il ne reste aucune section effective.
        raise ValueError(
            f"Aucune section effective : {dimension_initiale:g} mm - {nombre_de_faces_exposees} × {perte:g} mm "
            f"= {resultat:g} mm (B.6.2)."
        )
    return resultat


def analyse_de_transfert_de_chaleur_possiblement_necessaire(
    largeur_effective: float,
    nombre_de_faces_exposees_selon_la_largeur: int,
    hauteur_effective: float,
    nombre_de_faces_exposees_selon_la_hauteur: int,
) -> bool:
    """
    Note du tableau B.2 (p. 349) : section effective trop mince d'un élément chauffé sur des faces
    parallèles.

    « Lorsque la plus petite dimension de la section effective d'un élément soumis à de la chaleur sur
    ses faces parallèles est inférieure à 70 mm, la vitesse de combustion augmentera [...]. Dans ce cas,
    une analyse de transfert de chaleur peut être nécessaire pour déterminer la section transversale
    effective à utiliser. »
    (« Where the minimum dimension of the effective cross-section of a member exposed to heat on
    parallel faces is less than 70 mm [...] »)

    Lecture retenue (conservatrice, à confirmer par l'utilisateur) : l'élément est « soumis à de la
    chaleur sur ses faces parallèles » dès qu'une paire de faces opposées est exposée (les deux côtés,
    ou le dessus et le dessous) ; on compare alors la **plus petite** des deux dimensions effectives,
    peu importe sa direction. Exactement 70 mm : la note ne s'applique pas (« inférieure à »).
    La suite à donner (refus du calcul ou avertissement) reste à décider avec l'utilisateur.

    Args:
        largeur_effective (float): Largeur de la section effective (B.6.2), mm.
        nombre_de_faces_exposees_selon_la_largeur (int): Faces latérales exposées : 0, 1 ou 2.
        hauteur_effective (float): Hauteur de la section effective (B.6.2), mm.
        nombre_de_faces_exposees_selon_la_hauteur (int): Faces exposées parmi le dessus et le dessous :
            0, 1 ou 2.

    Returns:
        bool: True si une paire de faces parallèles est exposée et que la plus petite dimension
            effective est inférieure à 70 mm.
    """
    faces_paralleles_exposees = 2 in (
        nombre_de_faces_exposees_selon_la_largeur,
        nombre_de_faces_exposees_selon_la_hauteur,
    )
    plus_petite_dimension_effective = min(largeur_effective, hauteur_effective)
    return faces_paralleles_exposees and plus_petite_dimension_effective < DIMENSION_EFFECTIVE_MINIMALE
