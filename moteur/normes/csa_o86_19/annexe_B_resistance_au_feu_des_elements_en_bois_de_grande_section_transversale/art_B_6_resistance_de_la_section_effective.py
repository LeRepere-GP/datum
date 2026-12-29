"""
CSA O86:19 - B.6 Résistance de la section effective (annexe B, informative, p. 350 et 351).

    B.6.2 Section transversale effective : section initiale moins x_c + x_t sur chaque surface exposée
    Note du tableau B.2 (p. 349) : plus petite dimension effective < 70 mm entre deux faces parallèles
    exposées
    B.6.3 Résistance de la section transversale effective : équations du chapitre 6 avec les
        coefficients de B.3 et la section effective (flexion de 6.5.3, cisaillement de
        6.5.4.3, compression de 6.5.5.2 et traction de 6.5.8)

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
Les fonctions simples de B.6.2 reçoivent x_c en chiffre (comme K_e pour les poteaux) ; x_c_selon_les_coins()
fait ce choix pour les vérifications de B.6.3.

Les dimensions effectives n'ont pas de symbole dans la norme (figure B.3 : « Section transversale
effective ») : noms en toutes lettres dans le code.
"""

import functools

from moteur.commun.nombres import cs
from moteur.commun.piece import lire_piece
from moteur.commun.registre import enregistrer
from moteur.commun.resultat import Donnee, Etape, Resultat
from moteur.normes.csa_o86_19 import NORME
from moteur.normes.csa_o86_19.annexe_A_renseignements_supplementaires_et_autres_methodes.tableaux import (  # noqa: E501
    tableau_A_3_dimensions_minimales_apres_rabotage_du_bois_d_oeuvre as tableau_A_3,
)
from moteur.normes.csa_o86_19.annexe_B_resistance_au_feu_des_elements_en_bois_de_grande_section_transversale import (  # noqa: E501
    art_B_3_coefficients_influant_sur_la_resistance as B3,
    art_B_4_profondeur_de_la_couche_carbonisee as B4,
    art_B_5_epaisseur_de_la_couche_de_resistance_nulle as B5,
    art_B_7_degre_de_resistance_au_feu as B7,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances import (
    art_6_5_3_resistance_au_moment_de_flexion as art_6_5_3,
    art_6_5_4_resistance_au_cisaillement as art_6_5_4,
    art_6_5_5_resistance_a_la_compression_parallele_au_fil as art_6_5_5,
    art_6_5_8_resistance_a_la_traction_parallele_au_fil as art_6_5_8,
)

EDITION = "csa_o86_19"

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
    # Au millionième de mm : sans cet arrondi, 181,6 mm - 2 × 55,8 mm donne 69,99999999999999 mm en binaire et une
    # section d'exactement 70 mm serait refusée (note du tableau B.2)
    resultat = round(dimension_initiale - nombre_de_faces_exposees * perte, 6)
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

    Lecture retenue (conservatrice) : l'élément est « soumis à de la chaleur sur ses faces parallèles »
    dès qu'une paire de faces opposées est exposée (les deux côtés, ou le dessus et le dessous) ; on
    compare alors la **plus petite** des deux dimensions effectives, peu importe sa direction.
    Exactement 70 mm : la note ne s'applique pas (« inférieure à »). Suite à donner, décision de
    l'utilisateur (PR #176, 16 déc. 2026) : le calcul est **refusé** (voir
    verifier_la_dimension_effective_minimale()) ; une seule face exposée : aucun message.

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


def verifier_la_dimension_effective_minimale(
    largeur_effective: float,
    nombre_de_faces_exposees_selon_la_largeur: int,
    hauteur_effective: float,
    nombre_de_faces_exposees_selon_la_hauteur: int,
) -> None:
    """
    Note du tableau B.2 (p. 349) : refus du calcul si la section effective est trop mince.

    Décision de l'utilisateur (PR #176, 16 déc. 2026) : quand une paire de faces opposées est exposée
    et que la plus petite dimension effective est inférieure à 70 mm, la section effective de B.6.2
    n'est plus fiable (la vitesse de combustion augmente) : le calcul est refusé plutôt que d'afficher
    un avertissement. Voir analyse_de_transfert_de_chaleur_possiblement_necessaire().

    Args:
        largeur_effective (float): Largeur de la section effective (B.6.2), mm.
        nombre_de_faces_exposees_selon_la_largeur (int): Faces latérales exposées : 0, 1 ou 2.
        hauteur_effective (float): Hauteur de la section effective (B.6.2), mm.
        nombre_de_faces_exposees_selon_la_hauteur (int): Faces exposées parmi le dessus et le dessous :
            0, 1 ou 2.

    Raises:
        ValueError: Si la note du tableau B.2 s'applique.
    """
    if analyse_de_transfert_de_chaleur_possiblement_necessaire(
        largeur_effective,
        nombre_de_faces_exposees_selon_la_largeur,
        hauteur_effective,
        nombre_de_faces_exposees_selon_la_hauteur,
    ):
        raise ValueError(
            f"Plus petite dimension de la section effective = {min(largeur_effective, hauteur_effective):g} mm "
            f"< {DIMENSION_EFFECTIVE_MINIMALE:g} mm avec des faces parallèles exposées : la vitesse de "
            "combustion augmente et une analyse de transfert de chaleur peut être nécessaire pour "
            "déterminer la section effective (note du tableau B.2). Calcul refusé."
        )


def coin_expose(nombre_de_faces_exposees_selon_la_largeur: int, nombre_de_faces_exposees_selon_la_hauteur: int) -> bool:
    """
    B.4.1 Un coin de la section rectangulaire est-il exposé au feu ?

    Un coin est la rencontre d'une face latérale (qui borne la largeur) et du dessus ou du dessous (qui
    bornent la hauteur). Il est exposé dès qu'une face de chaque paire est exposée : le transfert de
    chaleur n'est alors plus unidimensionnel (B.4.1).

    Args:
        nombre_de_faces_exposees_selon_la_largeur (int): Faces latérales exposées : 0, 1 ou 2.
        nombre_de_faces_exposees_selon_la_hauteur (int): Faces exposées parmi le dessus et le dessous :
            0, 1 ou 2.

    Returns:
        bool: True si au moins un coin est exposé.
    """
    return nombre_de_faces_exposees_selon_la_largeur > 0 and nombre_de_faces_exposees_selon_la_hauteur > 0


def x_c_selon_les_coins(produit: str, t: float, coin_expose: bool) -> float:
    """
    B.4.1 Profondeur de la couche carbonisée à retirer d'une section rectangulaire : x_c,0 ou x_c,n.

    Décision de l'utilisateur (PR #176, 16 déc. 2026) :
    - aucun coin exposé : transfert de chaleur unidimensionnel, x_c,0 = beta_o t (B.4.3) ;
    - au moins un coin exposé : x_c,n = beta_n t (B.4.4). La section effective reste rectangulaire (les
      arrondis de coins de B.4.5 ne sont pas retirés) : beta_n en tient compte (note de B.4.1).

    Args:
        produit (str): Produit du tableau B.2 (ex. BOIS_ET_PLATELAGE).
        t (float): Durée d'exposition au feu, min.
        coin_expose (bool): Voir coin_expose().

    Returns:
        float: x_c, mm.
    """
    if coin_expose:
        return B4.x_c_n(B4.beta_n(produit), t)
    return B4.x_c_0(B4.beta_o(produit), t)


