"""
CSA O86:19 - 6.5.9 Résistance à la flexion et à la charge axiale combinées (p. 74 et 75).

« Les éléments sollicités à la fois en flexion et à des charges axiales de compression ou de traction
doivent être calculés de manière à satisfaire l'équation d'interaction appropriée suivante : »

    (P_f / P_r)² + (M_f / M_r) [1 / (1 - P_f / P_E)] <= 1        (compression)

ou

    T_f / T_r + M_f / M_r <= 1                                   (traction)

où
    P_f = charge axiale pondérée en compression
    P_r = résistance pondérée à la compression parallèle au fil calculée selon l'article 6.5.5
    M_f = moment de flexion pondéré
    M_r = résistance pondérée au moment de flexion calculée selon l'article 6.5.3
    P_E = charge critique (de flambage) d'Euler dans le plan du moment appliqué
        = π² E_05 K_SE K_T I / L_e²
          où
          E_05 = module d'élasticité pour le calcul des éléments en compression, MPa
          I    = moment d'inertie dans le plan du moment appliqué, mm⁴
          L_e  = longueur effective dans le plan du moment appliqué, mm
               = K_e L (K_e : coefficient de longueur effective précisé à l'article A.6.5.5.1)
    T_f = charge axiale pondérée en traction
    T_r = résistance pondérée à la traction parallèle au fil calculée selon l'article 6.5.8

Texte anglais (version anglaise, p. 69 et 70) : « Members subject to combined bending and compressive
or tensile axial loads shall be designed to satisfy the following appropriate interaction equation
[...] P_E = Euler buckling load in the plane of the applied moment [...] ».

Note de 6.5.9 : « L'article A.6.5.9 présente une équation d'interaction plus détaillée pour la flexion
et la compression combinées. » (annexe informative : voir art_A_6_5_9_flexion_et_compression_combinees.py)

Décisions de l'utilisateur (issue #124, 30 novembre 2026) appliquées dans les vérifications :
    1. K_T dans P_E : K_T du module d'élasticité (tableau 6.11), puisqu'il y multiplie E_05 (rigidité).
       Différent de K_C (6.5.5.2.5), qui garde le K_T des « autres propriétés ».
    2. Plan du moment au choix : axe fort (moment dans le plan de d) ou axe faible (plan de b). I et L_e
       suivent ce plan.
    3. P_r = la plus petite des résistances des deux axes (6.5.5.2.1), peu importe le plan du moment
       (conservateur). La vérification la reçoit déjà calculée par 6.5.5.
    4. P_f >= P_E : vérification non conforme, sans ratio, avec le message « l'élément flambe dans le plan
       du moment » (pas un refus du calcul).
    5. M_r (6.5.3) et T_r (6.5.8) viennent des vérifications de ces articles (onglets existants).
    6. Élément composé fléchi selon l'axe faible : P_E suit la méthode de 6.5.5.4 (section pleine réduite
       selon l'assemblage, ou somme des plis seuls ; la plus grande des deux).
"""

import math

from moteur.commun.nombres import cs
from moteur.commun.registre import enregistrer
from moteur.commun.resultat import Donnee, Etape, Resultat, Verification
from moteur.normes.csa_o86_19 import NORME
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances.art_6_5_5_resistance_a_la_compression_parallele_au_fil import (  # noqa: E501
    ASSEMBLAGES,
    L_e,
    P_r_element_compose,
    coefficient_de_reduction,
    exigences_de_l_assemblage,
    resistance_combinee_des_pieces_individuelles,
    resistance_reduite,
    verifier_les_plis,
)

EDITION = "csa_o86_19"

# Plan du moment appliqué (décision 2 de l'issue #124). Le moment « selon l'axe fort » fléchit la pièce
# dans le plan de d (la flexion habituelle d'une poutre) ; « selon l'axe faible », dans le plan de b.
AXE_FORT = "fort"
AXE_FAIBLE = "faible"
# Dimension de la section dans le plan du moment, pour chaque axe : elle donne le nom de l'axe de
# flambage entre parenthèses (CLAUDE.md, ex. L_e(d)), comme en 6.5.5.
DIMENSION_DANS_LE_PLAN = {AXE_FORT: "d", AXE_FAIBLE: "b"}
MOTIF_P_F_ATTEINT_P_E = "P_f ≥ P_E : l'élément flambe dans le plan du moment (6.5.9)"


