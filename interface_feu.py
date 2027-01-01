"""
Résistance au feu, en une case à cocher dans un calcul (CSA O86:19, annexe B informative, p. 344 à 351).

Décision de Gabriel (1er janv. 2027) : pas de page ni d'onglet à part. La case « Résistance au feu » est dans chaque calcul
que l'annexe B permet ; cochée, elle donne un degré de résistance au feu en heures selon la pièce déjà entrée et les
charges spécifiées D et L ou S (non pondérées, B.1.4), entrées à part. Datum ne se rabat jamais sur la charge pondérée.
Si le calcul est impossible dans le contexte, la case n'est pas proposée ; s'il manque une donnée, la page le dit.

L ou S : B.1.4 (p. 344) écrit « D + L » sans nommer la neige. Décision de Gabriel (1er janv. 2027) : dans ce contexte, S et L
sont la même chose, l'une ou l'autre. Un seul champ sert donc pour la surcharge L ou la neige S (ex. un toit).

Conçu pour servir à d'autres produits (bois lamellé-collé, bois lamellé-croisé) : ce module ne connaît que la section, la
charge et une fonction du moteur ; chaque page lui donne les siennes. Rien n'est calculé tant que la case n'est pas cochée.

Aucune logique de calcul ici : le moteur cherche la durée (art_B_7.degre_de_resistance_au_feu()).
"""

from collections.abc import Callable
from dataclasses import dataclass, field

import streamlit as st

import acces
import interface_parcours as parcours
import interface_unites as iu
from interface_commune import avec_les_symboles, champ_garde, valeur_de_l_etape
from moteur.commun.figures import largeur_de_la_vue, section_au_feu
from moteur.commun.resultat import Donnee, Resultat
from moteur.commun.resume import VerificationPrevue, texte_de_la_duree
from moteur.normes.csa_o86_19.annexe_B_resistance_au_feu_des_elements_en_bois_de_grande_section_transversale import (  # noqa: E501
    art_B_7_degre_de_resistance_au_feu as art_B_7,
)
from moteur.normes.csa_o86_19.annexe_B_resistance_au_feu_des_elements_en_bois_de_grande_section_transversale.art_B_6_resistance_de_la_section_effective import (  # noqa: E501
    DIMENSION_EFFECTIVE_MINIMALE,
)

CLE_ACTIF = "feu_actif"
# Charges spécifiées demandées : clé du champ -> (symbole dans la page, nom). « L » reçoit la surcharge L ou la neige S.
CHARGES_AU_FEU = {
    "D": ("$D$", "charge permanente spécifiée D"),
    "L": ("$L$ ou $S$", "surcharge L ou neige S spécifiée"),
}
# Faces exposées proposées : texte du bouton -> (faces latérales, faces parmi le dessus et le dessous)
POUTRE, AXIAL = "poutre", "axial"
AUTRE = "Autre"
FACES_PROPOSEES = {
    # Poutre : dessus protégé par le plancher, par défaut (note de B.6.1, p. 350)
    POUTRE: {"3 faces (dessus protégé)": (2, 1), "4 faces": (2, 2), AUTRE: None},
    # Poteau ou traction : dire quelle face est protégée, car la durée peut en dépendre beaucoup
    AXIAL: {
        "4 faces": (2, 2), "3 faces (un côté de $b$ protégé)": (1, 2), "3 faces (un côté de $d$ protégé)": (2, 1),
        AUTRE: None,
    },
}


@dataclass(frozen=True)
class CalculAuFeu:
    """
    Ce que le feu demande à un calcul d'une page.

    Args:
        calcul (str): Identifiant du calcul (ex. « flexion »).
        nom (str): Nom de la vérification, dans la note (ex. « Résistance au feu, flexion (B.6.3) »).
        precision (str): Ce qui la distingue des autres vérifications de B.6.3 (ex. « flexion »).
        element (str): POUTRE ou AXIAL : faces proposées ; les calculs du même élément partagent les mêmes faces.
        effort (str): Effort causé par D et par L ou S (ex. « Moment »), pour le libellé de leurs champs.
        symbole_resistance (str): Symbole de la résistance (ex. « M_r »).
        nom_grandeur (str): « moment » ou « force ».
    """

    calcul: str
    nom: str
    precision: str
    element: str
    effort: str
    symbole_resistance: str
    nom_grandeur: str

    def verification_prevue(self) -> VerificationPrevue:
        """Ligne du résumé. La charge spécifiée n'a pas de symbole dans la norme (B.7) : symbole vide."""
        unite = "kN·m" if self.nom_grandeur == "moment" else "kN"
        return VerificationPrevue(
            f"Résistance au feu : {self.precision}", "B.6.3", "", self.symbole_resistance, unite, self.nom_grandeur,
            self.precision,
        )