def dimensions_initiales_minimales(
    produit: str,
    t: float,
    nombre_de_faces_exposees_selon_la_largeur: int,
    nombre_de_faces_exposees_selon_la_hauteur: int,
) -> tuple[float, float]:
    """
    B.6.2 et note du tableau B.2 Plus petites dimensions initiales qui laissent une section effective calculable.

    B.6.2 à l'envers : dimension initiale = dimension effective minimale + (faces exposées) × (x_c + x_t).
    Dimension effective minimale :
    - une paire de faces opposées exposée : 70 mm pour les **deux** dimensions (note du tableau B.2, p. 349,
      voir verifier_la_dimension_effective_minimale()) ; exactement 70 mm est accepté ;
    - sinon : 0 mm. La dimension initiale doit alors être **plus grande** que la valeur retournée (à égalité,
      il ne reste aucune section).

    Args:
        produit (str): Produit du tableau B.2 (ex. BOIS_ET_PLATELAGE).
        t (float): Durée d'exposition au feu, min.
        nombre_de_faces_exposees_selon_la_largeur (int): Faces latérales exposées : 0, 1 ou 2.
        nombre_de_faces_exposees_selon_la_hauteur (int): Faces exposées parmi le dessus et le dessous :
            0, 1 ou 2.

    Returns:
        tuple[float, float]: Largeur et hauteur initiales minimales, mm.
    """
    coin = coin_expose(nombre_de_faces_exposees_selon_la_largeur, nombre_de_faces_exposees_selon_la_hauteur)
    perte = perte_par_face_exposee(x_c_selon_les_coins(produit, t, coin), B5.x_t(t))
    faces_paralleles_exposees = 2 in (
        nombre_de_faces_exposees_selon_la_largeur, nombre_de_faces_exposees_selon_la_hauteur
    )
    effective_minimale = DIMENSION_EFFECTIVE_MINIMALE if faces_paralleles_exposees else 0.0
    return (
        effective_minimale + nombre_de_faces_exposees_selon_la_largeur * perte,
        effective_minimale + nombre_de_faces_exposees_selon_la_hauteur * perte,
    )


def section_initiale_suffisante(
    produit: str,
    b: float,
    d: float,
    t: float,
    nombre_de_faces_exposees_selon_la_largeur: int,
    nombre_de_faces_exposees_selon_la_hauteur: int,
) -> bool:
    """
    B.6.2 et note du tableau B.2 True si la section initiale laisse une section effective calculable.

    Mêmes conditions que les vérifications de B.6.3 : la section effective ne disparaît pas et, si une paire
    de faces opposées est exposée, sa plus petite dimension est d'au moins 70 mm.

    Args:
        produit (str): Produit du tableau B.2 (ex. BOIS_ET_PLATELAGE).
        b, d (float): Largeur et hauteur de la section initiale, mm.
        t (float): Durée d'exposition au feu, min.
        nombre_de_faces_exposees_selon_la_largeur (int): Faces latérales exposées : 0, 1 ou 2.
        nombre_de_faces_exposees_selon_la_hauteur (int): Faces exposées parmi le dessus et le dessous :
            0, 1 ou 2.

    Returns:
        bool: True si les vérifications de B.6.3 acceptent cette section.
    """
    faces = (nombre_de_faces_exposees_selon_la_largeur, nombre_de_faces_exposees_selon_la_hauteur)
    x_c, x_t = x_c_selon_les_coins(produit, t, coin_expose(*faces)), B5.x_t(t)
    try:
        largeur = dimension_effective(b, faces[0], x_c, x_t)
        hauteur = dimension_effective(d, faces[1], x_c, x_t)
        verifier_la_dimension_effective_minimale(largeur, faces[0], hauteur, faces[1])
    except ValueError:
        return False
    return True


@functools.cache
def _pieces_nominales() -> tuple[tuple[float, float, str], ...]:
    """
    Pièces sèches en dimensions nominales du tableau A.3, de la plus petite aire nette à la plus grande.

    La hauteur nominale est au moins égale à la largeur (écriture courante, ex. 8x10). Gardées en mémoire :
    la page en a besoin à chaque passage quand la pièce est trop mince (CLAUDE.md, « Rapidité »).

    Returns:
        tuple[tuple[float, float, str], ...]: Largeur nette (mm), hauteur nette (mm) et nom (ex. « 8x10 »).
    """
    pieces = []
    dimensions = tableau_A_3.dimensions_nominales()
    for largeur in dimensions:
        for hauteur in dimensions:
            nom = f"{largeur}x{hauteur}"
            piece = tableau_A_3.dimensions_de_la_piece(lire_piece(nom))
            # 7 et 9 po n'existent que pour le gros bois vert : lus comme bruts en bois sec, donc écartés
            if hauteur >= largeur and piece.lecture == tableau_A_3.NOMINALES:
                pieces.append((piece.b, piece.d, nom))
    return tuple(sorted(pieces, key=lambda piece: piece[0] * piece[1]))


def plus_petite_piece_nominale(largeur_minimale: float, hauteur_minimale: float) -> str | None:
    """
    Plus petite pièce sèche du tableau A.3 (aire nette) plus grande que les dimensions minimales données.

    Sert à proposer une pièce quand celle qui est choisie est trop mince pour le feu
    (dimensions_initiales_minimales()). Seule la section est regardée : la résistance n'est pas comparée
    à une charge.

    Args:
        largeur_minimale, hauteur_minimale (float): Dimensions initiales à dépasser, mm. À égalité, la
            pièce n'est pas proposée (cas « plus grande que » de dimensions_initiales_minimales()).

    Returns:
        str | None: Pièce en dimensions nominales (ex. « 8x8 »), None si aucune n'est assez grande.
    """
    for largeur, hauteur, nom in _pieces_nominales():
        if largeur > largeur_minimale and hauteur > hauteur_minimale:
            return nom
    return None


def resistance_prevue_moyenne(resistance_prevue: float, K_fi: float) -> float:
    """
    B.3.1 et B.3.9 Résistance prévue multipliée par K_fi (tableau B.1, p. 348).

    B.3.1 : « Les résistances prévues des matériaux [...] doivent être multipliées par les coefficients de
    correction précisés à l'article B.3 [...] ». Note du tableau B.1 : K_fi « convertit la résistance
    prévue en résistance moyenne ». Pas de symbole dans la norme pour ce produit.

    Le module d'élasticité n'est pas multiplié par K_fi : B.6.4 donne directement sa valeur moyenne.

    Args:
        resistance_prevue (float): Résistance prévue (ex. f_b des tableaux 6.4 à 6.9), MPa.
        K_fi (float): Coefficient de correction pour le calcul de la résistance au feu (tableau B.1).

    Returns:
        float: Résistance prévue moyenne, MPa.
    """
    return resistance_prevue * K_fi