# FONCTIONS SIMPLES (dans l'ordre de la norme : équation en compression, P_E, équation en traction)
def equation_d_interaction_en_compression(P_f: float, P_r: float, M_f: float, M_r: float, P_E: float) -> float:
    """
    6.5.9 Équation d'interaction, flexion et compression combinées (p. 74).

    (P_f / P_r)² + (M_f / M_r) [1 / (1 - P_f / P_E)] <= 1

    Retourne le membre de gauche de l'équation : l'élément est conforme si la valeur est <= 1.
    Le terme 1 / (1 - P_f / P_E) amplifie le moment pour tenir compte de la flèche latérale
    (effet P-delta) : il tend vers l'infini quand P_f s'approche de P_E.

    Args:
        P_f (float): Charge axiale pondérée en compression, N.
        P_r (float): Résistance pondérée à la compression parallèle au fil (6.5.5), N.
        M_f (float): Moment de flexion pondéré, N·mm.
        M_r (float): Résistance pondérée au moment de flexion (6.5.3), N·mm.
        P_E (float): Charge critique (de flambage) d'Euler dans le plan du moment appliqué, N
            (voir P_E()).

    Returns:
        float: Valeur du membre de gauche, sans unité (conforme si <= 1).

    Raises:
        ValueError: Si P_f ou M_f est négative, si P_r, M_r ou P_E n'est pas positive, ou si
            P_f >= P_E.
    """
    # Calculs de base : valeurs positives seulement (CLAUDE.md). Une charge nulle est permise
    # (ex. P_f = 0 N : flexion seule ; M_f = 0 N·mm : compression seule).
    if P_f < 0 or M_f < 0:
        raise ValueError("P_f et M_f ne doivent pas être négatives (6.5.9).")
    # Les résistances et P_E sont aux dénominateurs : elles doivent être positives
    if P_r <= 0 or M_r <= 0 or P_E <= 0:
        raise ValueError("P_r, M_r et P_E doivent être positives (6.5.9).")
    # Si P_f >= P_E, 1 - P_f / P_E est nul ou négatif : l'équation n'a plus de sens (division par
    # zéro ou amplification négative, qui rendrait le résultat faussement favorable). L'élément
    # flambe avant même d'atteindre P_f : on refuse le calcul au lieu de retourner une valeur.
    if P_f >= P_E:
        raise ValueError("P_f doit être inférieure à P_E, sinon l'élément flambe (6.5.9).")

    terme_de_compression = (P_f / P_r) ** 2
    coefficient_d_amplification_du_moment = 1 / (1 - P_f / P_E)
    terme_de_flexion = (M_f / M_r) * coefficient_d_amplification_du_moment
    return terme_de_compression + terme_de_flexion


def P_E(E_05: float, K_SE: float, K_T: float, I: float, L_e: float) -> float:
    """
    6.5.9 Charge critique (de flambage) d'Euler dans le plan du moment appliqué, P_E (p. 74).

    P_E = π² E_05 K_SE K_T I / L_e²

    L_e est reçu en chiffre (L_e = K_e L, voir L_e() de 6.5.5.1 ; K_e : article A.6.5.5.1).

    Args:
        E_05 (float): Module d'élasticité pour le calcul des éléments en compression, MPa.
        K_SE (float): Coefficient de conditions d'utilisation relatif au module d'élasticité.
        K_T (float): Coefficient de traitement (tableau 6.11).
        I (float): Moment d'inertie dans le plan du moment appliqué, mm⁴.
        L_e (float): Longueur effective dans le plan du moment appliqué, mm.

    Returns:
        float: P_E, N (MPa x mm⁴ / mm² = N/mm² x mm² = N).

    Raises:
        ValueError: Si une valeur n'est pas positive.
    """
    # Toutes les grandeurs sont des propriétés physiques positives ; L_e est au dénominateur
    if E_05 <= 0 or K_SE <= 0 or K_T <= 0 or I <= 0 or L_e <= 0:
        raise ValueError("E_05, K_SE, K_T, I et L_e doivent être positifs (6.5.9).")

    return math.pi**2 * E_05 * K_SE * K_T * I / L_e**2


