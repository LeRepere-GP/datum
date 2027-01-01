"""
Page Streamlit : tenue en service (CSA O86:19, 5.4, p. 44).

Flèche élastique (5.4.2) et déformation permanente (5.4.3). Page à part, parce que 5.4 est dans le chapitre 5
(conception générale) et non dans le chapitre 6 du bois de sciage (demande de Gabriel, 1er janv. 2027). Elle ne
dépend d'aucune entrée des autres pages.

La norme ne donne pas de formule de flèche : l'ingénieur entre la sienne (réponse de l'utilisateur, PR #119) ;
Datum donne les limites et compare. Aucune flèche par défaut (jamais de valeur devinée) : à l'ouverture, les
limites sont affichées pour la portée par défaut. Aucune logique de calcul ici : le moteur (moteur/) fait tout.
"""

# IMPORTS
import streamlit as st

import acces
import config
import interface_note
import interface_unites as iu
from interface_commune import afficher_titre_de_l_onglet, show_verification, valeur_de_l_etape
from moteur.commun.figures import figure_avant_le_calcul, largeur_de_la_vue
from moteur.commun.resume import FLECHE_MANQUANTE, VerificationPrevue
from moteur.normes.csa_o86_19.ch_5_conception_generale.art_5_4_exigences_relatives_a_la_tenue_en_service import (
    art_5_4_2_fleche_elastique as art_5_4_2,
    art_5_4_3_deformation_permanente as art_5_4_3,
)

PORTEE_PAR_DEFAUT = 2438.4  # mm (8 pi), comme la longueur par défaut de la page Bois de sciage
NOM_FLECHE_ELASTIQUE = "Flèche élastique (5.4.2)"
NOM_DEFORMATION_PERMANENTE = "Déformation permanente (5.4.3)"
MESSAGE_SANS_FLECHE = "Entrez la flèche pour la comparer à cette limite"


def afficher_la_verification(trace) -> None:
    """
    Flèche maximale et vérification, tirées de la trace du moteur ; sans flèche entrée, un message invite à
    l'entrer.

    Args:
        trace (Resultat): Trace de 5.4.2 ou de 5.4.3 (une seule étape : la flèche maximale).
    """
    (limite,) = trace.etapes
    st.write(f"Maximum : ${limite.formule} = {valeur_de_l_etape(limite)}$")
    show_verification(trace.verification.message() if trace.verification else MESSAGE_SANS_FLECHE)


# ---- en-tête ----
config.configurer_page("Tenue en service")
if not acces.permis("fleche"):  # page ouverte par son adresse, sans accès
    st.info("Aucune vérification n'est encore offerte à ce compte.", icon=":material/info:")
    st.stop()
config.choisir_edition()  # une seule pour l'instant : CSA O86:19 (issue #72)
iu.choisir_systemes()  # unités par défaut des champs, dans la barre latérale
st.title(config.TITLE, anchor=False)
st.caption(config.SOUS_TITRE)
st.header("Tenue en service", anchor=False)
EN_TETE_DE_LA_NOTE = interface_note.place_de_l_en_tete()
st.divider()