# VÉRIFICATIONS
def _ajouter_la_section_effective(
    r: Resultat,
    produit: str,
    b: float,
    d: float,
    t: float,
    nombre_de_faces_exposees_selon_la_largeur: int,
    nombre_de_faces_exposees_selon_la_hauteur: int,
) -> tuple[float, float]:
    """
    B.4, B.5 et B.6.2 Ajoute à la trace les étapes de la section effective, communes aux vérifications.

    Args:
        r (Resultat): Trace à compléter.
        produit (str): Produit des tableaux B.1 et B.2 (ex. BOIS_ET_PLATELAGE).
        b, d (float): Largeur et hauteur de la section initiale, mm.
        t (float): Durée d'exposition au feu, min.
        nombre_de_faces_exposees_selon_la_largeur (int): Faces latérales exposées : 0, 1 ou 2.
        nombre_de_faces_exposees_selon_la_hauteur (int): Faces exposées parmi le dessus et le dessous :
            0, 1 ou 2.

    Returns:
        tuple[float, float]: Largeur et hauteur de la section effective, mm.

    Raises:
        ValueError: Si la section effective disparaît ou si la note du tableau B.2 s'applique.
    """
    # B.4 et B.5 : profondeurs à retirer de chaque face exposée
    coin = coin_expose(nombre_de_faces_exposees_selon_la_largeur, nombre_de_faces_exposees_selon_la_hauteur)
    if coin:
        beta = r.ajouter_etape(Etape(
            "B.4.2", "Vitesse de combustion fictive (coin exposé)", r"\beta_n",
            r"\beta_n \text{ (tableau B.2)}", r"\text{bois de sciage}", B4.beta_n(produit), "mm/min",
        ))
        x_c = r.ajouter_etape(Etape(
            "B.4.4", "Profondeur de la couche carbonisée fictive", "x_{c,n}",
            r"x_{c,n} = \beta_n \, t", rf"{cs(beta)} \times {cs(t)}", x_c_selon_les_coins(produit, t, coin),
            "mm", "dimension",
        ))
        symbole_x_c = "x_{c,n}"
    else:
        beta = r.ajouter_etape(Etape(
            "B.4.2", "Vitesse de combustion unidimensionnelle (aucun coin exposé)", r"\beta_o",
            r"\beta_o \text{ (tableau B.2)}", r"\text{bois de sciage}", B4.beta_o(produit), "mm/min",
        ))
        x_c = r.ajouter_etape(Etape(
            "B.4.3", "Profondeur de la couche carbonisée unidimensionnelle", "x_{c,0}",
            r"x_{c,0} = \beta_o \, t", rf"{cs(beta)} \times {cs(t)}", x_c_selon_les_coins(produit, t, coin),
            "mm", "dimension",
        ))
        symbole_x_c = "x_{c,0}"
    if t < B5.DUREE_DE_TRANSITION:
        formule_x_t, substitution_x_t = r"x_t = \frac{t}{20} \times 7", rf"\frac{{{cs(t)}}}{{20}} \times 7"
    else:
        formule_x_t, substitution_x_t = r"x_t = 7 \text{ mm } (t \geq 20 \text{ min})", rf"t = {cs(t)} \geq 20"
    x_t = r.ajouter_etape(Etape(
        "B.5", "Profondeur de la couche de résistance nulle", "x_t",
        formule_x_t, substitution_x_t, B5.x_t(t), "mm", "dimension",
    ))

    # B.6.2 : section effective (dimensions sans symbole dans la norme, figure B.3)
    largeur = r.ajouter_etape(Etape(
        "B.6.2", "Largeur de la section effective", "",
        rf"b - \text{{faces exposées}} \times ({symbole_x_c} + x_t)",
        rf"{cs(b)} - {nombre_de_faces_exposees_selon_la_largeur} \times ({cs(x_c)} + {cs(x_t)})",
        dimension_effective(b, nombre_de_faces_exposees_selon_la_largeur, x_c, x_t), "mm", "dimension",
    ))
    hauteur = r.ajouter_etape(Etape(
        "B.6.2", "Hauteur de la section effective", "",
        rf"d - \text{{faces exposées}} \times ({symbole_x_c} + x_t)",
        rf"{cs(d)} - {nombre_de_faces_exposees_selon_la_hauteur} \times ({cs(x_c)} + {cs(x_t)})",
        dimension_effective(d, nombre_de_faces_exposees_selon_la_hauteur, x_c, x_t), "mm", "dimension",
    ))
    verifier_la_dimension_effective_minimale(
        largeur, nombre_de_faces_exposees_selon_la_largeur, hauteur, nombre_de_faces_exposees_selon_la_hauteur
    )
    return largeur, hauteur


def _noter_l_excentricite(
    r: Resultat,
    b: float,
    d: float,
    largeur: float,
    hauteur: float,
    nombre_de_faces_exposees_selon_la_largeur: int,
    nombre_de_faces_exposees_selon_la_hauteur: int,
) -> None:
    """
    B.6.2 Ajoute une note si le feu décale le centre de la section effective (compression et traction).

    Une seule de deux faces opposées exposée : la section ne perd du bois que d'un côté, donc son centre se
    déplace de la moitié de la profondeur perdue. Une charge axiale centrée sur la section initiale devient
    alors excentrique et cause une flexion. L'annexe B n'en parle pas : P_r et T_r supposent une charge
    centrée sur la section effective ; la note le dit pour que l'ingénieur en tienne compte.
    Décision de Gabriel (PR #204, 26 déc. 2026) : note, sans refuser le calcul.

    Args:
        r (Resultat): Trace à compléter.
        b, d (float): Largeur et hauteur de la section initiale, mm.
        largeur, hauteur (float): Largeur et hauteur de la section effective, mm.
        nombre_de_faces_exposees_selon_la_largeur (int): Faces qui bornent b exposées : 0, 1 ou 2.
        nombre_de_faces_exposees_selon_la_hauteur (int): Faces qui bornent d exposées : 0, 1 ou 2.
    """
    for axe, nombre_de_faces, initiale, effective in (
        ("b", nombre_de_faces_exposees_selon_la_largeur, b, largeur),
        ("d", nombre_de_faces_exposees_selon_la_hauteur, d, hauteur),
    ):
        # 0 face : rien n'est perdu ; 2 faces : perte égale des deux côtés, le centre ne bouge pas
        if nombre_de_faces == 1:
            r.ajouter_note(
                f"Une seule des deux faces opposées est exposée selon {axe} : le centre de la section effective "
                f"se déplace de {cs((initiale - effective) / 2)} mm. La résistance suppose une charge centrée sur "
                "la section effective ; la flexion causée par une charge centrée sur la section initiale n'est "
                "pas calculée."
            )