CALCULS_AU_FEU = {
    c.calcul: c for c in (
        CalculAuFeu("flexion", "Résistance au feu, flexion (B.6.3)", "flexion", POUTRE, "Moment", "M_r", "moment"),
        CalculAuFeu("cisaillement", "Résistance au feu, cisaillement (B.6.3)", "cisaillement", POUTRE, "Cisaillement", "V_r", "force"),
        CalculAuFeu(
            "compression_parallele", "Résistance au feu, compression parallèle au fil (B.6.3)", "compression", AXIAL, "Compression",
            "P_r", "force",
        ),
        CalculAuFeu("traction", "Résistance au feu, traction parallèle au fil (B.6.3)", "traction", AXIAL, "Traction", "T_r", "force"),
    )
}


@dataclass
class Feu:
    """
    Résultats du feu d'une page : ce que la page ajoute au résumé, à la note, aux figures et aux avertissements.

    Args:
        demandees (list[CalculAuFeu]): Calculs offerts au feu quand la case est cochée, même sans résultat : ils restent dans
            le résumé (« Non calculé »), pour qu'une durée trouvée ailleurs ne les fasse jamais oublier.
        traces (dict[str, Resultat]): Nom de la vérification -> trace à la durée trouvée.
        alertes (list[str]): Ce qui manque ou ce qui empêche une durée, pour le calcul choisi.
        figures (list[tuple[str, int]]): Figure du calcul choisi : (SVG, largeur en pixels).
    """

    demandees: list[CalculAuFeu] = field(default_factory=list)
    traces: dict[str, Resultat] = field(default_factory=dict)
    alertes: list[str] = field(default_factory=list)
    figures: list[tuple[str, int]] = field(default_factory=list)

    def verifications(self) -> list[tuple[str, str, VerificationPrevue]]:
        """Vérifications demandées au feu, comme celles de la page (nom, calcul, vérification prévue)."""
        return [(c.nom, c.calcul, c.verification_prevue()) for c in self.demandees]


def empechement_de_la_piece(b: float, d: float, nombre_de_plis: int) -> str:
    """
    Pourquoi la pièce n'est pas visée par l'annexe B ; « » si elle l'est.

    Args:
        b, d (float): Largeur d'un pli et hauteur, mm.
        nombre_de_plis (int): Nombre de plis.
    """
    if nombre_de_plis > 1:
        return "pas offerte pour une pièce de plusieurs plis, qui peuvent se séparer pendant le feu (B.1.5)."
    if min(b, d) < DIMENSION_EFFECTIVE_MINIMALE:
        return f"offerte pour une pièce d'au moins {iu.texte(DIMENSION_EFFECTIVE_MINIMALE, 'dimension')} d'épaisseur (tableau B.2)."
    return ""


def _valeur(cle: str, defaut):
    """Valeur d'un champ de champ_garde() qui n'est pas affiché dans ce passage (calcul caché)."""
    # La copie existe toujours : sinon, après un rafraîchissement, elle ne serait pas remise (memoire_des_entrees.separer())
    return st.session_state.get(cle, st.session_state.setdefault(f"_feu_garde_{cle}", defaut))


def _confirmer(cle: str) -> None:
    """Rappel : l'utilisateur a choisi ou confirmé les faces exposées, qui ne sont plus une valeur par défaut."""
    st.session_state[cle] = True


def _faces_exposees(element: str, affiche: bool) -> tuple[tuple[int, int], bool]:
    """
    Faces exposées de l'élément.

    Returns:
        tuple[tuple[int, int], bool]: (faces latérales, faces parmi le dessus et le dessous), puis True si c'est encore la
            valeur par défaut, jamais confirmée.
    """
    choix = FACES_PROPOSEES[element]
    cle, confirmees = f"feu_faces_{element}", f"feu_faces_confirmees_{element}"
    st.session_state.setdefault(confirmees, False)
    options = list(choix)
    if affiche:
        retenu = champ_garde(
            st.radio, "Faces exposées au feu", key=cle, defaut=options[0], options=options, horizontal=True, width=550,
            on_change=_confirmer, args=(confirmees,),
            help="Une face est protégée seulement si elle l'est pendant toute la durée du feu (note de B.6.1).",
        )
    else:
        retenu = _valeur(cle, options[0])
    faces = choix[retenu]
    if faces is None:
        compte = []
        for nom, libelle in (
            ("laterales", "Faces latérales exposées (de part et d'autre de $b$)"),
            ("dessus_dessous", "Dessus et dessous exposés (de part et d'autre de $d$)"),
        ):
            cle_du_nombre, defaut = f"feu_faces_{nom}_{element}_autre", 2 if nom == "laterales" else 1
            compte.append(
                champ_garde(
                    st.radio, libelle, key=cle_du_nombre, defaut=defaut, options=(0, 1, 2), horizontal=True, width=550,
                ) if affiche else _valeur(cle_du_nombre, defaut)
            )
        faces = tuple(compte)
    return faces, not st.session_state[confirmees]


