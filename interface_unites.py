"""
Unités dans l'interface Streamlit : saisie libre et affichage (retour
LeRepere-GP/datum-retours#10, PR #99).

Tous les calculs se font en métrique (CLAUDE.md, ARCHITECTURE.md section 8). Ce module sert UNIQUEMENT à
l'affichage : il lit les champs et rend toujours au moteur des valeurs métriques (mm, kN, kN·m), avec la
fonction générale moteur/commun/unites.lire_grandeur() ; aucune formule de la norme ici.

Décisions de l'utilisateur (PR #99) :
- chaque champ accepte n'importe quelle unité, même mélangées et fonctionne comme une calculatrice :
  « 8 pi 38 mm » = 2476.4 mm, « 3 1/2 po », « 5 kN », « 1124 lb », « (2+3)/2 po », « 8 pieds + 36 po - 50 mm » ;
  « - » est toujours une soustraction ;
- un nombre sans unité prend l'unité par défaut, choisie dans la barre latérale (deux bascules
  indépendantes : dimensions (en impérial au départ) et charges (en métrique au départ)) ;
- avec « + », un nombre sans unité prend l'unité du terme suivant : « 2 + 3 po » = 5 po ;
- le champ garde le texte entré ; une ligne dessous donne la valeur retenue.

Affichage (demande de Gabriel, 1er janv. 2027 : « beaucoup de texte pour rien ») :
- charges, résistances et contraintes : **une seule unité**, celle choisie dans la barre latérale (ex.
  « 14.34 kN » ou « 3 224 lb »), qu'on change en tout temps ;
- dimensions et longueurs : toujours les deux (ex. « 38 mm (1 1/2 po) ») ;
- la note de calcul PDF garde les deux unités partout (moteur/commun/note_de_calcul, indépendant de ce module).

Un texte déjà entré garde son sens si l'unité par défaut change (« 89 » entré en mm reste 89 mm).
Les dimensions nominales (ex. « 2x6 ») et les dimensions brutes restent en po (retour #10).
"""

import functools
import math

import streamlit as st

from moteur.commun.nombres import cs
from moteur.commun.unites import (
    ecrire_pieds_pouces,
    ecrire_pouces,
    grandeur,
    lire_grandeur,
    vers_imperial,
)

METRIQUE = "Métrique"
IMPERIAL = "Impérial"
SYSTEMES = (METRIQUE, IMPERIAL)

# Bascule de l'unité par défaut de chaque grandeur (clé de st.session_state)
DIMENSIONS = "unites_dimensions"
CHARGES = "unites_charges"
# Unité par défaut au départ (décision de l'utilisateur, PR #99) : dimensions en impérial, charges en
# métrique
_DEPART = {DIMENSIONS: IMPERIAL, CHARGES: METRIQUE}
_BASCULE = {
    "dimension": DIMENSIONS,
    "longueur": DIMENSIONS,
    "aire": DIMENSIONS,
    "force": CHARGES,
    "moment": CHARGES,
    "contrainte": CHARGES,
    "pression": CHARGES,  # charges du K_D (5.3.2.2) : unité seulement, aucune conversion
}

# Exemples de saisie, dans l'aide de chaque champ
_EXEMPLES = {
    "dimension": "Toute unité : ex. 89 mm, 3 1/2 po, 3 1/2\", 1' 2 1/4\", 8 pi 38 mm.",
    "longueur": "Toute unité : ex. 3000 mm, 3 m, 8' 6\", 8 pi 6 po, 3 pi 2 1/4 po, 8 pi 38 mm.",
    "force": "Toute unité : ex. 5 kN, 5000 N, 1124 lb, 1.2 kip.",
    "moment": "Toute unité : ex. 4.5 kN·m, 4500 N·m, 40 000 lb·po, 3300 lb·pi.",
}
_CALCULATRICE = (
    "Calculs permis : + - * x / ^ %, parenthèses (ex. (2 + 3)/2 po, 8 pi + 36 po - 50 mm, 50% de 4 po). "
    "Un pourcentage ajouté s'applique à la valeur qui précède : 10 kN + 10% = 11 kN. "
    "« - » est toujours une soustraction : écrire 8' 6\" ou 2 1/4 po, sans tiret. Décimales avec un point "
    "ou une virgule (3.5 ou 3,5) ; milliers avec une espace (40 000) ; notation scientifique (1e3)."
)