@enregistrer(EDITION, "B.6.3", "Résistance au feu : flexion", identifiant="B.6.3-flexion")
def verifier_flexion_au_feu(
    b: float,
    d: float,
    f_b: float,
    t: float,
    nombre_de_faces_exposees_selon_la_largeur: int,
    nombre_de_faces_exposees_selon_la_hauteur: int,
    K_Sb: float = 1,
    K_T: float = 1,
    K_Zb: float = 1,
    support_lateral_aux_appuis: bool = False,
    pannes_ou_tirants: bool = False,
    rive_comprimee_maintenue: bool = False,
    entretoises_ou_entremises: bool = False,
    rive_tendue_maintenue: bool = False,
    moment_du_aux_charges_specifiees: float | None = None,
    source_resistances: str = "Tableaux 6.4 à 6.9",
) -> Resultat:
    """
    B.6.3 Résistance au moment de flexion de la section effective d'une poutre en bois de sciage
    exposée au feu (selon l'axe fort) et B.7 si le moment dû aux charges spécifiées est donné.

    B.6.3 : « Les résistances des éléments exposés au feu doivent être calculées conformément aux
    équations applicables des articles 6, 7, 8 et 15.3, en utilisant les propriétés de résistance
    corrigées conformément à l'article B.3 et la section transversale effective conformément à
    l'article B.6.2. »

    Équations de 6.5.3 avec :
    - phi = 1,0 (B.3.2), K_D de durée courte = 1,15 (B.3.3), K_H = 1,0 (B.3.4), K_fi = 1,5 (tableau B.1,
      bois de sciage) multiplié à f_b (B.3.1) ;
    - K_Zb selon la section **d'origine** (B.3.5) : reçu en entrée, calculé par l'appelant avec b et d ;
    - S et K_L selon la section **effective** (B.6.2 et B.3.6). Les supports latéraux intermédiaires ne
      comptent que s'ils ont au moins le même degré de résistance au feu que la poutre (B.3.6, en note).
    Élément d'un seul pli : les poutres composées peuvent ne pas être visées par l'annexe B (B.1.5).
    K_S et K_T restent ceux des conditions d'utilisation et du traitement (« articles pertinents », B.3.1).

    Args:
        b (float): Largeur de la section initiale, mm.
        d (float): Hauteur de la section initiale, mm.
        f_b (float): Résistance prévue en flexion, MPa (tableaux 6.4 à 6.9).
        t (float): Durée d'exposition au feu, min.
        nombre_de_faces_exposees_selon_la_largeur (int): Faces latérales exposées : 0, 1 ou 2.
        nombre_de_faces_exposees_selon_la_hauteur (int): Faces exposées parmi le dessus et le dessous :
            0, 1 ou 2 (ex. 1 : dessous seulement, dessus protégé par un plancher, note de B.6.1).
        K_Sb, K_T (float, optional): Coefficients de 6.4 (tableaux 6.10 et 6.11). Default to 1.
        K_Zb (float, optional): Coefficient de dimensions en flexion de la section d'origine (tableau
            6.13, B.3.5). Default to 1.
        support_lateral_aux_appuis, pannes_ou_tirants, rive_comprimee_maintenue,
            entretoises_ou_entremises, rive_tendue_maintenue (bool, optional): Supports latéraux de
            6.5.3.2.3 (voir art_6_5_3.rapport_hauteur_largeur_maximal()). Default to False.
        moment_du_aux_charges_specifiees (float | None, optional): Moment dû aux charges spécifiées
            dues à la gravité (non pondérées, B.7), kN·m. Pas de symbole dans la norme. Default to None.
        source_resistances (str, optional): Tableau des résistances prévues, pour la note de calcul.
            Default to "Tableaux 6.4 à 6.9".

    Returns:
        Resultat: Trace du calcul. M_r en N·mm ; vérification de B.7 en kN·m.

    Raises:
        ValueError: Si aucune face n'est exposée, si la section effective disparaît, si la note du
            tableau B.2 s'applique (section effective de moins de 70 mm entre des faces parallèles
            exposées) ou si d/b de la section effective dépasse le rapport maximal de 6.5.3.2 (K_L
            selon 7.5.6.4, à venir).
    """
    if nombre_de_faces_exposees_selon_la_largeur == 0 and nombre_de_faces_exposees_selon_la_hauteur == 0:
        raise ValueError("Aucune face exposée au feu : la section n'est pas réduite (B.6.1).")
    produit = B3.BOIS_ET_PLATELAGE  # chapitre 6 : bois de sciage (tableaux B.1 et B.2)
    r = Resultat(NORME, "B.6.3", "Résistance au feu : moment de flexion de la section effective", "poutre")
    for donnee in (
        Donnee("b", "Largeur de la section initiale", b, "mm", "dimension"),
        Donnee("d", "Hauteur de la section initiale", d, "mm", "dimension"),
        Donnee("f_b", "Résistance prévue en flexion", f_b, "MPa", "contrainte", source_resistances),
        Donnee("t", "Durée d'exposition au feu", t, "min"),
        # Nombres de faces exposées : pas de symbole dans la norme
        Donnee("", "Faces latérales exposées", nombre_de_faces_exposees_selon_la_largeur),
        Donnee("", "Faces exposées (dessus et dessous)", nombre_de_faces_exposees_selon_la_hauteur),
        Donnee("K_{Sb}", "Coefficient de conditions d'utilisation (flexion)", K_Sb, source="Tableau 6.10"),
        Donnee("K_T", "Coefficient de traitement", K_T, source="Tableau 6.11"),
        Donnee("K_{Zb}", "Coefficient de dimensions (section d'origine)", K_Zb, source="Tableau 6.13, B.3.5"),
    ):
        r.ajouter_donnee(donnee)

    largeur, hauteur = _ajouter_la_section_effective(
        r, produit, b, d, t, nombre_de_faces_exposees_selon_la_largeur, nombre_de_faces_exposees_selon_la_hauteur
    )

    # B.3 : coefficients du calcul de la résistance au feu
    k_fi = B3.K_fi(produit)
    resistance_moyenne = r.ajouter_etape(Etape(
        "B.3.9", "Résistance prévue en flexion multipliée par K_fi (tableau B.1)", "",
        r"f_b \, K_{fi}", rf"{cs(f_b)} \times {cs(k_fi)}", resistance_prevue_moyenne(f_b, k_fi),
        "MPa", "contrainte",
    ))
    k_d, k_h, phi = B3.K_D(), B3.K_H(), B3.phi()
    f_b_corrige = r.ajouter_etape(Etape(
        "6.5.3.1, B.3.3, B.3.4", "Résistance corrigée en flexion (K_D durée courte, K_H = 1.0)", "F_b",
        r"F_b = f_b \, K_{fi} \, (K_D \, K_H \, K_{Sb} \, K_T)",
        rf"{cs(resistance_moyenne)} \times ({cs(k_d)} \times {cs(k_h)} \times {cs(K_Sb)} \times {cs(K_T)})",
        art_6_5_3.F_b(resistance_moyenne, k_d, k_h, K_Sb, K_T), "MPa", "contrainte",
    ))

    # 6.5.3 avec la section effective (B.6.2 et B.3.6)
    module = r.ajouter_etape(Etape(
        "6.5.3.1, B.6.2", "Module de section de la section effective", "S",
        r"S = \frac{b \, d^2}{6} \text{ (section effective)}",
        rf"\frac{{{cs(largeur)} \times {cs(hauteur)}^2}}{{6}}",
        art_6_5_3.S(largeur, hauteur), "mm³",
    ))
    rapport_maximal = art_6_5_3.rapport_hauteur_largeur_maximal(
        support_lateral_aux_appuis, pannes_ou_tirants, rive_comprimee_maintenue,
        entretoises_ou_entremises, rive_tendue_maintenue,
    )
    k_l = r.ajouter_etape(Etape(
        "6.5.3.2, B.3.6", "Coefficient de stabilité latérale (section effective)", "K_L",
        rf"K_L = 1 \text{{ si }} \frac{{d}}{{b}} \leq {rapport_maximal:g} \text{{ (section effective)}}",
        rf"\frac{{{cs(hauteur)}}}{{{cs(largeur)}}} = {cs(hauteur / largeur)} \leq {rapport_maximal:g}",
        art_6_5_3.K_L(largeur, hauteur, rapport_maximal),
    ))
    m_r = r.ajouter_etape(Etape(
        "6.5.3.1, B.3.2", "Résistance au moment de flexion de la section effective", "M_r",
        r"M_r = \phi \, F_b \, S \, K_{Zb} \, K_L \text{, } \phi = 1.0",
        rf"{cs(phi)} \times {cs(f_b_corrige)} \times {cs(module)} \times {cs(K_Zb)} \times {cs(k_l)}",
        art_6_5_3.M_r(f_b_corrige, module, K_Zb, k_l, phi), "N·mm",
    ))

    # B.3.6 vise les supports latéraux **intermédiaires** (pannes, platelage, entretoises...), ceux des
    # cas b) à e) de 6.5.3.2.3 ; le support aux appuis (cas a) n'est pas intermédiaire.
    supports_intermediaires = (
        pannes_ou_tirants or rive_comprimee_maintenue or entretoises_ou_entremises or rive_tendue_maintenue
    )
    if supports_intermediaires:
        r.ajouter_note(
            "B.3.6 : les éléments offrant un support latéral intermédiaire ne peuvent être pris en "
            "considération que s'ils ont au moins le même degré de résistance au feu que la poutre."
        )
    if moment_du_aux_charges_specifiees is not None:
        r.verification = B7.verifier_degre_de_resistance_au_feu(
            moment_du_aux_charges_specifiees, m_r / 1e6, "M_r", "kN·m", "moment"
        )
        r.ajouter_note(
            "B.7 : le degré de résistance au feu est attribué si la résistance de la section effective est "
            "supérieure au moment dû aux charges spécifiées (non pondérées) dues à la gravité ; à égalité, "
            "il n'est pas attribué."
        )
    return r


