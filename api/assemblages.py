"""
Page web des assemblages : un même assemblage en bois, calculé d'un coup avec des clous, des vis et des boulons.

L'utilisateur décrit l'assemblage une seule fois (deux pièces, angle, conditions, charge N_f) et la page compare les
attaches (principe de l'application proactive, CLAUDE.md). Ce module lit les entrées, appelle le moteur et prépare
les textes affichés. **Aucune formule de la norme ici** : toutes les résistances viennent de moteur/.

Portée de cette première version : bois sur bois, à deux ou trois éléments, un seul pli par élément. Les mêmes règles que la
page Streamlit (pages/3_Assemblages.py) s'appliquent ; tests/api/test_assemblages.py compare les deux chemins.

Pièces numérotées comme t_1 et t_2 de la norme (Gabriel, 2 janv. 2027) : pièce 1 = côté tête (champs « laterale »), pièce 2 =
celle que l'attache atteint ensuite (champs « principale ») ; à trois éléments, pièce 3 = côté pointe, identique à la pièce 1.

Orientation des pièces : t = épaisseur, dans le sens de l'attache ; d = largeur de la face assemblée.
"""

import functools
import math
import re
from dataclasses import dataclass

from moteur.commun.figures import figure
from moteur.commun.figure_a_l_echelle import Assemblage, figure_a_l_echelle
from moteur.commun.piece import lire_piece
from moteur.commun.resultat import Resultat
from moteur.commun.unites import ecrire_pouces, grandeur, lire_grandeur, vers_imperial
from moteur.normes.csa_o86_19.annexe_A_renseignements_supplementaires_et_autres_methodes.tableaux import (  # noqa: E501
    tableau_A_3_dimensions_minimales_apres_rabotage_du_bois_d_oeuvre as tableau_A_3,
    tableau_A_11_valeurs_de_densite as tableau_A_11,
    tableau_A_21_et_A_22_dimensions_des_clous_et_des_pointes as tableau_A_21_A_22,
)
from moteur.normes.csa_o86_19.ch_5_conception_generale import (
    art_5_3_conditions_et_coefficients_influant_sur_la_resistance as art_5_3,
)
from moteur.normes.csa_o86_19.ch_12_assemblages import art_12_2_exigences_generales as art_12_2
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_4_boulons_et_goujons import (
    art_12_4_3_disposition_des_boulons_et_des_goujons as art_12_4_3,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_4_boulons_et_goujons.art_12_4_4_resistance_laterale import (
    art_12_4_4_2_exigences as art_12_4_4_2,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_9_clous_et_pointes import (
    art_12_9_2_configuration_des_assemblages as art_12_9_2,
    art_12_9_3_resistance_laterale as art_12_9_3,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_11_vis_a_bois import (
    art_12_11_1_generalites as art_12_11_1,
    art_12_11_3_resistance_laterale as art_12_11_3,
)

ESSENCES = {"spf": "S-P-F", "df": "D Fir-L (N)", "hf": "Hem-Fir (N)", "ns": "N. Species"}  # groupe -> nom affiché
DUREES = ("courte", "normale", "continue")  # tableau 5.1
NOMBRE_PAR_DEFAUT = 4  # clous ou vis, tant que la charge N_f est vide (comme la page Streamlit)
NOMBRE_MAXIMAL = 500  # garde-fou d'un nombre entré à la main
CHARGE_MAXIMALE = 5000.0  # kN, garde-fou de la saisie (pas une limite de la norme)
# Attaches proposées en premier, comme la page Streamlit : clou de 3 po calibre 9, vis calibre 10 de 3 po
CLOU_PREFERE = ("calibre 9", "3")
CALIBRES_A_PROPOSER = (10, 8, 12, 6)
LONGUEURS_DES_VIS = {po: po * 25.4 for po in art_12_11_1.LONGUEURS_COURANTES_PO}  # po -> mm
LONGUEURS_A_PROPOSER = sorted(LONGUEURS_DES_VIS.values(), key=lambda longueur: (longueur != 3 * 25.4, longueur))
DIAMETRES_DES_BOULONS = {po: po * 25.4 for po in art_12_4_3.DIAMETRES_COURANTS_PO}  # po -> mm

# Couleur des cotes dans les figures. Le moteur dessine en noir sur blanc ; la feuille de style de la page (style.css)
# remplace ces couleurs selon l'affichage, clair ou sombre, sans refaire le calcul.
ACCENT_DES_FIGURES = "#9E5A00"

AVERTISSEMENT_BOIS_TRAITE = (
    "Bois traité : 12.2.1.7.3 ne donne pas de K_T pour les assemblages. Si le traitement est ignifuge ou réduit la "
    "résistance, la résistance doit venir d'essais documentés (4.3.2) : la valeur affichée ne s'applique pas."
)

AVERTISSEMENT_INSUFFISANT = (
    "Aucune disposition essayée par Datum ne suffit pour N_f : la plus résistante est affichée. Essayez un autre diamètre ou "
    "une plus grande pièce."
)


class EntreeRefusee(ValueError):
    """Une entrée illisible ou refusée : rien n'est calculé et le message est affiché sous son champ."""

    def __init__(self, champ: str, message: str):
        super().__init__(message)
        self.champ = champ


@dataclass(frozen=True)
class Element:
    """
    Un élément en bois de l'assemblage.

    Args:
        t (float): Épaisseur, dans le sens de l'attache, mm.
        d (float): Largeur de la face assemblée, perpendiculaire au fil, mm.
        essence (str): Groupe d'essences (clé de ESSENCES).
        vert (bool): True si la pièce est entrée « vert ».
        classes (tuple): Classes offertes pour la pièce (vide : pièce hors des tableaux 6.4 à 6.9).
        classe (ClasseDeBois | None): Classe retenue, pour f_v, f_t et G.
        classe_remplacee (str): Classe demandée qui n'est pas offerte pour la pièce (vide : aucune).
        G (float): Densité relative moyenne, tableau A.11.
    """

    t: float
    d: float
    essence: str
    vert: bool
    classes: tuple
    classe: art_12_4_4_2.ClasseDeBois | None
    classe_remplacee: str
    G: float


# --- Textes affichés ---

def texte(valeur: float, nom_grandeur: str, imperial: bool) -> str:
    """Valeur métrique dans l'unité choisie. Dimension : mm et po, comme dans l'application (Gabriel, 1er janv. 2027)."""
    if nom_grandeur == "dimension":
        return f"{f'{valeur:.1f}'.rstrip('0').rstrip('.')} mm ({ecrire_pouces(valeur)} po)"
    g = grandeur(nom_grandeur)
    if imperial:
        return f"{vers_imperial(valeur, nom_grandeur):,.{g.decimales_imperiale}f} {g.unite_imperiale}".replace(",", " ")
    return f"{valeur:,.{g.decimales_metrique}f} {g.unite_metrique}".replace(",", " ")


def texte_du_minimum(valeur: float) -> str:
    """Dimension minimale, arrondie **vers le haut** (au mm et au 1/16 po) : la valeur affichée suffit toujours."""
    def vers_le_haut(pas: float) -> float:
        return math.ceil(round(valeur / pas, 6)) * pas
    return f"{vers_le_haut(1):.0f} mm ({ecrire_pouces(vers_le_haut(25.4 / 16))} po)"


def pluriel(nombre: int, mot: str) -> str:
    """« 1 clou », « 6 clous », « 5 vis »."""
    return f"{nombre} {mot}{'s' if nombre > 1 and not mot.endswith('s') else ''}"


def nom_de_la_classe(classe: art_12_4_4_2.ClasseDeBois) -> str:
    """Ex. « n1-n2 », « const (charpente légère) » ou « MSR 1650-1.5 » (mêmes noms que la page Streamlit)."""
    if classe.categorie in ("MSR", "MEL"):
        return f"{classe.categorie} {classe.classe}"
    return classe.classe + (" (charpente légère)" if classe.categorie == "Light" else "")


def nom_du_clou(clou) -> str:
    """Longueur et calibre d'abord, pour rester lisible dans une liste étroite : « 3 po (calibre 9), clous ordinaires... »."""
    designation = f" ({clou.designation})" if clou.designation else ""
    return f"{clou.longueur_po} po{designation}, {clou.type[0].lower()}{clou.type[1:]}"


def avec_les_numeros_des_pieces(phrase: str, trois: bool) -> str:
    """
    Texte du moteur, avec « pièce 1 », « pièce 2 » et « pièce 3 » au lieu de « élément côté tête, latéral, principal... ».

    Le moteur garde les mots de la norme (note PDF, page Streamlit) ; la page numérote les pièces comme t_1 et t_2. À trois
    éléments, « latéral » et « incliné » désignent les pièces 1 et 3.
    """
    phrase = phrase.replace("ou pénétration côté pointe", "ou pénétration dans la pièce 3")
    phrase = phrase.replace("l'axe des éléments", "l'axe des pièces").replace("le long de son fil", "le long du fil")
    for mots, pieces in (("côté tête", "1"), ("latéral|incliné", "1 et 3" if trois else "1"),
                         ("principal|central|continu", "2"), ("côté pointe", "3" if trois else "2")):
        la, de_la = ("les pièces", "des pièces") if " et " in pieces else ("la pièce", "de la pièce")
        phrase = re.sub(rf"de l'élément (?:{mots})\b", f"{de_la} {pieces}", phrase)
        phrase = re.sub(rf"l'élément (?:{mots})\b", f"{la} {pieces}", phrase)
    return phrase


# --- Lecture des entrées ---

def _choix(entrees: dict, champ: str, permis, par_defaut):
    """Valeur d'un choix fermé ; EntreeRefusee si elle n'est pas dans la liste (jamais remplacée en silence)."""
    valeur = entrees.get(champ, par_defaut)
    if valeur not in list(permis):  # list() : une valeur non « hashable » (ex. une liste) est refusée, pas une erreur
        raise EntreeRefusee(champ, "choix inconnu")
    return valeur


def _nombre_entier(entrees: dict, champ: str) -> int | None:
    """Nombre d'attaches entré, ou None (proposé par Datum)."""
    valeur = entrees.get(champ)
    if valeur is None:
        return None
    if isinstance(valeur, bool) or not isinstance(valeur, int) or not 1 <= valeur <= NOMBRE_MAXIMAL:
        raise EntreeRefusee(champ, f"entrez un nombre entier de 1 à {NOMBRE_MAXIMAL}")
    return valeur


def lire_la_charge(entrees: dict, imperial: bool) -> float | None:
    """Charge pondérée N_f en kN, ou None si le champ est vide (ou 0 : rien à vérifier)."""
    saisie = str(entrees.get("N_f") or "").strip()
    if not saisie:
        return None
    try:
        N_f = lire_grandeur(saisie, "force", imperial)
    except ValueError as erreur:
        raise EntreeRefusee("N_f", str(erreur)) from None
    if N_f < 0:
        raise EntreeRefusee("N_f", "entrez une charge positive")
    if N_f > CHARGE_MAXIMALE:
        raise EntreeRefusee("N_f", f"charge de plus de {CHARGE_MAXIMALE:g} kN : vérifiez l'unité")
    return N_f or None


def lire_l_angle(entrees: dict) -> float:
    """Angle entre les fils des deux pièces, de 0° (parallèles) à 90°."""
    try:
        angle = float(str(entrees.get("angle", 0)).replace(",", ".").replace("°", "").strip() or 0)
    except ValueError:
        raise EntreeRefusee("angle", "entrez un angle de 0° à 90°") from None
    if not 0 <= angle <= 90:  # refuse aussi « nan »
        raise EntreeRefusee("angle", "entrez un angle de 0° à 90°")
    return angle


def lire_le_chevauchement(entrees: dict, imperial: bool) -> float | None:
    """Longueur de chevauchement disponible le long du fil, mm, ou None (vide : seul le minimum est proposé)."""
    saisie = str(entrees.get("chevauchement") or "").strip()
    if not saisie:
        return None
    try:
        longueur = lire_grandeur(saisie, "dimension", imperial)
    except ValueError as erreur:
        raise EntreeRefusee("chevauchement", str(erreur)) from None
    if longueur <= 0:
        raise EntreeRefusee("chevauchement", "entrez une longueur plus grande que 0")
    return longueur


# Cotes modifiables dans la figure (tableau 12.25). Pièces à un angle : e dans la pièce 1 et e_continu, e dans la pièce 2
COTES = ("S_P", "S_Q", "a", "e", "e_continu")
BOUTS = ("depasse", "bord")  # bout de la pièce 1, à un angle : elle dépasse la pièce 2 ou s'arrête à sa rive
COTE_MAXIMALE = 5000.0  # mm, garde-fou de la saisie (pas une limite de la norme)


def lire_les_cotes(entrees: dict, angle: float, au_bord: bool, imperial: bool) -> dict[str, float]:
    """
    Espacements choisis dans la figure, mm (champs « cote_S_P », « cote_S_Q », « cote_a », « cote_e » et
    « cote_e_continu » ; vide : proposé). Un nombre sans unité est dans l'unité affichée : mm, ou po en impérial.
    """
    cotes = {}
    for symbole in COTES:
        champ = f"cote_{symbole}"
        saisie = str(entrees.get(champ) or "").strip()
        if not saisie:
            continue
        try:
            valeur = lire_grandeur(saisie, "dimension", imperial)
        except ValueError as erreur:
            raise EntreeRefusee(champ, str(erreur)) from None
        if not 0 < valeur <= COTE_MAXIMALE:
            raise EntreeRefusee(champ, f"entrez une dimension de plus de 0 à {COTE_MAXIMALE:.0f} mm")
        cotes[symbole] = valeur
    if 0 < angle <= art_12_9_2.ANGLE_LIMITE:
        cotes.pop("S_P", None)  # figure 12.16 : à 30° ou moins, seul S_Q est coté
    if angle == 0 or au_bord:
        cotes.pop("e_continu", None)  # pièces parallèles : une seule distance e ; pièce 1 arrêtée au bord : elle suit a
    return cotes


def lire_l_element(entrees: dict, nom: str) -> Element:
    """Élément « laterale » (pièce 1) ou « principale » (pièce 2) : pièce en texte libre (ex. « 2x6 »), essence et classe."""
    champ = f"piece_{nom}"
    try:
        piece = tableau_A_3.dimensions_de_la_piece(lire_piece(str(entrees.get(champ, "2x6"))))
        if piece.nombre_de_plis != 1:
            raise ValueError("éléments composés non offerts ici : entrez un seul pli")
    except ValueError as erreur:
        raise EntreeRefusee(champ, str(erreur)) from None
    essence = _choix(entrees, f"essence_{nom}", ESSENCES, "spf")
    try:
        classes = tuple(art_12_4_4_2.classes_de_bois(piece.b, piece.d, essence))
    except ValueError:
        classes = ()  # ex. planche mince : clous et vis possibles (G du bois classé visuellement), pas de boulons
    voulue = str(entrees.get(f"classe_{nom}") or "")
    par_nom = {nom_de_la_classe(classe): classe for classe in classes}
    # Même classe par défaut que la page Streamlit : la 2e de la liste (ex. n° 1/n° 2)
    classe = par_nom.get(voulue) or (classes[1] if len(classes) > 1 else classes[0] if classes else None)
    if classe is None:
        G = tableau_A_11.G(essence, 0)
    else:
        # G dépend de la classe pour le MSR et le MEL (tableau A.11) : lue dans l'élément préparé par le moteur
        G = art_12_4_4_2.element_en_bois_de_sciage(piece.b, piece.d, essence, classe, 0, 1).G
    return Element(piece.b, piece.d, essence, piece.vert, classes, classe,
                   voulue if voulue and voulue not in par_nom else "", G)


# --- Calcul avec chaque attache ---

@functools.cache
def _clous() -> tuple[dict, list]:
    """Liste des clous (tableaux A.21 et A.22) et ordre des essais, lus une seule fois (rapidité)."""
    liste = {clou.identifiant: clou for clou in tableau_A_21_A_22.clous()}
    return liste, sorted(liste.values(), key=lambda clou: (clou.designation, clou.longueur_po) != CLOU_PREFERE)


def _donnee(resultat: Resultat, debut: str):
    return next((d.valeur for d in resultat.donnees if d.description.startswith(debut)), None)


def _etape(resultat: Resultat, debut: str):
    return next((e.valeur for e in resultat.etapes if e.description.startswith(debut)), None)


def _n_F(resultat: Resultat) -> int:
    return int(next(d.valeur for d in resultat.donnees if d.symbole == "n_F"))


def _trois(e: dict) -> bool:
    return e["nombre_d_elements"] == 3


def _piece_1(e: dict) -> str:
    """Pièce chargée dans son fil : la pièce 1 ou, à trois éléments, les pièces 1 et 3 (identiques)."""
    return "les pièces 1 et 3" if _trois(e) else "la pièce 1"


def _disposition(resultat: Resultat, attache: art_12_9_3.SorteDAttache, e: dict) -> str:
    """Phrase de la disposition proposée (12.9.2.1, tableau 12.25), tirée de la trace."""
    rangees, par_rangee = _donnee(resultat, attache.rangees_proposees), _donnee(resultat, attache.par_rangee_proposes)
    if rangees is None:
        return ""
    decales = int(_etape(resultat, attache.decales) or 0)
    phrase = f"{pluriel(int(rangees), 'rangée')} de {int(par_rangee)}"
    if decales:
        phrase += f" et {decales} décalé{attache.accord}{'s' if decales > 1 else ''} entre les files"
    elif rangees * par_rangee != _n_F(resultat):
        phrase += f" ({pluriel(_n_F(resultat), attache.nom)})"
    longueur = _etape(resultat, "Longueur de chevauchement minimale")
    depassement = _etape(resultat, "Dépassement minimal")
    if longueur:
        phrase += f", chevauchement d'au moins {texte_du_minimum(longueur)}"
    elif e["au_bord"]:
        phrase += f", {_piece_1(e)} s'arrête{'nt' if _trois(e) else ''} au bord de la pièce 2"
    elif depassement:
        phrase += f", {_piece_1(e)} dépasse{'nt' if _trois(e) else ''} la pièce 2 d'au moins {texte_du_minimum(depassement)}"
    return phrase


def _resume_des_clous_ou_vis(resultat: Resultat, attache, nom: str, e: dict) -> dict:
    """Réponse commune aux clous et aux vis : même trace, mêmes modes de rupture."""
    entrent = art_12_9_3.les_clous_entrent(resultat)
    n_u = resultat.etape("n_u").valeur
    mode = next(etape for etape in resultat.etapes if etape.description.startswith("Mode de rupture") and etape.valeur == n_u)
    n_F = _n_F(resultat)
    N_r = resultat.etape("N_r")
    empechement = "" if entrent else next(
        note for note in resultat.notes
        if note.startswith((art_12_9_3.DEBUT_NOTE_TROP_PETIT, art_12_9_3.DEBUT_NOTE_IMPOSSIBLE,
                            art_12_9_3.DEBUT_NOTE_NON_CENTREE)))
    return {
        "nombre": n_F,
        "titre": pluriel(n_F, attache.nom),
        "attache": nom,
        "symbole": "N_r",
        # La trace donne N_r en N (12.9.3.1)
        "resistance": texte(N_r.valeur / (1000 if N_r.unite == "N" else 1), "force", e["imperial"]),
        "gouverne": f"Mode {mode.article.split()[-1]} ({attache.article_resistance})",
        "disposition": _disposition(resultat, attache, e),
        "espacements": [{"symbole": s, "valeur": texte_du_minimum(resultat.etape(s).valeur)} for s in ("S_P", "S_Q", "a", "e")],
        "empechement": empechement,
        "resultat": resultat,
    }


def _entrees_communes(e: dict) -> dict:
    """Arguments communs à verifier_resistance_laterale() des clous (12.9.3) et des vis (12.11.3)."""
    lateral, principal, angle = e["lateral"], e["principal"], e["angle"]
    trois = _trois(e)
    # Tableau 12.25 : la 1re colonne (espacements plus grands) dès qu'une des deux pièces la demande ; le thuya géant
    # aussi, même s'il est vendu avec les essences nordiques
    categories = {art_12_9_2.categorie_d_essences_par_defaut(x.essence) for x in (lateral, principal)}
    douglas = art_12_9_2.ESSENCES_DOUGLAS_PRUCHE_ET_THUYA
    return dict(
        nombre_d_elements=e["nombre_d_elements"],
        epaisseur_de_l_element_cote_tete=lateral.t,
        epaisseur_de_l_element_principal=principal.t,
        epaisseur_de_l_element_cote_pointe=lateral.t if trois else None,  # deux éléments latéraux identiques
        G=lateral.G, G_de_l_element_principal=principal.G,
        categorie_d_essences=douglas if e["thuya"] or douglas in categories else art_12_9_2.ESSENCES_EPS_ET_NORDIQUES,
        K_D=e["K_D"],
        K_SF=art_12_2.K_SF(art_12_2.CHARGES_LATERALES, bois_vert_a_la_fabrication=e["vert"], milieu_humide=e["humide"]),
        # Pièces parallèles : la face la plus étroite limite le groupe. À un angle : chaque pièce a sa largeur
        largeur_de_la_face=lateral.d if angle else min(lateral.d, principal.d),
        angle_entre_les_pieces=angle,
        largeur_de_l_element_continu=principal.d if angle else None,
        longueur_de_chevauchement=None if angle else e["chevauchement"],  # le moteur la refuse à un angle
    )


def calculer_les_clous(e: dict) -> dict:
    """12.9 Clous : clou et nombre proposés selon N_f, ou ceux choisis par l'utilisateur."""
    liste, a_proposer = _clous()
    entrees, N_f, n_F = _entrees_communes(e), e["N_f"], e["nombre_clous"]
    choisi = e["clou"]
    clous = [liste[choisi]] if choisi is not None else a_proposer
    if N_f and n_F is None:
        propose = (art_12_9_3.proposer_un_assemblage(clous, N_f=N_f, **entrees) if choisi is None
                   else (clous[0], art_12_9_3.verifier_avec_le_nombre_requis(clous[0], N_f=N_f, **entrees)))
    elif choisi is None:
        propose = art_12_9_3.premier_clou_accepte(clous, n_F=n_F or NOMBRE_PAR_DEFAUT, N_f=N_f, **entrees)
    else:
        propose = clous[0], art_12_9_3.verifier_resistance_laterale(
            clous[0], n_F=n_F or NOMBRE_PAR_DEFAUT, N_f=N_f, **entrees)
    if propose is None:
        raise ValueError("Aucun clou de la liste ne respecte les épaisseurs et la pénétration minimales de 12.9.2.2.")
    clou, resultat = propose
    return _resume_des_clous_ou_vis(resultat, art_12_9_3.CLOU, nom_du_clou(clou), e) | {
        "choisi": clou.identifiant}


def calculer_les_vis(e: dict) -> dict:
    """
    12.11 Vis à bois : calibre, longueur et nombre proposés selon N_f, ou ceux choisis par l'utilisateur.

    Les espacements choisis dans la figure changent la disposition, jamais N_r. S'ils empêchent l'assemblage, la réponse
    donne des solutions qui fonctionnent (_solutions()).
    """
    entrees = _entrees_communes(e) | {"sans_depassement": e["au_bord"]}
    N_f, n_F, cotes = e["N_f"], e["nombre_vis"], e["cotes"]
    calibres = [e["calibre"]] if e["calibre"] is not None else CALIBRES_A_PROPOSER
    longueurs = [LONGUEURS_DES_VIS[e["longueur"]]] if e["longueur"] is not None else LONGUEURS_A_PROPOSER
    vis = [(calibre, longueur) for calibre in calibres for longueur in longueurs]
    raison = ""
    # Vis proposée avec les espacements minimaux : elle ne change pas pendant que l'utilisateur ajuste une cote. Si ses
    # espacements demandent une autre vis, elle est offerte dans les solutions
    if len(vis) == 1:
        choix = vis[0]
    elif N_f and n_F is None:
        choix, raison = art_12_11_3.proposer_une_vis(vis, N_f, **entrees) or (None, "")
    else:
        choix = art_12_11_3.premiere_vis_acceptee(vis, **entrees)
    if choix is None:
        raise ValueError("Aucune vis courante ne respecte les épaisseurs et la pénétration minimales de 12.11.2.4.")
    communes = dict(entrees)
    entrees |= dict(calibre=choix[0], longueur_de_la_vis=choix[1])

    def verifier(espacements: dict, **autres) -> Resultat:
        """Vis retenue, avec des espacements choisis (vide : ceux proposés par Datum) ; autres : entrées à remplacer."""
        donnees = entrees | {"espacements_choisis": espacements or None} | autres
        if N_f and n_F is None:
            return art_12_11_3.verifier_avec_le_nombre_propose(
                n_F=art_12_11_3.nombre_requis(N_f, **donnees), source_n_F=art_12_11_1.SOURCE_N_F_PROPOSE, N_f=N_f, **donnees)
        return art_12_11_3.verifier_resistance_laterale(n_F=n_F or NOMBRE_PAR_DEFAUT, N_f=N_f, **donnees)

    resultat = verifier(cotes)
    if raison:
        resultat.ajouter_note(raison)
    reponse = _resume_des_clous_ou_vis(
        resultat, art_12_11_3.VIS_A_BOIS, f"Vis à bois calibre {choix[0]}, {ecrire_pouces(choix[1])} po", e)
    d_F, categorie = art_12_11_1.d_F(choix[0]), entrees["categorie_d_essences"]
    minimums = art_12_9_2.espacements_retenus(d_F, categorie)  # aucun choix : les minimums, avec e_continu
    trop_petites = art_12_9_2.espacements_trop_petits(d_F, categorie, cotes)
    a_angle = e["angle"] > 0
    disposition = (
        art_12_9_2.disposition_des_clous_a_angle(
            reponse["nombre"], e["lateral"].d, e["principal"].d, e["angle"], d_F, categorie, cotes, e["au_bord"])
        if a_angle else art_12_9_2.disposition_des_clous(
            reponse["nombre"], entrees["largeur_de_la_face"], d_F, categorie, e["chevauchement"], cotes))
    descriptions = _descriptions_des_cotes(e)
    solutions = []
    if reponse["empechement"] and e["au_bord"] and art_12_11_3.les_vis_entrent(verifier(cotes, sans_depassement=False)):
        # cote_e_continu, sans objet « au bord », a pu rester dans la page : vidée, comme dans l'essai
        solutions.append({"champs": {"bout_piece_1": "depasse", "cote_e_continu": ""}, "texte": f"Laisser dépasser {_piece_1(e)}"})
    if reponse["empechement"] and cotes:
        solutions += _solutions(verifier, cotes, minimums, {s: nom for s, (nom, _) in descriptions.items()})
        if len(vis) > 1 and N_f and n_F is None:
            # Garder les cotes et changer de vis (ex. une plus petite, qui demande de plus petits espacements)
            autre, _ = art_12_11_3.proposer_une_vis(vis, N_f, espacements_choisis=cotes, **communes) or (None, "")
            if autre and autre != choix:
                entrees |= dict(calibre=autre[0], longueur_de_la_vis=autre[1])
                essai = verifier(cotes)
                if art_12_11_3.les_vis_entrent(essai):
                    solutions.append({
                        "champs": {"calibre": autre[0], "longueur": round(autre[1] / 25.4, 4)},
                        "texte": f"{pluriel(_n_F(essai), 'vis')} de calibre {autre[0]}, {ecrire_pouces(autre[1])} po"})
    for espacement in reponse["espacements"]:
        symbole = espacement["symbole"]
        # e : une distance par pièce quand elles sont à un angle
        choisies = [s for s in ((symbole, "e_continu") if symbole == "e" else (symbole,)) if s in cotes]
        espacement["choisi"] = " ; ".join(
            (f"{descriptions[s][0]} = " if a_angle and symbole == "e" else "") + texte(cotes[s], "dimension", False)
            for s in choisies) or None
        espacement["trop_petit"] = any(s in trop_petites for s in choisies)
    return reponse | {
        "choisi": [choix[0], round(choix[1] / 25.4, 4)],
        "raison": raison,
        "solutions": solutions,
        "cotes": {symbole: {"nom": nom, "description": description, "minimum": texte_du_minimum(minimums[symbole]),
                            "trop_petit": symbole in trop_petites}
                  for symbole, (nom, description) in descriptions.items()},
        "dessin": lambda: figure_a_l_echelle(
            Assemblage(e["lateral"].t, e["lateral"].d, e["principal"].t, e["principal"].d, _trois(e),
                       e["angle"], d_F, choix[1], reponse["nombre"], disposition, minimums, e["traction"], e["au_bord"],
                       {symbole: nom for symbole, (nom, _) in descriptions.items()}, e["imperial"]),
            ACCENT_DES_FIGURES, frozenset(trop_petites)),
    }


def _descriptions_des_cotes(e: dict) -> dict[str, tuple[str, str]]:
    """
    Nom affiché et description de chaque cote modifiable. Pièces à un angle : le numéro de la pièce est entre parenthèses dans
    l'indice, ex. e_(2). Pièce 1 arrêtée au bord, à 90° : a de la pièce 1 et e de la pièce 2 sont la même longueur, donc
    une seule cote, qui respecte le plus grand des deux minimums (a, 12 d_F ou plus, contre 4 d_F pour e).
    """
    parallele, perpendiculaire = "espacement parallèle au fil", "espacement perpendiculaire au fil"
    if not e["angle"]:
        return {"S_P": ("S_P", parallele), "S_Q": ("S_Q", perpendiculaire), "a": ("a", "distance d'extrémité"),
                "e": ("e", "distance de rive")}
    petit_angle = e["angle"] <= art_12_9_2.ANGLE_LIMITE  # figure 12.16 : S_Q entre les lignes de la pièce 2 aussi
    noms = {
        "S_P": ("S_{P(2)}", f"{parallele}, pièce 2"),
        "S_Q": ("S_Q", f"{perpendiculaire}, pièces 1 et 2") if petit_angle else ("S_{Q(1)}", f"{perpendiculaire}, pièce 1"),
        "a": ("a_{(1)}", "distance d'extrémité, pièce 1"),
        "e": ("e_{(1)}", "distance de rive, pièce 1"),
        "e_continu": ("e_{(2)}", "distance de rive, pièce 2"),
    }
    if e["au_bord"] and e["angle"] == 90:
        noms["a"] = ("a_{(1)} = e_{(2)}", "distance d'extrémité de la pièce 1 et distance de rive de la pièce 2")
    return noms


def _solutions(verifier, cotes: dict[str, float], minimums: dict[str, float], noms: dict[str, str]) -> list[dict]:
    """
    Cotes qui règlent une disposition impossible, chacune essayée avec la même vis : rien n'est offert sans avoir été vérifié.

    - une cote plus petite que le minimum : le minimum du tableau 12.25 ;
    - sinon, la plus grande valeur entière (mm) de cette cote avec laquelle les vis entrent, les autres cotes gardées ;
    - si aucune cote seule ne suffit : toutes les cotes proposées par Datum, si elles fonctionnent.

    Args:
        verifier (Callable[[dict], Resultat]): Calcul avec d'autres espacements.
        cotes (dict[str, float]): Espacements choisis, mm.
        minimums (dict[str, float]): Minimums du tableau 12.25, mm.
        noms (dict[str, str]): Nom affiché de chaque cote.

    Returns:
        list[dict]: {"champs": {champ de la page: valeur, "" = proposée}, "texte"}.
    """
    def entrent(essai: dict[str, float]) -> bool:
        return art_12_11_3.les_vis_entrent(verifier(essai))

    solutions = []
    for symbole, voulue in cotes.items():
        bas = math.ceil(round(minimums[symbole], 6))  # au mm, vers le haut : respecte toujours le minimum
        if not entrent(cotes | {symbole: bas}):
            continue
        haut = math.ceil(voulue)
        # Dichotomie : « bas » entre toujours dans l'assemblage, « haut » non (ou est la valeur refusée)
        while voulue >= minimums[symbole] and haut - bas > 1:
            milieu = (bas + haut) // 2
            if entrent(cotes | {symbole: milieu}):
                bas = milieu
            else:
                haut = milieu
        # Minimum : pouces arrondis vers le haut aussi, pour que la valeur écrite fonctionne si elle est recopiée
        ecrite = texte_du_minimum(minimums[symbole]) if bas - minimums[symbole] < 1 else texte(bas, "dimension", False)
        solutions.append({"champs": {f"cote_{symbole}": f"{bas} mm"}, "texte": f"{noms[symbole]} = {ecrite}"})
    if not solutions and entrent({}):
        solutions.append({"champs": {f"cote_{symbole}": "" for symbole in cotes}, "texte": "Espacements proposés"})
    return solutions


def calculer_les_boulons(e: dict) -> dict:
    """12.4 Boulons : disposition proposée selon N_f, avec les espacements minimaux de 12.4.3."""
    d_F, angle, traction = DIAMETRES_DES_BOULONS[e["diametre"]], e["angle"], e["traction"]
    for nom, element in ((1, e["lateral"]), (2, e["principal"])):
        if element.classe is None:
            raise ValueError(f"Pièce {nom} hors des classes de bois de sciage (6.3) : f_v et f_t sont exigées pour les boulons.")
    minimums = (art_12_4_3.espacements_minimaux_charge_parallele(d_F)
                | art_12_4_3.espacements_minimaux_a_un_angle(d_F, angle))
    # Mêmes règles que la page Streamlit : la charge suit la pièce 1 ; sous une charge oblique, la pièce 2
    # est considérée en traction (choix prudent) ; à 90°, elle n'a pas d'extrémité chargée
    principal_en_traction = traction or 0 < angle < 90
    a_lateral = minimums["a_L" if traction else "a"]
    a_principal = minimums["a_L" if principal_en_traction and angle < 90 else "a"]

    def element(piece: Element, theta: float, a: float, tendu: bool) -> art_12_4_4_2.ElementEnBois:
        return art_12_4_4_2.element_en_bois_de_sciage(
            piece.t, piece.d, piece.essence, piece.classe, theta, a, tendu, e["humide"], e["traite"], e["incise"])

    lateral = element(e["lateral"], 0, a_lateral, traction)
    principal = element(e["principal"], angle, a_principal, principal_en_traction)

    def verifier(par_file: int, files: int) -> Resultat:
        return art_12_4_4_2.verifier_bois_sur_bois(
            e["nombre_d_elements"], lateral, principal, d_F, par_file, files, minimums["S_P"], minimums["S_Q"], angle,
            N_f=e["N_f"], K_D=e["K_D"], bois_vert_a_la_fabrication=e["vert"], milieu_humide=e["humide"],
            bois_traite=e["traite"])

    proposition = art_12_4_4_2.disposition_proposee(verifier, e["N_f"], e["par_file"], e["files"])
    if proposition is None:
        verifier(e["par_file"] or 1, e["files"] or 1)  # lève la raison du refus du plus petit groupe
        raise ValueError("Aucune disposition de boulons n'est permise pour ces pièces (12.4.3).")
    par_file, files, resultat = proposition
    N_f_maximale = _etape(resultat, art_12_4_4_2.DESCRIPTION_DE_N_F_MAXIMALE)
    ductile = resultat.etape("N_r").valeur <= N_f_maximale * (1 + 1e-9)  # mêmes unités : N
    return {
        "nombre": par_file * files,
        "titre": pluriel(par_file * files, "boulon"),
        "attache": f"Boulon {ecrire_pouces(d_F)} po (A307 ou SAE J429, nuance 2)",
        "symbole": "N_f maximale",
        "resistance": texte(N_f_maximale / 1000, "force", e["imperial"]),
        "gouverne": "Rupture ductile (12.4.4.3)" if ductile else "Rupture fragile du bois (12.4.4.4 à 12.4.4.7)",
        "disposition": f"{pluriel(files, 'file')} de {par_file}, espacements minimaux de 12.4.3",
        "espacements": [
            {"symbole": "S_P", "valeur": texte_du_minimum(minimums["S_P"])},
            {"symbole": "S_Q", "valeur": texte_du_minimum(minimums["S_Q"])},
            {"symbole": "extrémité, pièce 1", "valeur": texte_du_minimum(a_lateral)},
            {"symbole": "extrémité, pièce 2", "valeur": texte_du_minimum(a_principal)},
        ],
        "empechement": "",
        "insuffisant": bool(resultat.verification) and not resultat.verification.respecte
        and None in (e["par_file"], e["files"]),
        "choisi": e["diametre"],
        "par_file": par_file,
        "files": files,
        "resultat": resultat,
    }


ATTACHES = {"clous": calculer_les_clous, "vis": calculer_les_vis, "boulons": calculer_les_boulons}


def _avertissements(attache: str, e: dict) -> list[str]:
    """Ce que le calcul ne couvre pas, à dire avec le résultat."""
    liste = []
    if e["traite"]:
        liste.append(AVERTISSEMENT_BOIS_TRAITE)
    if attache == "boulons":
        for nom, element in ((1, e["lateral"]), (2, e["principal"])):
            if element.classe_remplacee:
                liste.append(f"Pièce {nom} : la classe « {element.classe_remplacee} » n'est pas offerte pour cette pièce. "
                             f"Calcul fait avec « {nom_de_la_classe(element.classe)} » : choisissez la classe.")
        if e["angle"]:
            liste.append("Cisaillement de la pièce 2 non vérifié près de l'assemblage : à calculer avec d_e "
                         "de la figure 12.1 (12.2.1.6).")
        if e["chevauchement"] and not e["angle"]:
            liste.append("Le chevauchement entré est vérifié pour les clous et les vis seulement, pas pour les boulons.")
        if 0 < e["angle"] < 90 and not e["traction"]:
            liste.append("Pièce 2 considérée en traction (choix prudent sous une charge oblique).")
    return liste


def _etape_en_texte(etape, e: dict) -> dict:
    """Une ligne de « Voir le calcul » : article, description et valeur."""
    valeur, imperial = etape.valeur, e["imperial"]
    if etape.unite == "N":
        ecrite = texte(valeur / 1000, "force", imperial)
    elif etape.grandeur:
        ecrite = texte(valeur, etape.grandeur, imperial)
    else:
        ecrite = f"{valeur:.4g}" + (f" {etape.unite}" if etape.unite else "")
    return {"article": etape.article, "symbole": etape.symbole, "valeur": ecrite,
            "description": avec_les_numeros_des_pieces(etape.description, _trois(e))}


def lire_les_entrees(entrees: dict) -> dict:
    """Toutes les entrées, lues et vérifiées, en unités métriques (EntreeRefusee : champ et message)."""
    imperial = _choix(entrees, "unite", ("metrique", "imperial"), "metrique") == "imperial"
    lateral, principal = lire_l_element(entrees, "laterale"), lire_l_element(entrees, "principale")
    incise = entrees.get("incise") is True
    angle = lire_l_angle(entrees)
    au_bord = _choix(entrees, "bout_piece_1", BOUTS, "depasse") == "bord" and angle > 0  # sans objet en parallèle
    return {
        "imperial": imperial,
        "nombre_d_elements": _choix(entrees, "nombre_d_elements", (2, 3), 2),
        "lateral": lateral,
        "principal": principal,
        "angle": angle,
        "cotes": lire_les_cotes(entrees, angle, au_bord, imperial),
        "au_bord": au_bord,
        "N_f": lire_la_charge(entrees, imperial),
        "chevauchement": lire_le_chevauchement(entrees, imperial),
        "K_D": art_5_3.K_D_selon_les_charges(_choix(entrees, "duree", DUREES, "normale")),
        "traction": _choix(entrees, "sens", ("traction", "compression"), "traction") == "traction",
        "humide": entrees.get("humide") is True,
        "vert": entrees.get("vert") is True or lateral.vert or principal.vert,
        "incise": incise,
        "traite": entrees.get("traite") is True or incise,  # incisé sans traité : considéré comme traité (issue #210)
        "thuya": entrees.get("thuya") is True,
        "clou": _choix(entrees, "clou", (None, *_clous()[0]), None),
        "calibre": _choix(entrees, "calibre", (None, *art_12_11_1.CALIBRES), None),
        "longueur": _choix(entrees, "longueur", (None, *LONGUEURS_DES_VIS), None),
        "diametre": _choix(entrees, "diametre", DIAMETRES_DES_BOULONS, 0.5),
        "nombre_clous": _nombre_entier(entrees, "nombre_clous"),
        "nombre_vis": _nombre_entier(entrees, "nombre_vis"),
        "par_file": _nombre_entier(entrees, "par_file"),
        "files": _nombre_entier(entrees, "files"),
    }


def calculer(entrees: dict) -> dict:
    """
    Calcule l'assemblage avec l'attache choisie et prépare la réponse de la page.

    Une seule attache à la fois (décision de Gabriel, 2 janv. 2027 : « si on veut désigner un assemblage en clous, on a juste
    des clous »).

    Args:
        entrees (dict): Champs de la page (textes, choix et cases). Un champ absent prend sa valeur par défaut.

    Returns:
        dict: {"erreur": {"champ", "message"}} si une entrée est refusée (aucun résultat), sinon « pieces » (ce qui a été
            compris), « N_f » et « attache » : le résultat, sa figure et son calcul, ou la raison du refus (« refus »).
    """
    try:
        e = lire_les_entrees(entrees)
        nom = _choix(entrees, "attache", ATTACHES, "vis")
    except EntreeRefusee as refus:
        return {"erreur": {"champ": refus.champ, "message": str(refus)}}
    try:
        if nom != "vis" and (e["cotes"] or e["au_bord"]):
            # Jamais ignorés en silence : un espacement trop petit serait jugé conforme
            raise ValueError("Les cotes choisies et le bout de la pièce 1 « Au bord » sont offerts pour les vis seulement.")
        reponse = ATTACHES[nom](e)
    except ValueError as refus:  # refus du moteur (ex. vis trop courte) : jamais de valeur devinée
        reponse = {"refus": avec_les_numeros_des_pieces(str(refus), _trois(e))}
    else:
        resultat, dessin = reponse.pop("resultat"), reponse.pop("dessin", None)
        verification = resultat.verification
        reponse |= {
            "ratio": verification.ratio if verification and math.isfinite(verification.ratio) else None,
            # Conforme seulement si la résistance suffit ET si les attaches entrent dans l'assemblage
            "conforme": verification.respecte and not reponse["empechement"] if verification else None,
            "avertissements": ([AVERTISSEMENT_INSUFFISANT] if reponse.pop("insuffisant", False) else [])
            + _avertissements(nom, e),
            "figure": dessin() if dessin else figure(resultat, accent=ACCENT_DES_FIGURES, avec_section=False),
            "notes": [avec_les_numeros_des_pieces(note, _trois(e)) for note in resultat.notes
                      if note not in (reponse["empechement"], reponse.get("raison"))],
            "etapes": [_etape_en_texte(etape, e) for etape in resultat.etapes],
        }
        # Après le filtre des notes, qui compare les textes du moteur
        reponse["empechement"] = avec_les_numeros_des_pieces(reponse["empechement"], _trois(e))
    return {
        "pieces": {
            nom: {"compris": f"t = {texte(element.t, 'dimension', False)}, d = {texte(element.d, 'dimension', False)}",
                  "classes": [nom_de_la_classe(classe) for classe in element.classes],
                  "classe": nom_de_la_classe(element.classe) if element.classe else None}
            for nom, element in (("laterale", e["lateral"]), ("principale", e["principal"]))
        },
        "N_f": None if e["N_f"] is None else texte(e["N_f"], "force", e["imperial"]),
        "attache": reponse,
    }


@functools.cache
def choix_offerts() -> dict:
    """Listes de la page (attaches, essences), lues une seule fois."""
    return {
        "essences": [[cle, nom] for cle, nom in ESSENCES.items()],
        "clous": [[clou.identifiant, f"{nom_du_clou(clou)}, d_F = {clou.d_F:.2f} mm"] for clou in _clous()[0].values()],
        "calibres": list(art_12_11_1.CALIBRES),
        "longueurs": [[po, f"{ecrire_pouces(mm)} po ({mm:.0f} mm)"] for po, mm in LONGUEURS_DES_VIS.items()],
        "diametres": [[po, f"{ecrire_pouces(mm)} po"] for po, mm in DIAMETRES_DES_BOULONS.items()],
    }