def _changer_l_unite_des_charges() -> None:
    """Rappel (on_click) de bouton_de_l_unite_des_charges() : passe d'un système à l'autre."""
    st.session_state[CHARGES] = METRIQUE if en_imperial("force") else IMPERIAL


def bouton_de_l_unite_des_charges() -> None:
    """
    Bouton « Afficher en lb » ou « Afficher en kN », qui change la même bascule « Charges » que la barre latérale.
    Pour un cellulaire, où la barre latérale est cachée derrière « » ». Les valeurs déjà entrées ne changent pas.
    """
    st.button(
        "Afficher en kN" if en_imperial("force") else "Afficher en lb", key="bouton_unite_des_charges",
        type="tertiary", icon=":material/swap_horiz:", on_click=_changer_l_unite_des_charges,
    )


def choisir_systemes(bouton_sur_cellulaire: bool = True) -> None:
    """
    Bascules de l'unité dans la barre latérale : une pour les dimensions (impérial au départ), une pour les
    charges (métrique au départ) ; gardées pour la séance. Elles donnent l'unité d'un nombre entré sans unité ;
    celle des charges choisit aussi l'unité affichée des charges, des résistances et des contraintes.

    Args:
        bouton_sur_cellulaire (bool, optional): Affiche aussi bouton_de_l_unite_des_charges() en haut de la page,
            sur un cellulaire seulement. False si la page place le bouton elle-même. Default to True.
    """
    aide = """Unité d'un nombre entré sans unité. On peut toujours écrire l'unité dans le champ
    (ex. 89 mm, 3 1/2 po, 5 kN, 1124 lb), même mélangées (8 pi 38 mm), avec des opérations
    ((2 + 3)/2 po). Les calculs se font en
    métrique."""
    st.sidebar.markdown("**Unités**")
    st.sidebar.segmented_control(
        "Dimensions", options=SYSTEMES, default=_DEPART[DIMENSIONS], key=DIMENSIONS, width="stretch",
        help="Métrique : mm. Impérial : po (dimensions) et pi (longueurs). " + aide,
    )
    st.sidebar.segmented_control(
        "Charges", options=SYSTEMES, default=_DEPART[CHARGES], key=CHARGES, width="stretch",
        help="Métrique : kN, kN·m, MPa. Impérial : lb, lb·po, psi. C'est aussi l'unité affichée des charges, des "
        "résistances et des contraintes ; la note PDF donne les deux. " + aide,
    )
    if bouton_sur_cellulaire:
        # 768 px : largeur sous laquelle Streamlit replie la barre latérale
        st.html(
            "<style>@media (min-width: 768px) { .st-key-unite_sur_cellulaire, "
            '[data-testid="stLayoutWrapper"]:has(> .st-key-unite_sur_cellulaire) { display: none !important; } }</style>'
        )
        with st.container(key="unite_sur_cellulaire", horizontal_alignment="right"):
            bouton_de_l_unite_des_charges()


def en_imperial(nom_grandeur: str) -> bool:
    """True si l'unité par défaut de la grandeur est impériale (valeur de départ si rien n'est choisi)."""
    cle = _BASCULE[nom_grandeur]
    return (st.session_state.get(cle) or _DEPART[cle]) == IMPERIAL


def unite(nom_grandeur: str) -> str:
    """Unité par défaut de la grandeur (ex. « mm », « po » ; « pi » pour une longueur en impérial)."""
    if nom_grandeur == "pression":
        return "lb/pi²" if en_imperial(nom_grandeur) else "kPa"
    g = grandeur(nom_grandeur)
    return g.unite_imperiale if en_imperial(nom_grandeur) else g.unite_metrique


