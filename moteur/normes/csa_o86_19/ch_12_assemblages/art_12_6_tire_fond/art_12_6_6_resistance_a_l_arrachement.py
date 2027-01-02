"""
CSA O86:19 - 12.6.6 Résistance à l'arrachement des tire-fond (p. 216).

    12.6.6.1 Généralités : P_rw = phi Y_w L_t n_F J_E, phi = 0,6, Y_w = y_w (K_D K_SF K_T),
             y_w = 59 d_F^0,82 G^1,77 J_X
    12.6.6.2 Résistance à la traction du tire-fond : « à la section nette ne doit pas être dépassée » ;
             f_u >= 410 MPa. La norme ne donne pas de formule : L_t est donc toujours limitée à la profondeur
             maximale de 12.6.3.2, qui dispense de cette vérification.
    12.2.2.4.3 Rondelles pour les attaches soumises à une charge axiale (p. 177) : appui de la rondelle sur un élément
             latéral en bois et épaisseur de la rondelle.

Fonctions simples, puis la vérification avec trace, à la fin (verifier_resistance_a_l_arrachement()).

y_w et Y_w ont les mêmes formules qu'en 12.11.4.2 (vis à bois, p. 265 et 266) : elles sont importées. K_SF n'est
**pas** celui des vis à bois : voir K_SF_a_l_arrachement(). J_E est
propre aux tire-fond : l'arrachement en bout est permis (0,75), alors qu'il est interdit pour les vis (12.11.4.4).

Symboles : L_t = profondeur de pénétration de la partie filetée de la tige dans l'élément principal (12.6.3) ;
J_E = coefficient relatif aux tire-fond dans le bois de bout.
"""

import math
from dataclasses import dataclass

