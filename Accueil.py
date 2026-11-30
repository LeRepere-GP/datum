"""
Point d'entrée de Datum (streamlit run Accueil.py ; fichier principal de Streamlit Cloud).

Pas de page d'accueil pour l'instant (décision de l'utilisateur) : l'application ouvre directement la
page Bois de sciage. Les autres pages (ex. la calculatrice d'unités, issue #100) ne sont ajoutées au
menu que pour un compte connecté qui y a accès (ACCES_GROUPE_LANTIER.md). Le menu de navigation est
caché tant qu'il n'y a qu'une page (ex. avant la connexion).
"""

import streamlit as st

# Rechargement automatique après un merge (sans reboot de l'app) : si le code sur le disque a changé
# depuis la dernière exécution, les modules du projet sont retirés de la mémoire, et les « import » qui
# suivent (ici et dans les pages) relisent le nouveau code. À garder AVANT les autres imports du projet.
# Un changement de requirements.txt exige encore un reboot manuel (voir rechargement.py).
import rechargement

rechargement.recharger_si_le_code_a_change()

import acces  # noqa: E402 (importé après le rechargement, voulu)
import memoire_des_entrees  # noqa: E402 (importé après le rechargement, voulu)

# Entrées gardées dans le navigateur (travail en cours après un rafraîchissement de la page) : remises
# dans les champs au début du passage, avant leur affichage. Voir memoire_des_entrees.py.
memoire_des_entrees.restaurer()

PAGES = [st.Page("pages/1_Bois de sciage.py", title="Bois de sciage", icon=":material/park:")]
# Calculatrice d'unités (issue #100) : seulement si le compte connecté y a accès. Avant la connexion,
# aucun compte n'est connecté : la page n'est pas au menu, et la connexion se fait dans Bois de sciage.
if acces.permis("calculatrice_unites"):
    PAGES.append(
        st.Page("pages/2_Calculatrice d unites.py", title="Calculatrice d'unités", icon=":material/calculate:")
    )

st.navigation(PAGES, position="sidebar" if len(PAGES) > 1 else "hidden").run()

# Après la page (seulement une fois connecté : l'écran de connexion arrête le passage avant) : écrire
# les entrées du passage dans le navigateur, ou les y lire au premier passage d'une nouvelle séance.
memoire_des_entrees.garder()
