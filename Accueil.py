"""
Point d'entrée de Datum (streamlit run Accueil.py ; fichier principal de Streamlit Cloud).

Page d'accueil (issue #128, demande de l'utilisateur du 30 novembre 2026) : l'application ouvre la
page « Accueil » (pages/0_Accueil des outils.py). La connexion s'y fait ; une fois connecté, l'utilisateur y choisit
l'outil (une tuile par outil offert à son compte). Les autres pages (ex. la calculatrice d'unités, issue
#100) ne sont ajoutées au menu que pour un compte connecté qui y a accès (ACCES_GROUPE_LANTIER.md). Le
menu de navigation de la barre latérale est caché avant la connexion, puis affiché pour changer d'outil
sans revenir à l'accueil.
"""

import streamlit as st

# Rechargement automatique après un merge (sans reboot de l'app) : si le code sur le disque a changé
# depuis la dernière exécution, les modules du projet sont retirés de la mémoire et les « import » qui
# suivent (ici et dans les pages) relisent le nouveau code. À garder AVANT les autres imports du projet.
# Un changement de requirements.txt exige encore un reboot manuel (voir rechargement.py).
import rechargement

rechargement.recharger_si_le_code_a_change()

import acces  # noqa: E402 (importé après le rechargement, voulu)
import memoire_des_entrees  # noqa: E402 (importé après le rechargement, voulu)

# Page rafraîchie : connexion par le jeton du cookie (7 jours), avant de construire le menu, qui dépend
# du compte connecté. Voir acces.py.
acces.connecter_par_le_cookie()

# Entrées gardées dans le navigateur (travail en cours après un rafraîchissement de la page) : remises
# dans les champs au début du passage, avant leur affichage. Voir memoire_des_entrees.py.
memoire_des_entrees.restaurer()

PAGES = [
    # Accueil : page d'ouverture (default=True), avec l'écran de connexion. Le fichier ne peut pas
    # s'appeler « 0_Accueil.py » : Streamlit réserve déjà l'adresse /Accueil au point d'entrée Accueil.py.
    st.Page("pages/0_Accueil des outils.py", title="Accueil", icon=":material/home:", default=True),
    st.Page("pages/1_Bois de sciage.py", title="Bois de sciage", icon=":material/park:"),
]
# Assemblages (chapitre 12, datum-retours #30) : seulement si le compte a accès à au moins une attache (les
# clous, les vis à bois ou les boulons)
if any(acces.permis(attache) for attache in ("clous", "vis", "boulons")):
    PAGES.append(st.Page("pages/3_Assemblages.py", title="Assemblages", icon=":material/construction:"))
# Résistance au feu (annexe B) : page à part, hors du chapitre 6 du bois de sciage (demande de Gabriel, 1er janv. 2027)
if acces.permis("feu"):
    PAGES.append(
        st.Page("pages/5_Resistance au feu.py", title="Résistance au feu", icon=":material/local_fire_department:")
    )
# Tenue en service (5.4) : page à part, hors du chapitre 6 du bois de sciage (demande de Gabriel, 1er janv. 2027)
if acces.permis("fleche"):
    PAGES.append(st.Page("pages/4_Tenue en service.py", title="Tenue en service", icon=":material/straighten:"))
# Calculatrice d'unités (issue #100) : seulement si le compte connecté y a accès. Avant la connexion,
# aucun compte n'est connecté : la page n'est pas au menu.
if acces.permis("calculatrice_unites"):
    PAGES.append(
        st.Page("pages/2_Calculatrice d unites.py", title="Calculatrice d'unités", icon=":material/calculate:")
    )

# Menu caché avant la connexion (seul l'écran de connexion est utile), affiché une fois connecté.
connecte = st.session_state.get("compte") in acces.NOMS_DES_COMPTES
page = st.navigation(PAGES, position="sidebar" if connecte else "hidden")
# Changement de page : les entrées de la page quittée sont gardées (issue #196)
memoire_des_entrees.garder_au_changement_de_page(st.session_state, page.title)
# Bouton « Réinitialiser les entrées » dans la barre latérale (retour datum-retours#25), une fois
# connecté, sous le menu. Un bouton par outil (réponse de l'utilisateur du 2 décembre 2026, PR #143) :
# il n'efface que les champs de l'outil ouvert ; pas de bouton sur l'accueil (aucun champ). Affiché
# AVANT la page : une page qui s'arrête (st.stop(), ex. texte de la pièce refusé) ne doit pas cacher le
# bouton, utile justement dans ce cas.
OUTIL_DE_LA_PAGE = {
    "Bois de sciage": memoire_des_entrees.OUTIL_BOIS_DE_SCIAGE,
    "Assemblages": memoire_des_entrees.OUTIL_ASSEMBLAGES,
    "Résistance au feu": memoire_des_entrees.OUTIL_FEU,
    "Tenue en service": memoire_des_entrees.OUTIL_TENUE_EN_SERVICE,
    "Calculatrice d'unités": memoire_des_entrees.OUTIL_CALCULATRICE_UNITES,
}
memoire_des_entrees.bouton_de_reinitialisation(OUTIL_DE_LA_PAGE.get(page.title))
page.run()

# Après la page (seulement une fois connecté : l'écran de connexion arrête le passage avant) : écrire
# les entrées du passage dans le navigateur, ou les y lire au premier passage d'une nouvelle séance.
memoire_des_entrees.garder()