from moteur.commun.nombres import cs
from moteur.commun.registre import enregistrer
from moteur.commun.resultat import Donnee, Etape, Resultat
from moteur.commun.unites import dimension_sans_arrondi_au_mm
from moteur.normes.csa_o86_19 import NORME
from moteur.normes.csa_o86_19.ch_5_conception_generale.art_5_1_calculs_aux_etats_limites import (
    verifier_etat_limite_ultime,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_3_resistances_prevues_et_modules_d_elasticite import (
    resistances_prevues,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_4_coefficients_de_correction import (
    COMPRESSION_PERPENDICULAIRE,
    K_S,
    K_T,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances.art_6_5_6_resistance_a_la_compression_perpendiculaire_au_fil import (  # noqa: E501
    F_cp,
    Q_r,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_2_exigences_generales import (
    DETAIL_C,
    K_SF_boulons_goujons_et_tire_fond,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_11_vis_a_bois.art_12_11_4_resistance_a_l_arrachement import (
    J_x,  # 0,9 pour le bois lamellé-croisé, 1,0 sinon : mêmes valeurs que J_X de 12.6.6.1
    Y_w as _Y_w_12_11_4_2,
    y_w,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_4_boulons_et_goujons.art_12_4_3_disposition_des_boulons_et_des_goujons import (  # noqa: E501
    ESPACEMENT_MAXIMAL_DES_FILES_EXTERIEURES,  # 125 mm : même limite en 12.6.2.4 (p. 211)
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_6_tire_fond import (
    art_12_6_2_disposition_des_tire_fond_dans_les_assemblages as art_12_6_2,
    art_12_6_3_profondeur_de_penetration_des_tire_fond as art_12_6_3,
    art_12_6_5_resistance_laterale as art_12_6_5,
)

EDITION = "csa_o86_19"

PHI = 0.6  # 12.6.6.1 (p. 216)
F_U_MINIMALE = 410.0  # MPa, 12.6.6.2 (p. 216) : résistance à la traction prescrite minimale du tire-fond

# 12.6.6.1 (p. 216) : position des tire-fond et J_E
BOIS_DE_BOUT = "Bois de bout"
RIVE_DU_CLT = "Rive d'un panneau en bois lamellé-croisé"
AUTRES_CAS = "Tous les autres cas"
_J_E = {BOIS_DE_BOUT: 0.75, RIVE_DU_CLT: 0.67, AUTRES_CAS: 1.00}

__all__ = [
    "AUTRES_CAS", "BOIS_DE_BOUT", "ElementLateralEnBois", "F_U_MINIMALE", "J_E", "J_x",
    "K_SF_a_l_arrachement", "PHI", "P_rw", "PlaqueDAcier", "RIVE_DU_CLT", "Rondelle", "Y_w",
    "epaisseur_minimale_de_la_rondelle", "surface_d_appui_de_la_rondelle", "symbole_de_la_resistance",
    "verifier_resistance_a_l_arrachement", "y_w",
]


def J_E(position: str = AUTRES_CAS) -> float:
    """
    12.6.6.1 Coefficient relatif aux tire-fond dans le bois de bout, J_E (p. 216).

    0,75 pour le bois de bout ; 0,67 pour la rive d'un panneau en bois lamellé-croisé ; 1,00 pour tous les
    autres cas. Note : « L'utilisation des tire-fond dans le bois de bout devrait être évitée. »

    Args:
        position (str, optional): BOIS_DE_BOUT, RIVE_DU_CLT ou AUTRES_CAS. Default to AUTRES_CAS.

    Returns:
        float: J_E.

    Raises:
        ValueError: Si la position est inconnue.
    """
    if position not in _J_E:
        raise ValueError(f"12.6.6.1 : position des tire-fond inconnue ({position!r}).")
    return _J_E[position]


def K_SF_a_l_arrachement(detail_d_assemblage: str, position: str = AUTRES_CAS,
                         bois_vert_a_la_fabrication: bool = False, milieu_humide: bool = False) -> float:
    """
    12.6.6.1 K_SF d'un tire-fond à l'arrachement : tableau 12.1 (p. 174 et 175), selon le **détail réel** (A, B ou C).

    Le tableau 12.1 a une seule série de lignes pour les tire-fond (« Boulons, goujons, goujons forcés, tire-fond »).
    La ligne « Charges d'arrachement » est celle des clous et des vis à bois : pour du bois vert en milieu humide, elle
    donne 0,40 au lieu de 0,27 (non conservateur). Décision de Gabriel (1er janv. 2027, issue #61) : le détail A, B
    ou C est celui de l'assemblage, comme pour la charge latérale. Le manuel CWC 2021 prend aussi le même
    coefficient pour les deux charges (vol. 1, p. 493, 494 et 497).

    Ligne du tableau : l'arrachement tire le long du tire-fond. Dans la face, c'est perpendiculaire au fil (90°) ;
    dans le bois de bout, parallèle au fil (0°).

    Args:
        detail_d_assemblage (str): DETAIL_A, DETAIL_B ou DETAIL_C (légende du tableau 12.1).
        position (str, optional): AUTRES_CAS (tire-fond dans la face) ou BOIS_DE_BOUT. Default to AUTRES_CAS.
        bois_vert_a_la_fabrication (bool, optional): Teneur en humidité de plus de 19 % à la fabrication.
            Default to False.
        milieu_humide (bool, optional): Assemblage utilisé en milieu humide. Default to False.

    Returns:
        float: K_SF.

    Raises:
        ValueError: Si le détail ou la position est inconnu, ou pour la rive d'un panneau en bois lamellé-croisé : ses
            couches ont des fils croisés, donc ni 0° ni 90° (non couvert).
    """
    if position not in (AUTRES_CAS, BOIS_DE_BOUT):
        raise ValueError(f"12.6.6.1 : K_SF à l'arrachement non couvert pour cette position ({position!r}).")
    theta = 0 if position == BOIS_DE_BOUT else 90
    return K_SF_boulons_goujons_et_tire_fond(detail_d_assemblage, theta, bois_vert_a_la_fabrication, milieu_humide)


def Y_w(y_w: float, K_D: float = 1, K_SF: float = 1, K_T: float = 1) -> float:
    """
    12.6.6.1 Résistance à l'arrachement par millimètre de pénétration, corrigée, Y_w (p. 216).

    Y_w = y_w (K_D K_SF K_T)

    K_SF vient de K_SF_a_l_arrachement(), selon le détail réel de l'assemblage.

    Args:
        y_w (float): Résistance prévue par millimètre de pénétration, N/mm (fonction y_w()).
        K_D (float, optional): Coefficient de durée d'application de la charge (12.2.1.7.1). Default to 1.
        K_SF (float, optional): Coefficient de conditions d'utilisation, K_SF_a_l_arrachement(). Default to 1.
        K_T (float, optional): Coefficient de traitement (12.2.1.7.3). Default to 1.

    Returns:
        float: Y_w, N/mm.
    """
    return _Y_w_12_11_4_2(y_w, K_D=K_D, K_T=K_T, K_SF=K_SF)


def P_rw(Y_w: float, L_t: float, n_F: int, J_E: float = 1) -> float:
    """
    12.6.6.1 Résistance pondérée à l'arrachement, P_rw (p. 216).

    P_rw = phi Y_w L_t n_F J_E, phi = 0,6

    Args:
        Y_w (float): Résistance à l'arrachement par millimètre de pénétration, N/mm (fonction Y_w()).
        L_t (float): Profondeur de pénétration de la partie filetée dans l'élément principal, mm, limitée à la
            profondeur maximale de 12.6.3.2 si la traction du tire-fond n'est pas vérifiée (12.6.6.2).
        n_F (int): Nombre d'attaches dans l'assemblage.
        J_E (float, optional): Coefficient de bois de bout (fonction J_E()). Default to 1.

    Returns:
        float: P_rw, N.

    Raises:
        ValueError: Si une valeur est nulle ou négative.
    """
    for nom, valeur in {"Y_w": Y_w, "L_t": L_t, "n_F": n_F, "J_E": J_E}.items():
        if not valeur > 0:
            raise ValueError(f"12.6.6 : {nom} doit être plus grand que 0 (valeur reçue : {valeur:g}).")
    return PHI * Y_w * L_t * n_F * J_E


# --- 12.2.2.4.3 Rondelles pour les attaches soumises à une charge axiale (p. 177)

@dataclass(frozen=True)
class Rondelle:
    """
    Rondelle **en acier** sous la tête du tire-fond.

    Args:
        dimension_exterieure (float): Diamètre d'une rondelle ronde ou côté d'une plaquette carrée, mm.
        epaisseur (float): Épaisseur, mm.
        carree (bool, optional): True pour une plaquette carrée. Default to False (ronde).
    """

    dimension_exterieure: float
    epaisseur: float
    carree: bool = False


def epaisseur_minimale_de_la_rondelle(dimension_exterieure: float) -> float:
    """
    12.2.2.4.3 Épaisseur minimale d'une rondelle en acier sous une charge axiale (p. 177).

    « Si les rondelles utilisées sont en acier, leur épaisseur ne doit pas être inférieure au dixième de leur diamètre
    ou de leur côté le plus long. »

    Args:
        dimension_exterieure (float): Diamètre ou côté le plus long, mm.

    Returns:
        float: Épaisseur minimale, mm.
    """
    return dimension_exterieure / 10


def surface_d_appui_de_la_rondelle(rondelle: Rondelle, d_F: float) -> float:
    """
    12.2.2.4.3 Surface d'appui d'une rondelle sur le bois, mm² : aire de la rondelle moins le trou du tire-fond.

    Le trou de dégagement dans le bois a le diamètre d_F (12.6.2.5 a), p. 211) : il n'y a pas de bois à cet endroit.

    Args:
        rondelle (Rondelle): Dimensions de la rondelle, mm.
        d_F (float): Diamètre nominal du tire-fond, mm.

    Returns:
        float: Surface d'appui d'une rondelle, mm².

    Raises:
        ValueError: Si la rondelle n'est pas plus large que le tire-fond.
    """
    if not rondelle.dimension_exterieure > d_F:
        raise ValueError("12.2.2.4.3 : la rondelle doit être plus large que le tire-fond.")
    aire_brute = rondelle.dimension_exterieure**2 * (1 if rondelle.carree else math.pi / 4)
    return aire_brute - math.pi / 4 * d_F**2


# Tableau 12.4 (p. 181 et 182), plaquettes en acier : d_F (mm) -> (dimension extérieure d_o, épaisseur t), mm
_PLAQUETTES_DU_TABLEAU_12_4 = {12.7: (65, 5), 15.875: (70, 6), 19.05: (75, 6)}


def rondelle_courante(d_F: float) -> Rondelle:
    """
    Rondelle proposée par Datum : plaquette en acier du tableau 12.4 (p. 181 et 182), assez épaisse pour 12.2.2.4.3.

    Les plaquettes du tableau sont plus minces que le dixième de leur dimension (ex. 65 x 5 mm) : 12.2.2.4.3 les refuse
    sous une charge axiale (Gabriel, 2 janv. 2027, issue #61). L'épaisseur proposée est donc la plus grande des deux. Le
    tableau commence à 12,7 mm : rien n'est proposé pour un tire-fond plus petit, car la rondelle de 65 mm donnerait une
    surface d'appui, donc une résistance, bien plus grande que celle de sa vraie rondelle (non conservateur).

    Args:
        d_F (float): Diamètre nominal du tire-fond, mm.

    Returns:
        Rondelle: Rondelle ronde.

    Raises:
        ValueError: Si d_F est plus petit que 1/2 po (12,7 mm) ou plus grand que 3/4 po (19,05 mm).
    """
    if d_F < min(_PLAQUETTES_DU_TABLEAU_12_4) - 1e-9:
        raise ValueError(f"12.2.2.4.1 : aucune rondelle proposée pour un tire-fond de {d_F:g} mm (tableau 12.4 : 12.7 mm "
                         "et plus).")
    for diametre, (dimension, epaisseur) in _PLAQUETTES_DU_TABLEAU_12_4.items():
        if d_F <= diametre + 1e-9:
            return Rondelle(dimension, max(epaisseur, epaisseur_minimale_de_la_rondelle(dimension)))
    raise ValueError(f"12.2.2.4.1 : aucune rondelle proposée pour un tire-fond de {d_F:g} mm.")


# Groupe d'essences (tableau 6.4) -> essence de 12.6.3.2
ESSENCES_DE_12_6_3_2 = {
    "df": art_12_6_3.SAPIN_DE_DOUGLAS_MELEZE,
    "hf": art_12_6_3.PRUCHE_SAPIN,
    "spf": art_12_6_3.EPINETTE_PIN_SAPIN,
    "ns": art_12_6_3.ESSENCES_NORDIQUES,
}

NOTE_SANS_INTERACTION = (
    "Charge latérale et arrachement en même temps : 12.6 ne donne pas d'équation d'interaction pour les tire-fond. "
    "Chaque charge est vérifiée séparément."
)


# --- Vérification avec trace

@dataclass(frozen=True)
class PlaqueDAcier:
    """
    Élément latéral (côté tête) en acier. La plaque elle-même n'est pas vérifiée (12.6.4.2).

    Args:
        epaisseur (float): Épaisseur, mm.
    """

    epaisseur: float


@dataclass(frozen=True)
class ElementLateralEnBois:
    """
    Élément latéral (côté tête) en bois de sciage.

    Args:
        epaisseur (float): Dimension parallèle aux tire-fond, mm.
        hauteur (float): Dimension perpendiculaire au fil et aux tire-fond, mm.
        f_cp (float): Résistance prévue en compression perpendiculaire au fil, MPa (tableaux 6.4 à 6.9), pour l'appui
            de la rondelle.
        fil_perpendiculaire_aux_files (bool, optional): True si son fil est perpendiculaire aux files de tire-fond (ex.
            pièce posée en travers de l'élément principal) : sa section est alors coupée par les tire-fond d'une même
            file. Default to False (fil parallèle aux files).
        K_T (float, optional): Coefficient de traitement de f_cp (tableau 6.11, autres propriétés). Default to 1.
        source_f_cp (str, optional): Source de f_cp pour la note. Default to "Tableaux 6.4 à 6.9".
    """

    epaisseur: float
    hauteur: float
    f_cp: float
    fil_perpendiculaire_aux_files: bool = False
    K_T: float = 1.0
    source_f_cp: str = "Tableaux 6.4 à 6.9"


def element_lateral_en_bois_de_sciage(epaisseur: float, hauteur: float, essence: str, milieu_humide: bool = False,
                                      traite: bool = False, incise: bool = False) -> ElementLateralEnBois:
    """
    Élément latéral à partir de sa pièce : f_cp du tableau 6.4 (p. 51), qui dépend seulement de l'essence, et K_T du
    tableau 6.11 (autres propriétés). Fil parallèle aux files.

    Args:
        epaisseur, hauteur (float): Dimensions, mm.
        essence (str): Groupe d'essences ("df", "hf", "spf" ou "ns").
        milieu_humide, traite, incise (bool, optional): Conditions du tableau 6.11. Default to False.

    Returns:
        ElementLateralEnBois: L'élément latéral.
    """
    return ElementLateralEnBois(
        epaisseur, hauteur, resistances_prevues("Lumber", essence, "ss").f_cp,
        K_T=K_T(COMPRESSION_PERPENDICULAIRE, traite, incise, min(epaisseur, hauteur), milieu_humide),
        source_f_cp="Tableau 6.4",
    )


def _verifier_positif(**valeurs: float) -> None:
    """Refuse une valeur nulle ou négative (calculs de base : valeurs positives seulement)."""
    for nom, valeur in valeurs.items():
        if not valeur > 0:
            raise ValueError(f"12.6.6 : {nom} doit être plus grand que 0 (valeur reçue : {valeur:g}).")


def _etapes_de_la_penetration_filetee(
    r: Resultat, d_F: float, longueur_du_tire_fond: float, longueur_filetee: float, longueur_de_la_pointe: float,
    epaisseur_traversee: float, epaisseur_principale: float, essence: str,
) -> float:
    """
    12.6.3.1 et 12.6.3.2 (p. 212 et 213) Profondeur de pénétration du filet à utiliser, L_t, mm.

    Le filet au-delà de la profondeur maximale est permis, mais n'est pas compté : la résistance à la traction du
    tire-fond à la section nette (12.6.6.2) n'est pas calculée, faute de formule dans la norme.
    """
    reelle = art_12_6_3.L_t(longueur_du_tire_fond, longueur_filetee, longueur_de_la_pointe, epaisseur_traversee,
                            epaisseur_principale)
    if reelle <= 0:
        raise ValueError("12.6.3.1 : aucune partie filetée du tire-fond n'est dans l'élément principal.")
    r.ajouter_etape(Etape(
        "12.6.3.1", "Pénétration de la partie filetée dans l'élément principal, sans la pointe effilée", "",
        r"\min(\text{longueur} - \text{pointe} ; \text{épaisseurs}) - "
        r"\max(\text{tige sans filet} ; \text{épaisseur traversée})",
        rf"\min({cs(longueur_du_tire_fond)} - {cs(longueur_de_la_pointe)} ; "
        rf"{cs(epaisseur_traversee + epaisseur_principale)}) - "
        rf"\max({cs(longueur_du_tire_fond - longueur_filetee)} ; {cs(epaisseur_traversee)})",
        reelle, "mm", "dimension",
    ))
    maximum = art_12_6_3.profondeur_maximale_de_penetration(d_F, essence)
    r.ajouter_etape(Etape(
        "12.6.3.2", f"Profondeur maximale de pénétration ({essence})", "", rf"{maximum / d_F:.0f} \, d_F",
        rf"{maximum / d_F:.0f} \times {cs(d_F)}", maximum, "mm", "dimension",
    ))
    return r.ajouter_etape(Etape(
        "12.6.3.2", "Profondeur de pénétration utilisée", "L_t",
        r"L_t = \min(\text{pénétration} ; \text{maximum})", rf"\min({cs(reelle)} ; {cs(maximum)})",
        min(reelle, maximum), "mm", "dimension",
    ))


def _etape_de_l_epaisseur_de_la_rondelle(r: Resultat, d_F: float, rondelle: Rondelle) -> None:
    """
    12.2.2.4.3 (p. 177) Épaisseur minimale de la rondelle en acier, sur le bois comme sur une plaque d'acier. Trop mince :
    calcul refusé, même si elle est dans le tableau 12.4 (Gabriel, 2 janv. 2027, issue #61).
    """
    surface_d_appui_de_la_rondelle(rondelle, d_F)  # refuse une rondelle plus étroite que le tire-fond
    minimum = epaisseur_minimale_de_la_rondelle(rondelle.dimension_exterieure)
    if rondelle.epaisseur < minimum - 1e-9:  # 1e-9 mm : égalité acceptée malgré l'arrondi
        raise ValueError(
            f"12.2.2.4.3 : une rondelle en acier de {rondelle.dimension_exterieure:g} mm doit avoir une épaisseur d'au "
            f"moins 1/10 de cette dimension, soit {minimum:.1f} mm (épaisseur : {rondelle.epaisseur:g} mm)."
        )
    r.ajouter_etape(Etape(
        "12.2.2.4.3", "Minimum pour l'épaisseur de la rondelle, respecté", "",
        r"\text{dimension extérieure} / 10", rf"{cs(rondelle.dimension_exterieure)} / 10", minimum, "mm", "dimension",
    ))


def _verifier_la_place_des_rondelles(dimension: float, hauteur_laterale: float, groupe_selon_la_hauteur: float,
                                     *espacements: float | None) -> None:
    """
    Refuse des rondelles qui se chevauchent ou qui dépassent l'élément latéral en bois : leur surface d'appui au complet
    (12.2.2.4.3) surestimerait Q_r. Toutes les dimensions en mm ; espacement à None : sans objet.
    """
    if any(espacement is not None and dimension > espacement + 1e-9 for espacement in espacements):
        raise ValueError(f"12.2.2.4.3 : les rondelles de {dimension:g} mm se chevauchent, augmenter l'espacement.")
    if groupe_selon_la_hauteur + dimension > hauteur_laterale + 1e-9:
        raise ValueError(f"12.2.2.4.3 : les rondelles de {dimension:g} mm dépassent la hauteur de l'élément latéral.")


def _etapes_de_la_rondelle(
    r: Resultat, d_F: float, rondelle: Rondelle, element: ElementLateralEnBois, n_F: int, K_D: float,
    milieu_humide: bool,
) -> float:
    """
    12.2.2.4.3 (p. 177) Résistance pondérée du bois sous les rondelles, Q_r de 6.5.6.2 (p. 71), N.

    « La grosseur des rondelles doit être telle que la contrainte de compression d'appui qui s'exerce sur le bois, sous
    la rondelle, ne dépasse pas la résistance pondérée en compression perpendiculaire au fil. » Multipliée par la
    surface d'appui, cette limite est Q_r. K_B et K_Zcp, qui « peuvent » augmenter la résistance (6.5.6.4 et 6.5.6.5),
    sont pris égaux à 1,00 (conservateur).
    """
    carre = rondelle.carree
    A_b = r.ajouter_etape(Etape(
        "12.2.2.4.3", "Surface d'appui des rondelles sur l'élément latéral, trous déduits", "A_b",
        r"A_b = n_F \left( \text{côté}^2 - \frac{\pi}{4} d_F^2 \right)" if carre else
        r"A_b = n_F \, \frac{\pi}{4} \left( \text{diamètre}^2 - d_F^2 \right)",
        rf"{n_F} \times \left( {cs(rondelle.dimension_exterieure)}^2 - \frac{{\pi}}{{4}} \times {cs(d_F)}^2 \right)"
        if carre else
        rf"{n_F} \times \frac{{\pi}}{{4}} \times \left( {cs(rondelle.dimension_exterieure)}^2 - {cs(d_F)}^2 \right)",
        n_F * surface_d_appui_de_la_rondelle(rondelle, d_F), "mm²", "aire",
    ))
    K_Scp = K_S(COMPRESSION_PERPENDICULAIRE, milieu_humide)
    valeur_F_cp = r.ajouter_etape(Etape(
        "6.5.6.2", "Résistance corrigée en compression perpendiculaire au fil, élément latéral", "F_{cp}",
        r"F_{cp} = f_{cp} \, (K_D \, K_{Scp} \, K_T)",
        rf"{cs(element.f_cp)} \times ({cs(K_D)} \times {cs(K_Scp)} \times {cs(element.K_T)})",
        F_cp(element.f_cp, K_D, K_Scp, element.K_T), "MPa", "contrainte",
    ))
    return r.ajouter_etape(Etape(
        "6.5.6.2", "Résistance pondérée du bois sous les rondelles", "Q_r",
        r"Q_r = \phi \, F_{cp} \, A_b \, K_B \, K_{Zcp}",
        rf"0.8 \times {cs(valeur_F_cp)} \times {cs(A_b)} \times 1.00 \times 1.00", Q_r(valeur_F_cp, A_b), "N",
    ))


@enregistrer(EDITION, "12.6.6", "Résistance à l'arrachement des tire-fond")
def verifier_resistance_a_l_arrachement(
    d_F: float,
    longueur_du_tire_fond: float,
    longueur_filetee: float,
    longueur_de_la_pointe: float,
    element_lateral: PlaqueDAcier | ElementLateralEnBois,
    epaisseur_de_l_element_principal: float,
    hauteur_de_l_element_principal: float,
    essence: str,
    G: float,
    nombre_d_attaches_par_file: int,
    nombre_de_files: int,
    S_P: float | None = None,
    S_Q: float | None = None,
    rondelle: Rondelle | None = None,
    position: str = AUTRES_CAS,
    bois_vert_a_la_fabrication: bool = False,
    milieu_humide: bool = False,
    K_D: float = 1,
    P_fw: float | None = None,
    source_G: str = "Tableau A.11",
    source_K_D: str = "Tableau 5.1",
) -> Resultat:
    """
    12.6.6 Résistance à l'arrachement d'un assemblage de **deux éléments** à tire-fond (12.6.1.1), élément principal en
    bois de sciage, élément latéral en acier ou en bois de sciage.

    Étapes :

    1. Rondelle : épaisseur d'au moins 1/10 de sa dimension (12.2.2.4.3). Élément latéral en bois : épaisseur d'au moins 2 d_F (12.6.4.1), avec l'exception de 38 mm pour 3/4 po.
    2. Section nette d'au moins 75 % de la section brute (12.6.1.4 et 5.3.8), dans chaque élément en bois. Dans le bois
       de bout, les trous sont parallèles au fil : non vérifiée dans l'élément principal (note).
    3. Pénétration L_t (12.6.3.1), limitée à la profondeur maximale (12.6.3.2).
    4. y_w, Y_w et P_rw (12.6.6.1).
    5. Élément latéral en bois : appui des rondelles (12.2.2.4.3), Q_r de 6.5.6.2. Une rondelle trop petite s'enfonce
       dans le bois avant que le filet s'arrache. Avec une plaque d'acier, la rondelle peut être omise (12.2.2.4.2).
    6. P_fw comparée à P_rw ou à Q_r, la plus petite des deux.

    **K_SF** : détail réel A, B ou C du tableau 12.1, selon les files parallèles au fil de l'élément principal, où le
    filet s'arrache (K_SF_a_l_arrachement() ; Gabriel, 1er janv. 2027, issue #61). Dans le **bois de bout**, aucune file
    n'est parallèle au fil : plus d'un tire-fond = détail C, « tout autre agencement » de la légende
    (Gabriel, 2 janv. 2027, issue #61).

    **P_fw** : la norme ne donne pas de symbole à la charge d'arrachement. Même symbole que les clous et les vis à bois
    (Gabriel, 30 déc. 2026).

    Non couvert : bois lamellé-croisé, éléments composés, charge latérale en même temps, plaque distincte pour chaque
    file, rondelle qui n'est pas en acier.

    Args:
        d_F (float): Diamètre nominal du tire-fond, mm.
        longueur_du_tire_fond (float): Longueur sous la tête, pointe comprise, mm.
        longueur_filetee (float): Longueur de la partie filetée, pointe comprise, mm.
        longueur_de_la_pointe (float): Longueur de la pointe effilée, mm (la norme n'en donne pas).
        element_lateral (PlaqueDAcier | ElementLateralEnBois): Élément du côté de la tête.
        epaisseur_de_l_element_principal (float): Dimension de l'élément principal parallèle aux tire-fond, mm (bois de
            bout : sa longueur).
        hauteur_de_l_element_principal (float): Dimension perpendiculaire au fil et aux tire-fond, mm.
        essence (str): Essence de l'élément principal, pour 12.6.3.2 (constantes de art_12_6_3_...py).
        G (float): Densité relative moyenne de l'élément principal (tableau A.11).
        nombre_d_attaches_par_file (int): Tire-fond dans une file parallèle au fil.
        nombre_de_files (int): Files parallèles au fil. Dans le bois de bout, aucune file n'est parallèle au fil : les
            files sont alors les rangées perpendiculaires à la hauteur de l'élément principal.
        S_P (float | None, optional): Espacement dans une file, mm. Exigé à partir de 2 tire-fond par file.
        S_Q (float | None, optional): Espacement entre les files, mm. Exigé à partir de 2 files.
        rondelle (Rondelle | None, optional): Rondelle sous la tête. Exigée sur un élément latéral en bois
            (12.2.2.4.1). Default to None.
        position (str, optional): AUTRES_CAS (face de l'élément principal) ou BOIS_DE_BOUT. Default to AUTRES_CAS.
        bois_vert_a_la_fabrication, milieu_humide (bool, optional): Colonne du tableau 12.1 (K_SF) ; milieu_humide
            donne aussi K_Scp. Default to False.
        K_D (float, optional): Coefficient de durée d'application de la charge (12.2.1.7.1). Default to 1.
        P_fw (float | None, optional): Charge d'arrachement pondérée sur l'assemblage, kN. Default to None (pas de
            vérification).
        source_G, source_K_D (str, optional): Sources pour la note de calcul.

    Returns:
        Resultat: Trace du calcul. Forces en N ; vérification en kN.

    Raises:
        ValueError: Si une entrée est manquante, nulle, négative ou hors de la portée, si l'essence n'a pas de
            profondeur maximale (12.6.3.2 d)) ou si une exigence de la norme n'est pas respectée.
    """
    # --- Entrées
    acier = isinstance(element_lateral, PlaqueDAcier)
    _verifier_positif(
        d_F=d_F, G=G, K_D=K_D, epaisseur_de_l_element_lateral=element_lateral.epaisseur,
        epaisseur_de_l_element_principal=epaisseur_de_l_element_principal,
        hauteur_de_l_element_principal=hauteur_de_l_element_principal,
    )
    if not acier:
        _verifier_positif(hauteur_de_l_element_lateral=element_lateral.hauteur, f_cp=element_lateral.f_cp,
                          K_T=element_lateral.K_T)
        if rondelle is None:
            raise ValueError("12.2.2.4.1 : une rondelle est exigée entre le bois et la tête du tire-fond.")
    if rondelle is not None:
        _verifier_positif(epaisseur_de_la_rondelle=rondelle.epaisseur,
                          dimension_de_la_rondelle=rondelle.dimension_exterieure)
    # Même contrôle du groupe que pour la charge latérale ; theta n'entre pas dans ce calcul
    par_file, files, S_P, S_Q = art_12_6_5._verifier_le_groupe(0, nombre_d_attaches_par_file, nombre_de_files, S_P, S_Q)
    n_F = par_file * files
    for nom, espacement in (("S_P", S_P), ("S_Q", S_Q)):
        if espacement is not None:
            _verifier_positif(**{nom: espacement})
    en_bout = position == BOIS_DE_BOUT

    # K_SF : tableau 12.1. La légende parle de files « parallèle[s] au fil » : il n'y en a pas dans le bois de bout
    valeur_J_E = J_E(position)
    detail = (DETAIL_C if en_bout and n_F > 1 else
              art_12_6_5.detail_d_assemblage(files, S_Q, plaque_d_acier=acier))
    K_SF = K_SF_a_l_arrachement(detail, position, bois_vert_a_la_fabrication, milieu_humide)

    # Distances entre les tire-fond extérieurs : d'une file à l'autre, puis dans une file
    entre_les_files, dans_une_file = (files - 1) * (S_Q or 0), (par_file - 1) * (S_P or 0)
    # Élément latéral en travers : ce sont les tire-fond d'une file qui se suivent dans sa hauteur
    if not acier and element_lateral.fil_perpendiculaire_aux_files:
        trous_lateraux, groupe_lateral = par_file, dans_une_file
    else:
        trous_lateraux, groupe_lateral = files, entre_les_files
    # Le groupe doit tenir dans chaque élément en bois, sinon la section nette n'a pas de sens
    for nom, groupe, hauteur in (("principal", entre_les_files, hauteur_de_l_element_principal),
                                 *([] if acier else [("latéral", groupe_lateral, element_lateral.hauteur)])):
        if groupe + d_F > hauteur + 1e-9:
            raise ValueError(f"12.6.2 : les tire-fond dépassent la hauteur de l'élément {nom}.")
    if not acier:
        _verifier_la_place_des_rondelles(rondelle.dimension_exterieure, element_lateral.hauteur, groupe_lateral, S_P, S_Q)
    if acier:
        # 12.6.2.4 : distance perpendiculaire au fil. Dans le bois de bout, les deux directions le sont
        for distance in (entre_les_files, dans_une_file if en_bout else 0):
            if not art_12_6_2.une_seule_plaque_d_acier_permise(round(distance, 9)):
                raise ValueError(
                    f"12.6.2.4 : une même plaque d'acier ne peut pas recevoir des files extérieures espacées de plus de "
                    f"{ESPACEMENT_MAXIMAL_DES_FILES_EXTERIEURES:g} mm (espacement : {distance:.1f} mm)."
                )

    r = Resultat(NORME, "12.6.6", "Résistance à l'arrachement des tire-fond")
    for donnee in (
        Donnee("d_F", "Diamètre nominal du tire-fond", dimension_sans_arrondi_au_mm(d_F)),
        Donnee("", "Longueur du tire-fond, pointe comprise", longueur_du_tire_fond, "mm", "dimension"),
        Donnee("", "Longueur de la partie filetée, pointe comprise", longueur_filetee, "mm", "dimension"),
        Donnee("", "Longueur de la pointe effilée", dimension_sans_arrondi_au_mm(longueur_de_la_pointe)),
        Donnee("", "Élément latéral", "Plaque d'acier" if acier else "Bois de sciage"),
        Donnee("", "Épaisseur de l'élément latéral", dimension_sans_arrondi_au_mm(element_lateral.epaisseur))
        if acier else
        Donnee("", "Épaisseur de l'élément latéral", element_lateral.epaisseur, "mm", "dimension"),
        *([] if acier else [
            Donnee("", "Hauteur de l'élément latéral", element_lateral.hauteur, "mm", "dimension"),
            Donnee("", "Fil de l'élément latéral par rapport aux files",
                   "Perpendiculaire" if element_lateral.fil_perpendiculaire_aux_files else "Parallèle"),
            Donnee("f_{cp}", "Résistance prévue en compression perpendiculaire au fil, élément latéral",
                   element_lateral.f_cp, "MPa", "contrainte", element_lateral.source_f_cp),
        ]),
        *([] if rondelle is None else [
            Donnee("", "Côté de la plaquette carrée" if rondelle.carree else "Diamètre de la rondelle",
                   dimension_sans_arrondi_au_mm(rondelle.dimension_exterieure)),
            Donnee("", "Épaisseur de la rondelle", dimension_sans_arrondi_au_mm(rondelle.epaisseur)),
        ]),
        Donnee("", "Épaisseur de l'élément principal en bois", epaisseur_de_l_element_principal, "mm", "dimension"),
        Donnee("", "Hauteur de l'élément principal en bois", hauteur_de_l_element_principal, "mm", "dimension"),
        Donnee("", "Essence de l'élément principal", essence),
        Donnee("G", "Densité relative moyenne de l'élément principal", G, source=source_G),
        Donnee("", "Position des tire-fond", "Bois de bout" if en_bout else "Face de l'élément principal"),
        Donnee("n_F", "Nombre d'attaches dans l'assemblage", n_F),
        Donnee("", "Nombre de tire-fond par file", par_file),
        Donnee("", "Nombre de files", files),
        # Dans le bois de bout, S_P et S_Q (parallèle et perpendiculaire au fil) n'ont pas de sens : pas de symbole
        *([Donnee("" if en_bout else "S_P", "Espacement dans une file", S_P, "mm", "dimension")] if S_P else []),
        *([Donnee("" if en_bout else "S_Q", "Espacement entre les files", S_Q, "mm", "dimension")] if S_Q else []),
        Donnee("K_D", "Coefficient de durée d'application de la charge", K_D, source=source_K_D),
        Donnee("", "Détail d'assemblage", detail, source="Tableau 12.1"),
        Donnee("K_{SF}", f"Coefficient de conditions d'utilisation, à {0 if en_bout else 90}°", K_SF,
               source="Tableau 12.1"),
        Donnee("K_T", "Coefficient de traitement", 1.0, source="12.2.1.7.3"),
        Donnee("J_E", "Coefficient relatif aux tire-fond dans le bois de bout", valeur_J_E, source="12.6.6.1"),
    ):
        r.ajouter_donnee(donnee)

    # --- 1. 12.2.2.4.3 et 12.6.4.1 : épaisseurs de la rondelle et de l'élément latéral en bois
    if rondelle is not None:
        _etape_de_l_epaisseur_de_la_rondelle(r, d_F, rondelle)
    if not acier:
        art_12_6_5._etape_de_l_epaisseur_laterale(r, d_F, element_lateral.epaisseur)

    # --- 2. 12.6.1.4 et 5.3.8 : section nette, avec les mêmes trous que pour la charge latérale
    epaisseur_traversee = element_lateral.epaisseur + (rondelle.epaisseur if rondelle else 0)
    if not acier:
        art_12_6_5._etapes_de_la_section_nette(
            r, d_F, trous_lateraux, "A_s", "latéral", element_lateral.epaisseur, element_lateral.hauteur,
            element_lateral.epaisseur, ", élément latéral")
    if not en_bout:
        art_12_6_5._etapes_de_la_section_nette(
            r, d_F, files, "A_m", "principal", epaisseur_de_l_element_principal, hauteur_de_l_element_principal,
            min(longueur_du_tire_fond - epaisseur_traversee, epaisseur_de_l_element_principal),
            ", élément principal")

    # --- 3. 12.6.3 : pénétration de la partie filetée
    valeur_L_t = _etapes_de_la_penetration_filetee(
        r, d_F, longueur_du_tire_fond, longueur_filetee, longueur_de_la_pointe, epaisseur_traversee,
        epaisseur_de_l_element_principal, essence)

    # --- 4. 12.6.6.1 : arrachement (J_X = 1,0 : bois de sciage)
    valeur_y_w = r.ajouter_etape(Etape(
        "12.6.6.1", "Résistance prévue à l'arrachement par mm de pénétration", "y_w",
        r"y_w = 59 \, d_F^{0.82} \, G^{1.77} \, J_X",
        rf"59 \times {cs(d_F)}^{{0.82}} \times {cs(G)}^{{1.77}} \times 1.0", y_w(d_F, G), "N/mm",
    ))
    valeur_Y_w = r.ajouter_etape(Etape(
        "12.6.6.1", "Résistance à l'arrachement par mm de pénétration, corrigée", "Y_w",
        r"Y_w = y_w \, (K_D \, K_{SF} \, K_T)",
        rf"{cs(valeur_y_w)} \times ({cs(K_D)} \times {cs(K_SF)} \times 1.00)", Y_w(valeur_y_w, K_D, K_SF, 1.0), "N/mm",
    ))
    resistance = r.ajouter_etape(Etape(
        "12.6.6.1", "Résistance pondérée à l'arrachement", "P_{rw}",
        r"P_{rw} = \phi \, Y_w \, L_t \, n_F \, J_E",
        rf"{cs(PHI)} \times {cs(valeur_Y_w)} \times {cs(valeur_L_t)} \times {n_F} \times {cs(valeur_J_E)}",
        P_rw(valeur_Y_w, valeur_L_t, n_F, valeur_J_E), "N",
    ))

    # --- 5. 12.2.2.4.3 : appui des rondelles sur l'élément latéral en bois
    if not acier:
        valeur_Q_r = _etapes_de_la_rondelle(r, d_F, rondelle, element_lateral, n_F, K_D, milieu_humide)
        resistance = r.ajouter_etape(Etape(
            "12.6.6.1", "Résistance de l'assemblage (la moindre des deux)", "", r"\min(P_{rw} ; Q_r)",
            rf"\min({cs(resistance)} ; {cs(valeur_Q_r)})", min(resistance, valeur_Q_r), "N",
        ))

    # --- Notes de la norme, sans valeur calculée
    if acier:
        r.ajouter_note(art_12_6_5.NOTE_PLAQUE_D_ACIER_NON_VERIFIEE)
    r.ajouter_note(
        f"12.6.6.2 : la résistance à la traction prescrite du tire-fond doit être d'au moins {F_U_MINIMALE:g} MPa. Sa "
        "résistance à la section nette n'est pas calculée : L_t est limitée à la profondeur maximale de 12.6.3.2."
    )
    r.ajouter_note(
        "12.6.2 : les espacements et les distances (tableaux 12.18 et 12.19) ne sont pas vérifiés par ce calcul."
        + ("" if acier else " La rondelle doit porter au complet sur l'élément latéral, aussi près de son extrémité.")
    )
    r.ajouter_note(
        "La charge est centrée sur le groupe et répartie également entre les tire-fond. L'effet de levier d'une plaque "
        "qui fléchit et la charge latérale appliquée en même temps ne sont pas vérifiés."
    )
    if en_bout:
        r.ajouter_note(
            "12.6.6.1 : l'utilisation des tire-fond dans le bois de bout devrait être évitée. 12.6.1.4 : la section "
            "nette de l'élément principal n'est pas vérifiée, car les trous sont parallèles au fil."
        )
    art_12_6_5._notes_communes(r, position_dans_la_face=False)

    if P_fw is not None:
        r.verification = verifier_etat_limite_ultime(
            P_fw, resistance / 1000, "P_{fw}", symbole_de_la_resistance(r), "kN", "force")
    return r


def symbole_de_la_resistance(resultat: Resultat) -> str:
    """Symbole de la résistance qui gouverne : P_rw ou Q_r (bois sous les rondelles, élément latéral en bois)."""
    symboles = [e.symbole for e in resultat.etapes if e.symbole in ("P_{rw}", "Q_r")]
    return min(symboles, key=lambda symbole: resultat.etape(symbole).valeur)
