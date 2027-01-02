"""
Figures schématiques des vérifications (ARCHITECTURE.md, section 8 ; issue #62).

Chaque figure est un SVG, pas à l'échelle, dessiné à partir de la trace du calcul (Resultat) : la
même figure sert dans l'interface et dans la note de calcul PDF. Les cotes montrent les symboles des
variables utilisées dans le calcul (ex. « L_b »), sans valeurs : les valeurs sont dans le tableau des
données (demande de l'utilisateur, issue #62).

Aucune logique de calcul ici : les valeurs viennent telles quelles de la trace.
"""

import functools
import math
import re
from html import escape
from pathlib import Path

from moteur.commun.groupe_centre import clous_de_chaque_rangee, places_centrees
from moteur.commun.resultat import Donnee, Resultat

COULEUR_PRINCIPALE = "#233614"  # vert de la marque (marque/couleurs.md), remplacé par le noir dans les figures
NOIR = "#000000"  # éléments, attaches et appuis (règle de Gabriel, 17 déc. 2026 : CLAUDE.md, « Lignes des figures »)
COULEUR_ACCENT = "#9E5A00"  # charges et cotes
COULEUR_TEXTE = "#333333"
POLICE = "font-family='Arial, Helvetica, sans-serif'"
TAILLE = 16  # taille du texte des cotes, en unités du SVG (lisible dans la note PDF)


def _symbole(symbole: str) -> str:
    """« L_b » -> L avec b en indice (tspan), pour le texte SVG."""
    base, _, indice = symbole.partition("_")
    texte = escape(base)
    if indice:
        # Indice abaissé avec dy (baseline-shift n'est pas rendu dans la note PDF), puis retour
        texte += (f"<tspan dy='4' font-size='75%'>{escape(indice)}</tspan>"
                  f"<tspan dy='-4'>\u200b</tspan>")
    return texte


def _etiquette(x: float, y: float, symbole: str, ancre: str = "middle") -> str:
    """Étiquette d'une cote ou d'une charge : son symbole seulement (ex. « L_b »)."""
    return (f"<text x='{x}' y='{y}' text-anchor='{ancre}' font-size='{TAILLE}' "
            f"fill='{COULEUR_TEXTE}' {POLICE}>{_symbole(symbole)}</text>")


def _donnee(resultat: Resultat, symbole: str) -> float | None:
    """Valeur d'une donnée de la trace, ou None si elle est absente."""
    for d in resultat.donnees:
        if d.symbole == symbole:
            return d.valeur
    return None


def _sans_symbole(resultat: Resultat, description: str) -> float | None:
    """
    Valeur d'une donnée sans symbole dans la norme (ex. « Nombre de plis »), trouvée par sa
    description, ou None si elle est absente.
    """
    for d in resultat.donnees:
        if d.symbole == "" and d.description == description:
            return d.valeur
    return None


def _bois_de_bout(x: float, y: float, largeur: float, hauteur: float, couleur: str,
                  epaisseur: float = 2) -> str:
    """
    Pièce de bois vue en bout (fil d'extrémité) : rectangle avec un X, convention des dessins de
    charpente en bois (figure 6.1 de la norme ; Manuel de calcul des charpentes en bois, figure 11.3a).
    """
    return (f"<rect x='{x}' y='{y}' width='{largeur}' height='{hauteur}' stroke='{couleur}' "
            f"stroke-width='{epaisseur}'/>"
            f"<path d='M{x} {y} L{x + largeur} {y + hauteur} M{x + largeur} {y} L{x} {y + hauteur}' "
            f"stroke='{couleur}' stroke-width='0.8'/>")


def _hachures(x: float, y: float, largeur: float, hauteur: float, couleur: str) -> str:
    """Appui quelconque, hachuré (rectangle et traits à 45°), comme les icônes de marque/icones/."""
    traits = []
    pas = 7
    for k in range(int((largeur + hauteur) / pas) + 1):
        d = k * pas
        x1, y1 = x + max(0, d - hauteur), y + min(d, hauteur)
        x2, y2 = x + min(d, largeur), y + max(0, d - largeur)
        if d > 0 and (x1, y1) != (x2, y2):
            traits.append(f"M{x1:g} {y1:g} L{x2:g} {y2:g}")
    return (f"<rect x='{x}' y='{y}' width='{largeur}' height='{hauteur}' stroke='{couleur}' "
            f"stroke-width='2'/><path d='{' '.join(traits)}' stroke='{couleur}' stroke-width='0.8'/>")


def _cote_horizontale(x1: float, x2: float, y: float, couleur: str) -> str:
    """Ligne de cote horizontale avec traits d'extrémité."""
    return (f"<path d='M{x1} {y} H{x2} M{x1} {y - 4} V{y + 4} M{x2} {y - 4} V{y + 4}' "
            f"stroke='{couleur}' stroke-width='1.2'/>")


def _cote_verticale(x: float, y1: float, y2: float, couleur: str) -> str:
    """Ligne de cote verticale avec traits d'extrémité."""
    return (f"<path d='M{x} {y1} V{y2} M{x - 4} {y1} H{x + 4} M{x - 4} {y2} H{x + 4}' "
            f"stroke='{couleur}' stroke-width='1.2'/>")


def _fleches_reparties(x1: float, x2: float, y_haut: float, y_bas: float, accent: str) -> str:
    """Charge répartie : une ligne et des flèches vers le bas, entre x1 et x2."""
    nombre = max(2, round((x2 - x1) / 24))
    pas = (x2 - x1) / nombre
    fleches = " ".join(
        f"M{x1 + i * pas:g} {y_haut} V{y_bas} M{x1 + i * pas - 4:g} {y_bas - 6} "
        f"L{x1 + i * pas:g} {y_bas} L{x1 + i * pas + 4:g} {y_bas - 6}"
        for i in range(nombre + 1)
    )
    return (f"<path d='M{x1} {y_haut} H{x2} {fleches}' stroke='{accent}' stroke-width='1.8' "
            f"stroke-linecap='round' stroke-linejoin='round'/>")


def _svg(vue_avec_section: str, vue_sans_section: str, avec_section: bool) -> str:
    """Balise d'ouverture du SVG, avec la zone visible (viewBox) de la figure avec ou sans la section."""
    vue = vue_avec_section if avec_section else vue_sans_section
    return f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='{vue}' fill='none'>"


def _section_seule(x_section: float, y: float, plis: int, principale: str, accent: str) -> str:
    """
    Section de l'élément, sans appui, avec les cotes b et d. L'élément est vu en bout : chaque pli
    avec son X (figure 6.1 de la norme). La cote b couvre toute la largeur, plis compris :
    b = « largeur de l'élément, mm » (3.2, p. 35 ; issue #95).

    Args:
        x_section, y (float): Coin supérieur gauche de l'élément, en unités du SVG.
        plis (int): Nombre de plis.
        principale, accent (str): Couleurs de l'élément et des cotes.

    Returns:
        str: Éléments SVG de la section.
    """
    pointille = f"stroke='{principale}' stroke-width='0.8' stroke-dasharray='3 3'"
    largeur_pli = 40 if plis == 1 else max(16, 76 / plis)
    largeur_section = largeur_pli * plis
    largeur_b = largeur_section
    x_cote_d = x_section + largeur_section + 12
    return (
        "".join(_bois_de_bout(x_section + i * largeur_pli, y, largeur_pli, 46, principale,
                              epaisseur=2.5) for i in range(plis))
        + f"<path d='M{x_section} {y + 48} V{y + 64} M{x_section + largeur_b} {y + 48} V{y + 64}' "
          f"{pointille}/>"
        + _cote_horizontale(x_section, x_section + largeur_b, y + 60, accent)
        + _etiquette(x_section + largeur_b / 2, y + 82, "b")
        + f"<path d='M{x_section + largeur_section + 2} {y} H{x_cote_d + 4} "
          f"M{x_section + largeur_section + 2} {y + 46} H{x_cote_d + 4}' {pointille}/>"
        + _cote_verticale(x_cote_d, y, y + 46, accent)
        + _etiquette(x_cote_d + 8, y + 28, "d", ancre="start")
    )


def _section(x_section: float, y: float, b: float | None, b_element: float | None, plis: int,
             principale: str, accent: str) -> str:
    """
    Section de l'élément sur son appui, avec les cotes d et b. L'élément est vu en bout : chaque pli
    avec son X (figure 6.1 de la norme). L'appui (hachuré) est dessiné plus étroit si b < b_élément.

    Args:
        x_section, y (float): Coin supérieur gauche de l'élément, en unités du SVG.
        b, b_element (float | None): Largeur d'appui et largeur de l'élément, mm (dessin de l'appui).
        plis (int): Nombre de plis.
        principale, accent (str): Couleurs de l'élément et des cotes.

    Returns:
        str: Éléments SVG de la section.
    """
    pointille = f"stroke='{principale}' stroke-width='0.8' stroke-dasharray='3 3'"
    largeur_pli = 40 if plis == 1 else max(16, 76 / plis)  # la section s'élargit avec les plis
    largeur_section = largeur_pli * plis
    largeur_appui = (
        round(largeur_section * 0.7) if b is not None and b_element and b < b_element
        else largeur_section
    )
    x_appui = x_section + (largeur_section - largeur_appui) / 2
    x_cote_d = x_section + largeur_section + 12
    return (
        "".join(_bois_de_bout(x_section + i * largeur_pli, y, largeur_pli, 46, principale,
                              epaisseur=2.5) for i in range(plis))
        + _hachures(x_appui, y + 46, largeur_appui, 24, principale)
        + f"<path d='M{x_appui} {y + 72} V{y + 122} M{x_appui + largeur_appui} {y + 72} V{y + 122}' "
          f"{pointille}/>"
        + _cote_horizontale(x_appui, x_appui + largeur_appui, y + 118, accent)
        + _etiquette(x_section + largeur_section / 2, y + 140, "b")
        + f"<path d='M{x_section + largeur_section + 2} {y} H{x_cote_d + 4} "
          f"M{x_section + largeur_section + 2} {y + 46} H{x_cote_d + 4}' {pointille}/>"
        + _cote_verticale(x_cote_d, y, y + 46, accent)
        + _etiquette(x_cote_d + 8, y + 28, "d", ancre="start")
    )


def compression_perpendiculaire(
    resultat: Resultat, principale: str = COULEUR_PRINCIPALE, accent: str = COULEUR_ACCENT
) -> str:
    """
    Figure de 6.5.6.2 (compression perpendiculaire au fil à un appui) : la réaction de l'appui
    seulement, par-dessous (figure 6.2 de la norme : R_f ≤ Q_r).

    À gauche, l'élévation : l'élément sur l'appui (hachuré), la longueur d'appui L_b et la réaction
    R_f. À droite, la section (élément vu en bout, chaque pli avec son X) : la hauteur d de l'élément et
    la largeur d'appui b. Symboles seulement : les valeurs sont dans le tableau des données.

    Args:
        resultat (Resultat): Trace de verifier_compression_perpendiculaire_au_fil().
        principale (str, optional): Couleur de l'élément et de l'appui. Default to celle de la marque.
        accent (str, optional): Couleur de la charge et des cotes. Default to celle de la marque.

    Returns:
        str: SVG de la figure.
    """
    b = _donnee(resultat, "b")
    b_element = _sans_symbole(resultat, "Largeur de l'élément")
    plis = int(_sans_symbole(resultat, "Nombre de plis") or 1)
    pointille = f"stroke='{principale}' stroke-width='0.8' stroke-dasharray='3 3'"

    # Élévation : élément (y 20 à 66) coupé à droite, appui sous l'extrémité gauche (x 14 à 60)
    elevation = (
        f"<path d='M6 20 H150 L145 32 L155 43 L145 55 L150 66 H6 Z' stroke='{principale}' "
        f"stroke-width='2.5' stroke-linejoin='round'/>"
        + _hachures(14, 66, 46, 24, principale)
        # Réaction R_f, par-dessous
        + f"<path d='M37 128 V94 M31 101 L37 94 L43 101 M30 128 H44' stroke='{accent}' "
          f"stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'/>"
        + _etiquette(66, 116, "R_f", ancre="start")
        # Longueur d'appui L_b
        + f"<path d='M14 92 V142 M60 92 V142' {pointille}/>"
        + _cote_horizontale(14, 60, 138, accent)
        + _etiquette(37, 158, "L_b")
    )

    section = _section(196, 20, b, b_element, plis, principale, accent)

    return (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 330 168' fill='none'>"
        f"<g transform='translate(16 0)'>{elevation}{section}</g></svg>"
    )


def compression_pres_d_un_appui(
    resultat: Resultat, principale: str = COULEUR_PRINCIPALE, accent: str = COULEUR_ACCENT
) -> str:
    """
    Figure de 6.5.6.3 (compression perpendiculaire au fil près d'un appui) : l'élément sur son appui,
    avec un autre élément appuyé sur le dessus, dont la charge P_f est à une distance du centre de
    l'appui inférieure ou égale à la hauteur d de l'élément (figure 6.2 de la norme : P_f ≤ Q'_r).

    À gauche, l'élévation : l'élément appuyé sur le dessus (hachuré) avec la charge P_f et sa longueur
    d'appui, l'appui (hachuré) avec la sienne et la distance ≤ d entre les deux. Les longueurs d'appui
    portent les symboles de 6.5.6.3.2 : L_b1 pour la plus petite, L_b2 pour la plus grande.
    À droite, la section (chaque pli avec son X) : la hauteur d et la largeur d'appui b.

    Args:
        resultat (Resultat): Trace de verifier_compression_perpendiculaire_pres_d_un_appui().
        principale (str, optional): Couleur de l'élément et des appuis. Default to celle de la marque.
        accent (str, optional): Couleur de la charge et des cotes. Default to celle de la marque.

    Returns:
        str: SVG de la figure.
    """
    b = _donnee(resultat, "b")
    b_element = _sans_symbole(resultat, "Largeur de l'élément")
    plis = int(_sans_symbole(resultat, "Nombre de plis") or 1)
    pointille = f"stroke='{principale}' stroke-width='0.8' stroke-dasharray='3 3'"
    # 6.5.6.3.2 : L_b1 est la plus petite longueur d'appui, L_b2 la plus grande ; la trace indique
    # laquelle est celle de la charge (sur le dessus)
    # Sans longueurs d'appui (figure affichée avant le calcul) : L_b1 sur le dessus, comme la figure 6.2
    description_1 = next((d.description for d in resultat.donnees if d.symbole == "L_{b1}"), None)
    if description_1 is None or "(charge)" in description_1:
        L_b_charge, L_b_appui = "L_b1", "L_b2"
    else:
        L_b_charge, L_b_appui = "L_b2", "L_b1"

    # Élévation : élément (y 82 à 128) coupé à gauche, appui sous l'extrémité droite (x 214 à 260),
    # élément appuyé sur le dessus (x 170 à 206) près de l'appui
    elevation = (
        f"<path d='M260 82 H50 L45 94 L55 105 L45 117 L50 128 H260 Z' stroke='{principale}' "
        f"stroke-width='2.5' stroke-linejoin='round'/>"
        + _hachures(170, 60, 36, 22, principale)
        + _hachures(214, 128, 46, 24, principale)
        # Charge P_f sur l'élément du dessus
        + f"<path d='M188 4 V56 M182 49 L188 56 L194 49' stroke='{accent}' stroke-width='2.2' "
          f"stroke-linecap='round' stroke-linejoin='round'/>"
        + _etiquette(180, 26, "P_f", ancre="end")
        # Longueur d'appui de la charge (au-dessus de l'élément du dessus)
        + f"<path d='M170 58 V42 M206 58 V42' {pointille}/>"
        + _cote_horizontale(170, 206, 46, accent)
        + _etiquette(164, 52, L_b_charge, ancre="end")
        # Distance entre la charge et le centre de l'appui : au plus d (6.5.6.3.1)
        + f"<path d='M188 130 V176 M237 154 V176' {pointille}/>"
        + _cote_horizontale(188, 237, 172, accent)
        + f"<text x='182' y='177' text-anchor='end' font-size='{TAILLE}' fill='{COULEUR_TEXTE}' "
          f"{POLICE}>≤ {_symbole('d')}</text>"
        # Longueur d'appui à l'appui
        + f"<path d='M214 154 V196 M260 154 V196' {pointille}/>"
        + _cote_horizontale(214, 260, 192, accent)
        + _etiquette(237, 212, L_b_appui)
    )
    section = _section(296, 82, b, b_element, plis, principale, accent)

    return (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='30 0 380 222' fill='none'>"
        f"{elevation}{section}</svg>"
    )


def flexion(
    resultat: Resultat, principale: str = COULEUR_PRINCIPALE, accent: str = COULEUR_ACCENT,
    avec_section: bool = True,
) -> str:
    """
    Figure de 6.5.3 (résistance au moment de flexion) : poutre sur deux appuis (hachurés) sous une
    charge répartie, moment pondéré M_f (M_f ≤ M_r). À droite, la section : chaque pli avec son X, b
    (largeur de l'élément, plis compris) et d.

    Args:
        resultat (Resultat): Trace de verifier_flexion().
        principale, accent (str, optional): Couleurs de l'élément et des charges. Default to celles
            de la marque.
        avec_section (bool, optional): Dessiner la section à droite. Default to True (note PDF) ;
            l'interface la montre une seule fois, dans « Matériaux » (retour #12).

    Returns:
        str: SVG de la figure.
    """
    plis = int(_sans_symbole(resultat, "Nombre de plis") or 1)
    elevation = (
        _fleches_reparties(14, 206, 8, 30, accent)
        + f"<rect x='14' y='32' width='192' height='36' stroke='{principale}' stroke-width='2.5'/>"
        + _hachures(14, 68, 26, 16, principale)
        + _hachures(180, 68, 26, 16, principale)
        + f"<path d='M40 76 Q110 104 180 76' stroke='{principale}' stroke-width='1.2' "
          f"stroke-dasharray='4 4'/>"
        + _etiquette(110, 114, "M_f")
    )
    return (
        _svg("0 0 360 124", "0 0 220 124", avec_section)
        + f"{elevation}{_section_seule(240, 26, plis, principale, accent) if avec_section else ''}</svg>"
    )


def fleche(
    resultat: Resultat, principale: str = COULEUR_PRINCIPALE, accent: str = COULEUR_ACCENT,
) -> str:
    """
    Figure de 5.4.2 (flèche élastique) et de 5.4.3 (déformation permanente) : poutre sur deux appuis (hachurés) sous
    une charge répartie, déformée en pointillé, flèche au milieu et portée ℓ entre les centres des appuis. La flèche
    n'a pas de symbole dans ces articles : son nom est écrit.

    Args:
        resultat (Resultat): Trace de 5.4.2 ou de 5.4.3 (non utilisée : la figure est schématique).
        principale, accent (str, optional): Couleurs de l'élément, puis des charges et des cotes. Default to
            celles de la marque.

    Returns:
        str: SVG de la figure.
    """
    return (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 260 146' fill='none'>"
        + _fleches_reparties(20, 240, 6, 26, accent)
        + f"<rect x='20' y='28' width='220' height='26' stroke='{principale}' stroke-width='2.5'/>"
        + _hachures(20, 55, 24, 16, principale)
        + _hachures(216, 55, 24, 16, principale)
        # Déformée de la sous-face, entre les appuis
        + f"<path d='M46 56 Q130 104 214 56' stroke='{principale}' stroke-width='1.5' stroke-dasharray='5 4'/>"
        + _cote_verticale(130, 55, 80, accent)
        + _etiquette(130, 98, "flèche")
        + f"<path d='M32 74 V106 M228 74 V106' stroke='{accent}' stroke-width='0.8' stroke-dasharray='2 3'/>"
        + _cote_horizontale(32, 228, 112, accent)
        + _etiquette(130, 132, "ℓ")
        + "</svg>"
    )


