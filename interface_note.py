"""
Résumé des vérifications et note de calcul PDF (issue #50), communs aux pages de calcul (Bois de sciage,
Assemblages).

Chaque page donne ses vérifications prévues et leurs traces (Resultat) ; ce module affiche l'en-tête de la
note, le tableau « Résumé », la boîte de commentaires de chaque onglet et le bouton de téléchargement. Les
champs de l'en-tête (client, projet, ingénieur…) ont les mêmes clés dans toutes les pages : c'est le même
projet. Aucune logique de calcul ici.
"""

import datetime
import functools

import streamlit as st

import acces
import config
from interface_commune import champ_garde
from memoire_des_entrees import CLE_EN_ATTENTE
from moteur.commun.note_de_calcul import (
    EnTete,
    formater_ligne_du_resume,
    nom_du_pdf,
    produire_pdf,
)
from moteur.commun.resultat import Resultat
from moteur.commun.resume import (
    CHARGE_MANQUANTE,
    CONFORME,
    FLECHE_MANQUANTE,
    NON_CALCULE,
    NON_CONFORME,
    VerificationPrevue,
    colonnes_du_resume,
    resume_des_verifications_offertes,
)

# Statut affiché dans le tableau « Résumé » (couleurs de Streamlit) ; les trois derniers en gris : la
# vérification n'est pas faite
STATUT_AFFICHE = {
    CONFORME: ":green[✔ Conforme]",
    NON_CONFORME: ":red[✖ Non conforme]",
    CHARGE_MANQUANTE: ":gray[Charge manquante]",
    FLECHE_MANQUANTE: ":gray[Flèche manquante]",
    NON_CALCULE: ":gray[Non calculé]",
}


def place_de_l_en_tete() -> bool | None:
    """
    Dit si la note (donc son en-tête) est offerte au compte. N'affiche rien : l'en-tête (client, projet, adresse,
    dossier, date, ingénieur, OIQ, titre) est affiché par resume_et_note(), à la fin de la page, juste avant la
    note. En haut de la page (datum-retours #21), il obligeait à défiler avant de voir le calcul (demande de
    Gabriel, 1er janv. 2027 : moins de défilement).

    Returns:
        bool | None: True si la note PDF est offerte au compte, sinon None.
    """
    return True if acces.permis("note_pdf") else None


def resume_et_note(
    verifications: list[tuple[str, str, VerificationPrevue]],
    traces: dict[str, Resultat],
    onglets: dict,
    place,
    titre_par_defaut: str,
    prefixe: str = "",
    place_du_resume=None,
    onglet_affiche: str | None = None,
) -> None:
    """
    Résumé, commentaires des onglets, en-tête et note PDF d'une page de calcul, à appeler à la fin de la
    page. N'affiche rien si la note PDF n'est pas offerte au compte.

    Args:
        verifications (list[tuple[str, str, VerificationPrevue]]): Vérifications de la page, dans l'ordre
            des onglets : nom (clé de « traces »), identifiant de l'onglet (acces.py) et vérification
            prévue (article et symboles).
        traces (dict[str, Resultat]): Traces calculées, par nom de vérification.
        onglets (dict): Onglets offerts au compte (identifiant -> conteneur Streamlit).
        place (bool | None): Résultat de place_de_l_en_tete() ; None : rien n'est affiché.
        titre_par_defaut (str): Titre proposé pour la note (ex. « 2x6 »).
        prefixe (str, optional): Préfixe des clés propres à la page (titre et commentaires généraux), ex.
            « assemblages_ ». Default to "" (page Bois de sciage).
        place_du_resume (optional): Conteneur du tableau « Résumé », affiché dans une section repliable (parcours
            guidé : la liste des autres résistances donne déjà l'essentiel). Default to None (tableau affiché
            en entier à l'endroit de l'appel).
        onglet_affiche (str | None, optional): Parcours guidé : seul onglet visible, le seul dont la boîte de
            commentaires est envoyée au navigateur (rapidité). Default to None (tous les onglets sont visibles).
    """
    if not acces.permis("note_pdf") or place is None:
        return
    # Onglet de chaque vérification (accès du compte, avertissement « en test », commentaire de l'onglet)
    onglet_de_la_verification = {nom: onglet for nom, onglet, _ in verifications}
    # Vérifications offertes au compte (onglet offert, acces.py) : les autres sont absentes du résumé
    # (décision de l'utilisateur, datum-retours #22)
    offertes = [(nom, prevue) for nom, onglet, prevue in verifications if onglet in onglets]
    if offertes and place_du_resume is None:
        st.divider()
        st.subheader("Résumé", anchor=False)
        _afficher_le_resume(offertes, traces)
    elif offertes:
        with place_du_resume.expander("Résumé de toutes les vérifications, comme dans la note"):
            _afficher_le_resume(offertes, traces)
    commentaires_des_onglets = _commentaires_des_onglets(onglet_de_la_verification, onglets, onglet_affiche)
    with st.container(horizontal_alignment="center"):
        section_de_l_en_tete = st.expander(
            "En-tête de la note de calcul", expanded=True, icon=":material/description:", width=650
        )
    en_tete, titre = _champs_de_l_en_tete(section_de_l_en_tete, titre_par_defaut, f"{prefixe}note_titre")
    _afficher_la_note(
        offertes, traces, onglet_de_la_verification, commentaires_des_onglets, en_tete, titre, prefixe
    )


