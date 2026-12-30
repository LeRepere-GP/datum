"""
Affichages communs aux pages de calcul (Bois de sciage, Assemblages) : résistance et vérification tirées de
la trace, titre d'un onglet et charges de K_D (5.3.2.2).

Aucune logique de calcul ici : les valeurs viennent du moteur (moteur/). Le résumé et la note de calcul
PDF, communs aussi, sont dans interface_note.py.
"""

import re

import streamlit as st

import config
import interface_unites as iu
from moteur.commun.figures import icone_de_l_article
from moteur.commun.nombres import cs
from moteur.normes.csa_o86_19.ch_5_conception_generale import (
    art_5_3_conditions_et_coefficients_influant_sur_la_resistance as art_5_3,
)

# Message affiché quand aucune charge pondérée n'est entrée (même texte que l'ancienne fonction
# limit_states_design, retirée avec general_design.py)
MESSAGE_SANS_CHARGE = "Spécifiez une charge pour vérifier l'état limite"


def show_verification(message: str) -> None:
    """Affiche le résultat de la vérification à l'état limite avec la bonne couleur."""
    if message.startswith("État limite respecté"):
        st.success(message, width=650, icon=":material/check_circle:")
    elif message.startswith("État limite dépassé"):
        st.error(message, width=650, icon=":material/error:")
    else:
        st.info(message, width=650, icon=":material/info:")


def afficher_verification(resultat) -> None:
    """
    Affiche la vérification à l'état limite (5.1.2) tirée de la trace du nouveau moteur. Sans charge
    pondérée entrée, le moteur ne fait pas de vérification : un message invite à entrer la charge.
    """
    if resultat.verification is None:
        show_verification(MESSAGE_SANS_CHARGE)
    else:
        show_verification(resultat.verification.message())


def afficher_resistance_et_verification(resultat, symbole: str) -> None:
    """
    Affiche la résistance pondérée (en N ou en N·mm dans la trace, affichée en kN ou en kN·m) et la
    vérification, tirées de la trace du nouveau moteur (issue #98). Mêmes chiffres significatifs que le
    Résumé et la note PDF.
    """
    etape = resultat.etape(symbole)
    assert etape.unite in ("N", "N·mm"), f"{symbole} : unité {etape.unite!r} inattendue (N ou N·mm attendu)"
    st.write(f"${symbole} = {valeur_de_l_etape(etape)}$")
    afficher_verification(resultat)


def valeur_de_l_etape(etape) -> str:
    """
    Résultat d'une étape de la trace pour l'affichage (« Voir plus ») : les forces sont en N et les moments
    en N·mm dans la trace, affichés en kN et en kN·m, avec l'impérial ; les autres valeurs avec leur
    grandeur ou leur unité, ou sans unité.
    """
    if etape.unite == "N":
        return iu.latex_significatif(etape.valeur / 1000, "force")  # N / 1000 = kN
    if etape.unite == "N·mm":
        return iu.latex_significatif(etape.valeur / 1e6, "moment")  # N·mm / 1 000 000 = kN·m
    if etape.grandeur is not None:
        return iu.latex_significatif(etape.valeur, etape.grandeur)
    if etape.unite:
        # Unité en lettres droites, comme les autres (ex. « 0.800 mm/min »)
        return f"{cs(etape.valeur)}\\text{{ {etape.unite}}}"
    return cs(etape.valeur)


def avec_les_symboles(texte: str) -> str:
    """
    Texte de la trace (note ou description) avec ses symboles en LaTeX : « K_SE » devient « $K_{SE}$ »
    (même règle que texte-de-la-trace du gabarit de la note PDF).
    """
    return re.sub(r"\b([A-Za-z])_([A-Za-z0-9]{1,3})\b", r"$\1_{\2}$", texte)


def champ_garde(widget, libelle: str, key: str, defaut, **kwargs):
    """
    Champ qui n'est pas toujours affiché (selon le matériau, le type d'élément...) et qui retrouve sa valeur
    quand il revient. Streamlit oublie la valeur d'un champ qui n'est plus affiché : sans cette copie, un
    aller-retour (ex. bois, plaque, bois, ou poutre, poteau, poutre) remettrait la valeur par défaut, parfois
    plus favorable que la valeur choisie (résistance trop grande, non conservateur).

    Args:
        widget: Fonction du champ (ex. st.selectbox ou colonne.number_input).
        libelle (str): Libellé du champ.
        key (str): Clé du champ (ex. « clous_… », « feu_… »). La copie va sous « _clous_garde_… » ou
            « _feu_garde_… » : le début de la clé dit à quel outil elle appartient (memoire_des_entrees.py).
        defaut: Valeur au premier affichage.
        **kwargs: Autres arguments du champ, sans sa valeur par défaut.

    Returns:
        La valeur du champ.
    """
    copie = f"_{key.split('_')[0]}_garde_{key}"
    if key not in st.session_state:
        st.session_state[key] = st.session_state.get(copie, defaut)
    valeur = widget(libelle, key=key, **kwargs)
    st.session_state[copie] = valeur
    return valeur


