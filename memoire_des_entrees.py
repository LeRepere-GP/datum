"""
Entrées gardées dans le navigateur : le travail en cours survit à un rafraîchissement de la page.

Le problème : les valeurs entrées dans les champs (pièce, matériau, charges, appuis, en-tête de la
note…) sont gardées dans st.session_state, dans la mémoire du serveur, le temps de la séance. Un
rafraîchissement de la page (manuel, téléphone qui recharge un onglet laissé en arrière-plan, reboot ou
mise en veille de l'app) ouvre une nouvelle séance vide : tout le travail est perdu.

La solution : à la fin de chaque passage, les valeurs des champs sont écrites dans le stockage du
navigateur (localStorage), sur l'appareil de l'utilisateur. Au premier passage d'une nouvelle séance,
elles sont relues et remises dans les champs.

- Confidentialité (décision de l'utilisateur, PR #105 : Datum ne garde aucune copie des projets) : les
  entrées restent dans le navigateur de l'utilisateur ; le serveur n'en garde aucune copie. Elles sont
  effacées à la déconnexion (bouton « Se déconnecter », voir acces.py), pour un ordinateur partagé.
- Une clé par compte (« datum_entrees_admin », « datum_entrees_lantier ») : un compte ne voit jamais
  les entrées d'un autre sur le même appareil.
- Seules les entrées sont gardées, jamais les résultats : les calculs sont refaits à chaque passage avec
  le moteur à jour (comme le fichier « .datum », issue #85, option A).

Quelles valeurs sont gardées (entrees_a_garder()) : toutes les valeurs de st.session_state qui ont une
clé (key=…) et une valeur simple (texte, nombre, vrai/faux, vide, ou liste de ces valeurs), sauf :
- les boutons (clés qui commencent par « bouton_ ») et les boutons « Envoyer » des formulaires (clés
  « FormSubmitter:… » données par Streamlit) : Streamlit refuse qu'on donne une valeur à un bouton et
  un clic ne doit jamais être rejoué ;
- les clés internes de la connexion et de ce module (CLES_JAMAIS_GARDEES) ;
- les valeurs qui ne sont pas du JSON simple (ex. une date, un fichier téléversé) : la date de la note
  reprend la date du jour.
Un champ sans clé (key=…) n'est pas gardé : chaque champ d'entrée de la page a donc une clé.

Déroulement après un rafraîchissement :
1. passage 1 : la page s'affiche avec les valeurs par défaut ; à la fin, le composant (JavaScript) lit
   le stockage du navigateur et renvoie les entrées gardées à Python, ce qui relance un passage ;
2. passage 2 : au début (restaurer(), avant les champs), les entrées sont remises dans
   st.session_state ; les champs s'affichent avec ces valeurs, puis le composant écrit de nouveau les
   valeurs à chaque passage. Une entrée dont le champ n'existe pas encore (ex. champ qui apparaît une
   fois une case cochée) attend le passage suivant (voir separer()).
Tant que les entrées n'ont pas été relues (passage 1), rien n'est écrit : sinon les valeurs par défaut
remplaceraient le travail gardé.

Bouton « Réinitialiser les entrées » (barre latérale, retour datum-retours#25) : remet les champs de
l'outil ouvert à leur valeur par défaut, sans déconnecter (voir bouton_de_reinitialisation()). Les
unités d'affichage, l'en-tête de la note et les champs des autres outils restent dans le navigateur,
puis la page est rechargée (réponses de l'utilisateur du 2 décembre 2026, PR #143).

Aucune logique de calcul ici.
"""

import math

import streamlit as st

import acces

# Clé du composant dans st.session_state (son état : les entrées lues dans le navigateur)
CLE_DU_COMPOSANT = "memoire_des_entrees"

# Compte pour lequel les entrées gardées ont déjà été remises dans les champs, dans cette séance.
# Absente : pas encore fait (nouvelle séance, ou déconnexion, qui vide st.session_state).
CLE_DEJA_RESTAUREES = "memoire_des_entrees_restaurees_pour"