def cisaillement(
    resultat: Resultat, principale: str = COULEUR_PRINCIPALE, accent: str = COULEUR_ACCENT,
    avec_section: bool = True,
) -> str:
    """
    Figure de 6.5.4.3 (résistance au cisaillement) : poutre sur son appui (hachuré) sous une charge
    répartie, effort tranchant pondéré V_f près de l'appui (V_f ≤ V_r). À droite, la section : chaque
    pli avec son X, b (largeur de l'élément, plis compris) et d.

    Args:
        resultat (Resultat): Trace de verifier_cisaillement().
        principale, accent (str, optional): Couleurs de l'élément et des charges. Default to celles
            de la marque.
        avec_section (bool, optional): Dessiner la section à droite. Default to True (note PDF) ;
            l'interface la montre une seule fois, dans « Matériaux » (retour #12).

    Returns:
        str: SVG de la figure.
    """
    plis = int(_sans_symbole(resultat, "Nombre de plis") or 1)
    elevation = (
        _fleches_reparties(14, 196, 8, 30, accent)
        + f"<path d='M14 32 H206 L201 41 L211 50 L201 59 L206 68 H14 Z' stroke='{principale}' "
          f"stroke-width='2.5' stroke-linejoin='round'/>"
        + _hachures(14, 68, 26, 16, principale)
        # Coupe près de l'appui et efforts tranchants de part et d'autre
        + f"<path d='M78 24 V76' stroke='{principale}' stroke-width='1' stroke-dasharray='4 3'/>"
        + f"<path d='M70 106 V84 M66 90 L70 84 L74 90 M86 84 V106 M82 100 L86 106 L90 100' "
          f"stroke='{accent}' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'/>"
        + _etiquette(96, 102, "V_f", ancre="start")
    )
    return (
        _svg("0 0 360 124", "0 0 226 124", avec_section)
        + f"{elevation}{_section_seule(240, 26, plis, principale, accent) if avec_section else ''}</svg>"
    )


def cisaillement_a_l_entaille(
    resultat: Resultat, principale: str = COULEUR_PRINCIPALE, accent: str = COULEUR_ACCENT,
    avec_section: bool = True,
) -> str:
    """
    Figure de 6.5.4.4 (cisaillement par fissuration à l'entaille), d'après la figure 6.1 de la norme :
    entaille à la rive en traction au-dessus de l'appui (hachuré), profondeur d_n, longueur e du centre
    de l'appui au coin rentrant, fissure (pointillé) au coin rentrant, effort tranchant pondéré V_f à
    l'appui (V_f ≤ F_r, 6.5.4.4.3). À droite, la section : chaque pli avec son X, b et d.

    Args:
        resultat (Resultat): Trace de verifier_cisaillement_par_fissuration().
        principale, accent (str, optional): Couleurs de l'élément et des charges. Default to celles
            de la marque.
        avec_section (bool, optional): Dessiner la section à droite. Default to True (note PDF) ;
            l'interface la montre une seule fois, dans « Matériaux » (retour #12).

    Returns:
        str: SVG de la figure.
    """
    plis = int(_sans_symbole(resultat, "Nombre de plis") or 1)
    pointille = f"stroke='{principale}' stroke-width='0.8' stroke-dasharray='3 3'"
    elevation = (
        _fleches_reparties(14, 196, 8, 30, accent)
        # Élément entaillé (y 32 à 72) : rive inférieure remontée de d_n (y 52) entre l'extrémité et le
        # coin rentrant (x 90)
        + f"<path d='M14 32 H206 L201 42 L211 52 L201 62 L206 72 H90 V52 H14 Z' stroke='{principale}' "
          f"stroke-width='2.5' stroke-linejoin='round'/>"
        + _hachures(22, 52, 32, 16, principale)
        # Fissure au coin rentrant, dans le prolongement de l'entaille
        + f"<path d='M92 52 H132' stroke='{accent}' stroke-width='1.8' stroke-dasharray='4 3'/>"
        # Profondeur de l'entaille d_n, dans le vide de l'entaille
        + f"<path d='M74 72 H88' {pointille}/>"
        + _cote_verticale(80, 52, 72, accent)
        + _etiquette(73, 67, "d_n", ancre="end")
        # Longueur de l'entaille e : du centre de l'appui au coin rentrant
        + f"<path d='M38 70 V122 M90 74 V122' {pointille}/>"
        + _cote_horizontale(38, 90, 118, accent)
        + _etiquette(64, 138, "e")
        # Effort tranchant à l'appui (sous l'appui, à gauche de la cote e)
        + f"<path d='M28 104 V72 M24 78 L28 72 L32 78' stroke='{accent}' stroke-width='2' "
          f"stroke-linecap='round' stroke-linejoin='round'/>"
        + _etiquette(20, 98, "V_f", ancre="end")
    )
    return (
        _svg("-24 0 384 146", "-24 0 250 146", avec_section)
        + f"{elevation}{_section_seule(240, 26, plis, principale, accent) if avec_section else ''}</svg>"
    )


def _poteau(x: float, entraxe: float | None, L: float | None, symbole_entraxe: str, symbole_k_e: str,
            principale: str, accent: str) -> str:
    """
    Une vue du poteau (y 30 à 190) pour le flambage selon un axe : appuis latéraux (hachurés) en tête
    et, si l'entraxe est plus petit que L, à mi-hauteur ; déformée de flambage entre les appuis ; cote
    de l'entraxe (L_(b) ou L_(d)) et K_e sous la vue.
    """
    pointille = f"stroke='{principale}' stroke-width='0.8' stroke-dasharray='3 3'"
    intermediaire = entraxe is not None and L is not None and entraxe < L
    y_appui = 110 if intermediaire else 30  # haut du tronçon coté
    svg = (
        f"<path d='M{x + 12} 4 V28 M{x + 6} 21 L{x + 12} 28 L{x + 18} 21' stroke='{accent}' "
        f"stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'/>"
        + f"<rect x='{x}' y='30' width='24' height='160' stroke='{principale}' stroke-width='2.5'/>"
        + _hachures(x - 12, 190, 48, 14, principale)
        + _hachures(x + 24, 26, 12, 10, principale)  # appui latéral en tête
    )
    if intermediaire:
        svg += _hachures(x + 24, 105, 12, 10, principale)  # appui latéral intermédiaire
        courbes = f"M{x - 2} 32 Q{x - 14} 71 {x - 2} 108 M{x - 2} 112 Q{x - 14} 151 {x - 2} 188"
    else:
        courbes = f"M{x - 2} 32 Q{x - 20} 110 {x - 2} 188"
    svg += f"<path d='{courbes}' stroke='{principale}' stroke-width='1.2' stroke-dasharray='4 4'/>"
    # Entraxe des appuis latéraux, à gauche (déformée entre les deux)
    svg += (
        f"<path d='M{x - 4} {y_appui} H{x - 32} M{x - 4} 190 H{x - 32}' {pointille}/>"
        + _cote_verticale(x - 28, y_appui, 190, accent)
        + _etiquette(x - 34, (y_appui + 190) / 2 + 6, symbole_entraxe, ancre="end")
        + _etiquette(x + 12, 226, symbole_k_e)
    )
    return svg


def compression_parallele(
    resultat: Resultat, principale: str = COULEUR_PRINCIPALE, accent: str = COULEUR_ACCENT,
    avec_section: bool = True,
) -> str:
    """
    Figure de 6.5.5 (compression parallèle au fil) : poteau de longueur L sous la charge pondérée P_f
    (P_f ≤ P_r), vu pour le flambage selon b puis selon d (6.5.5.2.1 : P_r vérifiée pour les deux axes).
    Chaque vue montre l'entraxe des appuis latéraux L et son coefficient de longueur effective K_e
    (L_e = K_e L, 6.5.5.1), avec l'axe de flambage entre parenthèses : L_(b), K_e(b), L_(d), K_e(d), avec un appui latéral intermédiaire si l'entraxe est plus
    petit que L. À droite, la section : b et d.

    Args:
        resultat (Resultat): Trace de verifier_compression_parallele_au_fil() ou de
            verifier_compression_parallele_element_compose() (6.5.5.4, issue #32).
        principale, accent (str, optional): Couleurs de l'élément et des charges. Default to celles
            de la marque.
        avec_section (bool, optional): Dessiner la section à droite. Default to True (note PDF) ;
            l'interface la montre une seule fois, dans « Matériaux » (retour #12).

    Returns:
        str: SVG de la figure.
    """
    plis = int(_sans_symbole(resultat, "Nombre de plis") or 1)
    L, L_selon_b, L_selon_d = (_donnee(resultat, s) for s in ("L", "L_{(b)}", "L_{(d)}"))
    pointille = f"stroke='{principale}' stroke-width='0.8' stroke-dasharray='3 3'"
    elevation = (
        _etiquette(56, 20, "P_f", ancre="start")
        + _poteau(30, L_selon_b, L, "L_(b)", "K_e(b)", principale, accent)
        + _poteau(150, L_selon_d, L, "L_(d)", "K_e(d)", principale, accent)
        # Longueur L de l'élément, à droite de la deuxième vue
        + f"<path d='M188 30 H214 M188 190 H214' {pointille}/>"
        + _cote_verticale(208, 30, 190, accent)
        + _etiquette(216, 116, "L", ancre="start")
    )
    return (
        _svg("-30 0 390 236", "-30 0 270 236", avec_section)
        + f"{elevation}{_section_seule(250, 80, plis, principale, accent) if avec_section else ''}</svg>"
    )


def traction(
    resultat: Resultat, principale: str = COULEUR_PRINCIPALE, accent: str = COULEUR_ACCENT,
    avec_section: bool = True,
) -> str:
    """
    Figure de 6.5.8 (résistance à la traction parallèle au fil) : élément tiré à ses deux bouts par la
    charge de traction axiale pondérée T_f (T_f ≤ T_r), comme l'icône « traction ». À droite, la
    section : chaque pli avec son X, b (largeur de l'élément, plis compris) et d.

    Args:
        resultat (Resultat): Trace de verifier_traction().
        principale, accent (str, optional): Couleurs de l'élément et des charges. Default to celles
            de la marque.
        avec_section (bool, optional): Dessiner la section à droite. Default to True (note PDF) ;
            l'interface la montre une seule fois, dans « Matériaux » (retour #12).

    Returns:
        str: SVG de la figure.
    """
    plis = int(_sans_symbole(resultat, "Nombre de plis") or 1)
    elevation = (
        f"<rect x='46' y='32' width='128' height='36' stroke='{principale}' stroke-width='2.5'/>"
        + f"<path d='M42 50 H8 M16 42 L8 50 L16 58 M178 50 H212 M204 42 L212 50 L204 58' "
          f"stroke='{accent}' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'/>"
        + _etiquette(24, 30, "T_f")
        + _etiquette(196, 30, "T_f")
    )
    return (
        _svg("0 0 360 124", "0 0 220 124", avec_section)
        + f"{elevation}{_section_seule(240, 26, plis, principale, accent) if avec_section else ''}</svg>"
    )


def compression_cales_d_espacement(
    resultat: Resultat, principale: str = COULEUR_PRINCIPALE, accent: str = COULEUR_ACCENT,
    avec_section: bool = True,
) -> str:
    """
    Figure de A.6.5.5.3 (élément en compression assemblé avec cales d'espacement, figure A.2 de la
    norme, p. 308), sous la charge pondérée P_f (P_f ≤ P_r).

    - Vue de gauche, flambage selon b (élément assemblé, A.6.5.5.3.5.2) : les pièces vues sur leur face
      étroite, séparées par une cale d'extrémité en haut et en bas et une cale intermédiaire au centre
      (A.6.5.5.3.2 b)). Les connecteurs (cercles) des cales d'extrémité sont à L / 20 ou moins de
      l'extrémité (condition A) ou entre L / 20 et L / 10 (condition B), A.6.5.5.3.3. Cote L_(b).
    - Vue de droite, flambage selon d (pièces seules, A.6.5.5.3.5.5) : une pièce vue sur sa grande face.
      Cote L_(d), puis la longueur L de l'élément.
    - À droite, la section : pièces vues en bout (X), cale entre elles (pointillé), cote d.

    Args:
        resultat (Resultat): Trace de verifier_compression_element_avec_cales_d_espacement().
        principale, accent (str, optional): Couleurs de l'élément et des charges. Default to celles
            de la marque.
        avec_section (bool, optional): Dessiner la section à droite. Default to True (note PDF).

    Returns:
        str: SVG de la figure.
    """
    # Nombre de pièces de la trace ; avant le calcul, le nombre de plis de la boîte « Pièce »
    pieces = int(
        _sans_symbole(resultat, "Nombre de pièces") or _sans_symbole(resultat, "Nombre de plis") or 2
    )
    retenue = _sans_symbole(resultat, "Degré de retenue")
    condition_b = isinstance(retenue, str) and retenue.startswith("Condition B")
    pointille = f"stroke='{principale}' stroke-width='0.8' stroke-dasharray='3 3'"
    fleche = (
        "<path d='M{x} 4 V28 M{g} 21 L{x} 28 L{d} 21' stroke='" + accent
        + "' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'/>"
    )

    # --- Vue selon b : 2 pièces dessinées (schéma), cales d'extrémité et intermédiaire ---
    x1, x2, largeur, vide = 40, 70, 14, 16  # pièces de x1 à x1 + 14 et de x2 à x2 + 14
    cales = "".join(
        f"<rect x='{x1 + largeur}' y='{y}' width='{vide}' height='{h}' stroke='{principale}' "
        f"stroke-width='1.5'/>"
        for y, h in ((30, 28), (98, 24), (162, 28))  # extrémité haut, intermédiaire, extrémité bas
    )
    # Connecteurs des cales d'extrémité : plus près de l'extrémité en condition A qu'en condition B
    y_connecteur = 52 if condition_b else 40
    connecteurs = "".join(
        f"<circle cx='{x1 + largeur + vide / 2}' cy='{y}' r='4' stroke='{accent}' stroke-width='1.5'/>"
        for y in (y_connecteur, 220 - y_connecteur)
    )
    vue_selon_b = (
        fleche.format(x=x1 + 22, g=x1 + 16, d=x1 + 28)
        + f"<rect x='{x1}' y='30' width='{largeur}' height='160' stroke='{principale}' stroke-width='2.5'/>"
        + f"<rect x='{x2}' y='30' width='{largeur}' height='160' stroke='{principale}' stroke-width='2.5'/>"
        + cales + connecteurs
        + _hachures(x1 - 12, 190, 68, 14, principale)
        + _hachures(x2 + largeur, 26, 12, 10, principale)  # support latéral en tête
        # Distance entre les supports latéraux, à gauche
        + f"<path d='M{x1 - 4} 30 H{x1 - 32} M{x1 - 4} 190 H{x1 - 32}' {pointille}/>"
        + _cote_verticale(x1 - 28, 30, 190, accent)
        + _etiquette(x1 - 34, 116, "L_(b)", ancre="end")
        # Position des connecteurs depuis l'extrémité (A.6.5.5.3.3), à droite de la cale du haut
        + f"<path d='M{x2 + largeur + 2} {y_connecteur} H{x2 + largeur + 22}' {pointille}/>"
        + _etiquette(x1 + 34, 226, "L/20 à L/10" if condition_b else "≤ L/20")
    )

    # --- Vue selon d : une pièce sur sa grande face ---
    x = 180
    vue_selon_d = (
        fleche.format(x=x + 20, g=x + 14, d=x + 26)
        + f"<rect x='{x}' y='30' width='40' height='160' stroke='{principale}' stroke-width='2.5'/>"
        + _hachures(x - 12, 190, 64, 14, principale)
        + _hachures(x + 40, 26, 12, 10, principale)
        + f"<path d='M{x - 2} 32 Q{x - 18} 110 {x - 2} 188' stroke='{principale}' stroke-width='1.2' "
          f"stroke-dasharray='4 4'/>"
        + f"<path d='M{x - 4} 30 H{x - 30} M{x - 4} 190 H{x - 30}' {pointille}/>"
        + _cote_verticale(x - 26, 30, 190, accent)
        + _etiquette(x - 32, 116, "L_(d)", ancre="end")
        # Longueur L de l'élément, à droite
        + f"<path d='M{x + 54} 30 H{x + 78} M{x + 54} 190 H{x + 78}' {pointille}/>"
        + _cote_verticale(x + 72, 30, 190, accent)
        + _etiquette(x + 80, 116, "L", ancre="start")
    )
    elevation = _etiquette(x1 + 12, 20, "P_f", ancre="end") + vue_selon_b + vue_selon_d

    # --- Section : pièces en bout, une cale (pointillé) entre deux pièces, cote d ---
    section = ""
    largeur_vue = 300  # sans la section : jusqu'à l'étiquette de la cote L
    if avec_section:
        x0, y0, l_piece, l_vide = 300, 80, 14, 12
        largeur_totale = pieces * l_piece + (pieces - 1) * l_vide
        section += "".join(
            _bois_de_bout(x0 + i * (l_piece + l_vide), y0, l_piece, 46, principale, epaisseur=2.5)
            for i in range(pieces)
        )
        section += "".join(
            f"<rect x='{x0 + i * (l_piece + l_vide) + l_piece}' y='{y0 + 4}' width='{l_vide}' "
            f"height='38' {pointille}/>"
            for i in range(pieces - 1)
        )
        x_cote = x0 + largeur_totale + 12
        section += (
            f"<path d='M{x0 + largeur_totale + 2} {y0} H{x_cote + 4} M{x0 + largeur_totale + 2} {y0 + 46} "
            f"H{x_cote + 4}' {pointille}/>"
            + _cote_verticale(x_cote, y0, y0 + 46, accent)
            + _etiquette(x_cote + 8, y0 + 28, "d", ancre="start")
        )
        largeur_vue = x_cote + 30 + 20  # étiquette d, plus la marge de gauche (-20)
    return (
        _svg(f"-20 0 {largeur_vue} 236", "-20 0 300 236", avec_section)
        + f"{elevation}{section}</svg>"
    )


def flexion_et_charge_axiale(
    resultat: Resultat, principale: str = COULEUR_PRINCIPALE, accent: str = COULEUR_ACCENT,
    avec_section: bool = True,
) -> str:
    """
    Figure de 6.5.9 et de A.6.5.9 (flexion et charge axiale combinées) : poutre sur deux appuis
    (hachurés) sous une charge répartie (moment pondéré M_f), avec la charge axiale pondérée à ses deux
    bouts : P_f vers l'élément (compression) ou T_f vers l'extérieur (traction). À droite, la section.

    La traction est reconnue à la donnée T_f de la trace (verifier_flexion_et_traction()) ; sinon,
    c'est la compression (aussi avant le calcul).

    Args:
        resultat (Resultat): Trace de verifier_flexion_et_compression(),
            verifier_flexion_et_traction() ou verifier_flexion_et_compression_detaillee().
        principale, accent (str, optional): Couleurs de l'élément et des charges. Default to celles
            de la marque.
        avec_section (bool, optional): Dessiner la section à droite. Default to True (note PDF) ;
            l'interface la montre une seule fois, dans « Matériaux » (retour #12).

    Returns:
        str: SVG de la figure.
    """
    plis = int(_sans_symbole(resultat, "Nombre de plis") or 1)
    traction = _donnee(resultat, "T_f") is not None
    trait = f"stroke='{accent}' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'"
    if traction:
        # Flèches vers l'extérieur, comme la figure de 6.5.8
        fleches = "M38 50 H6 M14 42 L6 50 L14 58 M222 50 H254 M246 42 L254 50 L246 58"
    else:
        # Flèches vers l'élément (compression)
        fleches = "M6 50 H38 M30 42 L38 50 L30 58 M254 50 H222 M230 42 L222 50 L230 58"
    symbole_axial = "T_f" if traction else "P_f"
    elevation = (
        _fleches_reparties(48, 212, 8, 30, accent)
        + f"<rect x='42' y='32' width='176' height='36' stroke='{principale}' stroke-width='2.5'/>"
        + _hachures(42, 68, 26, 16, principale)
        + _hachures(192, 68, 26, 16, principale)
        + f"<path d='M68 76 Q130 104 192 76' stroke='{principale}' stroke-width='1.2' "
          f"stroke-dasharray='4 4'/>"
        + f"<path d='{fleches}' {trait}/>"
        + _etiquette(20, 30, symbole_axial)
        + _etiquette(240, 30, symbole_axial)
        + _etiquette(130, 114, "M_f")
    )
    return (
        _svg("0 0 400 124", "0 0 260 124", avec_section)
        + f"{elevation}{_section_seule(280, 26, plis, principale, accent) if avec_section else ''}</svg>"
    )


