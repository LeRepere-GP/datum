"""
Page Streamlit : calculatrice d'unités (issue #100), un outil indépendant des calculs de la norme.

On entre une expression avec des unités et des opérations (ex. « 8" x 600 mm en m² »). Le calcul est
fait par le moteur (moteur.commun.calculatrice.calculer, PR #102) : la page ne fait que lire le texte,
afficher le résultat dans les unités proposées pour sa dimension et garder l'historique de la séance.
Aucune formule de la norme ici, seulement des conversions d'unités.
"""

import math

import streamlit as st

import acces
import config
from moteur.commun.calculatrice import Calcul, calculer
from moteur.commun.nombres import cs

# Chiffres significatifs affichés : 3 par défaut (retour de l'utilisateur, datum-retours #24), comme le
# reste de Datum (moteur.commun.nombres.CHIFFRES_SIGNIFICATIFS ; ex. 121 920 mm² = 0.122 m²).
# L'utilisateur peut les changer (PR #127), de 1 à 10.
CHIFFRES_PAR_DEFAUT = 3
CHIFFRES_MINIMUM = 1
CHIFFRES_MAXIMUM = 10
# Nombre de calculs gardés dans l'historique de la séance (les plus récents d'abord)
TAILLE_DE_L_HISTORIQUE = 20
CLE_DE_L_HISTORIQUE = "historique_de_la_calculatrice"

EXEMPLES = (
    '8" x 600 mm en m²',
    '400 lb sur 3 po x 3 1/4" en kPa',
    "100 psf x 12 pi en plf",
    "5 kN * 2 m",
    "2000 lb en kg",
)


def texte_de_la_valeur(calcul: Calcul, unite: str, chiffres: int = CHIFFRES_PAR_DEFAUT) -> str:
    """
    Valeur du résultat dans une unité, formatée pour l'affichage (ex. « 0.122 m² »).

    Args:
        calcul (Calcul): Résultat de la calculatrice.
        unite (str): Unité d'affichage, de la même dimension que le résultat (ex. « m² »).
        chiffres (int, optional): Chiffres significatifs. Default to CHIFFRES_PAR_DEFAUT (3).

    Returns:
        str: Valeur avec le nombre de chiffres significatifs demandé et un point décimal, suivie de
            l'unité.
    """
    return f"{cs(calcul.dans(unite), chiffres)} {unite}"


def textes_du_resultat(calcul: Calcul, chiffres: int = CHIFFRES_PAR_DEFAUT) -> tuple[str, list[str]]:
    """
    Résultat principal et conversions à afficher.

    - Unité demandée (« en m² ») : c'est le résultat principal ; les autres unités proposées pour la
      dimension suivent.
    - Sans unité demandée : la première unité proposée (métrique) est le résultat principal.
    - Nombre sans unité (ex. « 3*4 ») : le nombre seul.
    - Dimension sans unité proposée (ex. N/mm⁴) : la valeur dans l'unité de base (mm et N).

    Args:
        calcul (Calcul): Résultat de la calculatrice.
        chiffres (int, optional): Chiffres significatifs. Default to CHIFFRES_PAR_DEFAUT (3).

    Returns:
        tuple[str, list[str]]: Résultat principal, puis les conversions dans les autres unités proposées.
    """
    proposees = list(calcul.unites_proposees)
    if calcul.unite_demandee is not None:
        principal = texte_de_la_valeur(calcul, calcul.unite_demandee, chiffres)
        # L'unité demandée (même écrite autrement, ex. « m2 » pour « m² ») est retirée de la liste des
        # conversions pour ne pas l'afficher deux fois : même valeur = même unité (même dimension).
        valeur_demandee = calcul.dans(calcul.unite_demandee)
        autres = [u for u in proposees if not math.isclose(calcul.dans(u), valeur_demandee, rel_tol=1e-12)]
        return principal, [texte_de_la_valeur(calcul, u, chiffres) for u in autres]
    if calcul.dimension == (0, 0):
        return cs(calcul.valeur, chiffres), []
    if not proposees:
        # calcul.nom est alors l'unité de base de la dimension (ex. « N/mm⁴ »)
        return f"{cs(calcul.valeur, chiffres)} {calcul.nom}", []
    return (
        texte_de_la_valeur(calcul, proposees[0], chiffres),
        [texte_de_la_valeur(calcul, u, chiffres) for u in proposees[1:]],
    )