# Entrées lues dans le navigateur, pas encore remises : leur champ n'existe pas encore (voir separer())
CLE_EN_ATTENTE = "memoire_des_entrees_en_attente"

# Titre de la page affichée au passage précédent (voir garder_au_changement_de_page())
CLE_DE_LA_PAGE = "memoire_des_entrees_page"
# Dernière valeur connue de chaque entrée de la séance, toutes pages confondues (même fonction)
CLE_DES_ENTREES_CONNUES = "memoire_des_entrees_connues"

# Bouton « Réinitialiser les entrées » : demande notée par le clic sur « Oui, réinitialiser », traitée
# au début du passage suivant, et clé du composant qui récrit le navigateur et recharge la page
CLE_REINITIALISATION_DEMANDEE = "memoire_des_entrees_reinitialisation_demandee"
CLE_DU_COMPOSANT_DE_REINITIALISATION = "memoire_des_entrees_reinitialisation"

# Préfixe des clés de boutons : jamais gardées (Streamlit refuse qu'on donne une valeur à un bouton)
PREFIXE_DES_BOUTONS = "bouton_"

# Préfixe des clés que Streamlit donne lui-même aux boutons « Envoyer » des formulaires (st.form_submit_button),
# ex. « FormSubmitter:commentaire-Envoyer ». Elles apparaissent dans st.session_state une fois le
# formulaire envoyé. Comme pour les autres boutons, Streamlit refuse qu'on leur donne une valeur : les
# remettre faisait planter la page (bogue en production après la PR #133). Jamais gardées ni remises ;
# une entrée déjà gardée avec ce préfixe est ignorée à la lecture, puis disparaît du navigateur à la
# prochaine écriture.
PREFIXE_DES_FORMULAIRES = "FormSubmitter:"

# Clés de st.session_state qui ne sont jamais gardées : la connexion (acces.py ; le compte et le jeton
# ne doivent jamais être remis par le navigateur, seul le cookie signé connecte), le composant
# lui-même et l'état de ce module.
CLES_JAMAIS_GARDEES = frozenset(
    {"compte", "jeton", "deconnecte", "cookie_de_connexion", CLE_DU_COMPOSANT, CLE_DEJA_RESTAUREES,
     CLE_EN_ATTENTE, CLE_DE_LA_PAGE, CLE_DES_ENTREES_CONNUES,
     CLE_REINITIALISATION_DEMANDEE,
     CLE_DU_COMPOSANT_DE_REINITIALISATION}
)

# JavaScript du composant (st.components.v2), sans affichage. Il est appelé à chaque passage avec
# data = {cle, pret, entrees} :
# - pret faux : lire les entrées gardées (une seule fois par affichage du composant) et les renvoyer à
#   Python (état « lu ») ; l'heure de lecture rend chaque réponse différente, pour que Streamlit relance
#   toujours un passage, même si les entrées sont les mêmes qu'à une lecture précédente ;
# - pret vrai : écrire les entrées du passage dans le stockage du navigateur.
# Un stockage bloqué (ex. navigation privée stricte) n'empêche pas l'app de fonctionner : les entrées
# ne sont simplement pas gardées.
_JS = """
export default function(component) {
    const { data, setStateValue, parentElement } = component;
    if (!data.pret) {
        // parentElement est la racine du composant (ShadowRoot) : une propriété notée dessus évite de
        // relire le stockage à chaque passage tant que Python n'a pas reçu la réponse
        if (parentElement.datumLu === data.cle) return;
        parentElement.datumLu = data.cle;
        let entrees = null;
        try {
            entrees = JSON.parse(window.localStorage.getItem(data.cle) || "null");
        } catch (erreur) {
            entrees = null;  // stockage bloqué ou contenu illisible : rien à remettre
        }
        setStateValue("lu", { cle: data.cle, entrees: entrees, heure: Date.now() });
        return;
    }
    try {
        window.localStorage.setItem(data.cle, JSON.stringify(data.entrees));
    } catch (erreur) {
        // Stockage bloqué ou plein : les entrées ne sont pas gardées
    }
}
"""
_composant = st.components.v2.component("datum_memoire_des_entrees", js=_JS)