def embrevement(
    resultat: Resultat, principale: str = COULEUR_PRINCIPALE, accent: str = COULEUR_ACCENT,
    avec_section: bool = True,
) -> str:
    """
    Figure de 6.5.7 appliquée à un embrèvement (issue #122) : la pièce principale avec son entaille et
    la pièce secondaire appuyée complètement, d'après les croquis de l'utilisateur (embrèvement simple
    de la figure 66 du guide cecobois des assemblages).

    Cotes : la profondeur totale de l'entaille (pas de symbole dans la norme, d'où le mot
    « profondeur »), la longueur d'appui horizontale L_b et l'angle θ entre la pièce secondaire et le
    fil de la pièce principale. La charge axiale de la pièce secondaire (P_f) est une flèche sans
    étiquette.

    Args:
        resultat (Resultat): Trace de verifier_compression_oblique_embrevement() (seul le nombre de
            plis sert : la figure ne montre que des symboles).
        principale, accent (str, optional): Couleurs des pièces et des cotes. Default to celles de la
            marque.
        avec_section (bool, optional): Dessiner la section de la pièce principale (b, d) à droite,
            comme les autres figures. Default to True (note PDF) ; l'interface la montre une seule
            fois, dans « Matériaux » (retour #12).

    Returns:
        str: SVG de la figure.
    """
    pointille = f"stroke='{principale}' stroke-width='0.8' stroke-dasharray='3 3'"
    trait = f"stroke='{principale}' stroke-width='2.5' stroke-linejoin='round'"
    pieces = (
        # Pièce principale (dessus à y = 70, hauteur 46 comme les autres figures), coupée à droite, avec
        # l'entaille : coupe avant de (90, 70) à (95, 82), puis fond qui remonte jusqu'au dessus en
        # (140, 70)
        f"<path d='M10 70 H90 L95 82 L140 70 H220 L215 82 L225 93 L215 105 L220 116 H10 Z' {trait}/>"
        # Pièce secondaire à 30°, appuyée complètement dans l'entaille
        f"<path d='M90 70 L185.3 15 L197.8 36.65 L140 70' {trait}/>"
    )
    cotes = (
        # Profondeur totale de l'entaille (bleu des croquis : surface « parallèle »)
        f"<path d='M54 70 H88 M54 82 H93' {pointille}/>"
        + _cote_verticale(60, 70, 82, accent)
        + f"<text x='56' y='62' text-anchor='end' font-size='{TAILLE * 0.8}' fill='{COULEUR_TEXTE}' "
          f"{POLICE}>profondeur</text>"
        # Longueur d'appui horizontale L_b (rouge des croquis : surface « perpendiculaire »)
        + f"<path d='M90 72 V138 M140 72 V138' {pointille}/>"
        + _cote_horizontale(90, 140, 134, accent)
        + _etiquette(115, 156, "L_b")
        # Angle θ entre la pièce secondaire et le fil de la pièce principale
        + f"<path d='M164 70 A24 24 0 0 0 160.8 58' stroke='{accent}' stroke-width='1.2'/>"
        + _etiquette(170, 64, "θ", ancre="start")
        # Charge axiale de la pièce secondaire (P_f), flèche sans étiquette
        + f"<path d='M165 8 L133 26.5 M137.7 18.6 L133 26.5 L142.2 26.4' stroke='{accent}' "
          f"stroke-width='2' stroke-linecap='round' stroke-linejoin='round'/>"
    )
    # Section de la pièce principale à droite (b, d), comme les autres figures
    plis = int(_sans_symbole(resultat, "Nombre de plis") or 1)
    section = _section_seule(250, 70, plis, principale, accent) if avec_section else ""
    return _svg("-36 0 370 166", "-36 0 270 166", avec_section) + f"{pieces}{cotes}{section}</svg>"


# --- Clous et pointes (12.9) : traits noirs (règle de Gabriel, 17 déc. 2026 : CLAUDE.md, « Lignes des
# figures en noir ») ; les charges et les cotes gardent la couleur d'accent du compte.
GRIS_RESISTANCE_NULLE = "#CFCFCF"  # résistance au feu : couche de résistance nulle (B.5)
GRIS_PROTECTION = "#E4E4E4"  # résistance au feu : plancher ou autre protection d'une face


def _etape_sans_symbole(resultat: Resultat, debut: str) -> float | None:
    """Valeur de la première étape dont la description commence par « debut », ou None si absente."""
    for etape in resultat.etapes:
        if etape.description.startswith(debut):
            return etape.valeur
    return None


def _etape(resultat: Resultat, symbole: str) -> float | None:
    """Valeur de la dernière étape qui a ce symbole, ou None si absente."""
    return next((e.valeur for e in reversed(resultat.etapes) if e.symbole == symbole), None)


def _fleche_horizontale(x: float, y: float, longueur: float, accent: str) -> str:
    """Flèche de charge horizontale qui part de x, vers la droite (longueur > 0) ou la gauche (< 0)."""
    bout = x + longueur
    sens = 1 if longueur > 0 else -1
    return (f"<path d='M{x:g} {y:g} H{bout:g} M{bout - 7 * sens:g} {y - 5:g} L{bout:g} {y:g} "
            f"L{bout - 7 * sens:g} {y + 5:g}' stroke='{accent}' stroke-width='2' stroke-linecap='round' "
            f"stroke-linejoin='round'/>")


def _clou_vu_de_dessus(x: float, y: float, decale: bool = False) -> str:
    """Tête d'un clou dans la vue en plan : rond plein, ou vide pour un clou décalé (figure 12.16)."""
    fond = "" if decale else f" fill='{NOIR}'"
    return f"<circle cx='{x:g}' cy='{y:g}' r='3' stroke='{NOIR}' stroke-width='1.5'{fond}/>"


def _clous_decales_dessines(clous_decales: int, rangees: int, par_rangee: int) -> int:
    """
    Nombre de clous décalés à dessiner quand la grille est réduite pour rester lisible : pas plus que les
    places entre les clous, et un nombre pair si aucune place n'est au centre (le groupe reste centré).
    """
    nombre = min(clous_decales, (rangees - 1) * (par_rangee - 1))
    return nombre if rangees % 2 == 0 and par_rangee % 2 == 0 else nombre - nombre % 2


def _cote_oblique(x1: float, y1: float, x2: float, y2: float, couleur: str) -> str:
    """Ligne de cote entre deux points, avec un trait perpendiculaire à chaque extrémité."""
    longueur = math.hypot(x2 - x1, y2 - y1) or 1
    dx, dy = -4 * (y2 - y1) / longueur, 4 * (x2 - x1) / longueur
    traits = "".join(f" M{x - dx:.1f} {y - dy:.1f} L{x + dx:.1f} {y + dy:.1f}" for x, y in ((x1, y1), (x2, y2)))
    return f"<path d='M{x1:.1f} {y1:.1f} L{x2:.1f} {y2:.1f}{traits}' stroke='{couleur}' stroke-width='1.2'/>"


INCLINAISON_EN_BIAIS = math.radians(30)  # angle du clou avec la verticale (issues #217 et #221)


def _pose_en_biais(resultat: Resultat) -> bool:
    """Vrai si l'attache est en biais (note de la trace, note_de_la_pose_en_biais() de 12.9.3)."""
    return any("pose en biais" in note for note in resultat.notes)


def _est_une_vis(resultat: Resultat) -> bool:
    """Vrai pour la trace d'un assemblage de vis à bois (12.11), dont la figure est celle des clous avec des vis."""
    return resultat.article.startswith("12.11")


def _disposition_proposee(resultat: Resultat, direction: str) -> tuple[int | None, int | None, int]:
    """
    Rangées, attaches par rangée et attaches décalées de la disposition dans la trace (12.9.2.1 pour les clous,
    12.11.2.2 pour les vis, avec leurs propres mots). None pour les deux premières si la trace n'en a pas.
    """
    rangees, par_rangee, decales = (
        ("Rangées de vis proposées", "Vis par rangée proposées", "Vis décalées") if _est_une_vis(resultat)
        else ("Rangées de clous proposées", "Clous par rangée proposés", "Clous décalés")
    )
    return (_sans_symbole(resultat, f"{rangees}, {direction}"), _sans_symbole(resultat, par_rangee),
            int(_etape_sans_symbole(resultat, decales) or 0))


def _vis_dessinee(x: float, y_tete: float, y_filet: float, y_pointe: float) -> str:
    """
    Vis à bois verticale à tête fraisée (figures approuvées par Gabriel, 30 déc. 2026) : tête au ras de la face
    en y_tete, tige lisse jusqu'à y_filet, puis filet (traits obliques) jusqu'à la pointe en y_pointe.
    """
    filets = " ".join(f"M{x - 4:g} {y + 2.5:.1f} L{x + 4:g} {y:.1f}"
                      for y in range(math.ceil(y_filet), int(y_pointe - 7), 5))
    return (f"<path d='M{x - 7:g} {y_tete:g} H{x + 7:g} L{x + 2:g} {y_tete + 6:g} V{y_pointe - 7:.1f} "
            f"L{x:g} {y_pointe:.1f} L{x - 2:g} {y_pointe - 7:.1f} V{y_tete + 6:g} Z' stroke='{NOIR}' "
            f"stroke-width='1.2' fill='#FFFFFF'/><path d='{filets}' stroke='{NOIR}' stroke-width='1.3'/>")


def _clou_en_elevation(x: float, y_tete: float, y_pointe: float, en_biais: bool, accent: str | None = None,
                       vis: bool = False) -> str:
    """
    Clou caché (pointillé), de sa tête en (x, y_tete) à la profondeur y_pointe.

    En biais, le clou est dessiné vertical et plus long, puis tourné autour de sa tête : sa pointe reste à la
    profondeur y_pointe. Avec une couleur accent, l'angle de 30° avec la verticale est montré. Une vis à bois
    (vis=True) est dessinée à la place du clou, filetée sur sa moitié du bas environ (pas à l'échelle).
    """
    inclinaison = INCLINAISON_EN_BIAIS if en_biais else 0.0
    bout = y_tete + (y_pointe - y_tete) / math.cos(inclinaison)
    clou = (f"<path d='M{x - 1.5:g} {y_tete:g} V{bout - 3:g} L{x:g} {bout:g} L{x + 1.5:g} {bout - 3:g} V{y_tete:g}' "
            f"stroke='{NOIR}' stroke-width='1' stroke-dasharray='4 3'/>"
            f"<path d='M{x - 5:g} {y_tete - 1.5:g} H{x + 5:g}' stroke='{NOIR}' stroke-width='3'/>")
    if vis:
        clou = _vis_dessinee(x, y_tete, y_tete + 0.48 * (bout - y_tete), bout)
    if not en_biais:
        return clou
    clou = f"<g transform='rotate(-30 {x:g} {y_tete:g})'>{clou}</g>"
    if accent is None:
        return clou
    rayon = 30
    return clou + (
        f"<path d='M{x:g} {y_tete + 2:g} V{y_pointe:g}' stroke='{accent}' stroke-width='0.8' stroke-dasharray='3 3'/>"
        f"<path d='M{x:g} {y_tete + rayon:g} A{rayon} {rayon} 0 0 0 {x + rayon * math.sin(inclinaison):g} "
        f"{y_tete + rayon * math.cos(inclinaison):g}' stroke='{accent}' stroke-width='1.2'/>"
        f"<text x='{x + 14:g}' y='{y_tete + 15:g}' font-size='11' fill='{COULEUR_TEXTE}' {POLICE}>30°</text>"
    )


def _clous_au_bout(accent: str, vis: bool = False) -> str:
    """
    Figure de 12.9.3 en biais, bout d'une pièce sur l'autre (issue #221, approuvée par Gabriel, 30 déc. 2026) :
    le clou entre dans la face de la pièce de bout, à la distance a de son extrémité, à 30° de son fil. t_1 est
    horizontal (perpendiculaire à la face, jusqu'au joint) ; t_2 est la profondeur dans l'autre pièce.

    Pas à l'échelle ; symboles seulement.

    Args:
        accent (str): Couleur de la charge et des cotes.
        vis (bool, optional): Vis à bois au lieu d'un clou (12.11.3). Default to False.

    Returns:
        str: SVG de la figure.
    """
    trait = f"stroke='{NOIR}' stroke-width='2'"
    rappel = f"stroke='{accent}' stroke-width='0.8' stroke-dasharray='3 3'"
    face, largeur, joint, a, profondeur = 105, 74, 126, 82, 52  # position et dimensions dessinées
    y_tete, y_pointe = joint - a, joint + profondeur
    t_1 = a * math.tan(INCLINAISON_EN_BIAIS)
    x_pointe = face + (a + profondeur) * math.tan(INCLINAISON_EN_BIAIS)
    bout = y_tete + (a + profondeur) / math.cos(INCLINAISON_EN_BIAIS)
    pieces = (
        f"<path d='M{face} 20 V{joint} H{face + largeur} V20' {trait}/>"  # pièce de bout, coupée en haut
        f"<path d='M{face - 6} 20 H{face + 30} l4 -5 l6 10 l4 -5 H{face + largeur + 6}' stroke='{NOIR}' "
        f"stroke-width='1.2'/>"
        f"<rect x='30' y='{joint}' width='225' height='68' {trait}/>"
    )
    # Clou vertical, puis tourné autour de sa tête ; la tête est perpendiculaire au clou
    clou = (
        f"<g transform='rotate(-30 {face} {y_tete})'>"
        f"<path d='M{face - 1.5} {y_tete} V{bout - 4:g} L{face} {bout:g} L{face + 1.5} {bout - 4:g} V{y_tete}' "
        f"stroke='{NOIR}' stroke-width='1' stroke-dasharray='4 3'/>"
        f"<path d='M{face - 5} {y_tete - 1.5} H{face + 5}' stroke='{NOIR}' stroke-width='3'/></g>"
    )
    if vis:
        clou = (f"<g transform='rotate(-30 {face} {y_tete})'>"
                f"{_vis_dessinee(face, y_tete, y_tete + 0.48 * (bout - y_tete), bout)}</g>")
    angle = (
        f"<path d='M{face} {y_tete + 30} A30 30 0 0 0 {face + 15} {y_tete + 30 * math.cos(INCLINAISON_EN_BIAIS):g}' "
        f"stroke='{accent}' stroke-width='1.2'/>"
        f"<text x='{face + 24}' y='{y_tete + 18}' font-size='11' fill='{COULEUR_TEXTE}' {POLICE}>30°</text>"
    )
    cotes = (
        f"<path d='M12 {y_tete} H{face - 7} M{x_pointe + 4:g} {y_pointe} H276' {rappel}/>"
        + _cote_verticale(16, y_tete, joint, accent) + _etiquette(9, (y_tete + joint) / 2 + 6, "a", ancre="end")
        + _cote_verticale(272, joint, y_pointe, accent)
        + _etiquette(280, (joint + y_pointe) / 2 + 6, "t_2", ancre="start")
        + f"<path d='M{face} {joint + 2} V{joint + 24} M{face + t_1:g} {joint + 4} V{joint + 24}' {rappel}/>"
        + _cote_horizontale(face, round(face + t_1, 1), joint + 20, accent)
        + _etiquette(round(face + t_1 / 2, 1), joint + 40, "t_1")
    )
    charge = (_fleche_horizontale(face + largeur + 42, 55, -32, accent)
              + _etiquette(face + largeur + 56, 60, "N_f", ancre="start"))
    return (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='-12 6 320 196' fill='none'>"
            f"{pieces}{clou}{angle}{cotes}{charge}</svg>")