def I(b: float, d: float, axe: str) -> float:
    """
    6.5.9 Moment d'inertie dans le plan du moment appliqué, I, d'une section rectangulaire pleine (6.5.1).

    Axe fort (moment dans le plan de d) : I = b d³ / 12.
    Axe faible (moment dans le plan de b) : I = d b³ / 12.

    Pour un élément composé fléchi selon l'axe faible, P_E suit la méthode de 6.5.5.4 (voir
    verifier_flexion_et_compression()) : cette fonction sert alors à la section pleine et à un pli seul.

    Args:
        b (float): Largeur de la section, mm (largeur totale, ou largeur d'un pli).
        d (float): Hauteur de la section, mm.
        axe (str): AXE_FORT ou AXE_FAIBLE.

    Returns:
        float: I, mm⁴.

    Raises:
        ValueError: Si b ou d n'est pas positif, ou si l'axe est inconnu.
    """
    if b <= 0 or d <= 0:
        raise ValueError("b et d doivent être positifs (6.5.9).")
    if axe == AXE_FORT:
        return b * d**3 / 12
    if axe == AXE_FAIBLE:
        return d * b**3 / 12
    raise ValueError(f"Axe du moment inconnu : {axe!r} (« {AXE_FORT} » ou « {AXE_FAIBLE} »).")


def equation_d_interaction_en_traction(T_f: float, T_r: float, M_f: float, M_r: float) -> float:
    """
    6.5.9 Équation d'interaction, flexion et traction combinées (p. 74).

    T_f / T_r + M_f / M_r <= 1

    Retourne le membre de gauche de l'équation : l'élément est conforme si la valeur est <= 1.

    Args:
        T_f (float): Charge axiale pondérée en traction, N.
        T_r (float): Résistance pondérée à la traction parallèle au fil (6.5.8), N.
        M_f (float): Moment de flexion pondéré, N·mm.
        M_r (float): Résistance pondérée au moment de flexion (6.5.3), N·mm.

    Returns:
        float: Valeur du membre de gauche, sans unité (conforme si <= 1).

    Raises:
        ValueError: Si T_f ou M_f est négative, ou si T_r ou M_r n'est pas positive.
    """
    # Calculs de base : valeurs positives seulement (CLAUDE.md) ; une charge nulle est permise
    if T_f < 0 or M_f < 0:
        raise ValueError("T_f et M_f ne doivent pas être négatives (6.5.9).")
    # Les résistances sont aux dénominateurs : elles doivent être positives
    if T_r <= 0 or M_r <= 0:
        raise ValueError("T_r et M_r doivent être positives (6.5.9).")

    return T_f / T_r + M_f / M_r


# VÉRIFICATIONS
def _donnees_de_la_flexion(r: Resultat, M_f: float, M_r: float) -> None:
    """Données communes : moment pondéré M_f (kN·m) et résistance M_r de 6.5.3 (N·mm, affichée en kN·m)."""
    r.ajouter_donnee(Donnee("M_f", "Moment de flexion pondéré", M_f, "kN·m", "moment"))
    r.ajouter_donnee(Donnee("M_r", "Résistance pondérée au moment de flexion", M_r / 1e6, "kN·m", "moment",
                            "6.5.3"))


def verification_P_f_atteint_P_E(P_f: float, P_E: float) -> Verification:
    """
    6.5.9 P_f >= P_E : l'élément flambe dans le plan du moment (décision 4 de l'issue #124).

    Non conforme, sans ratio : le terme 1 / (1 - P_f / P_E) serait infini ou négatif. La vérification
    montre P_f et P_E ; le motif remplace le ratio dans le message.

    Args:
        P_f (float): Charge axiale pondérée en compression, kN.
        P_E (float): Charge critique d'Euler dans le plan du moment, N.

    Returns:
        Verification: État limite dépassé, ratio infini, avec le motif.
    """
    return Verification(
        article="6.5.9", symbole_charge="P_f", charge=P_f, symbole_resistance="P_E", resistance=P_E / 1000,
        ratio=math.inf, respecte=False, unite="kN", grandeur="force", motif=MOTIF_P_F_ATTEINT_P_E,
    )