# Préfixes des clés qui ne sont pas remises à leur valeur par défaut par le bouton « Réinitialiser les
# entrées » (réponses de l'utilisateur du 2 décembre 2026, PR #143) :
# - les unités d'affichage (interface_unites.py) : une préférence de l'utilisateur, pas une donnée du
#   calcul ;
# - l'en-tête de la note de calcul (client, projet, adresse, dossier, ingénieur et numéro OIQ, page Bois
#   de sciage) : on enchaîne souvent plusieurs éléments d'un même projet. Le titre de la note
#   (« note_titre ») décrit l'élément : il est réinitialisé. Le numéro OIQ a une clé par ingénieur
#   (« note_oiq_<nom> »).
PREFIXES_GARDES_A_LA_REINITIALISATION = (
    "unites_",
    "note_client",
    "note_projet",
    "note_adresse",
    "note_dossier",
    "note_ingenieur",
    "note_oiq_",
)

# Un bouton par outil (réponse de l'utilisateur du 2 décembre 2026, PR #143) : le bouton n'efface que
# les champs de l'outil ouvert. Préfixes des clés de chaque outil, sauf Bois de sciage, qui a toutes les
# autres clés (ses clés n'ont pas de préfixe commun). Un nouvel outil ajoute ici le préfixe de ses clés.
OUTIL_BOIS_DE_SCIAGE = "bois_de_sciage"
OUTIL_ASSEMBLAGES = "assemblages"
OUTIL_TENUE_EN_SERVICE = "tenue_en_service"
OUTIL_FEU = "feu"
OUTIL_CALCULATRICE_UNITES = "calculatrice_unites"
PREFIXES_DES_OUTILS = {
    # pages/3_Assemblages.py : champs des clous, des vis et des boulons, valeurs retenues par
    # interface_unites.champ() (« _clous_… », « _vis_… », « _boulons_… »), titre et commentaires généraux de la
    # note, commentaire et case à cocher de chaque onglet
    OUTIL_ASSEMBLAGES: (
        "clous_", "_clous_", "vis_", "_vis_", "boulons_", "_boulons_", "assemblages_",
        "note_commentaire_clous", "note_commentaire_vis", "note_commentaire_boulons",
        "note_Clous", "note_Vis", "note_Boulons",
    ),
    # pages/4_Tenue en service.py : mêmes sortes de clés ; les cases à cocher de la note portent le nom des
    # vérifications (« note_Flèche élastique… » et « note_Déformation permanente… »)
    OUTIL_TENUE_EN_SERVICE: (
        "fleche_", "_fleche_", "tenue_en_service_", "note_commentaire_fleche", "note_Flèche", "note_Déformation",
    ),
    # pages/5_Resistance au feu.py : mêmes sortes de clés ; les cases à cocher de la note portent le nom des
    # vérifications (« note_Résistance au feu, flexion… »)
    OUTIL_FEU: ("feu_", "_feu_", "note_commentaire_feu", "_note_garde_note_commentaire_feu", "note_Résistance au feu"),
    OUTIL_CALCULATRICE_UNITES: ("calc_",),  # pages/2_Calculatrice d unites.py
}


def cle_du_stockage(compte: str) -> str:
    """
    Clé des entrées d'un compte dans le stockage du navigateur (localStorage).

    Args:
        compte (str): Compte connecté (ex. "admin").

    Returns:
        str: Ex. « datum_entrees_admin ». Le préfixe est celui qu'acces.py efface à la déconnexion.
    """
    return f"{acces.PREFIXE_DES_ENTREES}{compte}"


