"""
Page Streamlit : accueil de Datum (issue #128).

L'écran de connexion s'affiche ici (config.configurer_page() appelle acces.exiger_connexion()). Une
fois connecté, l'utilisateur voit une présentation de Datum, l'avertissement du README et une tuile
par outil offert à son compte (ACCES_GROUPE_LANTIER.md). Chaque tuile ouvre son outil. Le menu de la
barre latérale reste offert pour changer d'outil sans revenir ici.

Décision de l'utilisateur (issue #128, 30 novembre 2026) : tant qu'on est dans Streamlit, l'accueil doit
être simple et intuitif, pas forcément beau ; la page peut contenir la présentation, l'avertissement et
les explications utiles. Aucune logique de calcul ici.
"""

from dataclasses import dataclass

import streamlit as st

import acces
import config


@dataclass(frozen=True)
class Outil:
    """
    Un outil de Datum, présenté par une tuile de l'accueil.

    Args:
        page (str): Fichier de la page Streamlit (le même chemin que dans Accueil.py).
        titre (str): Nom de l'outil, affiché sur la tuile et dans le menu.
        icone (str): Icône Material de Streamlit (ex. « :material/park: »).
        phrase (str): Une phrase qui dit ce que fait l'outil.
        fonctions (tuple[str, ...]): Identifiants de ACCES_GROUPE_LANTIER.md : un seul offert au compte donne
            accès à l'outil. Vide si l'outil est offert à tous les comptes connectés.
    """

    page: str
    titre: str
    icone: str
    phrase: str
    fonctions: tuple[str, ...] = ()


# Outils de Datum, dans l'ordre des tuiles. Un nouvel outil (lamellé-collé, assemblages, acier…)
# s'ajoute ici et dans PAGES d'Accueil.py.
OUTILS = (
    # Bois de sciage : offert à tous les comptes connectés. Les propriétés de base (A.3, 6.2, 6.3, 6.4)
    # sont affichées à tous ; chaque onglet de vérification suit ensuite sa propre case.
    Outil(
        page="pages/1_Bois de sciage.py",
        titre="Bois de sciage",
        icone=":material/park:",
        phrase="CSA O86:19, chapitre 6 : flexion, cisaillement, compression et traction, avec la note "
        "de calcul PDF.",
    ),
    Outil(
        page="pages/3_Assemblages.py",
        titre="Assemblages",
        icone=":material/construction:",
        phrase="CSA O86:19, chapitre 12 : clous et pointes, vis à bois et boulons, "
        "avec la note de calcul PDF.",
        fonctions=("clous", "vis", "boulons"),
    ),
    Outil(
        page="pages/5_Resistance au feu.py",
        titre="Résistance au feu",
        icone=":material/local_fire_department:",
        phrase="CSA O86:19, annexe B : poutre, poteau ou élément en traction en bois de sciage, avec la note de calcul "
        "PDF.",
        fonctions=("feu",),
    ),
    Outil(
        page="pages/4_Tenue en service.py",
        titre="Tenue en service",
        icone=":material/straighten:",
        phrase="CSA O86:19, article 5.4 : flèche élastique et déformation permanente, avec la note de calcul PDF.",
        fonctions=("fleche",),
    ),
    Outil(
        page="pages/2_Calculatrice d unites.py",
        titre="Calculatrice d'unités",
        icone=":material/calculate:",
        phrase="Conversions et calculs avec unités (ex. 8\" x 600 mm en m²), indépendants de la norme.",
        fonctions=("calculatrice_unites",),
    ),
)


def outils_offerts(compte: str | None = None) -> list[Outil]:
    """
    Outils offerts à un compte, dans l'ordre des tuiles.

    Args:
        compte (str | None, optional): Compte (ex. « lantier »). Default to None (le compte connecté).

    Returns:
        list[Outil]: Les outils sans case d'accès et ceux dont la case est offerte au compte.
    """
    return [
        o for o in OUTILS if not o.fonctions or any(acces.permis(f, compte) for f in o.fonctions)
    ]


# Avertissement du README : l'outil aide à la conception, il ne remplace pas le jugement de l'ingénieur.
AVERTISSEMENT = (
    "Cet outil aide à la conception. Il ne remplace pas le jugement d'un ingénieur. Les résultats "
    "doivent être vérifiés par un professionnel qualifié, qui reste responsable de la conception."
)


# ---- en-tête ----
config.configurer_page("Accueil")  # exige la connexion : rien de ce qui suit n'est affiché avant
st.title(config.TITLE, anchor=False)
st.caption(config.SOUS_TITRE)

with st.container(width=650):
    st.write(
        "Datum fait les calculs des charpentes selon les normes canadiennes, en commençant par le bois "
        "de sciage selon **CSA O86:19**. Chaque vérification compare une charge pondérée à une "
        "résistance pondérée, montre le détail du calcul avec les articles de la norme et peut être "
        "imprimée dans une note de calcul PDF."
    )
    st.warning(AVERTISSEMENT, icon=":material/warning:")

# ---- tuiles des outils ----
st.subheader("Choisir un outil", anchor=False)
# Rangée horizontale qui passe à la ligne (CLAUDE.md : sur un cellulaire, les tuiles s'empilent sans
# défilement horizontal). Chaque tuile a une largeur fixe et une bordure.
with st.container(horizontal=True, wrap=True, gap="medium"):
    for outil in outils_offerts():
        with st.container(border=True, width=310):
            st.page_link(outil.page, label=f"**{outil.titre}**", icon=outil.icone)
            st.caption(outil.phrase)

# ---- explications ----
with st.expander("Comment utiliser Datum", icon=":material/help:", width=650):
    st.markdown(
        """
- **Unités** : chaque champ accepte du texte libre, en métrique ou en impérial (ex. `8 pi 38 mm`,
  `5 kN`, `1124 lb`). Le système d'unités par défaut se choisit dans la barre latérale. Les calculs sont
  toujours faits en métrique ; les charges et les résistances s'affichent dans l'unité choisie et la note PDF
  donne les deux.
- **Note de calcul** : l'en-tête se remplit dans la page de l'outil et la note PDF se télécharge
  en bas de la page.
- **Changer d'outil** : le menu de la barre latérale, ou le retour à cet accueil.
- **Commentaire** : le bouton « Commentaire » de la barre latérale envoie une erreur ou une suggestion.
- Une fonction marquée « En test » doit être vérifiée avant d'être utilisée dans un dossier.
"""
    )