def ajouter_les_donnees_et_P_E(
    r: Resultat,
    b: float,
    d: float,
    axe: str,
    L: float,
    K_e: float,
    E_05: float,
    P_f: float,
    P_r: float,
    M_f: float,
    M_r: float,
    K_SE: float = 1,
    K_T: float = 1,
    plis: int = 1,
    source_E_05: str = "Tableaux 6.4 à 6.9",
    source_K_e: str = "Tableau A.4",
    assemblage: str | None = None,
) -> float:
    """
    6.5.9 Données de la flexion et de la compression combinées, puis P_E dans le plan du moment.

    Partie commune à 6.5.9 et à A.6.5.9 (même P_E, mêmes données) : ajoute les données et les étapes
    L_e, I et P_E à la trace. Les paramètres sont ceux de verifier_flexion_et_compression().

    Élément composé (2 plis ou plus) fléchi selon l'axe faible : P_E suit la méthode de 6.5.5.4 (décision
    de l'utilisateur, issue #124), comme P_r(b) en compression : la plus grande entre la P_E de la section
    pleine réduite (60, 75 ou 80 % selon l'assemblage) et la somme des P_E des plis seuls. Les exigences
    d'assemblage sont ajoutées en notes (Datum ne les vérifie pas, issue #32).

    Returns:
        float: P_E, N.

    Raises:
        ValueError: Si l'axe est inconnu ou si une valeur est invalide.
    """
    dimension = DIMENSION_DANS_LE_PLAN.get(axe)
    if dimension is None:
        raise ValueError(f"Axe du moment inconnu : {axe!r} (« {AXE_FORT} » ou « {AXE_FAIBLE} »).")
    for donnee in (
        Donnee("b", "Largeur de l'élément", b, "mm", "dimension"),
        Donnee("d", "Hauteur de l'élément", d, "mm", "dimension"),
        Donnee("", "Nombre de plis", plis),  # pas de symbole dans la norme
        Donnee("", "Plan du moment appliqué", f"axe {axe} (plan de {dimension})"),
        Donnee(f"L_{{({dimension})}}", f"Entraxe des appuis latéraux, flambage selon {dimension}", L, "mm",
               "longueur"),
        Donnee(f"K_{{e({dimension})}}", "Coefficient de longueur effective", K_e, source=source_K_e),
        Donnee("E_{05}", "Module d'élasticité pour les éléments en compression", E_05, "MPa", "contrainte",
               source_E_05),
        Donnee("K_{SE}", "Coefficient de conditions d'utilisation (module d'élasticité)", K_SE,
               source="Tableau 6.10"),
        Donnee("K_T", "Coefficient de traitement (module d'élasticité)", K_T, source="Tableau 6.11"),
        Donnee("P_f", "Charge axiale pondérée en compression", P_f, "kN", "force"),
        Donnee("P_r", "Résistance pondérée à la compression parallèle au fil", P_r / 1000, "kN", "force",
               "6.5.5"),
    ):
        r.ajouter_donnee(donnee)
    _donnees_de_la_flexion(r, M_f, M_r)

    # P_E dans le plan du moment appliqué : L_e = K_e L (6.5.5.1), puis I et P_E
    l_e = r.ajouter_etape(Etape(
        "6.5.5.1", f"Longueur effective dans le plan du moment, flambage selon {dimension}",
        f"L_{{e({dimension})}}", rf"L_{{e({dimension})}} = K_{{e({dimension})}} \, L_{{({dimension})}}",
        rf"{cs(K_e)} \times {cs(L)}", L_e(K_e, L), "mm", "longueur",
    ))
    formule_de_P_E = (
        r"P_E = \frac{\pi^2 \, E_{05} \, K_{SE} \, K_T \, I}" + rf"{{L_{{e({dimension})}}^2}}"
    )

    def substitution_de_P_E(i: float) -> str:
        return rf"\frac{{\pi^2 \times {cs(E_05)} \times {cs(K_SE)} \times {cs(K_T)} \times {cs(i)}}}{{{cs(l_e)}^2}}"

    # Section pleine (pièce simple, ou élément composé selon l'axe fort)
    if axe == AXE_FORT:
        formule_de_I, substitution_de_I = r"I = \frac{b \, d^3}{12}", rf"\frac{{{cs(b)} \times {cs(d)}^3}}{{12}}"
    else:
        formule_de_I, substitution_de_I = r"I = \frac{d \, b^3}{12}", rf"\frac{{{cs(d)} \times {cs(b)}^3}}{{12}}"
    i = r.ajouter_etape(Etape(
        "6.5.9", "Moment d'inertie dans le plan du moment appliqué (section pleine)", "I", formule_de_I,
        substitution_de_I, I(b, d, axe), "mm⁴",
    ))
    p_e_section_pleine = r.ajouter_etape(Etape(
        "6.5.9", "Charge critique (de flambage) d'Euler dans le plan du moment appliqué", "P_E",
        formule_de_P_E, substitution_de_P_E(i), P_E(E_05, K_SE, K_T, i, l_e), "N",
    ))
    # Pièce simple, ou élément composé selon l'axe fort : P_E de la section pleine. Selon l'axe fort, le
    # coefficient de réduction est omis, comme en compression (6.5.5.4.6 : « peuvent être omis pour le
    # flambage dans la direction de l'axe principal des pièces »).
    if plis == 1 or axe == AXE_FORT:
        return p_e_section_pleine

    # Élément composé selon l'axe faible (flambage selon b) : méthode de 6.5.5.4 (décision de
    # l'utilisateur, issue #124, 30 novembre 2026), comme P_r(b) dans l'onglet Compression :
    #   - section pleine réduite à 60, 75 ou 80 % selon l'assemblage (6.5.5.4.2 à 6.5.5.4.4) ;
    #   - ou somme des plis seuls ;
    #   - la plus grande des deux (6.5.5.4.1 ; décision de la PR #114 : valeur la plus permissive).
    verifier_les_plis(plis, b / plis)  # 2 à 5 plis d'au moins 38 mm (6.5.5.4.1), sinon refus
    coefficient = coefficient_de_reduction(assemblage)
    p_e_reduite = r.ajouter_etape(Etape(
        ASSEMBLAGES[assemblage][0],
        f"Charge critique d'Euler de la section pleine, réduite ({coefficient * 100:g} %, "
        "élément composé)", "",
        rf"{coefficient:g} \, P_E", rf"{coefficient:g} \times {cs(p_e_section_pleine)}",
        resistance_reduite(coefficient, p_e_section_pleine), "N",
    ))
    largeur_d_un_pli = b / plis  # pas de symbole dans la norme
    i_d_un_pli = r.ajouter_etape(Etape(
        "6.5.9", "Moment d'inertie d'un pli (élément individuel) dans le plan du moment", "",
        r"\frac{d \, (b / \text{nombre de plis})^3}{12}",
        rf"\frac{{{cs(d)} \times ({cs(b)} / {plis})^3}}{{12}}", I(largeur_d_un_pli, d, axe), "mm⁴",
    ))
    p_e_d_un_pli = P_E(E_05, K_SE, K_T, i_d_un_pli, l_e)
    p_e_des_plis = r.ajouter_etape(Etape(
        "6.5.5.4.1", "Charge critique d'Euler, somme des plis (éléments individuels)", "",
        r"(\text{nombre de plis}) \, \frac{\pi^2 \, E_{05} \, K_{SE} \, K_T \, I_{\text{pli}}}"
        + rf"{{L_{{e({dimension})}}^2}}",
        rf"{plis} \times " + substitution_de_P_E(i_d_un_pli),
        resistance_combinee_des_pieces_individuelles(plis, p_e_d_un_pli), "N",
    ))
    p_e = r.ajouter_etape(Etape(
        "6.5.5.4.1", "Charge critique d'Euler de l'élément composé (plus grande des deux)", "P_E",
        r"P_E = \max(\text{section pleine réduite} \, ; \, \text{somme des plis})",
        rf"\max({cs(p_e_reduite)} \, ; \, {cs(p_e_des_plis)})",
        P_r_element_compose(p_e_reduite, p_e_des_plis), "N",
    ))
    # Datum ne vérifie pas l'assemblage (issue #32) : exigences de la norme en notes
    for note in exigences_de_l_assemblage(assemblage, largeur_d_un_pli, d):
        r.ajouter_note(note)
    return p_e