def est_une_valeur_simple(valeur) -> bool:
    """
    True si la valeur peut être gardée en JSON et remise telle quelle dans un champ.

    Valeurs simples : texte, nombre entier ou décimal fini, vrai/faux, None, ou liste de ces valeurs
    (ex. un choix multiple). Un nombre infini ou NaN n'est pas du JSON valide : refusé.

    Args:
        valeur: Valeur de st.session_state.

    Returns:
        bool: True si la valeur peut être gardée.
    """
    if valeur is None or isinstance(valeur, (str, bool, int)):
        return True
    if isinstance(valeur, float):
        return math.isfinite(valeur)
    if isinstance(valeur, list):
        return all(not isinstance(element, list) and est_une_valeur_simple(element) for element in valeur)
    return False


def est_une_cle_gardee(cle) -> bool:
    """True si la clé de st.session_state peut être gardée (pas un bouton, un bouton de formulaire ou une
    clé interne)."""
    return (
        isinstance(cle, str)
        and cle not in CLES_JAMAIS_GARDEES
        and not cle.startswith(PREFIXE_DES_BOUTONS)
        and not cle.startswith(PREFIXE_DES_FORMULAIRES)
    )


def entrees_a_garder(etat) -> dict:
    """
    Entrées de la séance à écrire dans le stockage du navigateur.

    Args:
        etat: st.session_state (ou un dict, dans les tests).

    Returns:
        dict: Clé -> valeur simple, triées par clé (voir est_une_cle_gardee() et
            est_une_valeur_simple()).
    """
    return {
        cle: etat[cle]
        for cle in sorted(cle for cle in etat.keys() if isinstance(cle, str))
        if est_une_cle_gardee(cle) and est_une_valeur_simple(etat[cle])
    }


def outil_de_la_cle(cle: str) -> str:
    """
    Outil auquel appartient une clé de st.session_state (voir PREFIXES_DES_OUTILS).

    Args:
        cle (str): Clé d'une entrée (ex. « calc_expression », « piece »).

    Returns:
        str: Ex. OUTIL_CALCULATRICE_UNITES pour « calc_expression » ; OUTIL_BOIS_DE_SCIAGE pour une clé
            sans préfixe d'outil (ex. « piece »).
    """
    for outil, prefixes in PREFIXES_DES_OUTILS.items():
        if cle.startswith(prefixes):
            return outil
    return OUTIL_BOIS_DE_SCIAGE


def est_a_reinitialiser(cle: str, outil: str) -> bool:
    """
    True si le bouton « Réinitialiser les entrées » de l'outil efface cette entrée : elle appartient à
    l'outil et n'est ni une unité d'affichage ni l'en-tête de la note
    (PREFIXES_GARDES_A_LA_REINITIALISATION).

    Args:
        cle (str): Clé d'une entrée gardée.
        outil (str): Outil ouvert (ex. OUTIL_BOIS_DE_SCIAGE).

    Returns:
        bool: True si l'entrée est effacée.
    """
    return outil_de_la_cle(cle) == outil and not cle.startswith(PREFIXES_GARDES_A_LA_REINITIALISATION)


def cles_a_reinitialiser(etat, outil: str) -> list:
    """
    Clés de st.session_state à effacer par le bouton « Réinitialiser les entrées » de l'outil ouvert.

    Ce sont les entrées gardées dans le navigateur (entrees_a_garder()) de cet outil, sauf les unités
    d'affichage et l'en-tête de la note (voir est_a_reinitialiser()). La connexion, les boutons et l'état
    des composants ne sont jamais touchés : ils ne sont pas des entrées gardées.

    Args:
        etat: st.session_state (ou un dict, dans les tests).
        outil (str): Outil ouvert (ex. OUTIL_BOIS_DE_SCIAGE).

    Returns:
        list: Clés à effacer, triées.
    """
    return [cle for cle in entrees_a_garder(etat) if est_a_reinitialiser(cle, outil)]