def _afficher_le_resume(offertes: list[tuple[str, VerificationPrevue]], traces: dict[str, Resultat]) -> None:
    """Tableau « Résumé » : une ligne par vérification offerte au compte, faite ou non."""
    # Résumé de toutes les vérifications offertes (issue #85, simplifié par datum-retours #22) : mêmes
    # lignes et mêmes valeurs que la page résumé de la note PDF. Colonnes : article, charge et
    # résistance pondérées en métrique seulement (même avec la bascule en impérial), ratio et statut.
    # La vérification qui gouverne (ratio le plus élevé) est en gras.
    # Cellulaire : le tableau a 5 colonnes de mots qui ne se coupent pas (ex. « Conforme »,
    # « Résistance ») ; avec la police et les marges par défaut, il dépasse l'écran (environ 400 px pour
    # 360 px) et la colonne Statut est coupée. Sur un petit écran seulement, texte et marges plus petits.
    st.html(
        """<style>
        @media (max-width: 640px) {
            .st-key-tableau_du_resume table { font-size: 0.8rem; }
            .st-key-tableau_du_resume :is(th, td) { padding: 0.25rem 0.3rem; }
        }
        </style>"""
    )
    with st.container(horizontal_alignment="center", key="tableau_du_resume"):
        # traces.get(nom) : None si la vérification n'est pas calculée (« Non calculé »)
        lignes = resume_des_verifications_offertes([("", prevue, traces.get(nom)) for nom, prevue in offertes])
        tableau = [
            f"| Article | {' | '.join(colonnes_du_resume(lignes))} | Ratio | Statut |",
            "|---|---|---|--:|---|",
        ]
        for ligne in lignes:
            l = formater_ligne_du_resume(ligne)  # textes en métrique, « — » si la valeur manque
            gras = "**" if l["gouverne"] else ""
            cellules = [
                l["article"],
                # « symbole = valeur », ou « — » seul si la valeur n'est pas connue
                # Sans symbole (équation d'interaction de 6.5.9, sans unité) : la valeur seule
                # Charge sans symbole dans la norme (ex. charge spécifiée de B.7) : son nom
                f"{l['nom_charge']} = {l['charge']}" if l["nom_charge"]
                else l["charge"] if l["charge"] == "—" or not l["symbole_charge"]
                else f"${l['symbole_charge']}$ = {l['charge']}",
                l["resistance"] if l["resistance"] == "—" or not l["symbole_resistance"]
                else f"${l['symbole_resistance']}$ = {l['resistance']}",
                l["ratio"],
                # « † » : valeurs par défaut non entrées (issue #209), expliqué sous le tableau
                # Résistance au feu (B.7) : le statut est la durée trouvée (ex. « 1 h 12 min »)
                (f"{l['statut']} au feu" if l["duree_au_feu"] else STATUT_AFFICHE[l["statut"]]) + (" †" if l["valeurs_par_defaut"] else ""),
            ]
            tableau.append("| " + " | ".join(f"{gras}{c}{gras}" for c in cellules) + " |")
        st.markdown("\n".join(tableau), width=900)
        st.caption("En gras : la vérification qui gouverne (ratio le plus élevé).", width=900)
        if any(ligne.valeurs_par_defaut for ligne in lignes):
            st.caption(
                "† Calculé avec des valeurs par défaut, que vous n'avez pas entrées : voir l'avertissement du "
                "calcul.",
                width=900,
            )