NOTE = {}  # traces du moteur, pour le Résumé et la note PDF
SECTION_DE_LA_FLECHE = st.container()
with SECTION_DE_LA_FLECHE, st.container(horizontal_alignment="center"):
    with st.container(width=650):
        afficher_titre_de_l_onglet("Flèche (5.4.2 et 5.4.3)", "5.4.2")
    acces.avertir_si_en_test("fleche")
    st.caption(
        "Entrez la flèche de votre analyse : la norme ne donne pas de formule pour la calculer. Module "
        "d'élasticité à utiliser dans l'analyse : $E_S = E (K_{SE} K_T)$ (5.4.1).",
        width=650,
    )
    with st.container(width=650):
        l_portee, portee_non_entree = iu.champ_avec_defaut(
            "Portée, $\\ell$ ({unite})",
            "longueur",
            key="fleche_portee",
            defaut=PORTEE_PAR_DEFAUT,
            min_value=1.0,
            icon=":material/straighten:",
        )
        HYPOTHESE = f"Portée par défaut (non entrée) : {iu.texte(PORTEE_PAR_DEFAUT, 'longueur')}."
        if portee_non_entree:
            st.warning(f"{HYPOTHESE} Entrez la portée de l'élément.", icon=":material/warning:")
        if l_portee is None:
            # Portée refusée (texte illisible ou négatif) : jamais la valeur par défaut à la place
            st.info("Corrigez la portée $\\ell$ pour calculer les limites.", icon=":material/info:")
        contrefleche = st.toggle(
            "Contreflèche au moins égale à la flèche due aux charges permanentes",
            key="fleche_contrefleche",
            help="""5.4.2 : pour ces éléments, seule la flèche supplémentaire due aux surcharges et aux
            charges dues à la neige et au vent est limitée à 1/180 de la portée.""",
        )

        col1, col2 = st.columns(2)
        with col1:
            # Une clé par choix de contreflèche : une flèche supplémentaire ne devient jamais, sans être entrée
            # de nouveau, la flèche totale (ratio trop petit, non conservateur)
            cle_de_la_fleche = "fleche_supplementaire" if contrefleche else "fleche_elastique"
            fleche_de_service = iu.champ(
                "Flèche supplémentaire ({unite})" if contrefleche else "Flèche élastique ({unite})",
                "dimension",
                key=cle_de_la_fleche,
                min_value=0.0,
                placeholder="Flèche calculée",
                help="Flèche due aux surcharges et aux charges dues à la neige et au vent (5.4.2)."
                if contrefleche
                else "Flèche sous les combinaisons de charges de tenue en service (5.4.2).",
                icon=":material/input:",
            )
            if l_portee is not None:
                NOTE[NOM_FLECHE_ELASTIQUE] = art_5_4_2.verifier_fleche_elastique(
                    l_portee, fleche_de_service, contrefleche=contrefleche
                )
                afficher_la_verification(NOTE[NOM_FLECHE_ELASTIQUE])
        with col2:
            fleche_des_charges_continues = iu.champ(
                "Flèche, charges continues ({unite})",
                "dimension",
                key="fleche_charges_continues",
                min_value=0.0,
                placeholder="Flèche calculée",
                help="""Flèche élastique due aux combinaisons de charges de durée d'application continue
                (5.4.3). La limite de 1/360 s'applique faute d'une méthode d'évaluation plus précise.""",
                icon=":material/input:",
            )
            if l_portee is not None:
                NOTE[NOM_DEFORMATION_PERMANENTE] = art_5_4_3.verifier_deformation_permanente(
                    l_portee, fleche_des_charges_continues
                )
                afficher_la_verification(NOTE[NOM_DEFORMATION_PERMANENTE])
        # Exigence de 5.4.2 sans valeur chiffrée : rappelée ici et dans la note PDF
        st.caption(art_5_4_2.NOTE_DES_ELEMENTS_ATTACHES)
        if portee_non_entree:
            for trace in NOTE.values():
                # Écrite aussi dans la note PDF ; marque « † » dans le Résumé (issue #209)
                trace.ajouter_valeur_par_defaut(HYPOTHESE)

    # Une seule figure pour les deux vérifications (symboles seulement), à la même échelle que les autres pages
    apparence = config.apparence_du_compte(st.session_state.get("compte", ""))
    svg_de_la_fleche = figure_avant_le_calcul("5.4.2", principale=apparence.principale, accent=apparence.accent)
    st.image(svg_de_la_fleche, width=round(440 / 360 * largeur_de_la_vue(svg_de_la_fleche)))

# --- résumé et note de calcul PDF ---
# La flèche n'a pas de symbole dans la norme ; la limite est montrée par son calcul (« ℓ / 180 »)
interface_note.resume_et_note(
    [
        (NOM_FLECHE_ELASTIQUE, "fleche",
         VerificationPrevue("Flèche élastique", "5.4.2", "", r"\ell / 180", "mm", "dimension",
                            description_resistance=art_5_4_2.DESCRIPTION_DE_LA_LIMITE,
                            statut_sans_charge=FLECHE_MANQUANTE)),
        (NOM_DEFORMATION_PERMANENTE, "fleche",
         VerificationPrevue("Déformation permanente", "5.4.3", "", r"\ell / 360", "mm", "dimension",
                            description_resistance=art_5_4_3.DESCRIPTION_DE_LA_LIMITE,
                            statut_sans_charge=FLECHE_MANQUANTE)),
    ],
    NOTE, {"fleche": SECTION_DE_LA_FLECHE}, EN_TETE_DE_LA_NOTE,
    titre_par_defaut="Flèche", prefixe="tenue_en_service_",
)