# JavaScript de la réinitialisation (st.components.v2), sans affichage : écrit dans le stockage du
# navigateur les seules entrées à garder (voir entrees_gardees_a_la_reinitialisation()), puis recharge
# la page. La nouvelle
# séance relit ces entrées comme après un rafraîchissement : tous les autres champs sont neufs, avec
# leur valeur par défaut. Recharger la page est nécessaire : effacer une clé de st.session_state ne
# change pas la valeur déjà affichée dans le champ du navigateur (vérifié avec Playwright), donc le champ
# montrerait l'ancienne valeur alors que le calcul utiliserait la valeur par défaut.
_JS_DE_LA_REINITIALISATION = """
export default function(component) {
    const { data } = component;
    try {
        window.localStorage.setItem(data.cle, JSON.stringify(data.entrees));
    } catch (erreur) {
        // Stockage bloqué : la page rechargée part simplement des valeurs par défaut
    }
    window.location.reload();
}
"""
_composant_de_reinitialisation = st.components.v2.component(
    "datum_reinitialisation_des_entrees", js=_JS_DE_LA_REINITIALISATION
)


def entrees_gardees_a_la_reinitialisation(etat) -> dict:
    """
    Entrées qui restent après une réinitialisation, à écrire dans le navigateur : à appeler après
    reinitialiser(), qui a déjà effacé les entrées de l'outil. Ce sont, comme dans garder(), les entrées
    encore en attente (champ d'un autre outil pas encore affiché) et celles de la séance : unités
    d'affichage, en-tête de la note et champs des autres outils.

    Args:
        etat: st.session_state (ou un dict, dans les tests).

    Returns:
        dict: Clé -> valeur simple (ex. {"unites_dimensions": "Impérial", "note_client": "ABC"}).
    """
    return {**etat.get(CLE_DES_ENTREES_CONNUES, {}), **etat.get(CLE_EN_ATTENTE, {}), **entrees_a_garder(etat)}


def demander_la_reinitialisation(etat, outil: str) -> None:
    """
    Rappel (on_click) du bouton « Oui, réinitialiser » : note la demande et efface tout de suite les
    entrées de l'outil ouvert (voir reinitialiser()). La page est rechargée au passage suivant (voir
    bouton_de_reinitialisation()).

    Args:
        etat: st.session_state (ou un dict, dans les tests).
        outil (str): Outil ouvert (ex. OUTIL_BOIS_DE_SCIAGE).
    """
    reinitialiser(etat, outil)
    etat[CLE_REINITIALISATION_DEMANDEE] = True


def reinitialiser(etat, outil: str) -> None:
    """
    Efface de st.session_state les entrées à réinitialiser de l'outil (cles_a_reinitialiser()) et ses
    entrées encore en attente (lues dans le navigateur, champ pas encore affiché), qui reviendraient
    sinon au passage suivant. Les entrées en attente des autres outils, des unités et de l'en-tête
    restent en attente.

    Args:
        etat: st.session_state (ou un dict, dans les tests).
        outil (str): Outil ouvert (ex. OUTIL_BOIS_DE_SCIAGE).
    """
    for cle in cles_a_reinitialiser(etat, outil):
        del etat[cle]
    etat[CLE_EN_ATTENTE] = {
        cle: valeur for cle, valeur in etat.get(CLE_EN_ATTENTE, {}).items()
        if not est_a_reinitialiser(cle, outil)
    }
    if CLE_DES_ENTREES_CONNUES in etat:
        # Sinon, une entrée réinitialisée reviendrait au changement de page
        etat[CLE_DES_ENTREES_CONNUES] = {
            cle: valeur for cle, valeur in etat[CLE_DES_ENTREES_CONNUES].items()
            if not est_a_reinitialiser(cle, outil)
        }