def _commentaires_des_onglets(
    onglet_de_la_verification: dict[str, str], onglets: dict, onglet_affiche: str | None = None
) -> dict[str, str]:
    """
    Une boîte de commentaires par onglet (datum-retours #21, décision de l'utilisateur : un par onglet, ex.
    un seul pour le cisaillement, même avec l'entaille), ajoutée à la fin de chaque onglet qui a au moins
    une vérification. Le commentaire est une donnée de la note, pas du calcul : il n'entre pas dans la
    trace (Resultat).

    Onglet caché (voir « onglet_affiche » de resume_et_note()) : pas de boîte, mais son commentaire reste imprimé
    dans la note. Streamlit oublie la valeur d'un champ pas affiché : elle vient de la copie de champ_garde(), ou des
    entrées du navigateur pas encore remises (après un rafraîchissement).

    Returns:
        dict[str, str]: Identifiant de l'onglet -> commentaire.
    """
    commentaires = {}
    for onglet in dict.fromkeys(onglet_de_la_verification.values()):  # onglets, sans doublon, en ordre
        if onglet in onglets:
            cle = f"note_commentaire_{onglet}"
            if onglet_affiche is not None and onglet != onglet_affiche:
                copie = f"_note_garde_{cle}"
                if cle in st.session_state:
                    # Texte tapé juste avant le clic qui change de calcul : les deux arrivent dans le même passage et
                    # Streamlit oublie le champ à la fin de ce passage. Le garder dans la copie tout de suite.
                    st.session_state[copie] = st.session_state[cle]
                en_attente = st.session_state.get(CLE_EN_ATTENTE, {})
                commentaires[onglet] = st.session_state.get(copie) or en_attente.get(cle) or ""
                continue
            with onglets[onglet], st.container(horizontal_alignment="center"):
                commentaires[onglet] = champ_garde(
                    st.text_area,
                    "Commentaires pour la note",
                    key=cle,
                    defaut="",
                    width=650,
                    help="Facultatif. Imprimé à la fin de la page de cette vérification dans la note "
                    "de calcul, sous le titre « Commentaires ».",
                )
    return commentaires


def _champs_de_l_en_tete(place, titre_par_defaut: str, cle_du_titre: str) -> tuple[EnTete, str]:
    """
    Champs de l'en-tête, dans la section repliable « place ». Toujours créés, même avant le premier calcul.

    Une rangée de 2 colonnes par paire de champs : sur un cellulaire, les colonnes s'empilent et les champs
    restent dans l'ordre de lecture (Client, Projet, Adresse, Dossier…).

    Returns:
        tuple[EnTete, str]: L'en-tête et le titre de la note.
    """
    with place:
        col1, col2 = st.columns(2)
        client = col1.text_input("Client", key="note_client")
        projet = col2.text_input("Projet", key="note_projet")
        col1, col2 = st.columns(2)
        adresse = col1.text_input("Adresse du projet", key="note_adresse")
        dossier = col2.text_input("Numéro de dossier", key="note_dossier")
        # Liste des ingénieurs du compte ; un autre nom peut être tapé (datum-retours #6)
        INGENIEURS = config.ingenieurs_du_compte(st.session_state.get("compte", ""))
        OIQ_PAR_NOM = dict(INGENIEURS)
        col1, col2 = st.columns(2)
        ingenieur = col1.selectbox(
            "Ingénieur",
            options=[nom for nom, _ in INGENIEURS],
            index=None,
            accept_new_options=True,
            placeholder="Choisir ou taper un nom",
            key="note_ingenieur",
        )
        oiq = col2.text_input(
            "Numéro OIQ",
            value=OIQ_PAR_NOM.get(ingenieur, ""),
            key=f"note_oiq_{ingenieur}",  # se remplit quand l'ingénieur change
        )
        col1, col2 = st.columns(2)
        date = col1.date_input("Date", value=datetime.date.today(), format="YYYY-MM-DD")
        # Le titre suit le titre par défaut (ex. la pièce choisie), sauf s'il a été modifié à la main
        if st.session_state.get(cle_du_titre) in (None, st.session_state.get(f"{cle_du_titre}_defaut")):
            st.session_state[cle_du_titre] = titre_par_defaut
        st.session_state[f"{cle_du_titre}_defaut"] = titre_par_defaut
        titre = col2.text_input(
            "Titre",
            key=cle_du_titre,
            help="Titre de chaque page ; aussi dans le nom du fichier PDF",
        )
    return EnTete(client, projet, adresse, dossier, str(date), ingenieur or "", oiq), titre