def _clous_a_angle(resultat: Resultat, trois: bool, accent: str) -> str:
    """
    Figure de 12.9.3 pour des pièces qui se croisent à un angle, comme la figure 12.16 (p. 254) :

    - en haut, une coupe dans l'assemblage : les éléments empilés dans le sens du clou, t_1 et t_2 ;
    - en bas, la vue en plan : l'élément continu (horizontal), l'élément incliné par-dessus, chargé dans son
      fil (N_f), les clous aux croisements des lignes parallèles aux deux fils et les cotes du tableau 12.25
      (e et S_Q dans l'élément incliné ; e et S_P, ou S_Q à 30° ou moins, dans l'élément continu ; a au bout).

    Pas à l'échelle : un angle de moins de 25° est dessiné à 25° (l'élément incliné serait trop long). Une
    seule cote S par direction, entre les deux premières lignes.

    Args:
        resultat (Resultat): Trace de verifier_resistance_laterale() avec un angle.
        trois (bool): Trois éléments (deux sinon).
        accent (str): Couleur des charges et des cotes.

    Returns:
        str: SVG de la figure.
    """
    angle_reel = float(str(_sans_symbole(resultat, "Angle entre les pièces")).rstrip("°"))
    angle = math.radians(max(angle_reel, 25))
    sin, cos = math.sin(angle), math.cos(angle)
    # Disposition proposée ; aucune (face trop étroite) : aucun clou dessiné
    rangees, par_rangee, clous_decales = _disposition_proposee(resultat, "parallèles au fil de l'élément incliné")
    rangees, par_rangee = rangees or 0, par_rangee or 0
    n_F = int(_donnee(resultat, "n_F") or 0)
    # Beaucoup de clous : au plus 8 lignes dessinées dans chaque direction (figure lisible, pas à l'échelle)
    if max(rangees, par_rangee) > 8:
        rangees, par_rangee = min(rangees, 8), min(par_rangee, 8)
        clous_decales = _clous_decales_dessines(clous_decales, rangees, par_rangee)
        n_F = rangees * par_rangee + clous_decales  # grille dessinée pleine
    trait = f"stroke='{NOIR}' stroke-width='2'"
    cache = f"stroke='{NOIR}' stroke-width='1' stroke-dasharray='4 3'"
    rappel = f"stroke='{accent}' stroke-width='0.8' stroke-dasharray='3 3'"

    # Repère : origine au centre de l'assemblage, x le long de l'élément continu, y vers le bas. Un point de
    # l'élément incliné est donné par s (le long de son fil, vers le haut à droite) et t (en travers).
    DEMI, RIVE = 42, 16  # demi-largeur des deux éléments ; distance de rive e dessinée

    def point(s: float, t: float) -> tuple[float, float]:
        return s * cos + t * sin, -s * sin + t * cos

    def s_a_la_hauteur(y: float, t: float) -> float:
        """Position s, sur la ligne t de l'élément incliné, du point qui est à la hauteur y."""
        return (t * cos - y) / sin

    def lignes(nombre: int) -> list[float]:
        """Lignes de clous centrées, à RIVE des bords, ou plus rapprochées s'il y en a peu."""
        pas = 0 if nombre < 2 else min(34, 2 * (DEMI - RIVE) / (nombre - 1))
        return [(i - (nombre - 1) / 2) * pas for i in range(nombre)]

    t_rangees, y_lignes = lignes(rangees), lignes(par_rangee)

    # --- Élément incliné : bout coupé parallèle à l'élément continu, sous sa rive (dépassement) ; l'autre bout
    # est coupé d'équerre
    y_bout, s_haut = DEMI + 14, s_a_la_hauteur(-DEMI, -DEMI) + 58
    s_haut = max(s_haut, s_a_la_hauteur(-DEMI, DEMI) + 58)
    coins = [point(s_a_la_hauteur(y_bout, -DEMI), -DEMI), point(s_haut, -DEMI), point(s_haut, DEMI),
             point(s_a_la_hauteur(y_bout, DEMI), DEMI)]
    plan = "<path d='M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in coins) + f" Z' {trait}/>"

    # --- Élément continu : rives pleines hors de l'élément incliné, en pointillé dessous
    def x_de_la_rive(y: float, t: float) -> float:
        return point(s_a_la_hauteur(y, t), t)[0]

    x_gauche = min(x_de_la_rive(DEMI, -DEMI), coins[0][0]) - 40
    x_droite = max(x_de_la_rive(-DEMI, DEMI), x_de_la_rive(DEMI, DEMI)) + 40
    for y in (-DEMI, DEMI):
        x1, x2 = x_de_la_rive(y, -DEMI), x_de_la_rive(y, DEMI)
        plan += (f"<path d='M{x_gauche:.1f} {y} H{x1:.1f} M{x2:.1f} {y} H{x_droite:.1f}' {trait}/>"
                 f"<path d='M{x1:.1f} {y} H{x2:.1f}' {cache}/>")
    plan += f"<path d='M{x_gauche:.1f} {-DEMI} V{DEMI} M{x_droite:.1f} {-DEMI} V{DEMI}' {trait}/>"

    # --- Clous : croisements des lignes, rangées pleines d'abord, puis les clous décalés (ronds vides)
    grille = [[point(s_a_la_hauteur(y, t), t) for y in y_lignes] for t in t_rangees]
    # Groupe toujours centré sur le croisement des axes des deux pièces (règle de Gabriel). Si les n_F clous ne
    # peuvent pas l'être, la disposition proposée a un clou de plus ; trop de clous : la grille est pleine.
    if clous_decales:
        alignes = rangees * par_rangee
    else:
        alignes = min(n_F, rangees * par_rangee)
    places = places_centrees(alignes, rangees, par_rangee) or places_centrees(alignes + 1, rangees, par_rangee)
    for i, j in places or []:
        x, y = grille[i][j]
        plan += _clou_vu_de_dessus(round(x, 1), round(y, 1))
    for i, j in places_centrees(clous_decales, rangees - 1, par_rangee - 1) or []:
        voisins = (grille[i][j], grille[i + 1][j], grille[i][j + 1], grille[i + 1][j + 1])
        x, y = (sum(c) / 4 for c in zip(*voisins))
        plan += _clou_vu_de_dessus(round(x, 1), round(y, 1), decale=True)

    # --- Charge N_f dans le fil de l'élément incliné, au-delà de ses cotes
    (x1, y1), (x2, y2) = point(s_haut + 44, 0), point(s_haut + 74, 0)
    gx, gy = cos * 7, -sin * 7  # 7 le long de la flèche ; 5 en travers pour la pointe
    plan += (f"<path d='M{x1:.1f} {y1:.1f} L{x2:.1f} {y2:.1f} M{x2 - gx + 5 * sin:.1f} {y2 - gy + 5 * cos:.1f} "
             f"L{x2:.1f} {y2:.1f} L{x2 - gx - 5 * sin:.1f} {y2 - gy - 5 * cos:.1f}' stroke='{accent}' "
             f"stroke-width='2' stroke-linecap='round' stroke-linejoin='round'/>")
    xe, ye = point(s_haut + 60, -20)
    plan += _etiquette(round(xe, 1), round(ye + 5, 1), "N_f")

    cotes = ""
    if grille and grille[0]:
        # Élément continu, à sa gauche : e, puis S_P (plus de 30°) ou S_Q entre les deux premières lignes
        x_cote = x_gauche - 14
        symbole = "S_P" if angle_reel > 30 else "S_Q"
        for i, (ya, yb, nom) in enumerate([(-DEMI, y_lignes[0], "e"), *zip(y_lignes, y_lignes[1:], [symbole])]):
            cotes += (_cote_verticale(round(x_cote, 1), round(ya, 1), round(yb, 1), accent)
                      + _etiquette(round(x_cote - 7, 1), round((ya + yb) / 2 + 6, 1), nom, ancre="end")
                      + f"<path d='M{x_cote:.1f} {yb:.1f} H{grille[0][min(i, par_rangee - 1)][0] - 5:.1f}' {rappel}/>")
        # Élément incliné, à son bout du haut : e, puis S_Q entre les deux premières rangées
        s_cote = s_haut + 14
        for i, (ta, tb, nom) in enumerate([(-DEMI, t_rangees[0], "e"), *zip(t_rangees, t_rangees[1:], ["S_Q"])]):
            (xa, ya), (xb, yb) = point(s_cote, ta), point(s_cote, tb)
            xt, yt = point(s_cote + 14, (ta + tb) / 2)
            xc, yc = grille[i][0]  # premier clou de la rangée (en haut)
            cotes += (_cote_oblique(xa, ya, xb, yb, accent) + _etiquette(round(xt, 1), round(yt + 5, 1), nom)
                      + f"<path d='M{xc:.1f} {yc:.1f} L{xb:.1f} {yb:.1f}' {rappel}/>")
        # Distance d'extrémité a : du dernier clou de la dernière rangée au bout de l'élément incliné
        t = t_rangees[-1]
        s_clou, s_bout = s_a_la_hauteur(y_lignes[-1], t), s_a_la_hauteur(y_bout, t)
        (xa, ya), (xb, yb) = point(s_clou, DEMI + 14), point(s_bout, DEMI + 14)
        for s, (x, y) in ((s_clou, (xa, ya)), (s_bout, (xb, yb))):
            xo, yo = point(s, t)
            cotes += f"<path d='M{xo:.1f} {yo:.1f} L{x:.1f} {y:.1f}' {rappel}/>"
        # Étiquette plus près du clou que du bout : elle ne tombe pas sur la rive de l'élément continu
        xt, yt = point(0.7 * s_clou + 0.3 * s_bout, DEMI + 27)
        cotes += _cote_oblique(xa, ya, xb, yb, accent) + _etiquette(round(xt, 1), round(yt + 5, 1), "a")

    # --- Coupe dans l'assemblage, au-dessus de la vue en plan : épaisseurs, un clou, t_1 et t_2
    y_haut = min(y for _, y in (*coins, point(s_haut + 74, 0), (xe, ye - 12)))
    epaisseurs = (20, 28, 20) if trois else (22, 28)
    y0 = y_haut - 28 - sum(epaisseurs)
    ys = [y0]
    for epaisseur in epaisseurs:
        ys.append(ys[-1] + epaisseur)
    y_pointe = ys[-2] + 0.75 * epaisseurs[-1]
    coupe = "".join(f"<rect x='-60' y='{y:.1f}' width='120' height='{h}' {trait}/>" for y, h in zip(ys, epaisseurs))
    en_biais = _pose_en_biais(resultat)
    x_pointe = round((y_pointe - y0) * math.tan(INCLINAISON_EN_BIAIS), 1) if en_biais else 0
    coupe += _clou_en_elevation(0, round(y0, 1), round(y_pointe, 1), en_biais, accent,
                                vis=_est_une_vis(resultat))
    haut_t_1, bas_t_1 = (ys[2], y_pointe) if _t_1_est_la_penetration(resultat, trois) else (ys[0], ys[1])
    bas_t_2 = ys[2] if trois else y_pointe
    coupe += (
        _cote_verticale(-74, round(haut_t_1, 1), round(bas_t_1, 1), accent)
        + _etiquette(-81, round((haut_t_1 + bas_t_1) / 2 + 6, 1), "t_1", ancre="end")
        + _cote_verticale(74, round(ys[1], 1), round(bas_t_2, 1), accent)
        + _etiquette(81, round((ys[1] + bas_t_2) / 2 + 6, 1), "t_2", ancre="start")
        + f"<path d='M{-78 if haut_t_1 == ys[2] else x_pointe + 3:g} {y_pointe:.1f} H{-3 if haut_t_1 == ys[2] else 78}' {rappel}/>"
        * (not trois or haut_t_1 == ys[2])
    )
    # Cadre : tous les points, avec la place des étiquettes
    xs = [x for x, _ in coins] + [-106, 106, x_gauche - 44, x_droite + 6, x2 + 14, xe + 16, point(s_haut + 30, DEMI)[0] + 14]
    bas = max(y_bout, *(y for _, y in coins)) + 34
    vue = f"{min(xs):.0f} {y0 - 12:.0f} {max(xs) - min(xs):.0f} {bas - y0 + 12:.0f}"
    return f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='{vue}' fill='none'>{coupe}{plan}{cotes}</svg>"


def _cote_tete_en_acier(resultat: Resultat) -> bool | None:
    """True si une plaque d'acier est côté tête, False si c'est un panneau structural, None si c'est du bois."""
    materiau = _sans_symbole(resultat, "Matériau de l'élément côté tête")
    return None if materiau is None else str(materiau).startswith("Plaque")


def _t_1_est_la_penetration(resultat: Resultat, trois: bool) -> bool:
    """
    Vrai si t_1 est la pénétration côté pointe : à trois éléments, t_1 est « le moindre des deux » (12.9.3.2),
    l'épaisseur côté tête ou la pénétration côté pointe.
    """
    t_1 = _etape(resultat, "t_1")
    tete = _sans_symbole(resultat, "Épaisseur de l'élément côté tête")
    return trois and t_1 is not None and tete is not None and t_1 < tete


def clous(resultat: Resultat, principale: str = COULEUR_PRINCIPALE, accent: str = COULEUR_ACCENT) -> str:
    """
    Figure de 12.9.3 (résistance latérale des clous et des pointes) : assemblage bois sur bois à deux ou
    à trois éléments, en deux vues alignées (exemple de Gabriel, 17 déc. 2026 ; figures 12.16 et 12.17) :

    - en haut, l'élévation (vue de côté) : les éléments empilés dans le sens du clou, les clous cachés en
      pointillé, la charge N_f (12.4.4.2) qui fait glisser les éléments l'un sur l'autre, t_1 et t_2
      (12.9.3.2 : à deux éléments, t_2 = pénétration dans l'élément côté pointe ; à trois éléments,
      t_2 = épaisseur de l'élément central) ;
    - en bas, la vue en plan de la face clouée : la disposition des clous (rangées et clous par rangée de
      la trace, disposition_des_clous() de 12.9.2) et les cotes du tableau 12.25 (a, S_P, e, S_Q ; figure
      12.16). L'extrémité de l'élément caché est en pointillé.

    Plaque côté tête (12.9.3.2) : élément plus mince, hachuré s'il est en acier, comme à la figure 12.17
    (approuvé par Gabriel, 25 déc. 2026).

    Un clou décalé entre les files est un rond vide (figure 12.16). Pièces à un angle : _clous_a_angle().
    Vis à bois (12.11.3) : même figure avec des vis (approuvée par Gabriel, 30 déc. 2026).
    Clouage en fil de bout : l'élévation seulement (aucune disposition dans la norme). En biais, le clou est
    incliné de 30° par rapport à la verticale (issue #217) ; bout d'une pièce sur l'autre : _clous_au_bout().

    Pas à l'échelle ; symboles seulement (les valeurs sont dans la trace). Sans disposition dans la trace
    (largeur de la face non donnée) : 2 rangées de 2 clous.

    Args:
        resultat (Resultat): Trace de verifier_resistance_laterale().
        principale (str, optional): Non utilisée : les traits sont noirs (CLAUDE.md). Gardée pour
            l'appel commun de figure().
        accent (str, optional): Couleur des charges et des cotes. Default to celle de la marque.

    Returns:
        str: SVG de la figure.
    """
    trois = int(_sans_symbole(resultat, "Nombre d'éléments") or 2) == 3
    rangees, par_rangee, clous_decales = _disposition_proposee(resultat, "parallèles au fil")
    disposition = par_rangee is not None
    rangees, par_rangee = rangees or 2, par_rangee or 2
    n_F = int(_donnee(resultat, "n_F") or rangees * par_rangee)
    # Un très grand nombre de clous (ex. N_f entrée en N au lieu de kN) dépasserait la limite de la note
    # PDF : au plus 31 clous par rangée et 11 rangées sont dessinés. Au-delà, les cercles se touchent de
    # toute façon (180 / 30 = 6 = 2 rayons). Les valeurs de la trace ne changent pas.
    if par_rangee > 31 or rangees > 11:
        par_rangee, rangees = min(par_rangee, 31), min(rangees, 11)
        clous_decales = _clous_decales_dessines(clous_decales, rangees, par_rangee)
        n_F = rangees * par_rangee + clous_decales  # grille dessinée pleine
    trait = f"stroke='{NOIR}' stroke-width='2'"
    cache = f"stroke='{NOIR}' stroke-width='1' stroke-dasharray='4 3'"
    rappel = f"stroke='{accent}' stroke-width='0.8' stroke-dasharray='3 3'"

    if _sans_symbole(resultat, "Pose en biais") is not None:
        return _clous_au_bout(accent, _est_une_vis(resultat))
    if _sans_symbole(resultat, "Angle entre les pièces") is not None:
        return _clous_a_angle(resultat, trois, accent)

    # Le long du fil (x) : l'élément côté tête de 0 à x_fin_1, l'autre élément (central à 3 éléments) de
    # x_debut_2 au bout ; chevauchement = a + (clous par rangée - 1) S_P + a, dessiné sans échelle
    # Attache en biais (issue #217) : même élévation, clou incliné de 30° par rapport à la verticale
    en_biais = _pose_en_biais(resultat)
    A, depasse = 42 if en_biais else 26, 60
    P = min(30, 180 / max(par_rangee - 1, 1))
    chevauchement = 2 * A + (par_rangee - 1) * P
    x_debut_2, x_fin_1 = depasse, depasse + chevauchement
    x_fin = x_fin_1 + depasse
    colonnes = [x_debut_2 + A + j * P for j in range(par_rangee)]

    # --- Élévation : épaisseurs dans le sens du clou (vers le bas), éléments empilés
    y0 = 40
    epaisseurs = (20, 28, 20) if trois else (22, 28)
    acier = _cote_tete_en_acier(resultat)
    if acier is not None:
        # Plaque (hachurée si elle est en acier) ou panneau : plus mince que l'élément en bois
        epaisseurs = (10 if acier else 14, 36)
    y = [y0]
    for t in epaisseurs:
        y.append(y[-1] + t)
    etendues = [(0, x_fin_1), (x_debut_2, x_fin)] + ([(0, x_fin_1)] if trois else [])
    elevation = "".join(
        f"<rect x='{x1}' y='{y[i]}' width='{x2 - x1}' height='{epaisseurs[i]}' {trait}/>"
        for i, (x1, x2) in enumerate(etendues)
    )
    if acier:
        elevation += _hachures(0, y0, x_fin_1, epaisseurs[0], NOIR)  # acier en coupe (figure 12.17)
    # Clou caché (pointillé) : de la face côté tête à la pointe, aux 3/4 de l'élément côté pointe
    y_pointe = y[-2] + 0.75 * epaisseurs[-1]
    for x in colonnes:
        # En biais, l'angle est montré sur le dernier clou seulement
        elevation += _clou_en_elevation(x, y0, y_pointe, en_biais, accent if x == colonnes[-1] else None,
                                        vis=_est_une_vis(resultat))
    x_pointe = colonnes[-1] + ((y_pointe - y0) * math.tan(INCLINAISON_EN_BIAIS) if en_biais else 0)
    # Charges : l'élément côté tête (et côté pointe à 3 éléments) vers la gauche, l'autre vers la droite
    milieu_1 = y0 + epaisseurs[0] / 2
    milieu_2 = y[1] + epaisseurs[1] / 2
    # (au-delà des cotes t_1 et t_2, qui sont près des éléments)
    charges = (_fleche_horizontale(-44, milieu_1, -30, accent) + _etiquette(-62, milieu_1 - 8, "N_f")
               + _fleche_horizontale(x_fin + 44, milieu_2, 30, accent) + _etiquette(x_fin + 62, milieu_2 - 8, "N_f"))
    if trois:
        charges += _fleche_horizontale(-44, y[2] + epaisseurs[2] / 2, -30, accent)
    # Cotes : t_1 à gauche (élément côté tête) ; t_2 à droite (pénétration ou élément central)
    # À trois éléments, t_1 est « le moindre des deux » (12.9.3.2) : l'épaisseur côté tête ou la pénétration
    # côté pointe. La cote va sur la grandeur qui donne t_1 dans la trace (de la face à la pointe du clou).
    t_1_a_la_pointe = _t_1_est_la_penetration(resultat, trois)
    haut_t_1, bas_t_1 = (y[2], y_pointe) if t_1_a_la_pointe else (y0, y[1])
    bas_t_2 = y[2] if trois else y_pointe
    cotes = (
        (f"<path d='M{colonnes[0] - 3:g} {y_pointe:g} H-18' {rappel}/>" if t_1_a_la_pointe else "")
        + _cote_verticale(-14, haut_t_1, bas_t_1, accent)
        + _etiquette(-20, (haut_t_1 + bas_t_1) / 2 + 6, "t_1", ancre="end")
        + (f"<path d='M{x_pointe + 3:g} {y_pointe:g} H{x_fin + 18}' {rappel}/>" if not trois else "")
        + _cote_verticale(x_fin + 14, y[1], bas_t_2, accent)
        + _etiquette(x_fin + 22, (y[1] + bas_t_2) / 2 + 6, "t_2", ancre="start")
    )

    # Clouage en fil de bout : aucune disposition (12.9.2.1, note de la trace), donc pas de vue en
    # plan. Elle montrerait des clous et des espacements qui ne sont pas ceux de l'assemblage.
    # Vis à bois : même règle, le bois de bout est dit par J_E < 1 (12.11.3.1).
    if any("aucune disposition proposée" in note for note in resultat.notes) or (
        _est_une_vis(resultat) and _donnee(resultat, "J_E") < 1
    ):
        vue = f"-84 10 {x_fin + 168:g} {y[-1]:g}"
        return f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='{vue}' fill='none'>{elevation}{cotes}{charges}</svg>"

    # --- Vue en plan de la face clouée (côté tête), sous l'élévation, mêmes abscisses
    haut, largeur, E = y[-1] + 60, 84, 16
    Q = 0 if rangees == 1 else min(24, (largeur - 2 * E) / (rangees - 1))
    y_rangees = [haut + largeur / 2 + (i - (rangees - 1) / 2) * Q for i in range(rangees)]
    plan = (
        f"<rect x='0' y='{haut}' width='{x_fin}' height='{largeur}' {trait}/>"
        f"<path d='M{x_fin_1:g} {haut} V{haut + largeur}' {trait}/>"  # bout de l'élément côté tête
        f"<path d='M{x_debut_2} {haut} V{haut + largeur}' {cache}/>"  # bout de l'élément caché
    )
    # Groupe toujours centré sur l'axe des éléments (règle de Gabriel) : rangées symétriques, chacune centrée
    # dans la longueur (une rangée plus courte garde l'espacement S_P). Sans disposition dans la trace : grille pleine.
    alignes = clous_de_chaque_rangee(n_F - clous_decales, rangees) if disposition else [par_rangee] * rangees
    for y_rangee, nombre in zip(y_rangees, alignes):
        for j in range(nombre):
            plan += _clou_vu_de_dessus(colonnes[0] + (j + (par_rangee - nombre) / 2) * P, y_rangee)
    # Clous décalés (ronds vides) : au centre de quatre clous voisins, comme la figure 12.16
    for i, j in places_centrees(clous_decales, rangees - 1, par_rangee - 1, un_seul_axe=True) or []:
        plan += _clou_vu_de_dessus((colonnes[j] + colonnes[j + 1]) / 2, (y_rangees[i] + y_rangees[i + 1]) / 2,
                                   decale=True)
    # Cotes au-dessus de la face : a, S_P (si 2 clous ou plus par rangée), a
    y_cote = haut - 14
    plan += (f"<path d='M{x_debut_2} {haut - 4} V{y_cote - 4} M{x_fin_1:g} {haut - 4} V{y_cote - 4}' {rappel}/>"
             + "".join(f"<path d='M{x:g} {y_rangees[0] - 5:g} V{y_cote - 4}' {rappel}/>"
                       for x in {colonnes[0], colonnes[min(1, par_rangee - 1)], colonnes[-1]})
             + _cote_horizontale(x_debut_2, colonnes[0], y_cote, accent)
             + _etiquette(x_debut_2 + A / 2, y_cote - 8, "a"))
    if par_rangee > 1:
        plan += (_cote_horizontale(colonnes[0], colonnes[1], y_cote, accent)
                 + _etiquette((colonnes[0] + colonnes[1]) / 2, y_cote - 8, "S_P"))
    plan += (_cote_horizontale(colonnes[-1], x_fin_1, y_cote, accent)
             + _etiquette((colonnes[-1] + x_fin_1) / 2, y_cote - 8, "a"))
    # Cotes à gauche de la face : e (rive à la 1re rangée) et S_Q (entre deux rangées)
    x_cote = -14
    plan += (f"<path d='M{colonnes[0] - 5:g} {y_rangees[0]:g} H{x_cote - 4}' {rappel}/>"
             + _cote_verticale(x_cote, haut, y_rangees[0], accent)
             + _etiquette(x_cote - 6, (haut + y_rangees[0]) / 2 + 6, "e", ancre="end"))
    if rangees > 1:
        plan += (f"<path d='M{colonnes[0] - 5:g} {y_rangees[1]:g} H{x_cote - 4}' {rappel}/>"
                 + _cote_verticale(x_cote, y_rangees[0], y_rangees[1], accent)
                 + _etiquette(x_cote - 6, (y_rangees[0] + y_rangees[1]) / 2 + 6, "S_Q", ancre="end"))
    vue = f"-84 10 {x_fin + 168:g} {haut + largeur - 2:g}"
    return f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='{vue}' fill='none'>{elevation}{cotes}{charges}{plan}</svg>"