def bouton_de_reinitialisation(outil: str | None) -> None:
    """
    Affiche, dans la barre latérale, le bouton « Réinitialiser les entrées » de l'outil ouvert, avec une
    confirmation.

    Le bouton ouvre une fenêtre (popover) qui demande de confirmer : un clic par erreur ne doit pas
    effacer le travail en cours. Seulement une fois connecté (aucun champ avant la connexion) et dans un
    outil (pas de bouton sur la page d'accueil, qui n'a pas de champ à réinitialiser).

    Après la confirmation, au passage suivant : le composant de réinitialisation écrit dans le navigateur
    les entrées gardées (voir entrees_gardees_a_la_reinitialisation()), puis recharge la page ; le
    passage s'arrête ici (st.stop()), avant la page et avant garder(), qui réécrirait les anciennes
    entrées. À appeler au début du passage (Accueil.py), après st.navigation() et avant la page.

    Args:
        outil (str | None): Outil ouvert (ex. OUTIL_BOIS_DE_SCIAGE), ou None (page sans champ).
    """
    compte = st.session_state.get("compte")
    if not compte:
        return
    if st.session_state.pop(CLE_REINITIALISATION_DEMANDEE, False):
        _composant_de_reinitialisation(
            key=CLE_DU_COMPOSANT_DE_REINITIALISATION,
            data={
                "cle": cle_du_stockage(compte),
                "entrees": entrees_gardees_a_la_reinitialisation(st.session_state),
            },
        )
        st.stop()
    if outil is None:
        return
    with st.sidebar.popover("Réinitialiser les entrées", icon=":material/restart_alt:", width="stretch"):
        # Encadré (st.warning) plutôt que du texte simple : la fenêtre ouverte depuis la barre latérale
        # a son fond vert foncé, mais le texte simple y prend la couleur sombre de la page (illisible,
        # vérifié avec Playwright). L'encadré a ses propres couleurs.
        st.warning("Remettre **les champs de cet outil** à leur valeur par défaut ? Les unités "
                   "d'affichage et l'en-tête de la note sont gardés.", icon=":material/restart_alt:")
        st.button(
            "Oui, réinitialiser",
            key="bouton_reinitialiser_les_entrees",  # « bouton_ » : jamais gardé
            type="primary",
            on_click=demander_la_reinitialisation,
            args=(st.session_state, outil),
        )


def _meme_genre(gardee, actuelle) -> bool:
    """
    True si une valeur gardée peut remplacer la valeur actuelle d'un champ sans erreur.

    Streamlit plante si un champ reçoit une valeur d'un autre genre (ex. du texte dans un champ
    numérique). Cela peut arriver après une mise à jour de l'app, si une clé a changé de genre de champ.
    Règle : même genre (texte, nombre, vrai/faux, liste), ou une des deux valeurs est vide (None, ex. un
    champ numérique sans valeur par défaut). Les nombres entiers et décimaux sont du même genre (le
    JSON ne distingue pas 1 et 1.0), mais vrai/faux n'est pas un nombre.
    """
    if gardee is None or actuelle is None:
        return True
    if isinstance(gardee, bool) or isinstance(actuelle, bool):
        return isinstance(gardee, bool) and isinstance(actuelle, bool)
    if isinstance(gardee, (int, float)) and isinstance(actuelle, (int, float)):
        return True
    return type(gardee) is type(actuelle)


def convertir_les_anciennes_entrees(entrees) -> None:
    """
    Champs remplacés par une nouvelle version : l'ancienne entrée est convertie, sinon le nouveau champ prendrait sa
    valeur par défaut sans avertir.

    - « Position des éléments » des boulons (0.37.0 à 0.39.0) : « Perpendiculaires » devient un angle de 90°
      (0.40.0). À 0°, le fendage (12.4.4.7) ne serait plus vérifié (non conservateur). Le champ existait seulement
      pour des éléments en bois.

    Args:
        entrees: Clé -> valeur, modifié sur place (dict ou st.session_state).
    """
    if (entrees.get("boulons_position") == "Perpendiculaires" and "boulons_angle" not in entrees
            and "acier" not in str(entrees.get("boulons_assemblage"))):
        entrees["boulons_angle"] = 90