# --- Textes des valeurs ---

_ESPACE_INSECABLE = "\u00a0"  # entre les milliers et entre le nombre et son unité : pas de coupure


def nombre(valeur: float, decimales: int) -> str:
    """
    Nombre avec un point décimal et une espace insécable entre les milliers (ex. 150000 -> « 150 000 » ;
    2476.4 -> « 2 476.4 »), comme dans les commentaires du code (CLAUDE.md).
    """
    return f"{valeur:,.{decimales}f}".replace(",", _ESPACE_INSECABLE)


def _avec_milliers(texte_nombre: str) -> str:
    """« 150000 » -> « 150 000 » ; « 2476.4 » -> « 2 476.4 » ; garde le nombre de décimales du texte."""
    entier, _, decimales = texte_nombre.partition(".")
    signe = "-" if entier.startswith("-") else ""
    entier = f"{int(entier.lstrip('-')):,}".replace(",", _ESPACE_INSECABLE)
    return signe + entier + (f".{decimales}" if decimales else "")

def _metrique(valeur: float, nom_grandeur: str, decimales: int | None) -> str:
    g = grandeur(nom_grandeur)
    if decimales is None and nom_grandeur in ("dimension", "longueur"):
        # mm : au dixième, sans zéro inutile (ex. « 89 mm », « 88.9 mm », « 2476.4 mm »)
        texte_nombre = _avec_milliers(f"{valeur:.1f}".rstrip("0").rstrip("."))
    else:
        texte_nombre = nombre(valeur, g.decimales_metrique if decimales is None else decimales)
    return f"{texte_nombre} {g.unite_metrique}"


def _imperial(valeur: float, nom_grandeur: str) -> str:
    if nom_grandeur == "longueur":
        return ecrire_pieds_pouces(valeur)
    if nom_grandeur == "dimension":
        return f"{ecrire_pouces(valeur)} po"  # au 1/16 po près
    g = grandeur(nom_grandeur)
    return f"{nombre(vers_imperial(valeur, nom_grandeur), g.decimales_imperiale)} {g.unite_imperiale}"


def _dans_les_unites(metrique: str, imperial: str, nom_grandeur: str) -> str:
    """Charge ou contrainte : l'unité choisie seulement. Dimension : les deux, l'impérial entre parenthèses."""
    if _BASCULE.get(nom_grandeur) == CHARGES:
        return imperial if en_imperial(nom_grandeur) else metrique
    return f"{metrique} ({imperial})"


def texte(valeur_metrique: float, nom_grandeur: str, decimales: int | None = None) -> str:
    """
    Valeur métrique affichée avec un point décimal, dans l'unité choisie (charges) ou dans les deux (dimensions).

    Exemples : texte(38, "dimension") -> « 38 mm (1-1/2 po) » ;
    texte(2590.8, "longueur") -> « 2590.8 mm (8 pi - 6 po) » ; texte(14.34, "force") -> « 14.34 kN », ou
    « 3 224 lb » si les charges sont en impérial.

    Args:
        valeur_metrique (float): Valeur en unité métrique de la grandeur (mm, kN, kN·m, MPa...).
        nom_grandeur (str): Grandeur de moteur/commun/unites.py.
        decimales (int | None, optional): Décimales imposées en métrique. Default to celles de la grandeur.
    """
    return _dans_les_unites(
        _metrique(valeur_metrique, nom_grandeur, decimales), _imperial(valeur_metrique, nom_grandeur), nom_grandeur
    )