# Modes de rupture de 12.9.3.2 à considérer (12.9.3.2 : « Pour les assemblages à deux éléments, seuls les
# alinéas a), b) et d) à g) [...] Pour les assemblages à trois éléments, seules les formules a), c), d) et g) »)
_MODES_DEUX_ELEMENTS = ("a", "b", "d", "e", "f", "g")
_MODES_TROIS_ELEMENTS = ("a", "c", "d", "g")


def _forme_du_clou(mode: str, trois: bool, x_plans: list[float], x_tete: float, x_pointe: float,
                   y_fixe: float, y_bouge: float) -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
    """
    Ligne du clou déformé (points) et rotules plastiques, pour une petite vue d'un mode de rupture.

    Mêmes formes que les croquis de la norme à côté de chaque formule de 12.9.3.2 (p. 257-258), tournées de
    90° (clou horizontal, tête à gauche), avec les rotules plastiques et le bois écrasé en plus. Un élément
    dont l'épaisseur entre dans la formule tourne en bloc ou s'écrase ; une rotule plastique se forme dans
    l'élément dont l'épaisseur n'y est pas.

    À deux éléments, l'élément côté tête (à gauche) glisse de y_fixe à y_bouge ; à trois éléments, c'est
    l'élément central. Le clou suit l'élément qui ne s'écrase pas :
    a) f_1 d_F t_1 : écrasement de l'élément côté tête (des éléments extérieurs à trois éléments) ;
    b) f_2 d_F t_2 : écrasement de l'élément côté pointe ; c) écrasement de l'élément central ;
    d) t_1 dans la formule : l'élément côté tête tourne en bloc, rotule dans l'autre élément ;
    e) t_2 dans la formule : l'élément côté pointe tourne en bloc, rotule dans l'élément côté tête ;
    f) t_1 et t_2 : le clou tourne en bloc dans les deux éléments ;
    g) aucune épaisseur : deux rotules, une de chaque côté du plan de cisaillement.
    """
    h = 9  # distance d'une rotule au plan de cisaillement
    if not trois:
        p = x_plans[0]
        lignes = {
            "a": [(x_tete, y_fixe), (x_pointe, y_fixe)],
            "b": [(x_tete, y_bouge), (x_pointe, y_bouge)],
            "f": [(x_tete, y_bouge + 4), (x_pointe, y_fixe - 4)],
            "d": [(x_tete, y_bouge + 3), (p + h, y_fixe), (x_pointe, y_fixe)],
            "e": [(x_tete, y_bouge), (p - h, y_bouge), (x_pointe, y_fixe - 3)],
            "g": [(x_tete, y_bouge), (p - h, y_bouge), (p + h, y_fixe), (x_pointe, y_fixe)],
        }
        rotules = {"d": [(p + h, y_fixe)], "e": [(p - h, y_bouge)], "g": [(p - h, y_bouge), (p + h, y_fixe)]}
    else:
        p1, p2 = x_plans
        lignes = {
            "a": [(x_tete, y_bouge), (x_pointe, y_bouge)],
            "c": [(x_tete, y_fixe), (x_pointe, y_fixe)],
            "d": [(x_tete, y_fixe - 3), (p1 + h, y_bouge), (p2 - h, y_bouge), (x_pointe, y_fixe - 3)],
            "g": [(x_tete, y_fixe), (p1 - h, y_fixe), (p1 + h, y_bouge), (p2 - h, y_bouge), (p2 + h, y_fixe),
                  (x_pointe, y_fixe)],
        }
        rotules = {"d": [(p1 + h, y_bouge), (p2 - h, y_bouge)],
                   "g": [(p1 - h, y_fixe), (p1 + h, y_bouge), (p2 - h, y_bouge), (p2 + h, y_fixe)]}
    return lignes[mode], rotules.get(mode, [])


def _decouper(ligne: list[tuple[float, float]], x1: float, x2: float) -> list[tuple[float, float]]:
    """Partie d'une ligne brisée (x croissants) entre x1 et x2, avec ses points aux deux bouts."""
    def y_a(x: float) -> float:
        for (xa, ya), (xb, yb) in zip(ligne, ligne[1:]):
            if xa <= x <= xb:
                return ya + (yb - ya) * (x - xa) / (xb - xa) if xb > xa else ya
        return ligne[-1][1]
    debut, fin = max(x1, ligne[0][0]), min(x2, ligne[-1][0])
    if debut >= fin:
        return []
    return [(debut, y_a(debut))] + [p for p in ligne if debut < p[0] < fin] + [(fin, y_a(fin))]


def modes_de_rupture_des_clous(
    resultat: Resultat, principale: str = COULEUR_PRINCIPALE, accent: str = COULEUR_ACCENT
) -> str:
    """
    Petites vues des modes de rupture de 12.9.3.2 à considérer (deux éléments : a), b), d) à g) ; trois
    éléments : a), c), d) et g)), comme la figure 12.17 : éléments verticaux, clou horizontal, tête à
    gauche. Chaque vue montre le glissement des éléments, le clou déformé, les rotules plastiques (points)
    et le bois écrasé (gris). Le mode qui gouverne (valeur moindre, n_u) est encadré.

    Args:
        resultat (Resultat): Trace de verifier_resistance_laterale() (nombre d'éléments et modes).
        principale (str, optional): Non utilisée : les traits sont noirs (CLAUDE.md).
        accent (str, optional): Couleur du cadre du mode qui gouverne. Default to celle de la marque.

    Returns:
        str: SVG de la figure.
    """
    trois = int(_sans_symbole(resultat, "Nombre d'éléments") or 2) == 3
    modes = _MODES_TROIS_ELEMENTS if trois else _MODES_DEUX_ELEMENTS
    valeurs = {e.article.split()[-1].rstrip(")"): e.valeur for e in resultat.etapes
               if e.description.startswith("Mode de rupture")}
    gouverne = min(valeurs, key=valeurs.get) if valeurs else None
    acier = _cote_tete_en_acier(resultat)
    epaisseurs = (16, 24, 16) if trois else (22, 26) if acier is None else (10 if acier else 14, 34)
    cellule, haut, hauteur, glissement = 86, 14, 76, 10
    contenu = ""
    for k, mode in enumerate(modes):
        x0 = k * cellule + (cellule - sum(epaisseurs)) / 2
        x_plans = [x0 + sum(epaisseurs[:i + 1]) for i in range(len(epaisseurs) - 1)]
        y_fixe = haut + hauteur / 2
        y_bouge = y_fixe + glissement
        x_pointe = x0 + sum(epaisseurs[:-1]) + 0.8 * epaisseurs[-1]
        ligne, rotules = _forme_du_clou(mode, trois, x_plans, x0, x_pointe, y_fixe, y_bouge)
        x = x0
        for i, t in enumerate(epaisseurs):
            # L'élément qui glisse est décalé vers le bas (côté tête à 2 éléments, central à 3)
            decale = glissement if (i == 1 if trois else i == 0) else 0
            # Bois écrasé (gris) : entre le trou, qui suit l'élément, et le clou, dans cet élément
            trou = y_fixe + decale
            points = _decouper(ligne, x, x + t)
            if points and any(abs(py - trou) > 0.5 for _, py in points):
                poly = " ".join(f"{px:g},{py:g}" for px, py in points) + " " + " ".join(
                    f"{px:g},{trou:g}" for px, _ in reversed(points))
                contenu += f"<polygon points='{poly}' fill='#BBBBBB' stroke='none'/>"
            contenu += (f"<rect x='{x:g}' y='{haut + decale}' width='{t}' height='{hauteur}' "
                        f"stroke='{NOIR}' stroke-width='1.6'/>")
            if acier and i == 0:
                contenu += _hachures(x, haut + decale, t, hauteur, NOIR)
            x += t
        chemin = " ".join(f"{'M' if i == 0 else 'L'}{px:g} {py:g}" for i, (px, py) in enumerate(ligne))
        contenu += (f"<path d='{chemin}' stroke='{NOIR}' stroke-width='3' stroke-linejoin='round'/>"
                    f"<path d='M{ligne[0][0] - 1:g} {ligne[0][1] - 7:g} V{ligne[0][1] + 7:g}' stroke='{NOIR}' "
                    f"stroke-width='3'/>")
        contenu += "".join(f"<circle cx='{px:g}' cy='{py:g}' r='3.2' fill='{NOIR}'/>" for px, py in rotules)
        gras = " font-weight='bold'" if mode == gouverne else ""
        contenu += (f"<text x='{k * cellule + cellule / 2:g}' y='{haut + hauteur + glissement + 22}' "
                    f"text-anchor='middle' font-size='{TAILLE}' fill='{COULEUR_TEXTE}' {POLICE}{gras}>{mode})</text>")
        if mode == gouverne:
            contenu += (f"<rect x='{k * cellule + 3:g}' y='4' width='{cellule - 6}' "
                        f"height='{hauteur + glissement + 36}' rx='6' stroke='{accent}' stroke-width='2'/>")
    vue = f"0 0 {cellule * len(modes)} {haut + hauteur + glissement + 44}"
    return f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='{vue}' fill='none'>{contenu}</svg>"


def clou_en_arrachement(
    resultat: Resultat | None = None, principale: str = COULEUR_PRINCIPALE, accent: str = COULEUR_ACCENT
) -> str:
    """
    Figure de 12.9.4.2 (arrachement de la face d'un élément) : un clou planté dans la face, tiré dans son
    axe. Cote : L_p, la profondeur de pénétration dans l'élément côté pointe (12.9.4.2). Charge : P_fw vers
    le haut (symbole choisi par Gabriel, 30 déc. 2026 : la norme n'en donne pas). Traits noirs.

    Args:
        resultat (Resultat | None, optional): Trace (non utilisée : symboles seulement). Default to None.
        principale (str, optional): Non utilisée : les traits sont noirs (CLAUDE.md).
        accent (str, optional): Couleur de la charge et de la cote. Default to celle de la marque.

    Returns:
        str: SVG de la figure.
    """
    haut, epaisseur_1, epaisseur_2, x = 60, 20, 60, 120
    y_pointe = haut + epaisseur_1 + 44
    trait = f"stroke='{NOIR}' stroke-width='2'"
    return (
        f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='-10 0 280 {haut + epaisseur_1 + epaisseur_2 + 12}' "
        f"fill='none'>"
        # Élément côté tête (mince) et élément côté pointe, vus de côté
        f"<rect x='40' y='{haut}' width='160' height='{epaisseur_1}' {trait}/>"
        f"<rect x='0' y='{haut + epaisseur_1}' width='240' height='{epaisseur_2}' {trait}/>"
        # Clou : tête au-dessus de la face (soulevée), tige jusqu'à la pointe
        f"<path d='M{x - 2} {haut - 6} V{y_pointe - 6} L{x} {y_pointe} L{x + 2} {y_pointe - 6} V{haut - 6} Z' "
        f"fill='{NOIR}' stroke='{NOIR}'/>"
        f"<path d='M{x - 8} {haut - 7} H{x + 8}' stroke='{NOIR}' stroke-width='4'/>"
        # Charge d'arrachement dans l'axe du clou
        f"<path d='M{x} {haut - 12} V{haut - 46} M{x - 5} {haut - 39} L{x} {haut - 46} L{x + 5} {haut - 39}' "
        f"stroke='{accent}' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'/>"
        + _etiquette(x + 12, haut - 32, "P_fw", ancre="start")
        # L_p : de la face de l'élément côté pointe à la pointe
        + f"<path d='M{x + 4} {y_pointe} H{x + 70}' stroke='{accent}' stroke-width='0.8' stroke-dasharray='3 3'/>"
        + _cote_verticale(x + 64, haut + epaisseur_1, y_pointe, accent)
        + _etiquette(x + 72, (haut + epaisseur_1 + y_pointe) / 2 + 6, "L_p", ancre="start")
        + "</svg>"
    )


def vis_en_arrachement(
    resultat: Resultat, principale: str = COULEUR_PRINCIPALE, accent: str = COULEUR_ACCENT
) -> str:
    """
    Figure de 12.11.4 (arrachement des vis à bois), approuvée par Gabriel (30 déc. 2026) : une vis tirée dans son
    axe par la charge P_fw. Cote : L_pt, la partie filetée dans l'élément côté pointe (12.11.4.2).

    Si le filet commence dans l'élément côté tête, seule sa partie sous le joint est cotée, comme dans le calcul.
    Élément côté tête en acier : plus mince et hachuré, comme pour les clous.

    Args:
        resultat (Resultat): Trace de verifier_resistance_a_l_arrachement().
        principale (str, optional): Non utilisée : les traits sont noirs (CLAUDE.md).
        accent (str, optional): Couleur de la charge et de la cote. Default to celle de la marque.

    Returns:
        str: SVG de la figure.
    """
    acier = _sans_symbole(resultat, "Matériau de l'élément côté tête") == "Acier"
    # Le filet commence sous le joint si L_pt est plus petite que toute la pénétration de la vis
    penetration = _etape_sans_symbole(resultat, "Profondeur de pénétration de la vis")
    filet_sous_le_joint = _etape(resultat, "L_{pt}") < penetration - 1e-9
    haut, epaisseur_1, epaisseur_2, x = 60, 10 if acier else 20, 60, 120
    joint = haut + epaisseur_1
    y_pointe = joint + 48
    y_filet = joint + 14 if filet_sous_le_joint else haut + 0.6 * epaisseur_1
    y_cote = y_filet if filet_sous_le_joint else joint
    trait = f"stroke='{NOIR}' stroke-width='2'"
    rappel = f"stroke='{accent}' stroke-width='0.8' stroke-dasharray='3 3'"
    plaque = (_hachures(40, haut, 160, epaisseur_1, NOIR) if acier
              else f"<rect x='40' y='{haut}' width='160' height='{epaisseur_1}' {trait}/>")
    return (
        f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='-10 0 280 {joint + epaisseur_2 + 12}' fill='none'>"
        f"{plaque}<rect x='0' y='{joint}' width='240' height='{epaisseur_2}' {trait}/>"
        + _vis_dessinee(x, haut, y_filet, y_pointe)
        # Charge d'arrachement dans l'axe de la vis
        + f"<path d='M{x} {haut - 6} V{haut - 40} M{x - 5} {haut - 33} L{x} {haut - 40} L{x + 5} {haut - 33}' "
        f"stroke='{accent}' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'/>"
        + _etiquette(x + 12, haut - 26, "P_fw", ancre="start")
        + f"<path d='M{x + 6} {y_cote:g} H{x + 68} M{x + 4} {y_pointe} H{x + 68}' {rappel}/>"
        + _cote_verticale(x + 64, y_cote, y_pointe, accent)
        + _etiquette(x + 72, (y_cote + y_pointe) / 2 + 6, "L_pt", ancre="start")
        + "</svg>"
    )


def _boulon_en_coupe(x: float, y_tete: float, y_ecrou: float) -> str:
    """
    Boulon vertical vu de côté (figures approuvées par Gabriel, 30 déc. 2026) : tête et rondelle au-dessus de la
    face y_tete, tige cachée (traits interrompus) dans les éléments, rondelle et écrou sous la face y_ecrou.
    """
    contour = f"stroke='{NOIR}' stroke-width='1.5' fill='#FFFFFF'"
    pieces = (  # (x, y, largeur, hauteur) : rondelle, tête, rondelle, écrou et bout de la tige
        (x - 10, y_tete - 3, 20, 3), (x - 7, y_tete - 10, 14, 7),
        (x - 10, y_ecrou, 20, 3), (x - 7, y_ecrou + 3, 14, 7), (x - 3, y_ecrou + 10, 6, 4),
    )
    return "".join(f"<rect x='{a:g}' y='{b:g}' width='{c}' height='{d}' {contour}/>" for a, b, c, d in pieces) + (
        f"<path d='M{x - 3:g} {y_tete:g} V{y_ecrou:g} M{x + 3:g} {y_tete:g} V{y_ecrou:g}' {_TRAIT_CACHE}/>")


def _boulon_vu_de_face(x: float, y: float) -> str:
    """Boulon vu dans son axe : cercle et croix d'axe."""
    return (f"<circle cx='{x:g}' cy='{y:g}' r='5' stroke='{NOIR}' stroke-width='1.6' fill='#FFFFFF'/>"
            f"<path d='M{x - 8:g} {y:g} H{x + 8:g} M{x:g} {y - 8:g} V{y + 8:g}' stroke='{NOIR}' stroke-width='0.7'/>")


def _bout_casse(x: float, y1: float, y2: float) -> str:
    """Trait de coupure vertical : l'élément continue au-delà de la figure."""
    return (f"<path d='M{x:g} {y1 - 4:g} V{(y1 + y2) / 2 - 7:g} l-5 4 l10 6 l-5 4 V{y2 + 4:g}' stroke='{NOIR}' "
            f"stroke-width='1.2'/>")


def _fleche_verticale(x: float, y: float, longueur: float, accent: str) -> str:
    """Flèche de charge verticale qui part de y, vers le bas (longueur > 0) ou le haut (< 0)."""
    bout = y + longueur
    sens = 1 if longueur > 0 else -1
    return (f"<path d='M{x:g} {y:g} V{bout:g} M{x - 5:g} {bout - 7 * sens:g} L{x:g} {bout:g} "
            f"L{x + 5:g} {bout - 7 * sens:g}' stroke='{accent}' stroke-width='2' stroke-linecap='round' "
            f"stroke-linejoin='round'/>")


_TRAIT = f"stroke='{NOIR}' stroke-width='2'"
_TRAIT_CACHE = f"stroke='{NOIR}' stroke-width='1' stroke-dasharray='4 3'"
MAXIMUM_DESSINE = 3  # boulons par file et files dessinés au plus : la figure est schématique