def entrees_simples(gardees) -> dict:
    """
    Entrées lues dans le navigateur qui peuvent être remises : clé gardée et valeur simple.

    Args:
        gardees: Entrées lues dans le navigateur (dict ; tout autre contenu, ex. un stockage modifié à
            la main, est ignoré).

    Returns:
        dict: Clé -> valeur.
    """
    if not isinstance(gardees, dict):
        return {}
    entrees = {
        cle: valeur
        for cle, valeur in gardees.items()
        if est_une_cle_gardee(cle) and est_une_valeur_simple(valeur)
    }
    convertir_les_anciennes_entrees(entrees)
    return entrees


def separer(en_attente: dict, etat) -> tuple[dict, dict]:
    """
    Sépare les entrées en attente : celles à remettre dans ce passage et celles qui attendent encore.

    Une entrée est remise seulement si son champ existe déjà dans la séance (affiché au passage
    précédent), avec une valeur du même genre (voir _meme_genre()). Ainsi, Streamlit ne reçoit jamais
    une valeur d'un autre genre que celle de son champ (ex. du texte dans un champ numérique, qui le
    ferait planter). Un champ qui n'existe pas encore (ex. un champ qui n'apparaît qu'une fois une case
    cochée, ou un onglet pas encore offert) garde son entrée en attente : elle sera remise au passage
    qui suit son affichage. Une entrée d'un autre genre est abandonnée (le champ garde sa valeur par
    défaut).

    Une valeur d'option qui n'existe plus (ex. option renommée par une mise à jour) ne cause pas
    d'erreur : Streamlit remet alors le champ vide et la page prend sa valeur par défaut.

    Args:
        en_attente (dict): Entrées pas encore remises (clé -> valeur simple).
        etat: st.session_state (ou un dict, dans les tests).

    Returns:
        tuple[dict, dict]: (entrées à remettre maintenant, entrées toujours en attente).
    """
    a_remettre, toujours_en_attente = {}, {}
    for cle, valeur in en_attente.items():
        if cle not in etat:
            toujours_en_attente[cle] = valeur
        elif _meme_genre(valeur, etat[cle]):
            a_remettre[cle] = valeur
        # sinon : autre genre de valeur, abandonnée
    return a_remettre, toujours_en_attente


def _reponse_du_navigateur():
    """
    Réponse du navigateur (état « lu » du composant) : {cle, entrees, heure}, ou None si elle n'est pas
    encore arrivée.
    """
    return (st.session_state.get(CLE_DU_COMPOSANT) or {}).get("lu")


def restaurer() -> None:
    """
    Remet les entrées gardées dans le navigateur dans st.session_state.

    À appeler au début de chaque passage (Accueil.py), avant l'affichage des champs : une valeur donnée à
    un champ après son affichage dans le même passage est refusée par Streamlit.

    - Une fois par séance et par compte, à l'arrivée de la réponse du navigateur : les entrées lues sont
      mises en attente (CLE_EN_ATTENTE).
    - À chaque passage : les entrées en attente dont le champ existe sont remises (voir separer()).
    """
    compte = st.session_state.get("compte")
    if not compte:
        return
    if st.session_state.get(CLE_DEJA_RESTAUREES) != compte:
        lu = _reponse_du_navigateur()
        # Réponse du navigateur pas encore reçue, ou lue pour un autre compte : attendre
        if not isinstance(lu, dict) or lu.get("cle") != cle_du_stockage(compte):
            return
        st.session_state[CLE_EN_ATTENTE] = entrees_simples(lu.get("entrees"))
        st.session_state[CLE_DEJA_RESTAUREES] = compte
    a_remettre, en_attente = separer(st.session_state.get(CLE_EN_ATTENTE, {}), st.session_state)
    for cle, valeur in a_remettre.items():
        st.session_state[cle] = valeur
    st.session_state[CLE_EN_ATTENTE] = en_attente