def texte_du_minimum(valeur_metrique: float) -> str:
    """
    Dimension minimale (mm) dans les deux unités, chacune arrondie **vers le haut** : entrer la valeur
    affichée donne toujours une dimension suffisante. Avec texte(), 180 mm s'écrit « 7 1/16 po », soit
    179.4 mm, donc moins que le minimum. Ex. texte_du_minimum(180) -> « 180 mm (7 1/8 po) » ;
    texte_du_minimum(87.25) -> « 87.3 mm (3 7/16 po) ».

    Args:
        valeur_metrique (float): Dimension minimale, mm.
    """
    def vers_le_haut(pas: float) -> float:
        # round() à 6 décimales : un minimum déjà sur un pas ne monte pas au suivant (ex. 88.9 mm = 3 1/2 po)
        return math.ceil(round(valeur_metrique / pas, 6)) * pas

    return (
        f"{_metrique(vers_le_haut(0.1), 'dimension', None)} "  # au dixième de mm
        f"({_imperial(vers_le_haut(25.4 / 16), 'dimension')})"  # au 1/16 po
    )


def texte_significatif(valeur_metrique: float, nom_grandeur: str) -> str:
    """
    Comme texte(), avec le même nombre de chiffres significatifs que la note de calcul
    (moteur/commun/nombres.py ; ex. « 14.7 kN », ou « 3 310 lb » en impérial).
    """
    g = grandeur(nom_grandeur)
    return _dans_les_unites(
        f"{_avec_milliers(cs(valeur_metrique))} {g.unite_metrique}",
        f"{_avec_milliers(cs(vers_imperial(valeur_metrique, nom_grandeur)))} {g.unite_imperiale}",
        nom_grandeur,
    )


def latex(valeur_metrique: float, nom_grandeur: str, decimales: int | None = None) -> str:
    """
    Comme texte(), pour une formule LaTeX : dans \\text{...}, qui garde les espaces et les unités droites
    (ex. « \\text{22.51 kN} » ; sans lui, KaTeX affiche « 22.51kN »).
    """
    return "\\text{" + texte(valeur_metrique, nom_grandeur, decimales) + "}"


def latex_significatif(valeur_metrique: float, nom_grandeur: str) -> str:
    """
    Comme texte_significatif(), pour une formule LaTeX (voir latex()). Sert aux résistances pondérées
    affichées dans les onglets : mêmes chiffres significatifs que le Résumé et la note PDF (issue #98).
    """
    return "\\text{" + texte_significatif(valeur_metrique, nom_grandeur) + "}"


# --- Comparaison d'une dimension entrée à une limite ---

# Tolérance d'arrondi en impérial : la moitié du 1/16 po d'affichage des dimensions, soit
# 1/32 po = 25.4 mm/po / 32 = 0.79375 mm. Ex. un 2x : b = 38 mm, affiché 1 1/2 po (38 mm / 25.4 mm/po
# = 1.496 po) ; entré « 1.5 po », il donne 1.5 po x 25.4 mm/po = 38.1 mm, soit 0.1 mm de plus, sans
# dépasser vraiment la pièce.
TOLERANCE_DES_DIMENSIONS = 25.4 / 32  # mm


def _arrondi_au_mm(valeur: float) -> int:
    """Arrondi au mm près, 0.5 vers le haut (ex. 38.4 mm -> 38 mm ; 38.5 mm -> 39 mm)."""
    return math.floor(valeur + 0.5)


def depasse(valeur_entree: float, limite: float, imperial: bool | None = None) -> bool:
    """
    Dit si une dimension entrée dépasse vraiment une limite physique (ex. largeur d'appui plus grande
    que la largeur de l'élément), au-delà de l'arrondi de l'unité par défaut des dimensions (barre
    latérale) :

    - en métrique : arrondi au mm près (décision de Gabriel, 11 déc. 2026, PR #168). Ex. pièce de
      38 mm : 38.4 mm n'est pas signalée (38 mm) ; 38.5 mm l'est (39 mm) ;
    - en impérial : 1/32 po (TOLERANCE_DES_DIMENSIONS, 0.79 mm) au-dessus de la limite. Ex. « 1.5 po »
      = 38.1 mm sur une pièce de 38 mm n'est pas signalée ; 38.8 mm l'est.

    Sert à l'affichage seulement (avertissement) : la valeur utilisée dans le calcul reste limitée à la
    limite exacte par la page (ex. min(b entrée, largeur de l'élément)). Ne pas s'en servir pour une
    limite de la norme (ex. d_n <= 0.25 d, 6.5.4.4.2), qui reste stricte.

    Args:
        valeur_entree (float): Dimension entrée, en mm.
        limite (float): Dimension à ne pas dépasser, en mm.
        imperial (bool | None, optional): True pour la tolérance impériale, False pour l'arrondi au mm.
            Default to None : l'unité par défaut des dimensions choisie dans la barre latérale.

    Returns:
        bool: True si la valeur entrée dépasse la limite au-delà de l'arrondi.
    """
    if imperial is None:
        imperial = en_imperial("dimension")
    if imperial:
        return valeur_entree > limite + TOLERANCE_DES_DIMENSIONS
    return _arrondi_au_mm(valeur_entree) > _arrondi_au_mm(limite)