def _groupe_de_boulons(resultat: Resultat) -> tuple[int, int]:
    """Attaches par file et files à dessiner, vues dans l'élément latéral (ou dans le seul élément en bois)."""
    n_c = next(d.valeur for d in resultat.donnees if d.description.startswith("Nombre d'attaches par file"))
    n_R = next(d.valeur for d in resultat.donnees if d.description.startswith("Nombre de files"))
    return min(int(n_c), MAXIMUM_DESSINE), min(int(n_R), MAXIMUM_DESSINE)


def boulons(resultat: Resultat, principale: str = COULEUR_PRINCIPALE, accent: str = COULEUR_ACCENT) -> str:
    """
    Figure de 12.4.4 (résistance latérale des boulons), approuvée par Gabriel (30 déc. 2026).

    - Plaques d'acier (hachurées) ou éléments en bois parallèles : élévation, avec les épaisseurs t_1 et t_2,
      puis vue en plan, avec la disposition (S_P, S_Q, e_P et a_L, figure 12.5).
    - Éléments en bois perpendiculaires : élévation, avec la disposition vue dans chaque élément, puis coupe.
    - Charge oblique, ou perpendiculaire avec des plaques d'acier : _boulons_a_angle() (approuvée le 31 déc. 2026).

    Élément latéral d'un seul côté pour un assemblage à deux éléments. En compression, les charges sont inversées et
    la distance d'extrémité est a. Au plus 3 files de 3 boulons sont dessinées.

    Args:
        resultat (Resultat): Trace de verifier_bois_sur_plaques_d_acier() ou de verifier_bois_sur_bois().
        principale (str, optional): Non utilisée : les traits sont noirs (CLAUDE.md).
        accent (str, optional): Couleur des charges et des cotes. Default to celle de la marque.

    Returns:
        str: SVG de la figure.
    """
    plaques = _sans_symbole(resultat, "Nombre de plaques d'acier")
    trois = plaques == 2 if plaques else str(_sans_symbole(resultat, "Nombre d'éléments")).startswith("3")
    traction = any(d.description.startswith("Distance de l'extrémité chargée") for d in resultat.donnees)
    if plaques:
        theta = _donnee(resultat, r"\theta")
        if theta:
            # Sens entré : à 90°, il n'y a pas d'extrémité chargée pour le déduire, mais la rive chargée en dépend
            traction = _sans_symbole(resultat, "Sens de la charge") == "Traction"
            return _boulons_a_angle(resultat, theta, True, trois, traction, accent)
    else:
        theta_1, theta_2 = _donnee(resultat, r"\theta_{(1)}"), _donnee(resultat, r"\theta_{(2)}")
        if theta_1 == 0 and 0 < theta_2 < 90:
            # Sens de la charge : celui de l'élément latéral, chargé dans son fil
            traction = any(d.description == "Distance de l'extrémité chargée (élément latéral)" for d in resultat.donnees)
            return _boulons_a_angle(resultat, theta_2, False, trois, traction, accent)
        if theta_1 != theta_2:
            return _boulons_perpendiculaires(resultat, trois, traction, accent)
    return _boulons_paralleles(resultat, bool(plaques), trois, traction, accent)


def _boulons_paralleles(resultat: Resultat, acier: bool, trois: bool, traction: bool, accent: str) -> str:
    """Élévation et vue en plan : plaques d'acier, ou éléments latéraux en bois, parallèles à l'élément principal."""
    n_c, n_R = _groupe_de_boulons(resultat)
    rappel = f"stroke='{accent}' stroke-width='0.8' stroke-dasharray='3 3'"
    distance_d_extremite = "a_L" if traction else "a"
    colonnes = [110 + 55 * i for i in range(n_c)]
    x_lateral, x_bout = colonnes[-1] + 50, colonnes[-1] + 135  # fin de l'élément latéral et de la figure

    # --- Élévation : élément(s) latéral(aux) et élément principal, de x = 60 à x_bout
    y_1, t_1, t_2 = (40, 9, 40) if acier else (30, 22, 34)
    y_2 = y_1 + t_1
    y_3 = y_2 + t_2
    lateraux = [y_1, y_3] if trois else [y_1]
    dessin = [f"<path d='M{x_bout} {y_2} H60 V{y_3} H{x_bout}' {_TRAIT}/>", _bout_casse(x_bout, y_2, y_3)]
    for y in lateraux:
        if acier:
            dessin.append(_hachures(0, y, x_lateral, t_1, NOIR))
        else:
            dessin += [f"<path d='M0 {y} H{x_lateral} V{y + t_1} H0' {_TRAIT}/>", _bout_casse(0, y, y + t_1)]
        # Charge dans l'élément latéral, vers la gauche en traction
        milieu = y + t_1 / 2
        dessin += [_fleche_horizontale(-44, milieu, -30, accent) if traction
                   else _fleche_horizontale(-74, milieu, 30, accent),
                   _cote_verticale(-14, y, y + t_1, accent), _etiquette(-20, milieu + 6, "t_1", "end")]
    dessin += [_boulon_en_coupe(x, y_1, y_3 + (t_1 if trois else 0)) for x in colonnes]
    milieu = (y_2 + y_3) / 2
    dessin += [
        _etiquette(-62, milieu + 5 if trois else y_1 + t_1 / 2 - 12, "N_f"),
        _fleche_horizontale(x_bout + 46, milieu, 30, accent) if traction
        else _fleche_horizontale(x_bout + 76, milieu, -30, accent),
        _etiquette(x_bout + 64, milieu - 14, "N_f"),
        _cote_verticale(x_bout + 18, y_2, y_3, accent), _etiquette(x_bout + 26, milieu + 6, "t_2", "start"),
    ]

    # --- Vue en plan
    y, hauteur = 170, 44 + 40 * (n_R - 1)
    files = [y + 22 + 40 * j for j in range(n_R)]
    if acier:
        dessin += [f"<path d='M{x_bout} {y} H60 V{y + hauteur} H{x_bout}' {_TRAIT}/>",
                   f"<rect x='0' y='{y + 8}' width='{x_lateral}' height='{hauteur - 16}' {_TRAIT_CACHE}/>"]
    else:
        dessin += [f"<path d='M0 {y} H{x_bout} M0 {y + hauteur} H{x_bout} M{x_lateral} {y} V{y + hauteur}' {_TRAIT}/>",
                   f"<path d='M60 {y} V{y + hauteur}' {_TRAIT_CACHE}/>", _bout_casse(0, y, y + hauteur)]
    dessin.append(_bout_casse(x_bout, y, y + hauteur))
    dessin += [_boulon_vu_de_face(x, j) for x in colonnes for j in files]
    # Cotes parallèles au fil : a_L de l'élément principal, S_P, puis a_L de l'élément latéral en bois
    reperes = [60, *colonnes[:2]] + ([] if acier else [x_lateral])
    intervalles = [(60, colonnes[0], distance_d_extremite)]
    if n_c > 1:
        intervalles.append((colonnes[0], colonnes[1], "S_P"))
    if not acier:
        intervalles.append((colonnes[-1], x_lateral, distance_d_extremite))
        reperes.append(colonnes[-1])
    dessin.append("<path d='" + " ".join(
        f"M{x} {y + 12 if x in colonnes else y - 2} V{y - 20}" for x in sorted(set(reperes))) + f"' {rappel}/>")
    for x1, x2, symbole in intervalles:
        dessin += [_cote_horizontale(x1, x2, y - 16, accent), _etiquette((x1 + x2) / 2, y - 23, symbole)]
    # Cotes perpendiculaires au fil : e_P, S_Q et e_P
    dessin.append("<path d='" + " ".join(f"M102 {j} H-18" for j in files) + f"' {rappel}/>")
    limites = [y, *files, y + hauteur]
    symboles = ["e_P", *["S_Q"] * (n_R - 1), "e_P"]
    for y1, y2, symbole in zip(limites, limites[1:], symboles):
        dessin += [_cote_verticale(-14, y1, y2, accent), _etiquette(-20, (y1 + y2) / 2 + 6, symbole, "end")]
    return (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='-90 12 {x_bout + 180} {y + hauteur}' fill='none'>"
            + "".join(dessin) + "</svg>")


def _boulons_perpendiculaires(resultat: Resultat, trois: bool, traction: bool, accent: str) -> str:
    """
    Élévation (élément principal horizontal, éléments latéraux verticaux chargés parallèlement à leur fil), puis
    coupe avec les épaisseurs. La rive chargée e_Q de l'élément principal est du côté où pousse la charge : en bas
    si l'élément latéral est tiré vers le bas, en haut s'il est en compression.
    """
    n_c, n_R = _groupe_de_boulons(resultat)
    rappel = f"stroke='{accent}' stroke-width='0.8' stroke-dasharray='3 3'"
    marge = 32 if n_R == 1 else 20  # distance e_P de l'élément latéral
    largeur = 2 * marge + 44 * (n_R - 1)
    x_1, x_2 = 120 - largeur / 2, 120 + largeur / 2
    colonnes = [x_1 + marge + 44 * i for i in range(n_R)]
    marge_haut, marge_bas = (20, 34) if traction else (34, 20)
    rangees = [60 + marge_haut + 36 * j for j in range(n_c)]
    y_2 = rangees[-1] + marge_bas  # bas de l'élément principal, dont le haut est à y = 60
    y_bas = y_2 + 55  # bas des éléments latéraux
    fleche = (y_bas + 17, 32) if traction else (y_bas + 49, -32)

    dessin = [
        f"<path d='M0 60 H{x_1:g} M{x_2:g} 60 H240 M0 {y_2} H{x_1:g} M{x_2:g} {y_2} H240' {_TRAIT}/>",
        f"<path d='M{x_1:g} 60 H{x_2:g} M{x_1:g} {y_2} H{x_2:g}' {_TRAIT_CACHE}/>",
        _bout_casse(0, 60, y_2), _bout_casse(240, 60, y_2),
        f"<path d='M{x_1:g} {y_bas} V40 H{x_2:g} V{y_bas}' {_TRAIT}/>",
        f"<path d='M{x_1 - 6:g} {y_bas} H112 l4 -5 l8 10 l4 -5 H{x_2 + 6:g}' stroke='{NOIR}' stroke-width='1.2'/>",
        *(_boulon_vu_de_face(x, y) for x in colonnes for y in rangees),
        _fleche_verticale(120, *fleche, accent), _etiquette(134, y_bas + 41, "N_f", "start"),
    ]
    # Disposition vue dans l'élément principal (à gauche)
    dessin.append("<path d='" + " ".join(f"M{x_1 + 12:g} {y} H-18" for y in rangees) + f"' {rappel}/>")
    limites = [60, *rangees, y_2]
    symboles = ["e_P" if traction else "e_Q", *["S_Q"] * (n_c - 1), "e_Q" if traction else "e_P"]
    for y1, y2, symbole in zip(limites, limites[1:], symboles):
        dessin += [_cote_verticale(-14, y1, y2, accent), _etiquette(-21, (y1 + y2) / 2 + 6, symbole, "end")]
    # Disposition vue dans l'élément latéral (à droite et en haut)
    dessin.append(f"<path d='M{x_2 + 2:g} 40 H262 "
                  + " ".join(f"M{colonnes[-1] + 8:g} {y} H262" for y in rangees[:2]) + f"' {rappel}/>")
    limites = [40, *rangees[:2]]
    for y1, y2, symbole in zip(limites, limites[1:], ["a_L" if traction else "a", "S_P"]):
        dessin += [_cote_verticale(258, y1, y2, accent), _etiquette(266, (y1 + y2) / 2 + 6, symbole, "start")]
    dessin.append(f"<path d='M{x_1:g} 38 V18 M{x_2:g} 38 V18 "
                  + " ".join(f"M{x:g} {rangees[0] - 8} V18" for x in colonnes) + f"' {rappel}/>")
    limites = [x_1, *colonnes, x_2]
    for x1, x2, symbole in zip(limites, limites[1:], ["e_P", *["S_Q"] * (n_R - 1), "e_P"]):
        dessin += [_cote_horizontale(x1, x2, 22, accent), _etiquette((x1 + x2) / 2, 14, symbole)]

    # Coupe : élément latéral, élément principal et, à trois éléments, l'autre élément latéral
    lateraux = [340, 394] if trois else [340]
    x_fin = 414 if trois else 394
    dessin.append(f"<rect x='360' y='60' width='34' height='{y_2 - 60}' {_TRAIT}/>")
    for x in lateraux:
        dessin += [f"<rect x='{x}' y='40' width='20' height='{y_bas - 40}' {_TRAIT}/>",
                   _fleche_verticale(x + 10, *fleche, accent)]
    centre, demi = (340 + x_fin) / 2, (x_fin - 340) / 2
    dessin += [f"<g transform='rotate(-90 {centre:g} {y})'>{_boulon_en_coupe(centre, y - demi, y + demi)}</g>"
               for y in rangees]
    epaisseurs = [(340, 360, "t_1"), (360, 394, "t_2"), (394, 414, "t_1")][:3 if trois else 2]
    for x1, x2, symbole in epaisseurs:
        dessin += [_cote_horizontale(x1, x2, 22, accent), _etiquette((x1 + x2) / 2, 14, symbole)]
    dessin.append("<path d='" + " ".join(f"M{x} {38 if x != 394 or trois else 58} V18"
                                         for x in (340, 360, 394, *([414] if trois else []))) + f"' {rappel}/>")
    dessin.append(_etiquette(377 if trois else 366, y_bas + 41, "N_f", "middle" if trois else "start"))
    return (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='-55 -4 {x_fin + 85} {y_bas + 62}' fill='none'>"
            + "".join(dessin) + "</svg>")