def garder_au_changement_de_page(etat, page: str) -> None:
    """
    Garde les entrées de tous les champs quand l'utilisateur change de page (issue #196).

    Streamlit efface de st.session_state la valeur d'un champ qui n'est plus affiché. Sans ceci, au retour
    sur une page de calcul, le bois et la durée de la charge reprenaient leur valeur par défaut alors que la
    charge restait : la résistance affichée pouvait être trop grande.

    Même mécanisme qu'après un rafraîchissement : au changement de page, les entrées connues de la séance
    sont mises en attente (CLE_EN_ATTENTE) ; chacune est remise dès que son champ est affiché (garder() relance
    un passage, puis restaurer()), ex. l'en-tête de la note tout de suite dans l'autre page de calcul, le
    bois au retour.

    Les entrées connues (CLE_DES_ENTREES_CONNUES) sont notées au début de chaque passage, quand
    st.session_state contient déjà la dernière saisie ; au changement de page, il est trop tard : Streamlit
    les a effacées. Elles s'accumulent d'une page à l'autre (la plus récente l'emporte).

    À appeler dans Accueil.py, après restaurer() et st.navigation(), avant la page.

    Args:
        etat: st.session_state (ou un dict, dans les tests).
        page (str): Titre de la page ouverte.
    """
    # Entrées du navigateur pas encore relues (début de la séance) : restaurer() ne remet encore rien
    if etat.get(CLE_DEJA_RESTAUREES) is not None and etat.get(CLE_DE_LA_PAGE) not in (None, page):
        etat[CLE_EN_ATTENTE] = {**etat.get(CLE_EN_ATTENTE, {}), **etat.get(CLE_DES_ENTREES_CONNUES, {})}
    etat[CLE_DE_LA_PAGE] = page
    etat[CLE_DES_ENTREES_CONNUES] = {**etat.get(CLE_DES_ENTREES_CONNUES, {}), **entrees_a_garder(etat)}


def entrees_connues(etat) -> dict:
    """
    Dernières valeurs connues des entrées de toutes les pages, même celles qui ne sont pas affichées : permet à une page
    de reprendre les entrées d'une autre (ex. la pièce de la page Bois de sciage, à la page Résistance au feu).

    Args:
        etat: st.session_state (ou un dict, dans les tests).

    Returns:
        dict: Clé -> valeur ; les entrées lues dans le navigateur et pas encore remises, puis celles de la séance (plus
            récentes).
    """
    return {**etat.get(CLE_EN_ATTENTE, {}), **etat.get(CLE_DES_ENTREES_CONNUES, {})}


def garder() -> None:
    """
    Affiche le composant (sans affichage visible) qui lit ou écrit les entrées dans le navigateur.

    À appeler à la fin de chaque passage (Accueil.py, après la page), seulement une fois connecté (la
    page s'arrête avant, à l'écran de connexion). Tant que les entrées gardées n'ont pas été remises
    (restaurer()), le composant les lit ; ensuite, il écrit les entrées du passage.

    Si un champ dont l'entrée est en attente vient d'être affiché (ex. case cochée par la restauration,
    qui fait apparaître un champ), un nouveau passage est lancé tout de suite pour remettre son entrée.
    Chaque passage remet au moins une entrée et la retire de l'attente : le nombre de passages est
    limité.
    """
    compte = st.session_state.get("compte")
    if not compte:
        return
    en_attente = st.session_state.get(CLE_EN_ATTENTE, {})
    if any(cle in st.session_state for cle in en_attente):
        st.rerun()
    pret = st.session_state.get(CLE_DEJA_RESTAUREES) == compte
    _composant(
        key=CLE_DU_COMPOSANT,
        data={
            "cle": cle_du_stockage(compte),
            "pret": pret,
            # Les entrées encore en attente sont écrites aussi : un champ pas encore affiché (ex. onglet
            # d'une case pas encore cochée) ne perd pas son entrée gardée.
            # Celles des autres pages (entrées connues) aussi, pour un rafraîchissement après un
            # changement de page.
            "entrees": entrees_gardees_a_la_reinitialisation(st.session_state) if pret else None,
        },
        # Une réponse du navigateur (état « lu ») relance un passage, qui remet les entrées
        on_lu_change=lambda: None,
    )
