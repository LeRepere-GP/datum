"""
Point d'entrée de Datum (streamlit run Accueil.py ; fichier principal de Streamlit Cloud).

Pas de page d'accueil pour l'instant (décision de l'utilisateur) : l'application ouvre directement la
page Bois de sciage. Les autres pages (ex. la calculatrice d'unités, issue #100) ne sont ajoutées au
menu que pour un compte connecté qui y a accès (ACCES_GROUPE_LANTIER.md). Le menu de navigation est
caché tant qu'il n'y a qu'une page (ex. avant la connexion).
"""

import streamlit as st

import acces

PAGES = [st.Page("pages/1_Bois de sciage.py", title="Bois de sciage", icon=":material/park:")]
# Calculatrice d'unités (issue #100) : seulement si le compte connecté y a accès. Avant la connexion,
# aucun compte n'est connecté : la page n'est pas au menu, et la connexion se fait dans Bois de sciage.
if acces.permis("calculatrice_unites"):
    PAGES.append(
        st.Page("pages/2_Calculatrice d unites.py", title="Calculatrice d'unités", icon=":material/calculate:")
    )

st.navigation(PAGES, position="sidebar" if len(PAGES) > 1 else "hidden").run()