@enregistrer(EDITION, "B.6.3", "Résistance au feu : cisaillement", identifiant="B.6.3-cisaillement")
def verifier_cisaillement_au_feu(
    b: float,
    d: float,
    f_v: float,
    t: float,
    nombre_de_faces_exposees_selon_la_largeur: int,
    nombre_de_faces_exposees_selon_la_hauteur: int,
    K_Sv: float = 1,
    K_T: float = 1,
    K_Zv: float = 1,
    effort_tranchant_du_aux_charges_specifiees: float | None = None,
    source_resistances: str = "Tableaux 6.4 à 6.9",
) -> Resultat:
    """
    B.6.3 Résistance au cisaillement de la section effective d'une poutre en bois de sciage exposée au
    feu et B.7 si l'effort tranchant dû aux charges spécifiées est donné.

    Équations de 6.5.4.3 avec :
    - phi = 1,0 (B.3.2), K_D de durée courte = 1,15 (B.3.3), K_H = 1,0 (B.3.4), K_fi = 1,5 (tableau B.1,
      bois de sciage) multiplié à f_v (B.3.1) ;
    - K_Zv selon la section **d'origine** (B.3.5) : reçu en entrée, calculé par l'appelant avec b et d ;
    - A_n selon la section **effective** (B.6.2), sans entaille : la carbonisation dans une entaille ou un
      perçage n'est pas calculée. La fissuration à l'entaille (6.5.4.4) n'est donc pas couverte ici.
    Élément d'un seul pli : les éléments composés peuvent ne pas être visés par l'annexe B (B.1.5).

    Args:
        b (float): Largeur de la section initiale, mm.
        d (float): Hauteur de la section initiale, mm.
        f_v (float): Résistance prévue en cisaillement, MPa (tableaux 6.4 à 6.9).
        t (float): Durée d'exposition au feu, min.
        nombre_de_faces_exposees_selon_la_largeur (int): Faces latérales exposées : 0, 1 ou 2.
        nombre_de_faces_exposees_selon_la_hauteur (int): Faces exposées parmi le dessus et le dessous :
            0, 1 ou 2.
        K_Sv, K_T (float, optional): Coefficients de 6.4 (tableaux 6.10 et 6.11). Default to 1.
        K_Zv (float, optional): Coefficient de dimensions de la section d'origine (tableau 6.13,
            B.3.5). Default to 1.
        effort_tranchant_du_aux_charges_specifiees (float | None, optional): Effort tranchant dû aux
            charges spécifiées dues à la gravité (non pondérées, B.7), kN. Pas de symbole dans la norme.
            Default to None.
        source_resistances (str, optional): Tableau des résistances prévues, pour la note de calcul.
            Default to "Tableaux 6.4 à 6.9".

    Returns:
        Resultat: Trace du calcul. V_r en N ; vérification de B.7 en kN.

    Raises:
        ValueError: Si aucune face n'est exposée, si la section effective disparaît, si la note du
            tableau B.2 s'applique (section effective de moins de 70 mm entre des faces parallèles
            exposées).
    """
    if nombre_de_faces_exposees_selon_la_largeur == 0 and nombre_de_faces_exposees_selon_la_hauteur == 0:
        raise ValueError("Aucune face exposée au feu : la section n'est pas réduite (B.6.1).")
    produit = B3.BOIS_ET_PLATELAGE  # chapitre 6 : bois de sciage (tableaux B.1 et B.2)
    r = Resultat(NORME, "B.6.3", "Résistance au feu : cisaillement de la section effective", "poutre")
    for donnee in (
        Donnee("b", "Largeur de la section initiale", b, "mm", "dimension"),
        Donnee("d", "Hauteur de la section initiale", d, "mm", "dimension"),
        Donnee("f_v", "Résistance prévue en cisaillement", f_v, "MPa", "contrainte", source_resistances),
        Donnee("t", "Durée d'exposition au feu", t, "min"),
        # Nombres de faces exposées : pas de symbole dans la norme
        Donnee("", "Faces latérales exposées", nombre_de_faces_exposees_selon_la_largeur),
        Donnee("", "Faces exposées (dessus et dessous)", nombre_de_faces_exposees_selon_la_hauteur),
        Donnee("K_{Sv}", "Coefficient de conditions d'utilisation (cisaillement)", K_Sv, source="Tableau 6.10"),
        Donnee("K_T", "Coefficient de traitement", K_T, source="Tableau 6.11"),
        Donnee("K_{Zv}", "Coefficient de dimensions (section d'origine)", K_Zv, source="Tableau 6.13, B.3.5"),
    ):
        r.ajouter_donnee(donnee)

    largeur, hauteur = _ajouter_la_section_effective(
        r, produit, b, d, t, nombre_de_faces_exposees_selon_la_largeur, nombre_de_faces_exposees_selon_la_hauteur
    )
    aire = r.ajouter_etape(Etape(
        "6.5.4.3, B.6.2", "Aire nette de la section effective", "A_n",
        r"A_n = b \, d \text{ (section effective)}", rf"{cs(largeur)} \times {cs(hauteur)}",
        largeur * hauteur, "mm²", "aire",
    ))

    # B.3 : coefficients du calcul de la résistance au feu
    k_fi = B3.K_fi(produit)
    resistance_moyenne = r.ajouter_etape(Etape(
        "B.3.9", "Résistance prévue en cisaillement multipliée par K_fi (tableau B.1)", "",
        r"f_v \, K_{fi}", rf"{cs(f_v)} \times {cs(k_fi)}", resistance_prevue_moyenne(f_v, k_fi),
        "MPa", "contrainte",
    ))
    k_d, k_h, phi = B3.K_D(), B3.K_H(), B3.phi()
    resistance_corrigee = r.ajouter_etape(Etape(
        "6.5.4.3, B.3.3, B.3.4", "Résistance corrigée en cisaillement (K_D durée courte, K_H = 1.0)", "F_v",
        r"F_v = f_v \, K_{fi} \, (K_D \, K_H \, K_{Sv} \, K_T)",
        rf"{cs(resistance_moyenne)} \times ({cs(k_d)} \times {cs(k_h)} \times {cs(K_Sv)} \times {cs(K_T)})",
        art_6_5_4.F_v(resistance_moyenne, k_d, k_h, K_Sv, K_T), "MPa", "contrainte",
    ))
    resistance = r.ajouter_etape(Etape(
        "6.5.4.3, B.3.2", "Résistance de la section effective", "V_r",
        r"V_r = \phi \, F_v \, \frac{2 \, A_n}{3} \, K_{Zv} \text{, } \phi = 1.0",
        rf"{cs(phi)} \times {cs(resistance_corrigee)} \times \frac{{2 \times {cs(aire)}}}{{3}} \times {cs(K_Zv)}",
        art_6_5_4.V_r(resistance_corrigee, aire, K_Zv, phi), "N",
    ))

    r.ajouter_note(
        "A_n est l'aire de la section effective, sans entaille ni perçage (B.6.2, 5.3.8). Le cisaillement "
        "par fissuration à une entaille (6.5.4.4) n'est pas vérifié au feu."
    )
    if effort_tranchant_du_aux_charges_specifiees is not None:
        r.verification = B7.verifier_degre_de_resistance_au_feu(
            effort_tranchant_du_aux_charges_specifiees, resistance / 1000, "V_r", "kN", "force"
        )
        r.ajouter_note(
            "B.7 : le degré de résistance au feu est attribué si la résistance de la section effective est "
            "supérieure à l'effort tranchant dû aux charges spécifiées (non pondérées) dues à la gravité ; à "
            "égalité, il n'est pas attribué."
        )
    return r