def note_a_la_demande(*args, **kwargs):
    """
    PDF produit seulement au clic sur « Télécharger » (rapidité : environ 80 ms de moins à chaque saisie). Les traces et
    l'en-tête sont ceux du passage qui a affiché le bouton : la note est donc toujours celle de l'écran.

    Args:
        *args, **kwargs: Arguments de produire_pdf().

    Returns:
        functools.partial: Fonction sans argument, appelée par st.download_button au clic.
    """
    return functools.partial(produire_pdf, *args, **kwargs)


def _afficher_la_note(
    offertes: list[tuple[str, VerificationPrevue]],
    traces: dict[str, Resultat],
    onglet_de_la_verification: dict[str, str],
    commentaires_des_onglets: dict[str, str],
    en_tete: EnTete,
    titre: str,
    prefixe: str,
) -> None:
    """Section « Note de calcul (PDF) » : vérifications à inclure et bouton de téléchargement."""
    # Seulement les vérifications faites (charge pondérée entrée) : pas de page inutile dans la note
    faites = {nom: r for nom, r in traces.items() if r.verification is not None}
    st.divider()
    st.subheader("Note de calcul (PDF)", anchor=False)
    with st.container(horizontal_alignment="center"):
        if not faites:
            st.info(
                "Entrez la charge pondérée d'au moins une vérification pour produire la note de "
                "calcul.",
                width=650,
                icon=":material/info:",
            )
        else:
            with st.container(width=650):
                # Commentaires généraux : restent en bas, près du bouton (datum-retours #21)
                commentaires = st.text_area(
                    "Commentaires généraux",
                    help="En bas à gauche de la page résumé (2 vérifications ou plus), sinon à côté du résultat, sur la dernière page du calcul",
                    key=f"{prefixe}note_commentaires_generaux",
                )
            with st.container(width=650):
                acces.avertir_si_en_test("note_pdf")
                st.markdown("Vérifications à inclure :")
                choix = [nom for nom in faites if st.checkbox(nom, value=True, key=f"note_{nom}")]
                if choix:
                    # Commentaire de chaque onglet sur la page de sa première vérification incluse
                    # (datum-retours #21) : un onglet à deux vérifications (ex. cisaillement et
                    # entaille) n'imprime pas son commentaire deux fois.
                    resultats_de_la_note = []
                    onglets_deja_commentes = set()
                    for nom in choix:
                        onglet = onglet_de_la_verification[nom]
                        commentaire = (
                            "" if onglet in onglets_deja_commentes else commentaires_des_onglets.get(onglet, "")
                        )
                        onglets_deja_commentes.add(onglet)
                        en_test = acces.en_test(onglet) or (
                            faites[nom].duree_de_resistance_au_feu is not None and acces.en_test("feu")
                        )
                        resultats_de_la_note.append((titre, faites[nom], en_test, commentaire))
                    # Page résumé de la note (datum-retours #22) : mêmes lignes que le tableau « Résumé »
                    # (vérifications offertes, « Charge manquante », « Non calculé »), sauf une
                    # vérification faite mais décochée ci-dessus : elle n'est pas dans la note, donc
                    # pas dans son résumé non plus.
                    resume_de_la_note = [
                        (titre, prevue, traces.get(nom))
                        for nom, prevue in offertes
                        if nom not in faites or nom in choix
                    ]
                    pdf = note_a_la_demande(
                        resultats_de_la_note,
                        en_tete,
                        # Apparence du compte, sans options pour la changer (datum-retours #8)
                        config.apparence_du_compte(st.session_state.get("compte", "")),
                        commentaires,
                        verifications_offertes=resume_de_la_note,
                    )
                    st.download_button(
                        "Télécharger la note de calcul (PDF)",
                        data=pdf,
                        file_name=nom_du_pdf(titre, en_tete.date, en_tete.dossier),  # AAAAMMJJ_dossier_titre.pdf
                        mime="application/pdf",
                        icon=":material/download:",
                        type="primary",
                    )