def _boulons_a_angle(
    resultat: Resultat, theta: float, acier: bool, trois: bool, traction: bool, accent: str
) -> str:
    """
    Charge à un angle theta du fil de l'élément principal (horizontal), comme les clous (_clous_a_angle()) : élévation,
    puis coupe avec les épaisseurs. Figures approuvées par Gabriel (31 déc. 2026).

    Les boulons sont aux croisements de deux familles de lignes : parallèles au fil de l'élément principal et
    parallèles à l'élément incliné (élément latéral en bois ou plaque d'acier). Le groupe est centré sur le croisement
    des deux axes. Une plaque d'acier n'a pas de fil : seules les cotes du bois sont données et l'élément en bois se
    termine à droite de l'assemblage, à la distance a_L (ou a) du boulon le plus près. Un angle de moins de 25° est
    dessiné à 25°.
    """
    n_c, n_R = _groupe_de_boulons(resultat)
    # Lignes parallèles à l'élément incliné, puis à l'élément principal. Plaques : n_c et n_R sont ceux du bois.
    n_1, n_2 = (n_c, n_R) if acier else (n_R, n_c)
    alpha = math.radians(max(theta, 25))
    sin, cos = math.sin(alpha), math.cos(alpha)
    rappel = f"stroke='{accent}' stroke-width='0.8' stroke-dasharray='3 3'"
    extremite = "a_L" if traction and theta < 90 else "a"  # 90° : pas d'extrémité chargée (tableau 12.16)

    def lignes(nombre: int) -> list[float]:
        return [40 * (i - (nombre - 1) / 2) for i in range(nombre)]

    lignes_1, lignes_2 = lignes(n_1), lignes(n_2)
    demi_1, demi_2 = max(30, lignes_1[-1] + 22), max(34, lignes_2[-1] + 26)  # demi-hauteurs des deux éléments

    # Repère : origine au centre du groupe, y vers le bas. Un point de l'élément incliné est donné par u (le long de
    # l'élément, vers le haut à droite) et v (en travers).
    def point(u: float, v: float) -> tuple[float, float]:
        return u * cos + v * sin, -u * sin + v * cos

    def u_a(y: float, v: float) -> float:
        """Position u, sur la ligne v, du point qui est à la hauteur y."""
        return (v * cos - y) / sin

    def trace(*points: tuple[float, float]) -> str:
        return " L".join(f"{x:.1f} {y:.1f}" for x, y in points)

    grille = {(i, j): point(u_a(y, v), v) for i, v in enumerate(lignes_1) for j, y in enumerate(lignes_2)}
    # Arc de l'angle : assez grand pour que « θ » soit à côté de l'élément incliné
    rayon = max(104, demi_1 + 64, (demi_1 + 16) / math.sin(0.64 * alpha) - 13)
    haut = max(u_a(-demi_2, demi_1) + 60, rayon + 12)
    y_bout = demi_2 + 34  # bout de l'élément latéral en bois, coupé parallèle à l'élément principal
    if acier:
        bas = u_a(demi_2, -demi_1) - 6
        coins = [point(haut, -demi_1), point(bas, -demi_1), point(bas, demi_1), point(haut, demi_1)]
    else:
        coins = [point(haut, -demi_1), point(u_a(y_bout, -demi_1), -demi_1), point(u_a(y_bout, demi_1), demi_1),
                 point(haut, demi_1)]
    x_gauche = min(x for x, _ in coins) - 40
    x_boulon = grille[n_1 - 1, 0][0]  # boulon le plus à droite
    x_droite = max(rayon + 38, x_boulon + 80, point(u_a(-demi_2, demi_1), demi_1)[0] + 30)

    # --- Élément incliné, puis élément principal : rives pleines à côté, cachées dessous
    dessin = [f"<path d='M{trace(*coins)}{' Z' if acier else ''}' {_TRAIT}/>"]
    if not acier:
        coupure = [(haut, -demi_1 - 5), (haut, -7), (haut + 6, -3.5), (haut - 6, 3.5), (haut, 7), (haut, demi_1 + 5)]
        dessin.append(f"<path d='M{trace(*(point(u, v) for u, v in coupure))}' stroke='{NOIR}' stroke-width='1.2'/>")
    for y in (-demi_2, demi_2):
        x1, x2 = point(u_a(y, -demi_1), -demi_1)[0], point(u_a(y, demi_1), demi_1)[0]
        dessin.append(f"<path d='M{x_gauche:.1f} {y:g} H{x1:.1f} M{x2:.1f} {y:g} H{x_droite:.1f}' {_TRAIT}/>"
                      f"<path d='M{x1:.1f} {y:g} H{x2:.1f}' {_TRAIT_CACHE}/>")
    dessin.append(_bout_casse(round(x_gauche, 1), -demi_2, demi_2))
    dessin.append(f"<path d='M{x_droite:.1f} {-demi_2:g} V{demi_2:g}' {_TRAIT}/>" if acier
                  else _bout_casse(round(x_droite, 1), -demi_2, demi_2))
    dessin += [_boulon_vu_de_face(round(x, 1), round(y, 1)) for x, y in grille.values()]

    # --- Charge N_f dans l'axe de l'élément incliné : vers le haut en traction, vers le bas en compression
    depart, bout = (haut + 52, haut + 84) if traction else (haut + 84, haut + 52)
    recul = bout + (-7 if traction else 7)
    pointe = trace(point(recul, -5), point(bout, 0), point(recul, 5))
    dessin.append(f"<path d='M{trace(point(depart, 0), point(bout, 0))} M{pointe}' stroke='{accent}' stroke-width='2' "
                  f"stroke-linecap='round' stroke-linejoin='round'/>")
    x_N_f, y_N_f = point(haut + 74, -20)
    dessin.append(_etiquette(round(x_N_f), round(y_N_f + 4), "N_f", "end"))

    # --- Élément latéral en bois : e_P, S_Q et e_P en travers de son fil, puis S_P et a_L le long de son fil
    if not acier:
        def cote(debut: tuple[float, float], fin: tuple[float, float], nom: str, dx: float, dy: float) -> str:
            (xa, ya), (xb, yb) = debut, fin
            return (_cote_oblique(xa, ya, xb, yb, accent)
                    + _etiquette(round((xa + xb) / 2 + dx), round((ya + yb) / 2 + dy + 6), nom))

        limites = [-demi_1, *lignes_1, demi_1]
        for v1, v2, nom in zip(limites, limites[1:], ["e_P", *["S_Q"] * (n_1 - 1), "e_P"]):
            dessin.append(cote(point(haut + 14, v1), point(haut + 14, v2), nom, 13 * cos + 5, -13 * sin))
        dessin += [f"<path d='M{trace(grille[i, 0], point(haut + 14, v))}' {rappel}/>" for i, v in enumerate(lignes_1)]
        v = lignes_1[-1]
        reperes = [u_a(y, v) for y in (*lignes_2, y_bout)]
        dessin += [f"<path d='M{trace(point(u, v), point(u, demi_1 + 20))}' {rappel}/>" for u in reperes]
        for u1, u2, nom in zip(reperes, reperes[1:], [*["S_P"] * (n_2 - 1), extremite]):
            dessin.append(cote(point(u1, demi_1 + 16), point(u2, demi_1 + 16), nom, 16 * sin, 14 * cos))

    # --- Élément principal, en travers de son fil : la rive chargée e_Q est du côté où pousse la charge
    x_cote = round(x_gauche - 20, 1)
    limites = [-demi_2, *lignes_2, demi_2]
    symboles = ["e_Q" if traction else "e_P", *["S_Q"] * (n_2 - 1), "e_P" if traction else "e_Q"]
    for y1, y2, nom in zip(limites, limites[1:], symboles):
        dessin += [_cote_verticale(x_cote, y1, y2, accent), _etiquette(x_cote - 8, (y1 + y2) / 2 + 6, nom, "end")]
    dessin.append(f"<path d='M{x_gauche - 4:.1f} {-demi_2:g} H{x_cote - 4} M{x_gauche - 4:.1f} {demi_2:g} H{x_cote - 4} "
                  + " ".join(f"M{grille[0, j][0] - 9:.1f} {y:g} H{x_cote - 4}" for j, y in enumerate(lignes_2))
                  + f"' {rappel}/>")
    # Le long de son fil : S_P et, avec des plaques, la distance du boulon le plus près au bout
    derniere = n_2 - 1
    y_cote = max(y for _, y in coins) + 24 if acier else y_bout + 30
    cotes = [(grille[i, derniere][0], grille[i + 1, derniere][0], "S_P") for i in range(n_1 - 1)]
    reperes = [(grille[i, derniere][0], lignes_2[-1] + 9) for i in range(n_1)] if n_1 > 1 else []
    if acier:
        # Si un S_P est sous le boulon le plus à droite, a_L est une ligne plus bas
        y_extremite = y_cote if not cotes or x_boulon > cotes[-1][1] + 12 else y_cote + 34
        dessin.append(f"<path d='M{x_boulon:.1f} {lignes_2[0] + 9:g} V{y_extremite + 4:.1f} M{x_droite:.1f} "
                      f"{demi_2 + 3:g} V{y_extremite + 4:.1f}' {rappel}/>")
        dessin += [_cote_horizontale(round(x_boulon, 1), round(x_droite, 1), round(y_extremite, 1), accent),
                   _etiquette(round((x_boulon + x_droite) / 2), round(y_extremite + 20), extremite)]
    else:
        y_extremite = y_cote
    if reperes:
        dessin.append("<path d='" + " ".join(f"M{x:.1f} {y:g} V{y_cote + 4:.1f}" for x, y in reperes) + f"' {rappel}/>")
    for x1, x2, nom in cotes:
        dessin += [_cote_horizontale(round(x1, 1), round(x2, 1), round(y_cote, 1), accent),
                   _etiquette(round((x1 + x2) / 2), round(y_cote + 20), nom)]

    # --- Angle entre la charge et le fil de l'élément principal ; « θ » plus bas s'il tombait sur la rive du haut
    angle_du_theta = 0.36 * alpha
    if abs((rayon + 13) * math.sin(angle_du_theta) - demi_2) < 16:
        angle_du_theta = math.asin((demi_2 - 16) / (rayon + 13))
    dessin.append(
        f"<path d='M0 0 H{rayon + 14:.1f} M{trace((0, 0), point(haut, 0))}' {rappel}/>"
        f"<path d='M{rayon:.1f} 0 A{rayon:.1f} {rayon:.1f} 0 0 0 {trace(point(rayon, 0))}' stroke='{accent}' "
        f"stroke-width='1.2'/>"
        + _etiquette(round((rayon + 13) * math.cos(angle_du_theta)), round(-(rayon + 13) * math.sin(angle_du_theta) + 6), "θ")
    )

    # --- Coupe : épaisseurs, boulons à l'horizontale
    x0 = round(max(x_droite, point(haut + 84, demi_1)[0]) + 70)
    t_1 = 9 if acier else 20
    x1, x2 = x0 + t_1, x0 + t_1 + 34
    dessin.append(f"<rect x='{x1}' y='{-demi_2:g}' width='34' height='{2 * demi_2:g}' {_TRAIT}/>")
    for x in ([x0, x2] if trois else [x0]):
        dessin.append(_hachures(x, -demi_2 - 14, t_1, 2 * demi_2 + 28, NOIR) if acier else
                      f"<rect x='{x}' y='{-demi_2 - 14:g}' width='{t_1}' height='{2 * demi_2 + 28:g}' {_TRAIT}/>")
    x_fin = x2 + (t_1 if trois else 0)
    centre, demi = (x0 + x_fin) / 2, (x_fin - x0) / 2
    dessin += [f"<g transform='rotate(-90 {centre:g} {y:g})'>{_boulon_en_coupe(centre, y - demi, y + demi)}</g>"
               for y in lignes_2]
    y_t = -demi_2 - 30
    dessin.append("<path d='" + " ".join(f"M{x} {y_t + 14:g} V{y_t - 4:g}" for x in (x0, x1, x2)) + f"' {rappel}/>")
    dessin += [_cote_horizontale(x0, x1, y_t, accent), _cote_horizontale(x1, x2, y_t, accent),
               _etiquette((x0 + x1) / 2 - (4 if acier else 0), y_t - 8, "t_1"), _etiquette((x1 + x2) / 2, y_t - 8, "t_2")]

    # Cadre : tous les points, avec la place des étiquettes
    y_haut = min(point(haut + 84, 0)[1] - 8, y_N_f - 16, point(haut + 30, -demi_1)[1] - 14, y_t - 28)
    x_debut = x_cote - 42
    return (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='{x_debut:.0f} {y_haut:.0f} {x_fin + 24 - x_debut:.0f} "
            f"{y_extremite + 32 - y_haut:.0f}' fill='none'>" + "".join(dessin) + "</svg>")


# --- Résistance au feu (annexe B) : figure approuvée par Gabriel (27 déc. 2026), traits et cotes noirs

@functools.lru_cache(maxsize=16)  # 8 cas seulement : dessinée une fois, relue à chaque passage de la page
def section_au_feu(faces_laterales: int, faces_dessus_dessous: int) -> str:
    """
    Section exposée au feu, vue en bout (figure B.3, p. 351, avec les couches de B.4 et de B.5) : couche carbonisée
    hachurée, couche de résistance nulle grise, section effective blanche. Pas à l'échelle, symboles seulement.

    Une seule face exposée d'une paire : la face latérale de gauche ou le dessous (dessus protégé par le
    plancher, note de B.6.1, p. 350). Une face protégée est couverte d'une bande grise.

    Args:
        faces_laterales (int): Faces latérales exposées : 0, 1 ou 2 (de part et d'autre de b).
        faces_dessus_dessous (int): Faces exposées parmi le dessus et le dessous : 0, 1 ou 2.

    Returns:
        str: SVG de la figure.
    """
    x0, y0, largeur, hauteur = 46, 24, 120, 136  # section initiale, en unités du SVG
    carbonisee, nulle = 21, 11  # épaisseurs dessinées des deux couches
    protection = 12  # épaisseur dessinée d'une bande de protection
    x1, y1 = x0 + largeur, y0 + hauteur
    gauche, droite = faces_laterales >= 1, faces_laterales == 2
    dessus, dessous = faces_dessus_dessous == 2, faces_dessus_dessous >= 1
    # Un coin est exposé si deux faces voisines le sont : x_c,n (B.4.4), sinon x_c,0 (B.4.3)
    x_c = "x_c,n" if faces_laterales and faces_dessus_dessous else "x_c,0"

    def rectangle(retrait: float, fond: str, epaisseur: float) -> str:
        """Section moins « retrait » sur chaque face exposée."""
        x, y = x0 + retrait * gauche, y0 + retrait * dessus
        l, h = x1 - retrait * droite - x, y1 - retrait * dessous - y
        return f"<rect x='{x}' y='{y}' width='{l}' height='{h}' fill='{fond}' stroke='{NOIR}' stroke-width='{epaisseur}'/>"

    def bande(x: float, y: float, l: float, h: float) -> str:
        return f"<rect x='{x}' y='{y}' width='{l}' height='{h}' fill='{GRIS_PROTECTION}' stroke='{NOIR}'/>"

    dessin = [
        _hachures(x0, y0, largeur, hauteur, NOIR),
        rectangle(carbonisee, GRIS_RESISTANCE_NULLE, 1),
        rectangle(carbonisee + nulle, "#FFFFFF", 2),
    ]
    # Faces protégées. Le plancher dépasse de chaque côté, comme sur la figure approuvée
    if not dessus:
        dessin.append(bande(x0 - 18, y0 - protection, largeur + 36, protection))
    if not dessous:
        dessin.append(bande(x0 - 18, y1, largeur + 36, protection))
    if not gauche:
        dessin.append(bande(x0 - protection, y0, protection, hauteur))
    if not droite:
        dessin.append(bande(x1, y0, protection, hauteur))

    # Cotes des couches : sous la section pour les faces latérales, à droite pour le dessous. Les étiquettes des
    # deux couches voisines sont un peu écartées pour ne pas se toucher
    y = y1 + 12 + (0 if dessous else protection)
    if gauche:
        dessin += [
            _cote_horizontale(x0, x0 + carbonisee, y, NOIR),
            _cote_horizontale(x0 + carbonisee, x0 + carbonisee + nulle, y, NOIR),
            _etiquette(x0 + carbonisee / 2 - 5, y + 20, x_c),
            _etiquette(x0 + carbonisee + nulle / 2 + 5, y + 20, "x_t"),
        ]
    if droite:
        dessin += [
            _cote_horizontale(x1 - carbonisee, x1, y, NOIR),
            _cote_horizontale(x1 - carbonisee - nulle, x1 - carbonisee, y, NOIR),
            _etiquette(x1 - carbonisee / 2 + 7, y + 20, x_c),
            _etiquette(x1 - carbonisee - nulle / 2 - 5, y + 20, "x_t"),
        ]
    if dessous:
        x = x1 + 12 + (0 if droite else protection)
        dessin += [
            _cote_verticale(x, y1 - carbonisee, y1, NOIR),
            _cote_verticale(x, y1 - carbonisee - nulle, y1 - carbonisee, NOIR),
            _etiquette(x + 8, y1 - carbonisee / 2 + 6, x_c, ancre="start"),
            _etiquette(x + 8, y1 - carbonisee - nulle / 2 - 1, "x_t", ancre="start"),
        ]
    # Section initiale : b et d
    y_b = y + 34 if gauche else y
    dessin += [
        _cote_horizontale(x0, x1, y_b, NOIR), _etiquette((x0 + x1) / 2, y_b + 18, "b"),
        _cote_verticale(x0 - 24, y0, y1, NOIR), _etiquette(x0 - 36, (y0 + y1) / 2 + 5, "d"),
    ]

    # Légende, à droite ; « Plancher » seulement si le dessus est la seule face protégée
    protegees = [not dessus, not dessous, not gauche, not droite]
    legende = [
        (None, ("Couche", "carbonisée")),
        (GRIS_RESISTANCE_NULLE, ("Couche de", "résistance nulle")),
        ("#FFFFFF", ("Section", "effective")),
    ]
    if any(protegees):
        legende.append((
            GRIS_PROTECTION,
            ("Plancher", "(dessus protégé)") if protegees == [True, False, False, False] else ("Face", "protégée"),
        ))
    for i, (fond, lignes) in enumerate(legende):
        y = y0 + 4 + i * 38
        dessin.append(
            _hachures(238, y, 18, 18, NOIR) if fond is None
            else f"<rect x='238' y='{y}' width='18' height='18' fill='{fond}' stroke='{NOIR}'/>"
        )
        dessin += [
            f"<text x='264' y='{y + 7 + 14 * j}' font-size='13' fill='{COULEUR_TEXTE}' {POLICE}>{ligne}</text>"
            for j, ligne in enumerate(lignes)
        ]
    return (
        f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 6 370 {y_b + 20:g}' fill='none'>"
        + "".join(dessin) + "</svg>"
    )


def resistance_au_feu(
    resultat: Resultat, principale: str = COULEUR_PRINCIPALE, accent: str = COULEUR_ACCENT
) -> str | None:
    """
    B.6.3 Figure d'une vérification au feu : section_au_feu() selon les faces exposées de la trace.

    Args:
        resultat (Resultat): Trace d'une vérification de B.6.3 (flexion, cisaillement, compression ou traction).
        principale, accent (str, optional): Non utilisées : les traits et les cotes sont noirs.

    Returns:
        str | None: SVG de la figure, ou None si la trace ne donne pas les faces exposées.
    """
    # La compression nomme les faces selon la dimension qu'elles bornent (poteau : ni dessus ni dessous)
    laterales = _sans_symbole(resultat, "Faces latérales exposées")
    if laterales is None:
        laterales = _sans_symbole(resultat, "Faces exposées qui bornent la largeur b")
    dessus_dessous = _sans_symbole(resultat, "Faces exposées (dessus et dessous)")
    if dessus_dessous is None:
        dessus_dessous = _sans_symbole(resultat, "Faces exposées qui bornent la hauteur d")
    if laterales is None or dessus_dessous is None:
        return None
    return section_au_feu(int(laterales), int(dessus_dessous))


# Figure de chaque vérification, selon l'article de la trace
def _tire_fond_dessine(x: float, y_face: float, y_filet: float, y_pointe: float) -> str:
    """
    Tire-fond vertical : tête hexagonale et rondelle sur la face y_face, tige lisse jusqu'à y_filet, puis filet jusqu'à la
    pointe effilée en y_pointe.
    """
    filets = " ".join(f"M{x - 5:g} {y + 3:.1f} L{x + 5:g} {y:.1f}"
                      for y in range(math.ceil(y_filet), int(y_pointe - 9), 5))
    contour = f"stroke='{NOIR}' stroke-width='1.5' fill='#FFFFFF'"
    return (f"<path d='M{x - 3:g} {y_face:g} V{y_pointe - 9:g} L{x:g} {y_pointe:g} L{x + 3:g} {y_pointe - 9:g} "
            f"V{y_face:g} Z' stroke='{NOIR}' stroke-width='1.2' fill='#FFFFFF'/>"
            f"<path d='{filets}' stroke='{NOIR}' stroke-width='1.3'/>"
            f"<rect x='{x - 10:g}' y='{y_face - 3:g}' width='20' height='3' {contour}/>"
            f"<path d='M{x - 7:g} {y_face - 3:g} V{y_face - 10:g} H{x + 7:g} V{y_face - 3:g} Z "
            f"M{x - 3:g} {y_face - 3:g} V{y_face - 10:g} M{x + 3:g} {y_face - 3:g} V{y_face - 10:g}' {contour}/>")