@enregistrer(EDITION, "B.6.3", "Résistance au feu : compression parallèle au fil", identifiant="B.6.3-compression")
def verifier_compression_au_feu(
    b: float,
    d: float,
    L: float,
    L_selon_b: float,
    L_selon_d: float,
    f_c: float,
    E: float,
    t: float,
    nombre_de_faces_exposees_selon_la_largeur: int,
    nombre_de_faces_exposees_selon_la_hauteur: int,
    K_e_selon_b: float = 1,
    K_e_selon_d: float = 1,
    K_Sc: float = 1,
    K_T: float = 1,
    K_SE: float = 1,
    compression_due_aux_charges_specifiees: float | None = None,
    source_resistances: str = "Tableaux 6.4 à 6.9",
    source_K_e_selon_b: str = "Tableau A.4",
    source_K_e_selon_d: str = "Tableau A.4",
) -> Resultat:
    """
    B.6.3 Résistance à la compression parallèle au fil de la section effective d'un élément simple en
    bois de sciage exposé au feu, selon les deux axes et B.7 si la compression due aux charges
    spécifiées est donnée.

    Équations de 6.5.5.2 avec :
    - phi = 1,0 (B.3.2), K_D de durée courte = 1,15 (B.3.3), K_H = 1,0 (B.3.4), K_fi = 1,5 (tableau B.1,
      bois de sciage) multiplié à f_c (B.3.1). F_c comprend donc K_fi, aussi dans K_C ;
    - K_Zc selon la section **d'origine** (B.3.5) : calculé ici avec b, d et L ;
    - A, C_C et K_C selon la section **effective** (B.6.2, B.3.7 et B.3.8) ;
    - **E, le module moyen prévu**, à la place de E_05 dans K_C (B.3.8 : « le module d'élasticité moyen
      prévu (voir l'article B.6.4) »). K_SE et K_T restent dans K_C : décision de Gabriel (issue #30,
      23 déc. 2026), seul E_05 est remplacé.
    La limite C_C <= 50 (6.5.5.2.2) s'applique à la section effective, puisque B.3.7 définit C_C avec elle.
    Élément d'un seul pli : les éléments composés peuvent ne pas être visés par l'annexe B (B.1.5).

    Args:
        b (float): Largeur de la section initiale, mm.
        d (float): Hauteur de la section initiale, mm.
        L (float): Longueur de l'élément, mm (pour K_Zc).
        L_selon_b (float): Entraxe des appuis latéraux pour le flambage selon b, mm (6.5.5.1). Les appuis
            intermédiaires ne comptent que s'ils ont au moins le même degré de résistance au feu que le
            poteau (B.3.7, en note).
        L_selon_d (float): Entraxe des appuis latéraux pour le flambage selon d, mm.
        f_c (float): Résistance prévue en compression parallèle au fil, MPa (tableaux 6.4 à 6.9).
        E (float): Module d'élasticité moyen prévu, MPa (tableaux 6.4 à 6.9) ; pas E_05.
        t (float): Durée d'exposition au feu, min.
        nombre_de_faces_exposees_selon_la_largeur (int): Faces qui bornent b exposées : 0, 1 ou 2.
        nombre_de_faces_exposees_selon_la_hauteur (int): Faces qui bornent d exposées : 0, 1 ou 2.
        K_e_selon_b, K_e_selon_d (float, optional): K_e de 6.5.5.1 selon chaque axe. Default to 1.
        K_Sc, K_T, K_SE (float, optional): Coefficients de 6.4 (tableaux 6.10 et 6.11). Default to 1.
        compression_due_aux_charges_specifiees (float | None, optional): Compression due aux charges
            spécifiées dues à la gravité (non pondérées, B.7), kN. Pas de symbole dans la norme.
            Default to None.
        source_resistances (str, optional): Tableau des résistances prévues, pour la note de calcul.
            Default to "Tableaux 6.4 à 6.9".
        source_K_e_selon_b, source_K_e_selon_d (str, optional): Source de K_e, pour la note de calcul.
            Default to "Tableau A.4".

    Returns:
        Resultat: Trace du calcul. P_r en N ; vérification de B.7 en kN.

    Raises:
        ValueError: Si aucune face n'est exposée, si la section effective disparaît, si la note du
            tableau B.2 s'applique (section effective de moins de 70 mm entre des faces parallèles
            exposées) ou si C_C de la section effective dépasse 50 (6.5.5.2.2).
    """
    if nombre_de_faces_exposees_selon_la_largeur == 0 and nombre_de_faces_exposees_selon_la_hauteur == 0:
        raise ValueError("Aucune face exposée au feu : la section n'est pas réduite (B.6.1).")
    produit = B3.BOIS_ET_PLATELAGE  # chapitre 6 : bois de sciage (tableaux B.1 et B.2)
    r = Resultat(NORME, "B.6.3", "Résistance au feu : compression parallèle au fil de la section effective", "colonne")
    for donnee in (
        Donnee("b", "Largeur de la section initiale", b, "mm", "dimension"),
        Donnee("d", "Hauteur de la section initiale", d, "mm", "dimension"),
        Donnee("L", "Longueur de l'élément", L, "mm", "longueur"),
        Donnee("L_{(b)}", "Entraxe des appuis latéraux, flambage selon b", L_selon_b, "mm", "longueur"),
        Donnee("L_{(d)}", "Entraxe des appuis latéraux, flambage selon d", L_selon_d, "mm", "longueur"),
        Donnee("K_{e(b)}", "Coefficient de longueur effective", K_e_selon_b, source=source_K_e_selon_b),
        Donnee("K_{e(d)}", "Coefficient de longueur effective", K_e_selon_d, source=source_K_e_selon_d),
        Donnee("f_c", "Résistance prévue en compression parallèle au fil", f_c, "MPa", "contrainte",
               source_resistances),
        Donnee("E", "Module d'élasticité moyen prévu", E, "MPa", "contrainte", f"{source_resistances}, B.6.4"),
        Donnee("t", "Durée d'exposition au feu", t, "min"),
        # Nombres de faces exposées : pas de symbole dans la norme
        Donnee("", "Faces exposées qui bornent la largeur b", nombre_de_faces_exposees_selon_la_largeur),
        Donnee("", "Faces exposées qui bornent la hauteur d", nombre_de_faces_exposees_selon_la_hauteur),
        Donnee("K_{Sc}", "Coefficient de conditions d'utilisation (compression)", K_Sc, source="Tableau 6.10"),
        Donnee("K_T", "Coefficient de traitement", K_T, source="Tableau 6.11"),
        Donnee("K_{SE}", "Coefficient de conditions d'utilisation (module d'élasticité)", K_SE,
               source="Tableau 6.10"),
    ):
        r.ajouter_donnee(donnee)

    largeur, hauteur = _ajouter_la_section_effective(
        r, produit, b, d, t, nombre_de_faces_exposees_selon_la_largeur, nombre_de_faces_exposees_selon_la_hauteur
    )
    aire = r.ajouter_etape(Etape(
        "6.5.5.2.4, B.6.2", "Aire de la section effective", "A",
        r"A = b \, d \text{ (section effective)}", rf"{cs(largeur)} \times {cs(hauteur)}",
        largeur * hauteur, "mm²", "aire",  # aire : affichée aussi en po²
    ))

    # B.3 : coefficients du calcul de la résistance au feu
    k_fi = B3.K_fi(produit)
    resistance_moyenne = r.ajouter_etape(Etape(
        "B.3.9", "Résistance prévue en compression multipliée par K_fi (tableau B.1)", "",
        r"f_c \, K_{fi}", rf"{cs(f_c)} \times {cs(k_fi)}", resistance_prevue_moyenne(f_c, k_fi),
        "MPa", "contrainte",
    ))
    k_d, k_h, phi = B3.K_D(), B3.K_H(), B3.phi()
    f_c_corrige = r.ajouter_etape(Etape(
        "6.5.5.2.4, B.3.3, B.3.4", "Résistance corrigée en compression (K_D durée courte, K_H = 1.0)", "F_c",
        r"F_c = f_c \, K_{fi} \, (K_D \, K_H \, K_{Sc} \, K_T)",
        rf"{cs(resistance_moyenne)} \times ({cs(k_d)} \times {cs(k_h)} \times {cs(K_Sc)} \times {cs(K_T)})",
        art_6_5_5.F_c(resistance_moyenne, k_d, k_h, K_Sc, K_T), "MPa", "contrainte",
    ))

    # 6.5.5.2.1 : P_r vérifiée selon les deux axes
    resistances = []
    for axe, dimension_d_origine, dimension_reduite, K_e, L_appuis in (
        ("b", b, largeur, K_e_selon_b, L_selon_b), ("d", d, hauteur, K_e_selon_d, L_selon_d)
    ):
        l_e = r.ajouter_etape(Etape(
            "6.5.5.1", f"Longueur effective, flambage selon {axe}", f"L_{{e({axe})}}",
            rf"L_{{e({axe})}} = K_{{e({axe})}} \, L_{{({axe})}}", rf"{cs(K_e)} \times {cs(L_appuis)}",
            art_6_5_5.L_e(K_e, L_appuis), "mm", "longueur",
        ))
        c_c = r.ajouter_etape(Etape(
            "6.5.5.2.2, B.3.7", f"Élancement de la section effective, flambage selon {axe}", f"C_{{C({axe})}}",
            rf"C_{{C({axe})}} = L_{{e({axe})}} / {axe} \leq 50 \text{{ (section effective)}}",
            rf"{cs(l_e)} / {cs(dimension_reduite)}", art_6_5_5.C_C(l_e, dimension_reduite),
        ))
        k_zc = r.ajouter_etape(Etape(
            "6.5.5.2.4, B.3.5", f"Coefficient de dimensions (section d'origine), flambage selon {axe}",
            f"K_{{Zc({axe})}}",
            rf"K_{{Zc({axe})}} = 6.3 \, ({axe} \, L)^{{-0.13}} \leq 1.3 \text{{ (section initiale)}}",
            rf"6.3 \times ({cs(dimension_d_origine)} \times {cs(L)})^{{-0.13}}",
            art_6_5_5.K_Zc(dimension_d_origine, L),
        ))
        k_c = r.ajouter_etape(Etape(
            "6.5.5.2.5, B.3.8, B.6.4", f"Coefficient d'élancement (E moyen), flambage selon {axe}",
            f"K_{{C({axe})}}",
            rf"K_{{C({axe})}} = \left[1 + \frac{{F_c \, K_{{Zc({axe})}} \, C_{{C({axe})}}^3}}"
            r"{35 \, E \, K_{SE} \, K_T}\right]^{-1}",
            rf"\left[1 + \frac{{{cs(f_c_corrige)} \times {cs(k_zc)} \times {cs(c_c)}^3}}"
            rf"{{35 \times {cs(E)} \times {cs(K_SE)} \times {cs(K_T)}}}\right]^{{-1}}",
            # B.3.8 et B.6.4 : E moyen prévu passé à la place de E_05
            art_6_5_5.K_C(f_c_corrige, k_zc, c_c, E, K_SE, K_T),
        ))
        resistances.append(r.ajouter_etape(Etape(
            "6.5.5.2.4, B.3.2", f"Résistance de la section effective, flambage selon {axe}", f"P_{{r({axe})}}",
            rf"P_{{r({axe})}} = \phi \, F_c \, A \, K_{{Zc({axe})}} \, K_{{C({axe})}} \text{{, }} \phi = 1.0",
            rf"{cs(phi)} \times {cs(f_c_corrige)} \times {cs(aire)} \times {cs(k_zc)} \times {cs(k_c)}",
            art_6_5_5.P_r(f_c_corrige, aire, k_zc, k_c, phi), "N",
        )))
    p_r = r.ajouter_etape(Etape(
        "6.5.5.2.1", "Résistance de la section effective (plus petite des deux)", "P_r",
        r"P_r = \min(P_{r(b)} \, ; \, P_{r(d)})",
        rf"\min({cs(resistances[0])} \, ; \, {cs(resistances[1])})", min(resistances), "N",
    ))

    r.ajouter_note(
        "B.3.8 et B.6.4 : K_C utilise le module d'élasticité moyen prévu E, à la place de E_05 ; K_SE et K_T "
        "restent appliqués (6.5.5.2.5)."
    )
    if min(L_selon_b, L_selon_d) < L:
        # Un entraxe plus court que l'élément suppose au moins un appui latéral intermédiaire
        r.ajouter_note(
            "B.3.7 : les éléments offrant un support latéral intermédiaire ne peuvent être pris en "
            "considération que s'ils ont au moins le même degré de résistance au feu que le poteau."
        )
    _noter_l_excentricite(
        r, b, d, largeur, hauteur,
        nombre_de_faces_exposees_selon_la_largeur, nombre_de_faces_exposees_selon_la_hauteur,
    )
    if compression_due_aux_charges_specifiees is not None:
        r.verification = B7.verifier_degre_de_resistance_au_feu(
            compression_due_aux_charges_specifiees, p_r / 1000, "P_r", "kN", "force"
        )
        r.ajouter_note(
            "B.7 : le degré de résistance au feu est attribué si la résistance de la section effective est "
            "supérieure à la compression due aux charges spécifiées (non pondérées) dues à la gravité ; à "
            "égalité, il n'est pas attribué."
        )
    return r