def afficher_titre_de_l_onglet(titre: str, article: str) -> None:
    """
    Titre d'un onglet, précédé d'une seule petite icône (issue #89, retour de la PR #91), traits noirs et
    couleurs du compte. Streamlit n'accepte pas d'image dans le nom d'un onglet : l'icône va en haut
    de l'onglet. Un article sans icône n'en affiche pas.
    """
    apparence = config.apparence_du_compte(st.session_state.get("compte", ""))
    svg = icone_de_l_article(article, apparence.principale, apparence.accent)
    with st.container(horizontal=True, vertical_alignment="center", gap="small"):
        if svg:
            st.image(svg, width=44)
        st.markdown(f"**{titre}**")


def choisir_les_charges_de_K_D(prefixe: str = "") -> tuple[dict[str, float] | None, str]:
    """
    K_D à partir des charges (5.3.2.2, issue #58), en option pour une durée continue : une case à cocher,
    puis les charges spécifiées P_L, S et L.

    Args:
        prefixe (str, optional): Préfixe des clés des champs, propre à la page (ex. « assemblages_ »).
            Default to "" (page Bois de sciage).

    Returns:
        tuple[dict[str, float] | None, str]: Les charges {"P_L", "S", "L"} à passer à
            K_D_selon_les_charges() (None : K_D du tableau 5.1) et la source de K_D pour la note.
    """
    charges, source = None, "Tableau 5.1"
    if st.checkbox(
        "Calculer $K_D$ à partir des charges (5.3.2.2)",
        key=f"{prefixe}kd_charges",
        help="""Si la charge spécifiée de durée continue, P_L, est plus grande que la charge
        spécifiée de durée normale, P_s, K_D = 1.0 - 0.50 log(P_L / P_s) >= 0.65, où
        P_s = max(S ; L ; S + 0.5 L ; 0.5 S + L). Sans charges : K_D = 0.65 (tableau 5.1).""",
    ):
        AIDE_UNITE = """Toute unité cohérente convient pour les trois charges (ex. kN/m) :
        seul le rapport P_L / P_s compte."""
        c1, c2, c3 = st.columns(3)
        # Seul le rapport P_L / P_s compte : aucune conversion, l'unité n'est qu'un repère
        PRESSION = iu.unite("pression")
        p_l = c1.number_input(
            f"$P_L$ ({PRESSION})", min_value=0.0, value=None, key=f"{prefixe}kd_p_l",
            help="Charge spécifiée de durée d'application continue (ex. charge permanente). "
            + AIDE_UNITE,
        )
        neige = c2.number_input(
            f"$S$ ({PRESSION})", min_value=0.0, value=None, key=f"{prefixe}kd_s",
            help="Charge de neige spécifiée. " + AIDE_UNITE,
        )
        surcharge = c3.number_input(
            f"$L$ ({PRESSION})", min_value=0.0, value=None, key=f"{prefixe}kd_l",
            help="Surcharge spécifiée. " + AIDE_UNITE,
        )
        if p_l is None or not (neige or surcharge):
            st.info(
                "Entrez $P_L$ et au moins $S$ ou $L$. En attendant : $K_D$ = 0.65 "
                "(tableau 5.1).",
                icon=":material/info:",
            )
        else:
            # Charges spécifiées pour 5.3.2.2 (symboles de la norme : P_L, S et L)
            charges = {"P_L": p_l, "S": neige or 0.0, "L": surcharge or 0.0}
            source = "5.3.2.2"
            p_s = art_5_3.P_s(charges["S"], charges["L"])
            kd_charges = art_5_3.K_D_selon_les_charges("continue", **charges)
            st.write(f"$P_s = {p_s:.2f}$ {PRESSION} ; $K_D = {kd_charges:.3f}$")
            if p_l <= p_s:
                st.warning(
                    "$P_L \\leq P_s$ : la charge de durée continue ne domine pas. "
                    "$K_D$ = 1.00 (5.3.2.2 ne s'applique pas) ; la durée normale convient.",
                    icon=":material/warning:",
                )
    return charges, source