# --- Champs ---

def _cle_metrique(key: str) -> str:
    return f"_{key}__metrique"  # valeur métrique retenue, gardée pour la séance


def _cle_texte_lu(key: str) -> str:
    return f"_{key}__texte_lu"  # texte qui a donné la valeur retenue


@functools.lru_cache(maxsize=1024)  # refait à chaque passage pour chaque champ : lu une seule fois par texte
def _lectures(saisie: str, nom_grandeur: str) -> tuple[float, ...]:
    """
    Valeurs métriques que le texte peut donner aujourd'hui, avec l'unité par défaut métrique puis impériale.

    Returns:
        tuple[float, ...]: Une seule valeur si une unité est écrite (l'unité par défaut ne change rien), deux
            sinon ; vide si le texte est refusé.
    """
    try:
        metrique, imperiale = (lire_grandeur(saisie, nom_grandeur, defaut) for defaut in (False, True))
    except ValueError:
        return ()
    return (metrique,) if math.isclose(metrique, imperiale) else (metrique, imperiale)


def _est_encore_valide(valeur: float, saisie: str, nom_grandeur: str) -> bool:
    """
    True si la valeur retenue est encore une lecture du texte. Faux pour une valeur gardée dans le navigateur (ou
    dans une séance ouverte) avant une correction de la saisie : « 40 000/2 N » était lu 40 N (PR #230).
    """
    # Tolérance : remplir() écrit la valeur avec 6 chiffres significatifs, donc le texte peut être arrondi
    return any(math.isclose(valeur, lecture, rel_tol=1e-5, abs_tol=1e-9)
               for lecture in _lectures(saisie, nom_grandeur))


def _rappel_de_l_unite_entree(valeur: float, saisie: str, nom_grandeur: str) -> str:
    """
    Rappel quand l'unité a été changée après la saisie d'un nombre sans unité : le libellé montre la nouvelle unité,
    mais le nombre garde son sens. Ex. « 12 » entré en kN·m, puis charges en impérial : « , « 12 » entré en kN·m »
    (sans ce rappel, on lirait 12 lb·po). Vide dans les autres cas.
    """
    lectures = _lectures(saisie, nom_grandeur)
    if len(lectures) < 2 or math.isclose(valeur, lectures[en_imperial(nom_grandeur)], rel_tol=1e-5, abs_tol=1e-9):
        return ""
    g = grandeur(nom_grandeur)
    return f", « {saisie} » entré en {g.unite_metrique if en_imperial(nom_grandeur) else g.unite_imperiale}"