def tire_fond(resultat: Resultat, principale: str = COULEUR_PRINCIPALE, accent: str = COULEUR_ACCENT) -> str:
    """
    Figure de 12.6.5 (résistance latérale des tire-fond), sur le modèle des boulons : élévation, avec t_1 et la pénétration
    t_2 (sans la pointe effilée, 12.6.3.1), puis vue en plan, avec la disposition (figure 12.11).

    Une plaque d'acier est hachurée. Charge parallèle au fil : N_f dans les deux vues ; sinon, N_f et son angle theta avec
    le fil sont dans la vue en plan seulement. Au plus 3 files de 3 tire-fond sont dessinées.

    Args:
        resultat (Resultat): Trace de verifier_plaque_d_acier_sur_bois() ou de verifier_bois_sur_bois() (12.6.5).
        principale (str, optional): Non utilisée : les traits sont noirs (CLAUDE.md).
        accent (str, optional): Couleur de la charge et des cotes. Default to celle de la marque.

    Returns:
        str: SVG de la figure.
    """
    acier = any(d.description == "Épaisseur de la plaque d'acier" for d in resultat.donnees)
    theta = _donnee(resultat, r"\theta") or 0
    # Sens entré (absent à 90°, où aucune extrémité n'est chargée)
    traction = next((d.valeur == "Traction" for d in resultat.donnees if d.description.startswith("Sens de la charge")),
                    False)
    n_c = min(int(next(d.valeur for d in resultat.donnees if d.description.startswith("Nombre de tire-fond par file"))),
              MAXIMUM_DESSINE)
    n_R = min(int(_sans_symbole(resultat, "Nombre de files")), MAXIMUM_DESSINE)
    extremite = "a_L" if traction else "a"
    rappel = f"stroke='{accent}' stroke-width='0.8' stroke-dasharray='3 3'"
    colonnes = [110 + 55 * i for i in range(n_c)]
    x_lateral, x_bout = colonnes[-1] + 50, colonnes[-1] + 135  # fin de l'élément latéral et de la figure

    # --- Élévation : élément latéral sur l'élément principal
    y_1, t_1, t_2 = 40, 10 if acier else 24, 72
    y_2 = y_1 + t_1
    y_3 = y_2 + t_2
    y_pointe = y_2 + 60
    dessin = [f"<path d='M{x_bout} {y_2} H60 V{y_3} H{x_bout}' {_TRAIT}/>", _bout_casse(x_bout, y_2, y_3)]
    # Plaque d'acier sous une charge à un angle : dessinée autour du groupe, pour ne pas suggérer sa direction, que le
    # calcul ne connaît pas
    x_plaque, largeur_plaque = ((colonnes[0] - 22, colonnes[-1] - colonnes[0] + 44) if acier and theta else
                                (0, x_lateral))
    if acier:
        dessin.append(_hachures(x_plaque, y_1, largeur_plaque, t_1, NOIR))
    else:
        dessin += [f"<path d='M0 {y_1} H{x_lateral} V{y_2} H0' {_TRAIT}/>", _bout_casse(0, y_1, y_2)]
    dessin += [_tire_fond_dessine(x, y_1, y_2 + 12, y_pointe) for x in colonnes]
    x_t_2 = x_bout + 18
    dessin += [
        _cote_verticale(x_plaque - 14, y_1, y_2, accent), 
        # Plaque autour du groupe : étiquette au-dessus de la face du bois
        _etiquette(x_plaque - 20, y_2 - 6 if acier and theta else y_1 + t_1 / 2 + 6, "t_1", "end"),
        # t_2 s'arrête au début de la pointe effilée
        f"<path d='M{colonnes[-1] + 6} {y_pointe - 9} H{x_t_2 + 4} M{x_bout + 4} {y_2} H{x_t_2 + 4}' {rappel}/>",
        _cote_verticale(x_t_2, y_2, y_pointe - 9, accent), _etiquette(x_t_2 + 8, (y_2 + y_pointe - 9) / 2 + 6, "t_2", "start"),
    ]
    if theta == 0:
        milieu, y_bois = y_1 + t_1 / 2, (y_2 + y_3) / 2
        dessin += [
            _fleche_horizontale(-44, milieu, -30, accent) if traction else _fleche_horizontale(-74, milieu, 30, accent),
            _etiquette(-60, milieu - 14, "N_f"),
            _fleche_horizontale(x_bout + 50, y_bois, 30, accent) if traction
            else _fleche_horizontale(x_bout + 80, y_bois, -30, accent),
            _etiquette(x_bout + 66, y_bois - 14, "N_f"),
        ]

    # --- Vue en plan : l'élément latéral est sur le dessus, le bout de l'élément principal est caché dessous
    y, hauteur = y_3 + 62, 44 + 40 * (n_R - 1)
    files = [y + 22 + 40 * j for j in range(n_R)]
    if acier and theta:
        dessin += [f"<path d='M{x_bout} {y} H60 V{y + hauteur} H{x_bout}' {_TRAIT}/>",
                   f"<rect x='{x_plaque}' y='{y + 6}' width='{largeur_plaque}' height='{hauteur - 12}' {_TRAIT}/>"]
    elif acier:
        dessin += [f"<path d='M{x_lateral} {y} H{x_bout} M{x_lateral} {y + hauteur} H{x_bout} M60 {y} H{x_lateral} "
                   f"M60 {y + hauteur} H{x_lateral} M60 {y} V{y + 8} M60 {y + hauteur - 8} V{y + hauteur}' {_TRAIT}/>"
                   f"<rect x='0' y='{y + 8}' width='{x_lateral}' height='{hauteur - 16}' {_TRAIT}/>"
                   f"<path d='M60 {y + 8} V{y + hauteur - 8}' {_TRAIT_CACHE}/>"]
    else:
        dessin += [f"<path d='M0 {y} H{x_bout} M0 {y + hauteur} H{x_bout} M{x_lateral} {y} V{y + hauteur}' {_TRAIT}/>",
                   f"<path d='M60 {y} V{y + hauteur}' {_TRAIT_CACHE}/>", _bout_casse(0, y, y + hauteur)]
    dessin.append(_bout_casse(x_bout, y, y + hauteur))
    dessin += [_boulon_vu_de_face(x, j) for x in colonnes for j in files]
    # Cotes parallèles au fil : distance d'extrémité de l'élément principal, S_P, puis celle de l'élément latéral en bois
    reperes = {60, *colonnes[:2]} | (set() if acier else {x_lateral, colonnes[-1]})
    intervalles = [(60, colonnes[0], extremite)]
    if n_c > 1:
        intervalles.append((colonnes[0], colonnes[1], "S_P"))
    if not acier:
        intervalles.append((colonnes[-1], x_lateral, extremite))
    dessin.append("<path d='" + " ".join(
        f"M{x} {y + 12 if x in colonnes else y - 2} V{y - 20}" for x in sorted(reperes)) + f"' {rappel}/>")
    for x1, x2, symbole in intervalles:
        dessin += [_cote_horizontale(x1, x2, y - 16, accent), _etiquette((x1 + x2) / 2, y - 23, symbole)]
    # Cotes perpendiculaires au fil. Distance de rive : e sous une charge parallèle au fil (tableau 12.18) ; sinon, e_Q du
    # côté où pousse la charge et e_P de l'autre (tableau 12.19)
    dessin.append("<path d='" + " ".join(f"M{colonnes[0] - 8} {j} H-18" for j in files) + f"' {rappel}/>")
    if acier or theta:
        dessin.append(f"<path d='M{56 if acier else -4} {y} H-18 M{56 if acier else -4} {y + hauteur} H-18' {rappel}/>")
    limites = [y, *files, y + hauteur]
    symboles = ["e_P" if theta else "e", *["S_Q"] * (n_R - 1), "e_Q" if theta else "e"]
    for y1, y2, symbole in zip(limites, limites[1:], symboles):
        dessin += [_cote_verticale(-14, y1, y2, accent), _etiquette(-20, (y1 + y2) / 2 + 6, symbole, "end")]
    bas = y + hauteur
    if theta:
        # Charge dans l'axe du groupe, vers le bas, à l'angle theta du fil (au moins 35° dans le dessin). Traction :
        # l'élément latéral est tiré vers la gauche, comme dans l'élévation des autres figures
        alpha = math.radians(max(theta, 35))
        sens = 0 if theta == 90 else (-1 if traction else 1)
        cos, sin = sens * math.cos(alpha), math.sin(alpha)
        x_c, y_c = (colonnes[0] + colonnes[-1]) / 2, y + hauteur / 2
        # La charge passe par le centre du groupe ; son angle est coté au-dessous de la rive, qui est parallèle au fil
        x_r, y_r = x_c + hauteur / 2 * cos / sin, y + hauteur
        x1, y1, x2, y2 = x_r + 28 * cos, y_r + 28 * sin, x_r + 64 * cos, y_r + 64 * sin
        ailes = [(x2 - 7 * cos + 5 * s * sin, y2 - 7 * sin - 5 * s * cos) for s in (-1, 1)]
        cote = sens or 1
        rayon_du_theta = max(36, 14 / math.sin(alpha / 2))
        dessin.append(
            f"<path d='M{x_c:.1f} {y_c:.1f} L{x1:.1f} {y1:.1f}' {rappel}/>"
            f"<path d='M{x1:.1f} {y1:.1f} L{x2:.1f} {y2:.1f} M{ailes[0][0]:.1f} {ailes[0][1]:.1f} L{x2:.1f} {y2:.1f} "
            f"L{ailes[1][0]:.1f} {ailes[1][1]:.1f}' stroke='{accent}' stroke-width='2' stroke-linecap='round' "
            f"stroke-linejoin='round'/>"
            f"<path d='M{x_r + cote * 24:.1f} {y_r} A24 24 0 0 {1 if cote > 0 else 0} {x_r + 24 * cos:.1f} "
            f"{y_r + 24 * sin:.1f}' stroke='{accent}' stroke-width='1.2'/>"
            + _etiquette(round(x_r + cote * rayon_du_theta * math.cos(alpha / 2)),
                         round(y_r + rayon_du_theta * math.sin(alpha / 2) + 7), "θ")
            + _etiquette(round(x2 - cote * 12), round(y2 + 2), "N_f", "end" if cote > 0 else "start"))
        bas = y2
    return (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='-90 12 {x_bout + 190} {bas + 14 - 12:.0f}' fill='none'>"
            + "".join(dessin) + "</svg>")


def tire_fond_en_arrachement(
    resultat: Resultat, principale: str = COULEUR_PRINCIPALE, accent: str = COULEUR_ACCENT
) -> str:
    """
    Figure de 12.6.6 (arrachement des tire-fond), sur le modèle des vis à bois : un tire-fond tiré dans son axe par P_fw.
    Cote : L_t, la partie filetée dans l'élément principal, sans la pointe effilée (12.6.3.1 et 12.6.6.1).

    Args:
        resultat (Resultat): Trace de verifier_resistance_a_l_arrachement() (12.6.6).
        principale (str, optional): Non utilisée : les traits sont noirs (CLAUDE.md).
        accent (str, optional): Couleur de la charge et de la cote. Default to celle de la marque.

    Returns:
        str: SVG de la figure.
    """
    acier = _sans_symbole(resultat, "Élément latéral") == "Plaque d'acier"
    longueur, filet = (_sans_symbole(resultat, f"Longueur {nom}, pointe comprise")
                       for nom in ("du tire-fond", "de la partie filetée"))
    # Ces épaisseurs peuvent être un texte qui commence par les mm (dimension_sans_arrondi_au_mm(), ex. « 6.35 mm »)
    traversee = sum(float(str(_sans_symbole(resultat, f"Épaisseur de {nom}") or 0).split()[0])
                    for nom in ("l'élément latéral", "la rondelle"))
    # Sous le joint, la tige est lisse jusqu'au filet, sauf si le filet commence dans l'élément latéral
    filet_sous_le_joint = longueur - filet > traversee + 1e-9
    haut, epaisseur_1, epaisseur_2, x = 62, 10 if acier else 24, 84, 120
    joint = haut + epaisseur_1
    y_pointe = joint + 70
    y_filet = joint + 18 if filet_sous_le_joint else haut + 0.5 * epaisseur_1
    y_cote = y_filet if filet_sous_le_joint else joint
    rappel = f"stroke='{accent}' stroke-width='0.8' stroke-dasharray='3 3'"
    lateral = (_hachures(40, haut, 160, epaisseur_1, NOIR) if acier
               else f"<rect x='40' y='{haut}' width='160' height='{epaisseur_1}' {_TRAIT}/>")
    return (
        f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='-10 0 280 {joint + epaisseur_2 + 12}' fill='none'>"
        f"{lateral}<rect x='0' y='{joint}' width='240' height='{epaisseur_2}' {_TRAIT}/>"
        + _tire_fond_dessine(x, haut, y_filet, y_pointe)
        + _fleche_verticale(x, haut - 14, -36, accent) + _etiquette(x + 12, haut - 28, "P_fw", "start")
        + f"<path d='M{x + 7} {y_cote:g} H{x + 68} M{x + 6} {y_pointe - 9} H{x + 68}' {rappel}/>"
        + _cote_verticale(x + 64, y_cote, y_pointe - 9, accent)
        + _etiquette(x + 72, (y_cote + y_pointe - 9) / 2 + 6, "L_t", "start")
        + "</svg>"
    )


_FIGURES = {
    "5.4.2": fleche,  # tenue en service : flèche élastique
    "5.4.3": fleche,  # tenue en service : déformation permanente (même figure)
    "6.5.3": flexion,
    "6.5.4.3": cisaillement,
    "6.5.4.4": cisaillement_a_l_entaille,
    "6.5.5": compression_parallele,
    "6.5.5.3": compression_parallele,  # cales d'espacement, une pièce seule (issue #115)
    "6.5.5.4": compression_parallele,  # élément composé (issue #32) : même poteau, section avec les plis
    "6.5.6.2": compression_perpendiculaire,
    "6.5.6.3": compression_pres_d_un_appui,
    "6.5.8": traction,
    "6.5.9": flexion_et_charge_axiale,  # flexion et compression ou traction (issue #124)
    "A.6.5.9": flexion_et_charge_axiale,  # équation détaillée de l'annexe (issue #124)
    "A.6.5.5.3": compression_cales_d_espacement,  # cales d'espacement (issue #115)
    "6.5.7": embrevement,  # compression oblique, embrèvement (issue #122)
    "B.6.3": resistance_au_feu,  # section effective (annexe B, issue #30)
    "12.4.4": boulons,  # résistance latérale des boulons (plaques d'acier ou bois sur bois)
    "12.9.3": clous,  # résistance latérale des clous et des pointes (disposition et épaisseurs)
    "12.11.3": clous,  # résistance latérale des vis à bois : même figure, avec des vis
    "12.11.4": vis_en_arrachement,
    "12.6.5": tire_fond,  # résistance latérale des tire-fond (plaque d'acier ou bois sur bois)
    "12.6.6": tire_fond_en_arrachement,
}


# Figures qui dessinent la section de l'élément (b, d) à droite de l'élévation. Celles de 6.5.6 dessinent
# plutôt la section sur son appui, avec la largeur d'appui b : elles la gardent toujours (retour #12).
_FIGURES_AVEC_LA_SECTION_DE_L_ELEMENT = {
    "6.5.3", "6.5.4.3", "6.5.4.4", "6.5.5", "6.5.5.3", "6.5.5.4", "6.5.7", "6.5.8", "6.5.9",
    "A.6.5.5.3", "A.6.5.9",
}


def figure(
    resultat: Resultat, principale: str = COULEUR_PRINCIPALE, accent: str = COULEUR_ACCENT,
    avec_section: bool = True,
) -> str | None:
    """
    Figure schématique d'une vérification (même figure dans l'interface et dans la note PDF).

    Args:
        resultat (Resultat): Trace du calcul.
        principale (str, optional): Non utilisée : les éléments et les appuis sont noirs.
        accent (str, optional): Couleur des charges et des cotes. Default to celle de la marque.
        avec_section (bool, optional): Dessiner la section de l'élément (b, d) à droite de
            l'élévation. Default to True (note PDF : chaque page reste complète en elle-même).
            L'interface passe False : la section est affichée une seule fois, dans « Matériaux »
            (section_de_l_element(), retour #12). Sans effet sur les figures de 6.5.6, qui montrent la
            largeur d'appui b sur la section.

    Returns:
        str | None: SVG de la figure, ou None si la vérification n'a pas encore de figure.
    """
    dessiner = _FIGURES.get(resultat.article)
    if dessiner is None:
        return None
    if resultat.article in _FIGURES_AVEC_LA_SECTION_DE_L_ELEMENT:
        return dessiner(resultat, NOIR, accent, avec_section)
    return dessiner(resultat, NOIR, accent)


def figure_avant_le_calcul(
    article: str, plis: int = 1, principale: str = COULEUR_PRINCIPALE, accent: str = COULEUR_ACCENT,
    avec_section: bool = True,
) -> str | None:
    """
    Figure schématique d'une vérification pas encore faite (retours des utilisateurs : afficher la
    figure avant d'entrer les valeurs). Les figures ne montrent que des symboles : seul le nombre de
    plis est nécessaire. La largeur d'appui b est dessinée égale à la largeur de l'élément.

    Args:
        article (str): Article de la vérification (ex. "6.5.6.2").
        plis (int, optional): Nombre de plis de l'élément. Default to 1.
        principale (str, optional): Non utilisée : les éléments et les appuis sont noirs.
        accent (str, optional): Couleur des charges et des cotes. Default to celle de la marque.
        avec_section (bool, optional): Dessiner la section de l'élément (voir figure()). Default to
            True.

    Returns:
        str | None: SVG de la figure, ou None si la vérification n'a pas encore de figure.
    """
    resultat = Resultat(
        norme="", article=article, titre="",
        donnees=[Donnee("", "Nombre de plis", plis)],  # pas de symbole dans la norme
    )
    return figure(resultat, principale, accent, avec_section)


def section_de_l_element(
    plis: int = 1, principale: str = COULEUR_PRINCIPALE, accent: str = COULEUR_ACCENT
) -> str:
    """
    Section de l'élément seule, pour la section « Matériaux » de l'interface (retour #12) : chaque pli
    vu en bout avec son X (figure 6.1 de la norme), la cote b et la cote d. Symboles seulement.

    La cote b couvre toute la largeur de l'élément, plis compris : b = « largeur de l'élément, mm »
    (3.2, p. 35 ; « width of member »). Pour un élément composé, l'élément est l'assemblage ; ses plis
    sont les « éléments individuels » (6.5.3.2.4, p. 65) ou « éléments constitutifs » (6.5.5.4.1, note,
    p. 70), sans symbole dans la norme. C'est aussi la largeur affichée dans « Matériaux »
    (ex. 2*38 = 76 mm).

    Args:
        plis (int, optional): Nombre de plis de l'élément. Default to 1.
        principale (str, optional): Non utilisée : les éléments et les appuis sont noirs.
        accent (str, optional): Couleur des cotes. Default to celle de la marque.

    Returns:
        str: SVG de la section.
    """
    largeur_section = (40 if plis == 1 else max(16, 76 / plis)) * plis  # comme _section_seule()
    largeur = largeur_section + 50  # cote d et son étiquette à droite
    return (
        f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='-10 -10 {largeur:g} 104' fill='none'>"
        f"{_section_seule(0, 0, plis, NOIR, accent)}</svg>"
    )


def largeur_de_la_vue(svg: str) -> float:
    """
    Largeur de la zone visible (viewBox) d'une figure, en unités du SVG. L'interface s'en sert pour
    afficher toutes les figures à la même échelle (texte de même taille), avec ou sans la section.
    """
    vue = re.search(r"viewBox='([-\d.]+) ([-\d.]+) ([\d.]+) ([\d.]+)'", svg)
    if vue is None:
        raise ValueError("Le SVG n'a pas de viewBox.")
    return float(vue.group(3))


# --- Petites icônes des types de calcul (issue #89) ---
# Dessinées au trait (64 x 64, sans texte) dans marque/icones/, aux couleurs de Le Repère : le vert
# devient noir et l'accent prend la couleur du compte, comme les grandes figures.
DOSSIER_ICONES = Path(__file__).resolve().parents[2] / "marque" / "icones"

# Icône de chaque vérification, selon l'article de la trace (CSA O86:19, 6.5)
_ICONES = {
    "5.4.2": "fleche",  # tenue en service : flèche élastique et déformation permanente
    "5.4.3": "fleche",
    "6.5.3": "flexion",
    "6.5.4.3": "cisaillement",
    "6.5.4.4": "cisaillement_entaille",
    "6.5.5": "compression_parallele",
    "6.5.5.4": "compression_parallele",  # élément composé en compression (issue #32)
    "6.5.6.2": "compression_perpendiculaire",
    "6.5.6.3": "compression_pres_appui",
    "6.5.7": "compression_oblique",  # embrèvement (issue #122)
    "6.5.8": "traction",
    "6.5.5.3": "compression_parallele",  # cales d'espacement, pièces seules (issue #115)
    "A.6.5.5.3": "compression_parallele",  # éléments assemblés avec cales d'espacement (issue #115)
    "6.5.9": "flexion_et_charge_axiale",
    "A.6.5.9": "flexion_et_charge_axiale",  # équation détaillée de l'annexe (issue #124)
    "12.9.3": "clous",  # résistance latérale des clous et des pointes
    "12.11.3": "vis",  # résistance latérale des vis à bois
    "12.11.4": "vis",  # arrachement des vis à bois
    "12.4.4": "boulons",  # résistance latérale des boulons
    "12.6.5": "tire_fond",  # résistance latérale des tire-fond
    "12.6.6": "tire_fond",  # arrachement des tire-fond
}


def icone(nom: str, principale: str = COULEUR_PRINCIPALE, accent: str = COULEUR_ACCENT) -> str:
    """
    Petite icône d'un type de calcul (marque/icones/<nom>.svg) : traits noirs, accent du compte.

    Args:
        nom (str): Nom du fichier, sans l'extension (ex. "flexion").
        principale (str, optional): Non utilisée : les éléments et les appuis sont noirs.
        accent (str, optional): Couleur des charges. Default to celle de la marque.

    Returns:
        str: SVG de l'icône.

    Raises:
        FileNotFoundError: Si l'icône n'existe pas.
    """
    svg = (DOSSIER_ICONES / f"{nom}.svg").read_text(encoding="utf-8")
    # Remplacées ensemble (un remplacement ne touche pas l'autre) : vert -> noir, ocre -> accent du compte
    return re.sub(
        "#233614|#9E5A00",
        lambda m: NOIR if m.group(0).upper() == COULEUR_PRINCIPALE else accent,
        svg,
        flags=re.IGNORECASE,
    )


def icone_de_l_article(
    article: str, principale: str = COULEUR_PRINCIPALE, accent: str = COULEUR_ACCENT
) -> str | None:
    """
    Petite icône d'une vérification, selon son article (même icône dans l'interface et la note PDF).

    Args:
        article (str): Article de la vérification (ex. "6.5.6.2").
        principale (str, optional): Non utilisée : les éléments et les appuis sont noirs.
        accent (str, optional): Couleur des charges. Default to celle de la marque.

    Returns:
        str | None: SVG de l'icône, ou None si la vérification n'a pas d'icône.
    """
    nom = _ICONES.get(article)
    return icone(nom, principale, accent) if nom else None


def icones_des_degres_de_retenue(
    principale: str = COULEUR_PRINCIPALE, accent: str = COULEUR_ACCENT
) -> list[str]:
    """
    Icônes des degrés de retenue aux extrémités du tableau A.4 (CSA O86:19, annexe A, p. 303-304),
    dans l'ordre de la norme (issue #90) : marque/icones/conditions_d_appui/<n>_ke_<K_e>.svg.

    Args:
        principale (str, optional): Non utilisée : les éléments et les appuis sont noirs.
        accent (str, optional): Couleur d'accent. Default to celle de la marque.

    Returns:
        list[str]: SVG des 7 icônes, une par ligne du tableau A.4.
    """
    fichiers = sorted((DOSSIER_ICONES / "conditions_d_appui").glob("*_ke_*.svg"))
    return [icone(f"conditions_d_appui/{f.stem}", principale, accent) for f in fichiers]