# ---- en-tête ----
config.configurer_page("Calculatrice d'unités")
if not acces.permis("calculatrice_unites"):
    # Le menu ne montre la page qu'aux comptes qui y ont accès ; cette garde couvre un accès direct.
    st.info("Cette page n'est pas offerte à votre compte.", icon=":material/lock:")
    st.stop()
st.title(config.TITLE, anchor=False)
st.caption(config.SOUS_TITRE)
st.header(
    "Calculatrice d'unités",
    anchor=False,
    help="""Outil indépendant des calculs de la norme. Unités : mm, cm, m, po ("), pi ('), N, kN, lb,
    kip, kg et t (poids, avec g = 9.80665 m/s²), Pa, kPa, MPa, psi, ksi, psf, ksf, plf, klf, pcf et les unités composées (kN/m, kN·m, lb/pi²).
    Opérations : + - * / x ^ % ( ) ; « sur » divise par tout le produit qui suit. Unité de sortie à la
    fin : « en m² » ou « -> m² ».""",
)
acces.avertir_si_en_test("calculatrice_unites")

with st.container(width=650):
    st.caption("Exemples : " + " ; ".join(f"`{e}`" for e in EXEMPLES))
    # Formulaire : la touche Entrée lance le calcul (un seul ajout à l'historique par calcul)
    with st.form("calculatrice", border=False):
        expression = st.text_input(
            "Expression",
            placeholder='ex. 8" x 600 mm en m²',
            help="Écrire l'unité voulue à la fin avec « en » ou « -> » (ex. « en kPa »).",
            key="calc_expression",
        )
        calculer_maintenant = st.form_submit_button("Calculer", icon=":material/calculate:", type="primary")
    # Chiffres significatifs au choix (PR #127), hors du formulaire : un changement réaffiche tout de
    # suite le résultat et l'historique, sans refaire le calcul.
    chiffres = st.number_input(
        "Chiffres significatifs",
        min_value=CHIFFRES_MINIMUM,
        max_value=CHIFFRES_MAXIMUM,
        value=CHIFFRES_PAR_DEFAUT,
        step=1,
        width=200,
        key="calc_chiffres_significatifs",
    )

    # Historique : (expression entrée, Calcul), les plus récents d'abord. On garde le Calcul (valeur en
    # unités de base), pas le texte formaté, pour réafficher avec le nombre de chiffres choisi.
    historique: list[tuple[str, Calcul]] = st.session_state.setdefault(CLE_DE_L_HISTORIQUE, [])
    nouveau_calcul = False  # True si le calcul de ce passage a réussi (déjà affiché au-dessus)
    if calculer_maintenant and expression.strip():
        try:
            calcul = calculer(expression)
        except ValueError as erreur:
            # Le moteur donne la raison en quelques mots (ex. « unités incompatibles »)
            st.error(f"Calcul impossible : {erreur}", icon=":material/error:")
        else:
            historique.insert(0, (expression.strip(), calcul))
            del historique[TAILLE_DE_L_HISTORIQUE:]
            # Expression entre accents graves : affichée telle quelle (un « * » ou un « $ » entré ne
            # devient pas du Markdown ou du LaTeX)
            principal, conversions = textes_du_resultat(calcul, chiffres)
            st.success(f"`{expression.strip()}` = **{principal}**", icon=":material/check_circle:")
            if conversions:
                st.write(" = ".join(conversions))
            nouveau_calcul = True

    # Calculs précédents (le calcul qui vient d'être fait est déjà affiché au-dessus)
    precedents = historique[1:] if nouveau_calcul else historique
    if precedents:
        st.subheader("Historique de la séance", anchor=False)
        for texte, calcul_precedent in precedents:
            principal, conversions = textes_du_resultat(calcul_precedent, chiffres)
            st.markdown(f"`{texte}` = **{principal}**")
            if conversions:
                st.caption(" = ".join(conversions))
        if st.button("Effacer l'historique", icon=":material/delete:"):
            historique.clear()
            st.rerun()