def verification_de_l_equation_d_interaction(valeur: float) -> Verification:
    """
    6.5.9 Vérification d'une équation d'interaction : le membre de gauche ne doit pas dépasser 1.

    Le ratio est le membre de gauche lui-même (« ≤ 1 ») : 1.00 exactement est conforme. La « charge » de
    la vérification est ce membre de gauche ; la « résistance » est la limite 1 (sans unité).

    Args:
        valeur (float): Membre de gauche de l'équation d'interaction, sans unité.

    Returns:
        Verification: Ratio et état (respecté ou dépassé).
    """
    return Verification(
        article="6.5.9", symbole_charge="", charge=valeur, symbole_resistance="", resistance=1.0,
        ratio=valeur, respecte=valeur <= 1,
    )


@enregistrer(EDITION, "6.5.9", "Flexion et compression combinées", identifiant="6.5.9-compression")
def verifier_flexion_et_compression(
    b: float,
    d: float,
    axe: str,
    L: float,
    K_e: float,
    E_05: float,
    P_f: float,
    P_r: float,
    M_f: float,
    M_r: float,
    K_SE: float = 1,
    K_T: float = 1,
    plis: int = 1,
    source_E_05: str = "Tableaux 6.4 à 6.9",
    source_K_e: str = "Tableau A.4",
    assemblage: str | None = None,
) -> Resultat:
    """
    6.5.9 Flexion et compression combinées : (P_f / P_r)² + (M_f / M_r) [1 / (1 - P_f / P_E)] <= 1.

    Les résistances viennent des vérifications de leurs articles (décisions 3 et 5 de l'issue #124) :
    P_r de 6.5.5 (déjà la plus petite des deux axes) et M_r de 6.5.3. Seule P_E est calculée ici, dans le
    plan du moment choisi (décision 2), avec le K_T du module d'élasticité (décision 1).

    Args:
        b (float): Largeur de l'élément, mm (largeur totale d'un élément composé, issue #95).
        d (float): Hauteur de l'élément, mm.
        axe (str): Plan du moment appliqué : AXE_FORT (plan de d) ou AXE_FAIBLE (plan de b).
        L (float): L de 6.5.5.1 dans le plan du moment : entraxe des appuis latéraux qui empêchent le
            flambage dans ce plan, mm (le même que l'onglet Compression, L_(d) ou L_(b)).
        K_e (float): Coefficient de longueur effective dans le plan du moment (A.6.5.5.1).
        E_05 (float): Module d'élasticité pour le calcul des éléments en compression, MPa.
        P_f (float): Charge axiale pondérée en compression, kN.
        P_r (float): Résistance pondérée à la compression parallèle au fil (6.5.5), N.
        M_f (float): Moment de flexion pondéré, kN·m.
        M_r (float): Résistance pondérée au moment de flexion (6.5.3), N·mm.
        K_SE (float, optional): Coefficient de conditions d'utilisation, module d'élasticité (tableau
            6.10). Default to 1.
        K_T (float, optional): Coefficient de traitement du module d'élasticité (tableau 6.11, décision 1
            de l'issue #124). Default to 1.
        plis (int, optional): Nombre de plis (pas de symbole dans la norme). Default to 1.
        source_E_05 (str, optional): Tableau de E_05, pour la note de calcul. Default to
            "Tableaux 6.4 à 6.9".
        source_K_e (str, optional): Source de K_e : « Tableau A.4 » ou « Entré par l'utilisateur ».
            Default to "Tableau A.4".
        assemblage (str | None, optional): Élément composé (2 plis ou plus) : CLOUS, BOULONS ou
            ANNEAUX_FENDUS de 6.5.5.4 (exigé selon l'axe faible, voir ajouter_les_donnees_et_P_E()).
            Default to None (pièce simple).

    Returns:
        Resultat: Trace du calcul. P_E en N ; vérification sans unité (membre de gauche comparé à 1),
            ou non conforme avec un motif si P_f >= P_E (décision 4).

    Raises:
        ValueError: Si une valeur est invalide (charge négative, résistance nulle, axe inconnu…).
    """
    if P_f < 0 or M_f < 0:
        raise ValueError("P_f et M_f ne doivent pas être négatives (6.5.9).")
    r = Resultat(NORME, "6.5.9", "Flexion et compression combinées", "colonne")
    p_e = ajouter_les_donnees_et_P_E(r, b, d, axe, L, K_e, E_05, P_f, P_r, M_f, M_r, K_SE, K_T, plis,
                                     source_E_05, source_K_e, assemblage)

    # Décision 4 : P_f >= P_E, l'élément flambe dans le plan du moment (voir verification_P_f_atteint_P_E())
    if P_f * 1000 >= p_e:  # P_f en kN, P_E en N
        r.verification = verification_P_f_atteint_P_E(P_f, p_e)
        return r

    # Toutes les grandeurs en N et N·mm dans l'équation (P_f en kN x 1000 ; M_f en kN·m x 1 000 000)
    valeur = r.ajouter_etape(Etape(
        "6.5.9", "Équation d'interaction, flexion et compression combinées", "",
        r"\left(\frac{P_f}{P_r}\right)^2 + \frac{M_f}{M_r} \left[\frac{1}{1 - P_f / P_E}\right] \leq 1",
        rf"\left(\frac{{{cs(P_f * 1000)}}}{{{cs(P_r)}}}\right)^2 + \frac{{{cs(M_f * 1e6)}}}{{{cs(M_r)}}} "
        rf"\left[\frac{{1}}{{1 - {cs(P_f * 1000)} / {cs(p_e)}}}\right]",
        equation_d_interaction_en_compression(P_f * 1000, P_r, M_f * 1e6, M_r, p_e),
    ))
    r.verification = verification_de_l_equation_d_interaction(valeur)
    return r