def resistance_au_feu(
    feu: Feu,
    calcul: str,
    b: float,
    d: float,
    nombre_de_plis: int,
    verifier: Callable[[int, int, int, float, bool], Resultat],
    empechement: str = "",
    manque: str = "",
    appuis_intermediaires: bool = False,
    hypotheses: tuple[str, ...] = (),
) -> None:
    """
    Case « Résistance au feu » d'un calcul et, si elle est cochée, son degré de résistance au feu.

    Une seule case pour tous les calculs de la page : cochée en flexion, elle l'est aussi en cisaillement. Les calculs
    cachés n'affichent que D et L ou S (rien de visible), pour que leurs valeurs et leurs refus soient toujours connus ; ceux qui
    ont les deux charges sont calculés, pour la liste de la fin et la note.

    Args:
        feu (Feu): Résultats de la page, à compléter.
        calcul (str): Identifiant du calcul (CALCULS_AU_FEU).
        b, d (float): Largeur d'un pli et hauteur de la pièce, mm.
        nombre_de_plis (int): Nombre de plis.
        verifier (Callable): Vérification du moteur (B.6.3) : reçoit la durée (min), les faces latérales exposées, les faces
            exposées parmi le dessus et le dessous, la charge D + L ou D + S (kN ou kN·m) et True si les appuis latéraux
            intermédiaires résistent au feu aussi longtemps que la pièce.
        empechement (str, optional): Pourquoi le calcul n'est pas offert au feu dans ce contexte (ex. entaille) : la case
            n'est pas proposée et cette raison est écrite. Default to "".
        manque (str, optional): Autre donnée à corriger avant le calcul (ex. longueur refusée). Default to "".
        appuis_intermediaires (bool, optional): True si le calcul compte des appuis latéraux intermédiaires : il faut alors
            savoir s'ils résistent au feu (B.3.6 et B.3.7). Default to False.
        hypotheses (tuple[str, ...], optional): Valeurs par défaut du calcul, qui valent aussi au feu. Default to ().
    """
    if not acces.permis("feu"):
        return
    c, affiche = CALCULS_AU_FEU[calcul], parcours.calcul_choisi() == calcul
    empechement = empechement_de_la_piece(b, d, nombre_de_plis) or empechement
    if empechement:
        if affiche:
            st.caption(f":material/local_fire_department: Résistance au feu : {empechement}", width=550)
        return
    if affiche:
        actif = champ_garde(
            st.checkbox, "**Résistance au feu**", key=CLE_ACTIF, defaut=False, width=550,
            help="Annexe B (informative) : durée, en heures, pendant laquelle la pièce exposée au feu porte la charge. "
            "Assemblages (B.9) et plaques de plâtre (B.8) non calculés.",
        )
    else:
        actif = _valeur(CLE_ACTIF, False)
    if not actif:
        return
    feu.demandees.append(c)
    # D et L ou S : deux champs distincts, pour servir tels quels quand Datum pondérera lui-même les charges (Gabriel)
    charges = {}
    for colonne, (charge, (symbole, nom)) in zip(st.columns(2, width=550), CHARGES_AU_FEU.items()):
        cle = f"feu_{charge}_{calcul}"
        charges[charge] = iu.champ(
            f"{c.effort} dû à {symbole} ({{unite}})".replace("Compression dû", "Compression due").replace(
                "Traction dû", "Traction due"
            ),
            c.nom_grandeur, key=cle, conteneur=colonne, min_value=0.0, placeholder="Non pondéré",
            help=f"{c.effort} causé par la {nom}, **non pondérée** : l'annexe B compare la résistance aux "
            "charges spécifiées dues à la gravité, D + L (B.1.4 et B.7). L peut être la neige S. Entrez 0 s'il n'y en a pas.",
        )
        if iu.saisie_refusee(cle, charges[charge]):
            manque = f"corrigez la charge {symbole}."

    if affiche and not acces.en_test(calcul):  # sinon, le calcul affiche déjà le même avertissement
        acces.avertir_si_en_test("feu")
    faces, faces_par_defaut = _faces_exposees(c.element, affiche)
    appuis_resistent = False
    if appuis_intermediaires:
        # Sans cette confirmation, ils ne comptent pas (prudent) : B.3.6 et B.3.7
        cle = f"feu_appuis_resistent_{calcul}"
        libelle = "Les appuis latéraux intermédiaires résistent au feu aussi longtemps que la pièce"
        appuis_resistent = (
            champ_garde(
                st.checkbox, libelle, key=cle, defaut=False, width=550,
                help="Sinon, ils ne sont pas comptés au feu (B.3.6 et B.3.7).",
            ) if affiche else _valeur(cle, False)
        )
    if not manque and faces == (0, 0):
        manque = "choisissez au moins une face exposée."
    absentes = [CHARGES_AU_FEU[charge][0] for charge, valeur in charges.items() if valeur is None]
    if not manque and absentes:
        manque = f"entrez {' et '.join(absentes)} (non pondérées) pour obtenir la durée."
    if not manque and not sum(charges.values()):
        manque = "entrez une charge plus grande que 0 pour obtenir la durée."
    if affiche and any(faces):
        svg = section_au_feu(*faces)
        feu.figures.append((svg, round(440 / 360 * largeur_de_la_vue(svg))))
        # Cachée sur un ordinateur, où elle est à droite avec le résultat (même règle que les autres figures)
        with st.container(key="parcours_figure_feu", horizontal_alignment="center"):
            st.image(svg, width=feu.figures[-1][1])
    if manque:
        if affiche:
            st.info(f"Résistance au feu : {manque}", width=550, icon=":material/local_fire_department:")
            feu.alertes.append(f"Résistance au feu : {manque}")
        return

    degre = art_B_7.degre_de_resistance_au_feu(
        lambda duree: verifier(duree, *faces, charges["D"] + charges["L"], appuis_resistent)
    )
    if not degre.duree and affiche:
        message = "Aucune résistance au feu dès la première minute" + (f" : {degre.limite}" if degre.trace is None else ".")
        st.error(message, width=550, icon=":material/local_fire_department:")
        feu.alertes.append(message)
    if degre.trace is None:
        return
    trace = feu.traces[c.nom] = degre.trace
    unite = "kN·m" if c.nom_grandeur == "moment" else "kN"
    for charge in ("L", "D"):  # insérées en tête, donc D en premier
        trace.donnees.insert(0, Donnee(
            "", f"{c.effort}, {CHARGES_AU_FEU[charge][1]} (B.1.4)", charges[charge], unite, c.nom_grandeur
        ))
    if faces_par_defaut:
        trace.ajouter_valeur_par_defaut(
            f"Feu : {sum(faces)} faces exposées{', dessus protégé' * (faces == (2, 1) and c.element == POUTRE)}, par défaut. "
            "À confirmer."
        )
    for hypothese in hypotheses:
        trace.ajouter_valeur_par_defaut(hypothese)
    if appuis_intermediaires and not appuis_resistent:
        trace.ajouter_note("Appuis latéraux intermédiaires non comptés au feu (B.3.6 et B.3.7).")
    if affiche:
        _afficher_le_degre(c, degre, faces_par_defaut)