def champ(
    libelle: str,
    nom_grandeur: str,
    key: str,
    conteneur=st,
    min_value: float | None = None,
    max_value: float | None = None,
    **kwargs,
) -> float | None:
    """
    Champ texte en saisie libre (n'importe quelle unité, même mélangées), qui rend une valeur métrique
    (mm, kN, kN·m), ou None s'il est vide, illisible ou hors des bornes (avec un message).

    Le champ garde le texte entré ; une ligne dessous donne la valeur retenue (voir texte()). Un
    nombre sans unité prend l'unité par défaut (barre latérale). Le texte n'est relu que s'il change :
    changer l'unité par défaut ne change pas le sens d'une valeur déjà entrée. Exception : une valeur gardée
    qui n'est plus celle du texte (voir _est_encore_valide()) est relue.

    Args:
        libelle (str): Libellé ; « {unite} » y est remplacé par l'unité par défaut (ex. « $L_b$ ({unite}) »).
        nom_grandeur (str): « dimension », « longueur », « force » ou « moment ».
        key (str): Clé du champ.
        conteneur (optional): Où placer le champ (st, une colonne...). Default to st.
        min_value, max_value (float | None, optional): Bornes, en métrique. Default to None.
        **kwargs: Autres arguments de st.text_input (placeholder, help, icon, width...).

    Returns:
        float | None: Valeur en métrique (mm, kN, kN·m), ou None.
    """
    cle_metrique, cle_texte_lu = _cle_metrique(key), _cle_texte_lu(key)
    if key not in st.session_state:
        st.session_state[key] = st.session_state.get(cle_texte_lu) or ""
    aide = kwargs.pop("help", None)
    exemples = f"{_EXEMPLES[nom_grandeur]} {_CALCULATRICE} Sans unité : {unite(nom_grandeur)}."
    for inutile in ("step", "format", "value"):
        kwargs.pop(inutile, None)
    saisie = conteneur.text_input(
        libelle.replace("{unite}", unite(nom_grandeur)),
        key=key,
        help=f"{aide} {exemples}" if aide else exemples,
        **kwargs,
    )

    if not saisie.strip():
        st.session_state[cle_metrique], st.session_state[cle_texte_lu] = None, ""
        return None
    a_relire = saisie != st.session_state.get(cle_texte_lu) or st.session_state.get(cle_metrique) is None
    if not a_relire and not _est_encore_valide(st.session_state[cle_metrique], saisie, nom_grandeur):
        if len(_lectures(saisie, nom_grandeur)) == 2:
            # Sans unité écrite : l'unité par défaut du moment de la saisie n'est pas connue, donc on la demande
            # au lieu de deviner. L'ancienne valeur reste en mémoire : le message reste jusqu'à la correction.
            conteneur.error(
                f"« {saisie} » : la lecture de cette écriture a été corrigée. Ajouter l'unité "
                f"(ex. {unite(nom_grandeur)}).", icon=":material/error:")
            return None
        a_relire = True
    if a_relire:
        try:
            st.session_state[cle_metrique] = lire_grandeur(saisie, nom_grandeur, en_imperial(nom_grandeur))
        except ValueError as raison:
            st.session_state[cle_metrique], st.session_state[cle_texte_lu] = None, ""
            # Message court avec la raison ; les exemples restent dans l'aide (?)
            conteneur.error(f"« {saisie} » : {raison}. Exemples dans l'aide (?).", icon=":material/error:")
            return None
        st.session_state[cle_texte_lu] = saisie
    valeur = st.session_state[cle_metrique]

    if min_value is not None and valeur < min_value:
        # Calculs de base : valeurs positives seulement (CLAUDE.md)
        message = (
            "La valeur ne peut pas être négative." if min_value == 0 and valeur < 0
            else f"La valeur doit être d'au moins {texte(min_value, nom_grandeur)}."
        )
        conteneur.error(message, icon=":material/error:")
        return None
    if max_value is not None and valeur > max_value:
        conteneur.error(
            "La valeur ne doit pas dépasser "
            + _dans_les_unites(
                _metrique(max_value, nom_grandeur, None),
                f"{vers_imperial(max_value, nom_grandeur):.3f} {grandeur(nom_grandeur).unite_imperiale}",
                nom_grandeur,
            )
            + ".",
            icon=":material/error:",
        )
        return None
    conteneur.caption(f"= {texte(valeur, nom_grandeur)}{_rappel_de_l_unite_entree(valeur, saisie, nom_grandeur)}")
    return valeur


