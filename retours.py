"""
Commentaires des utilisateurs (issue #56) : un formulaire dans la barre latérale crée une issue dans un
dépôt GitHub privé (secrets [retours] : jeton et depot). Les utilisateurs n'ont pas besoin de compte
GitHub et les commentaires ne sont pas publics.

Aucune logique de calcul ici.
"""

import json
import urllib.request

import streamlit as st

import acces

API_GITHUB = "https://api.github.com"
ETIQUETTE = "retour"
# Champs du formulaire dans la barre latérale : fond pâle et texte foncé (le thème de la barre latérale
# donnait du texte pâle sur fond pâle, ou foncé sur fond foncé).
STYLE_DES_CHAMPS = """<style>
[data-testid="stSidebar"] [data-testid="stExpander"] :is(input, textarea),
[data-testid="stSidebar"] [data-testid="stExpander"] [data-testid="stSelectbox"] [role="group"],
[data-testid="stSidebar"] [data-testid="stExpander"] [data-testid="stSelectbox"] [role="group"] button,
[data-testid="stSidebar"] [data-testid="stExpander"] :is([data-baseweb="textarea"], [data-baseweb="input"]) {
    background-color: #FFFFFF !important; color: #333333 !important;
    -webkit-text-fill-color: #333333 !important; caret-color: #333333 !important;
    border-color: #FFFFFF !important;
}
/* Liste déroulante de « Fonction » : affichée hors de la barre latérale, mais avec son texte pâle */
[data-testid="stSelectboxVirtualDropdown"] [role="option"] {
    color: #333333 !important;
}
</style>"""


def corps_de_l_issue(page: str, fonction: str, commentaire: str, nom: str, compte: str) -> str:
    """Texte de l'issue créée dans le dépôt des commentaires."""
    return (
        f"**Page** : {page}\n"
        f"**Fonction** : {fonction}\n"
        f"**Compte** : {acces.NOMS_DES_COMPTES.get(compte, compte)}\n"
        f"**Nom** : {nom or '(non indiqué)'}\n\n"
        f"{commentaire}\n"
    )


def creer_issue(titre: str, corps: str, jeton: str, depot: str) -> str:
    """
    Crée l'issue dans le dépôt des commentaires (API GitHub).

    Returns:
        str: Adresse de l'issue créée.
    """
    requete = urllib.request.Request(
        f"{API_GITHUB}/repos/{depot}/issues",
        data=json.dumps({"title": titre, "body": corps, "labels": [ETIQUETTE]}).encode(),
        headers={
            "Authorization": f"Bearer {jeton}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "datum",
        },
        method="POST",
    )
    with urllib.request.urlopen(requete, timeout=15) as reponse:
        return json.load(reponse)["html_url"]


# Champs du formulaire dans st.session_state. Jamais gardés dans le navigateur, comme avant qu'ils aient une clé
# (memoire_des_entrees.CLES_JAMAIS_GARDEES).
CLE_FONCTION = "retour_fonction"
CLE_COMMENTAIRE = "retour_commentaire"
CLE_NOM = "retour_nom"
# Message à afficher sous le bouton après un envoi : (genre, texte), genre = "warning", "error" ou "success"
CLE_MESSAGE = "retour_message"
GENERAL = "Général"  # choix par défaut du champ « Fonction »


def _envoyer(page: str, compte: str, jeton: str, depot: str) -> None:
    """
    Envoie le commentaire (bouton « Envoyer »), puis vide le formulaire **seulement si l'envoi a réussi**.

    Si l'envoi échoue (ex. panne de réseau), le texte reste dans le formulaire : l'utilisateur peut le renvoyer ou
    le copier (décision de Gabriel, 1er janv. 2027, issue #180). Streamlit appelle cette fonction avant de
    réafficher la page : c'est le seul moment où la valeur d'un champ peut être changée par le code.

    Args:
        page (str): Titre de la page ouverte.
        compte (str): Compte connecté.
        jeton (str): Jeton d'accès à GitHub (secrets).
        depot (str): Dépôt des commentaires (secrets), ex. « organisation/depot ».
    """
    etat = st.session_state
    fonction, commentaire, nom = etat[CLE_FONCTION], etat[CLE_COMMENTAIRE], etat[CLE_NOM]
    if not commentaire.strip():
        etat[CLE_MESSAGE] = ("warning", "Écrivez un commentaire avant d'envoyer.")
        return
    titre = f"[{fonction}] {commentaire.strip().splitlines()[0][:60]}"
    try:
        creer_issue(titre, corps_de_l_issue(page, fonction, commentaire, nom, compte), jeton, depot)
    except OSError:  # panne de réseau, délai dépassé ou refus de GitHub (URLError et HTTPError sont des OSError)
        etat[CLE_MESSAGE] = (
            "error", "L'envoi a échoué. Votre commentaire est toujours dans le formulaire : réessayez plus tard.",
        )
        return
    etat[CLE_FONCTION], etat[CLE_COMMENTAIRE], etat[CLE_NOM] = GENERAL, "", ""
    etat[CLE_MESSAGE] = ("success", "Merci ! Votre commentaire a été envoyé.")


def formulaire(page: str) -> None:
    """
    Formulaire « Commentaire » dans la barre latérale : l'utilisateur voit la page (et l'erreur) à
    droite pendant qu'il écrit. Les champs ont un fond pâle et un texte foncé, lisibles sur la barre
    latérale foncée de tous les comptes.
    """
    try:
        secrets = st.secrets["retours"]
        jeton, depot = secrets["jeton"], secrets["depot"]
    except (KeyError, FileNotFoundError):
        return  # commentaires non configurés : pas de formulaire
    compte = st.session_state.get("compte", "")
    fonctions = [f.nom for cle, f in acces.FONCTIONS.items() if acces.permis(cle, compte)]
    st.sidebar.html(STYLE_DES_CHAMPS)
    with st.sidebar.expander("Commentaire", icon=":material/chat:"):
        # clear_on_submit=False : Streamlit viderait aussi le formulaire quand l'envoi échoue (voir _envoyer())
        with st.form("commentaire", clear_on_submit=False, border=False):
            st.selectbox("Fonction", [GENERAL] + fonctions, key=CLE_FONCTION)
            st.text_area("Commentaire, erreur ou suggestion", key=CLE_COMMENTAIRE)
            st.text_input("Votre nom (facultatif)", key=CLE_NOM)
            st.form_submit_button(
                "Envoyer", icon=":material/send:", on_click=_envoyer, args=(page, compte, jeton, depot)
            )
            # Affiché une seule fois, comme avant : pop() retire le message pour le prochain passage
            genre, message = st.session_state.pop(CLE_MESSAGE, (None, ""))
            if genre:
                {"warning": st.warning, "error": st.error, "success": st.success}[genre](message)