def _afficher_le_degre(c: CalculAuFeu, degre: art_B_7.DegreDeResistanceAuFeu, faces_par_defaut: bool) -> None:
    """Durée trouvée, ce qui la limite, valeurs par défaut, notes et détail du calcul."""
    if degre.duree:
        st.success(
            f"**Résistance au feu : {texte_de_la_duree(degre.duree)}**", width=550, icon=":material/local_fire_department:"
        )
        # Début de la raison seulement : elle est au complet dans « Voir plus » et dans la note
        st.caption(f"À la minute suivante : {avec_les_symboles(degre.limite.split(' : ')[0])}", width=550)
    trace = degre.trace
    if trace.valeurs_par_defaut:
        st.warning(
            "**Valeurs par défaut utilisées**\n\n" + "\n".join(f"- {avec_les_symboles(n)}" for n in trace.valeurs_par_defaut),
            width=550, icon=":material/warning:",
        )
        if faces_par_defaut:
            st.button(
                "Confirmer les faces exposées", key="bouton_feu_confirmer_les_faces", icon=":material/check:",
                on_click=_confirmer, args=(f"feu_faces_confirmees_{c.element}",),
            )
    # Excentricité : toujours visible (décision de Gabriel, PR #204)
    for note in trace.notes:
        if note.startswith("Une seule des deux faces opposées"):
            st.warning(avec_les_symboles(note), width=550, icon=":material/assignment:")
    with st.expander(f"Voir plus : calcul au feu à {texte_de_la_duree(max(degre.duree, 1))}", width=550):
        # Un seul texte pour toutes les étapes : plus rapide qu'un élément Streamlit par étape
        st.markdown("\n\n".join(
            f"{etape.article} {avec_les_symboles(etape.description)} : "
            f"${etape.formule} = {etape.substitution} = {valeur_de_l_etape(etape)}$"
            for etape in trace.etapes
        ))
        for note in trace.notes:
            if note not in trace.valeurs_par_defaut:
                st.caption(avec_les_symboles(note))