@enregistrer(EDITION, "6.5.9", "Flexion et traction combinées", identifiant="6.5.9-traction")
def verifier_flexion_et_traction(T_f: float, T_r: float, M_f: float, M_r: float) -> Resultat:
    """
    6.5.9 Flexion et traction combinées : T_f / T_r + M_f / M_r <= 1.

    T_r vient de 6.5.8 et M_r de 6.5.3 (décision 5 de l'issue #124).

    Args:
        T_f (float): Charge axiale pondérée en traction, kN.
        T_r (float): Résistance pondérée à la traction parallèle au fil (6.5.8), N.
        M_f (float): Moment de flexion pondéré, kN·m.
        M_r (float): Résistance pondérée au moment de flexion (6.5.3), N·mm.

    Returns:
        Resultat: Trace du calcul ; vérification sans unité (membre de gauche comparé à 1).

    Raises:
        ValueError: Si une charge est négative ou une résistance n'est pas positive.
    """
    r = Resultat(NORME, "6.5.9", "Flexion et traction combinées", "traction")
    r.ajouter_donnee(Donnee("T_f", "Charge axiale pondérée en traction", T_f, "kN", "force"))
    r.ajouter_donnee(Donnee("T_r", "Résistance pondérée à la traction parallèle au fil", T_r / 1000, "kN",
                            "force", "6.5.8"))
    _donnees_de_la_flexion(r, M_f, M_r)
    valeur = r.ajouter_etape(Etape(
        "6.5.9", "Équation d'interaction, flexion et traction combinées", "",
        r"\frac{T_f}{T_r} + \frac{M_f}{M_r} \leq 1",
        rf"\frac{{{cs(T_f * 1000)}}}{{{cs(T_r)}}} + \frac{{{cs(M_f * 1e6)}}}{{{cs(M_r)}}}",
        equation_d_interaction_en_traction(T_f * 1000, T_r, M_f * 1e6, M_r),
    ))
    r.verification = verification_de_l_equation_d_interaction(valeur)
    return r