def valeur_deja_entree(key: str, nom_grandeur: str) -> float | None:
    """
    Valeur métrique du texte d'un champ de champ(), lue avant l'affichage du champ dans ce passage (ex. quand le
    texte gris du champ dépend d'un choix qui dépend lui-même de cette valeur). Aucun message : champ() les affiche.

    Args:
        key (str): Clé du champ.
        nom_grandeur (str): Grandeur du champ (voir champ()).

    Returns:
        float | None: Valeur en métrique, ou None si le champ est vide ou illisible.
    """
    saisie = str(st.session_state.get(key) or "")
    if not saisie.strip():
        return None
    if saisie == st.session_state.get(_cle_texte_lu(key)):
        return st.session_state.get(_cle_metrique(key))  # même sens qu'à la saisie, même si l'unité a changé
    try:
        return lire_grandeur(saisie, nom_grandeur, en_imperial(nom_grandeur))
    except ValueError:
        return None


def saisie_refusee(key: str, valeur: float | None) -> bool:
    """
    True si le champ contient un texte que champ() a refusé (illisible ou hors des bornes).

    champ() rend None dans deux cas bien différents : le champ est vide, ou son texte est refusé. Un champ
    facultatif vide a un sens (ex. aucune entaille) ; un texte refusé n'en a pas : la page ne doit alors rien
    calculer, jamais faire comme si le champ était vide (résistance trop grande, non conservateur).

    Args:
        key (str): Clé du champ (celle donnée à champ()).
        valeur (float | None): Valeur rendue par champ().

    Returns:
        bool: True si le texte est refusé, False si le champ est vide ou valide.
    """
    return valeur is None and bool(str(st.session_state.get(key) or "").strip())


def champ_avec_defaut(
    libelle: str, nom_grandeur: str, key: str, defaut: float, conteneur=st, **kwargs
) -> tuple[float | None, bool]:
    """
    champ() avec une valeur par défaut quand il est vide (application proactive, issue #209) : un résultat est
    affiché dès l'ouverture. La valeur par défaut est écrite en gris dans le champ et répétée dessous avec
    « par défaut », pour que la valeur calculée soit toujours claire (comme les épaisseurs de l'onglet Clous).

    Args:
        libelle, nom_grandeur, key, conteneur, **kwargs: Voir champ() (« placeholder » est donné ici).
        defaut (float): Valeur par défaut, en métrique (mm, kN, kN·m).

    Returns:
        tuple[float | None, bool]: La valeur en métrique et True si c'est la valeur par défaut. Un texte refusé
            (illisible ou hors des bornes) donne (None, False) : jamais la valeur par défaut à la place d'une
            valeur entrée.
    """
    valeur = champ(
        libelle, nom_grandeur, key, conteneur, placeholder=texte(defaut, nom_grandeur), **kwargs
    )
    if valeur is not None or saisie_refusee(key, valeur):
        return valeur, False
    conteneur.caption(f"= {texte(defaut, nom_grandeur)}, par défaut")
    return defaut, True


def cles_d_un_champ(key: str) -> tuple[str, str, str]:
    """
    Toutes les clés d'un champ créé par champ() : son texte, sa valeur métrique retenue et le texte lu. À recopier
    ensemble d'un champ à l'autre : le texte seul (ex. « 5 ») serait relu dans l'unité du moment, peut-être une autre que
    celle de la saisie (5 kN deviendrait 5 lb).
    """
    return key, _cle_metrique(key), _cle_texte_lu(key)


def remplir(key: str, valeur_metrique: float | None) -> None:
    """
    Remplit un champ créé par champ() (ex. largeur d'appui préremplie avec la largeur de l'élément),
    avec sa valeur en mm. À appeler avant d'afficher le champ.
    """
    texte_ = "" if valeur_metrique is None else f"{valeur_metrique:g} mm"
    st.session_state[key] = texte_
    st.session_state[_cle_texte_lu(key)] = texte_
    st.session_state[_cle_metrique(key)] = valeur_metrique