@enregistrer(EDITION, "B.6.3", "Résistance au feu : traction parallèle au fil", identifiant="B.6.3-traction")
def verifier_traction_au_feu(
    b: float,
    d: float,
    f_t: float,
    t: float,
    nombre_de_faces_exposees_selon_la_largeur: int,
    nombre_de_faces_exposees_selon_la_hauteur: int,
    K_St: float = 1,
    K_T: float = 1,
    K_Zt: float = 1,
    traction_due_aux_charges_specifiees: float | None = None,
    source_resistances: str = "Tableaux 6.4 à 6.9",
    categorie: str = "",
) -> Resultat:
    """
    B.6.3 Résistance à la traction parallèle au fil de la section effective d'un élément en bois de sciage
    exposé au feu et B.7 si la traction due aux charges spécifiées est donnée.

    Équations de 6.5.8 avec :
    - phi = 1,0 (B.3.2), K_D de durée courte = 1,15 (B.3.3), K_H = 1,0 (B.3.4), K_fi = 1,5 (tableau B.1,
      bois de sciage) multiplié à f_t (B.3.1) ;
    - K_Zt selon la section **d'origine** (B.3.5) : reçu en entrée, calculé par l'appelant avec b et d ;
    - A_n selon la section **effective** (B.6.2), sans perçage ni entaille : la carbonisation dans un trou
      n'est pas calculée. L'assemblage aux extrémités n'est pas vérifié au feu.
    Élément d'un seul pli : les éléments composés peuvent ne pas être visés par l'annexe B (B.1.5).

    Args:
        b (float): Largeur de la section initiale, mm.
        d (float): Hauteur de la section initiale, mm.
        f_t (float): Résistance prévue en traction parallèle au fil, MPa (tableaux 6.4 à 6.9).
        t (float): Durée d'exposition au feu, min.
        nombre_de_faces_exposees_selon_la_largeur (int): Faces latérales exposées : 0, 1 ou 2.
        nombre_de_faces_exposees_selon_la_hauteur (int): Faces exposées parmi le dessus et le dessous :
            0, 1 ou 2.
        K_St, K_T (float, optional): Coefficients de 6.4 (tableaux 6.10 et 6.11). Default to 1.
        K_Zt (float, optional): Coefficient de dimensions de la section d'origine (tableau 6.13,
            B.3.5). Default to 1.
        traction_due_aux_charges_specifiees (float | None, optional): Traction due aux charges spécifiées
            dues à la gravité (non pondérées, B.7), kN. Pas de symbole dans la norme. Default to None.
        source_resistances (str, optional): Tableau des résistances prévues, pour la note de calcul.
            Default to "Tableaux 6.4 à 6.9".
        categorie (str, optional): Code de la catégorie (voir art_6_2_materiaux). Sert seulement à
            refuser le MSR de moins de 64 mm de hauteur (tableau 6.8). Default to "" (non précisée).

    Returns:
        Resultat: Trace du calcul. T_r en N ; vérification de B.7 en kN.

    Raises:
        ValueError: Si aucune face n'est exposée, si la section effective disparaît, si la note du
            tableau B.2 s'applique (section effective de moins de 70 mm entre des faces parallèles
            exposées) ou si la pièce est en MSR de moins de 64 mm de hauteur (tableau 6.8).
    """
    if nombre_de_faces_exposees_selon_la_largeur == 0 and nombre_de_faces_exposees_selon_la_hauteur == 0:
        raise ValueError("Aucune face exposée au feu : la section n'est pas réduite (B.6.1).")
    # f_t vient de la section d'origine : la limite du tableau 6.8 la vise aussi, pas la section effective
    art_6_5_8.verifier_hauteur_msr_en_traction(categorie, max(b, d))
    produit = B3.BOIS_ET_PLATELAGE  # chapitre 6 : bois de sciage (tableaux B.1 et B.2)
    r = Resultat(NORME, "B.6.3", "Résistance au feu : traction parallèle au fil de la section effective", "traction")
    for donnee in (
        Donnee("b", "Largeur de la section initiale", b, "mm", "dimension"),
        Donnee("d", "Hauteur de la section initiale", d, "mm", "dimension"),
        Donnee("f_t", "Résistance prévue en traction parallèle au fil", f_t, "MPa", "contrainte", source_resistances),
        Donnee("t", "Durée d'exposition au feu", t, "min"),
        # Nombres de faces exposées : pas de symbole dans la norme
        Donnee("", "Faces latérales exposées", nombre_de_faces_exposees_selon_la_largeur),
        Donnee("", "Faces exposées (dessus et dessous)", nombre_de_faces_exposees_selon_la_hauteur),
        Donnee("K_{St}", "Coefficient de conditions d'utilisation (traction)", K_St, source="Tableau 6.10"),
        Donnee("K_T", "Coefficient de traitement", K_T, source="Tableau 6.11"),
        Donnee("K_{Zt}", "Coefficient de dimensions (section d'origine)", K_Zt, source="Tableau 6.13, B.3.5"),
    ):
        r.ajouter_donnee(donnee)

    largeur, hauteur = _ajouter_la_section_effective(
        r, produit, b, d, t, nombre_de_faces_exposees_selon_la_largeur, nombre_de_faces_exposees_selon_la_hauteur
    )
    aire = r.ajouter_etape(Etape(
        "6.5.8, B.6.2", "Aire nette de la section effective", "A_n",
        r"A_n = b \, d \text{ (section effective)}", rf"{cs(largeur)} \times {cs(hauteur)}",
        largeur * hauteur, "mm²", "aire",
    ))

    # B.3 : coefficients du calcul de la résistance au feu
    k_fi = B3.K_fi(produit)
    resistance_moyenne = r.ajouter_etape(Etape(
        "B.3.9", "Résistance prévue en traction multipliée par K_fi (tableau B.1)", "",
        r"f_t \, K_{fi}", rf"{cs(f_t)} \times {cs(k_fi)}", resistance_prevue_moyenne(f_t, k_fi),
        "MPa", "contrainte",
    ))
    k_d, k_h, phi = B3.K_D(), B3.K_H(), B3.phi()
    resistance_corrigee = r.ajouter_etape(Etape(
        "6.5.8, B.3.3, B.3.4", "Résistance corrigée en traction (K_D durée courte, K_H = 1.0)", "F_t",
        r"F_t = f_t \, K_{fi} \, (K_D \, K_H \, K_{St} \, K_T)",
        rf"{cs(resistance_moyenne)} \times ({cs(k_d)} \times {cs(k_h)} \times {cs(K_St)} \times {cs(K_T)})",
        art_6_5_8.F_t(resistance_moyenne, k_d, k_h, K_St, K_T), "MPa", "contrainte",
    ))
    resistance = r.ajouter_etape(Etape(
        "6.5.8, B.3.2", "Résistance de la section effective", "T_r",
        r"T_r = \phi \, F_t \, A_n \, K_{Zt} \text{, } \phi = 1.0",
        rf"{cs(phi)} \times {cs(resistance_corrigee)} \times {cs(aire)} \times {cs(K_Zt)}",
        art_6_5_8.T_r(resistance_corrigee, aire, K_Zt, phi), "N",
    ))

    r.ajouter_note(
        "A_n est l'aire de la section effective, sans perçage ni entaille (B.6.2, 5.3.8). La résistance au feu "
        "de l'assemblage aux extrémités n'est pas vérifiée."
    )
    _noter_l_excentricite(
        r, b, d, largeur, hauteur,
        nombre_de_faces_exposees_selon_la_largeur, nombre_de_faces_exposees_selon_la_hauteur,
    )
    if traction_due_aux_charges_specifiees is not None:
        r.verification = B7.verifier_degre_de_resistance_au_feu(
            traction_due_aux_charges_specifiees, resistance / 1000, "T_r", "kN", "force"
        )
        r.ajouter_note(
            "B.7 : le degré de résistance au feu est attribué si la résistance de la section effective est "
            "supérieure à la traction due aux charges spécifiées (non pondérées) dues à la gravité ; à "
            "égalité, il n'est pas attribué."
        )
    return r
