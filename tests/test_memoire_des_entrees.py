"""Tests des entrées gardées dans le navigateur (memoire_des_entrees.py)."""

import ast
from pathlib import Path
from unittest import mock

import pytest
from streamlit.testing.v1 import AppTest

import memoire_des_entrees as memoire

RACINE = Path(__file__).resolve().parent.parent


def test_cle_du_stockage_par_compte():
    assert memoire.cle_du_stockage("admin") == "datum_entrees_admin"
    assert memoire.cle_du_stockage("lantier") == "datum_entrees_lantier"


@pytest.mark.parametrize(
    ("valeur", "attendu"),
    [
        ("2-2x10", True), ("", True), (0, True), (38.0, True), (True, True), (None, True),
        (["MSR", "MEL"], True), ([], True),
        (float("nan"), False), (float("inf"), False),  # pas du JSON valide
        ({"a": 1}, False), ([[1]], False), ((1, 2), False), (__import__("datetime").date(2026, 11, 30), False),
    ],
)
def test_est_une_valeur_simple(valeur, attendu):
    assert memoire.est_une_valeur_simple(valeur) is attendu


def test_entrees_a_garder():
    etat = {
        "piece": "2x10",
        "coef_bois_traite": True,
        "kd_s": 2.5,
        "bouton_cpa_degre_selon_b_0": False,  # bouton : jamais gardé
        "FormSubmitter:commentaire-Envoyer": False,  # bouton de formulaire : jamais gardé
        "compte": "admin",  # connexion : jamais gardée
        "jeton": "admin.1.abc",
        "deconnecte": True,
        memoire.CLE_DU_COMPOSANT: {"lu": None},
        memoire.CLE_DEJA_RESTAUREES: "admin",
        "historique": [("1+1", object())],  # pas une valeur simple
    }
    assert memoire.entrees_a_garder(etat) == {"coef_bois_traite": True, "kd_s": 2.5, "piece": "2x10"}


def test_entrees_simples():
    gardees = {
        "piece": "2-2x10",
        "kd_s": 2.5,
        "bouton_cpa_degre_selon_b_0": True,  # bouton : jamais remis
        "FormSubmitter:commentaire-Envoyer": False,  # bouton de formulaire : jamais remis
        "compte": "lantier",  # la connexion ne vient jamais du navigateur
        "mauvais": {"a": 1},  # pas une valeur simple
    }
    assert memoire.entrees_simples(gardees) == {"piece": "2-2x10", "kd_s": 2.5}


@pytest.mark.parametrize("entrees, angle", [
    ({"boulons_position": "Perpendiculaires", "boulons_assemblage": "Trois éléments en bois"}, 90),
    ({"boulons_position": "Perpendiculaires", "boulons_assemblage": "Trois éléments en bois", "boulons_angle": 30}, 30),
    ({"boulons_position": "Perpendiculaires", "boulons_assemblage": "Bois et une plaque d'acier"}, None),
    ({"boulons_position": "Parallèles"}, None),
])
def test_position_des_boulons_convertie_en_angle(entrees, angle):
    """0.40.0 : « Perpendiculaires » devient 90°, sinon le calcul reviendrait à 0° sans le fendage."""
    assert memoire.entrees_simples(entrees).get("boulons_angle") == angle


@pytest.mark.parametrize("gardees", [None, [], "texte", 3])
def test_entrees_simples_contenu_illisible(gardees):
    assert memoire.entrees_simples(gardees) == {}


def test_separer():
    etat = {"piece": "2x6", "kd_s": None, "coef_bois_traite": False, "chiffres": 4}
    en_attente = {
        "piece": "2-2x10",  # même genre (texte) : remis
        "kd_s": 2.5,  # champ vide (None) : remis
        "coef_bois_traite": "oui",  # texte dans une case à cocher : abandonné (Streamlit planterait)
        "chiffres": 5.0,  # 4 et 5.0 : deux nombres, remis
        "kd_p_l": 1.2,  # champ pas encore affiché : reste en attente
    }
    assert memoire.separer(en_attente, etat) == (
        {"piece": "2-2x10", "kd_s": 2.5, "chiffres": 5.0},
        {"kd_p_l": 1.2},
    )


@pytest.mark.parametrize(
    ("gardee", "actuelle", "attendu"),
    [
        (1, 2.5, True), (True, False, True), (True, 1, False), (1, True, False), ("a", 1, False),
        (None, 1, True), (1, None, True), (["a"], ["b"], True), (["a"], "a", False),
    ],
)
def test_meme_genre(gardee, actuelle, attendu):
    assert memoire._meme_genre(gardee, actuelle) is attendu


# --- Mécanisme dans une petite app (réponse du navigateur simulée) ---
#
# AppTest n'exécute le point d'entrée (Accueil.py) qu'au premier passage et pas du tout après
# switch_page() : on ne peut pas y simuler un rafraîchissement sur la page Bois de sciage. Le mécanisme
# est donc testé dans une petite app qui fait comme Accueil.py (restaurer() au début, garder() à la fin),
# avec des champs du même genre que ceux de la page, dont deux niveaux de champs conditionnels. Les clés
# des champs de la page sont vérifiées plus bas (garde-fous) et le tout a été testé dans un vrai
# navigateur (description de la PR #133).


def _petite_app():
    import streamlit as st

    import memoire_des_entrees

    memoire_des_entrees.restaurer()
    st.text_input("Pièce", value="2x6", key="piece")
    st.checkbox("Bois traité", key="coef_bois_traite")
    duree = st.radio("Durée", ["Courte", "Normale", "Continue"], index=1, key="coef_duree")
    if duree == "Continue":
        if st.checkbox("K_D par les charges", key="kd_charges"):
            st.number_input("P_L", value=None, key="kd_p_l")
    st.button("Effacer", key="bouton_effacer")
    # Formulaire comme celui des commentaires (retours.py) : Streamlit donne la clé
    # « FormSubmitter:commentaire-Envoyer » à son bouton
    with st.form("commentaire"):
        st.text_area("Commentaire", key="commentaire_texte")
        st.form_submit_button("Envoyer")
    memoire_des_entrees.garder()


def _rafraichir(entrees, compte="admin"):
    """Nouvelle séance connectée qui reçoit du navigateur les entrées gardées pour le compte."""
    at = AppTest.from_function(_petite_app, default_timeout=60)
    at.session_state["compte"] = compte
    reponse = {"cle": "datum_entrees_admin", "entrees": entrees, "heure": 1}
    with mock.patch.object(memoire, "_reponse_du_navigateur", return_value=reponse):
        at.run()
    return at


def _valeur(liste, cle):
    return [element.value for element in liste if element.key == cle]


def test_restaurer_remet_les_entrees_et_les_champs_conditionnels():
    # Deux niveaux : la case « K_D par les charges » n'apparaît qu'en durée continue et « P_L » qu'une
    # fois la case cochée. Chaque entrée attend le passage qui suit l'affichage de son champ.
    at = _rafraichir({
        "piece": "2-2x10",
        "coef_bois_traite": True,
        "coef_duree": "Continue",
        "kd_charges": True,
        "kd_p_l": 1.5,
        "compte": "lantier",  # ignoré : la connexion ne vient jamais du navigateur
        "bouton_effacer": True,  # ignoré : bouton
    })
    assert not at.exception
    assert at.session_state["compte"] == "admin"
    assert _valeur(at.text_input, "piece") == ["2-2x10"]
    assert _valeur(at.checkbox, "coef_bois_traite") == [True]
    assert _valeur(at.radio, "coef_duree") == ["Continue"]
    assert _valeur(at.checkbox, "kd_charges") == [True]
    assert _valeur(at.number_input, "kd_p_l") == [1.5]
    assert at.session_state[memoire.CLE_EN_ATTENTE] == {}


def test_bouton_de_formulaire_garde_par_l_ancienne_version_ignore():
    # Bogue en production après la PR #133 : la clé du bouton « Envoyer » du formulaire de commentaire
    # avait été gardée dans le navigateur, puis remise, et Streamlit refusait de lui donner une valeur
    # (StreamlitValueAssignmentNotAllowedError). Une entrée déjà gardée ainsi est maintenant ignorée.
    at = _rafraichir({"FormSubmitter:commentaire-Envoyer": False, "piece": "2-2x10"})
    assert not at.exception
    assert _valeur(at.text_input, "piece") == ["2-2x10"]
    # Après un envoi du formulaire, la clé du bouton est dans la séance, mais elle n'est jamais gardée
    at.button[1].click().run()
    assert not at.exception
    assert "FormSubmitter:commentaire-Envoyer" in at.session_state
    assert not memoire.est_une_cle_gardee("FormSubmitter:commentaire-Envoyer")


def test_valeur_du_mauvais_genre_ou_option_disparue_sans_erreur():
    at = _rafraichir({"coef_bois_traite": "oui", "coef_duree": "Option disparue", "kd_p_l": "texte"})
    assert not at.exception
    assert _valeur(at.checkbox, "coef_bois_traite") == [False]  # valeur par défaut


def test_restaurer_une_seule_fois_par_seance():
    at = _rafraichir({"piece": "A"})
    with mock.patch.object(
        memoire, "_reponse_du_navigateur",
        return_value={"cle": "datum_entrees_admin", "entrees": {"piece": "A"}, "heure": 1},
    ):
        [t for t in at.text_input if t.key == "piece"][0].input("B").run()
        at.run()  # un autre passage : la valeur entrée depuis reste (pas de retour à « A »)
    assert _valeur(at.text_input, "piece") == ["B"]


def test_restaurer_ignore_les_entrees_d_un_autre_compte():
    at = _rafraichir({"piece": "Autre"}, compte="lantier")  # réponse lue pour datum_entrees_admin
    assert not at.exception
    assert _valeur(at.text_input, "piece") == ["2x6"]
    assert memoire.CLE_DEJA_RESTAUREES not in at.session_state


# --- Bouton « Réinitialiser les entrées » (retour datum-retours#25) ---


BOIS = memoire.OUTIL_BOIS_DE_SCIAGE
CALCULATRICE = memoire.OUTIL_CALCULATRICE_UNITES
ASSEMBLAGES = memoire.OUTIL_ASSEMBLAGES


def test_outil_de_la_cle():
    assert memoire.outil_de_la_cle("calc_expression") == CALCULATRICE
    assert memoire.outil_de_la_cle("calc_chiffres_significatifs") == CALCULATRICE
    # Clés sans préfixe d'outil : Bois de sciage
    assert memoire.outil_de_la_cle("piece") == BOIS
    assert memoire.outil_de_la_cle("cob_L") == BOIS


def test_reinitialiser_les_assemblages_seulement():
    """
    Page Assemblages : ses champs, les valeurs retenues par interface_unites.champ() (sinon l'ancienne
    valeur reviendrait dans le champ) et ses champs de la note ; l'en-tête et l'autre page sont gardés.
    """
    des_assemblages = {
        "clous_nf": "4 kN", "_clous_nf__texte_lu": "4 kN", "_clous_nf__metrique": 4.0,
        "assemblages_note_titre": "A-1", "note_commentaire_clous": "x",
        "note_Clous : résistance latérale (12.9.3)": True,
    }
    des_autres = {"piece": "2x6", "note_titre": "2x6", "_cis_vf__metrique": 1.0, "note_client": "Client A"}
    etat = {**des_assemblages, **des_autres, "compte": "admin"}
    assert memoire.cles_a_reinitialiser(etat, ASSEMBLAGES) == sorted(des_assemblages)
    assert memoire.cles_a_reinitialiser(etat, BOIS) == ["_cis_vf__metrique", "note_titre", "piece"]


def test_cles_a_reinitialiser():
    etat = {
        "piece": "2x6",
        "coef_bois_traite": True,
        "note_titre": "Poutre P-1",  # titre de la note : décrit l'élément, réinitialisé
        "unites_dimensions": "Impérial",  # préférence d'affichage : gardée
        "unites_charges": "Métrique",
        # En-tête de la note : gardé (réponse de l'utilisateur, PR #143)
        "note_client": "Client A",
        "note_projet": "Garage",
        "note_adresse": "1 rue A",
        "note_dossier": "D-1",
        "note_ingenieur": "Ingénieur A",
        "note_oiq_Ingénieur A": "5000000",
        "calc_expression": "2 pi en mm",  # autre outil : gardé
        "compte": "admin",  # connexion : jamais touchée
        "jeton": "abc",
        "bouton_effacer": True,  # bouton : jamais touché
        "lecture_du_jeton": {"lu": "abc"},  # état d'un composant (pas une valeur simple)
        memoire.CLE_DEJA_RESTAUREES: "admin",
    }
    assert memoire.cles_a_reinitialiser(etat, BOIS) == ["coef_bois_traite", "note_titre", "piece"]
    # Bouton de la calculatrice : ses seules entrées
    assert memoire.cles_a_reinitialiser(etat, CALCULATRICE) == ["calc_expression"]


def test_reinitialiser_efface_les_entrees_de_l_outil_et_son_attente():
    etat = {
        "piece": "2x6",
        "unites_dimensions": "Impérial",
        "note_client": "Client A",
        "calc_expression": "2 pi en mm",
        "compte": "admin",
        memoire.CLE_DEJA_RESTAUREES: "admin",
        # En attente (champ pas encore affiché) : celle de l'outil est effacée, les autres restent
        memoire.CLE_EN_ATTENTE: {"kd_p_l": 1.5, "calc_chiffres_significatifs": 4, "note_projet": "Garage"},
    }
    memoire.reinitialiser(etat, BOIS)
    assert etat == {
        "unites_dimensions": "Impérial",
        "note_client": "Client A",
        "calc_expression": "2 pi en mm",
        "compte": "admin",
        memoire.CLE_DEJA_RESTAUREES: "admin",
        memoire.CLE_EN_ATTENTE: {"calc_chiffres_significatifs": 4, "note_projet": "Garage"},
    }


def test_reinitialiser_la_calculatrice_seulement():
    etat = {"piece": "2-2x10", "calc_expression": "2 pi en mm", "compte": "admin",
            memoire.CLE_EN_ATTENTE: {"calc_chiffres_significatifs": 4, "kd_p_l": 1.5}}
    memoire.reinitialiser(etat, CALCULATRICE)
    assert etat == {"piece": "2-2x10", "compte": "admin", memoire.CLE_EN_ATTENTE: {"kd_p_l": 1.5}}


def test_reinitialiser_oublie_les_entrees_connues_de_l_outil():
    """Issue #196 : une entrée réinitialisée ne revient pas au changement de page ; l'autre page est gardée."""
    etat = {"clous_nf": "4 kN", "compte": "admin", memoire.CLE_DEJA_RESTAUREES: "admin",
            memoire.CLE_DES_ENTREES_CONNUES: {"clous_nf": "4 kN", "clous_vert": True, "piece": "2x8"}}
    memoire.reinitialiser(etat, ASSEMBLAGES)
    assert etat[memoire.CLE_DES_ENTREES_CONNUES] == {"piece": "2x8"}
    assert memoire.entrees_gardees_a_la_reinitialisation(etat) == {"piece": "2x8"}


def test_reinitialiser_sans_entree():
    etat = {"compte": "admin"}
    memoire.reinitialiser(etat, BOIS)
    assert etat == {"compte": "admin", memoire.CLE_EN_ATTENTE: {}}


def test_entrees_gardees_a_la_reinitialisation():
    # Après reinitialiser() : entrées de la séance et entrées encore en attente, écrites au navigateur
    etat = {"piece": "2x6", "unites_dimensions": "Impérial", "unites_charges": None, "note_client": "A",
            "calc_expression": "1 + 1", "compte": "admin",
            memoire.CLE_EN_ATTENTE: {"calc_chiffres_significatifs": 4}}
    memoire.reinitialiser(etat, BOIS)
    assert memoire.entrees_gardees_a_la_reinitialisation(etat) == {
        "calc_chiffres_significatifs": 4, "calc_expression": "1 + 1", "note_client": "A",
        "unites_charges": None, "unites_dimensions": "Impérial",
    }


def test_demander_la_reinitialisation():
    etat = {"piece": "2x6", "unites_dimensions": "Impérial", "compte": "admin"}
    memoire.demander_la_reinitialisation(etat, BOIS)
    assert etat == {
        "unites_dimensions": "Impérial",
        "compte": "admin",
        memoire.CLE_EN_ATTENTE: {},
        memoire.CLE_REINITIALISATION_DEMANDEE: True,
    }
    # Clés internes de la réinitialisation : jamais gardées dans le navigateur
    assert not memoire.est_une_cle_gardee(memoire.CLE_REINITIALISATION_DEMANDEE)
    assert not memoire.est_une_cle_gardee(memoire.CLE_DU_COMPOSANT_DE_REINITIALISATION)


def _petite_app_avec_bouton():
    import streamlit as st

    import memoire_des_entrees

    memoire_des_entrees.bouton_de_reinitialisation(memoire_des_entrees.OUTIL_BOIS_DE_SCIAGE)
    st.text_input("Pièce", value="2x6", key="piece")
    st.text_input("Client", key="note_client")
    st.segmented_control("Dimensions", ["Métrique", "Impérial"], default="Métrique", key="unites_dimensions")


def _petite_app_sans_outil():
    import streamlit as st

    import memoire_des_entrees

    memoire_des_entrees.bouton_de_reinitialisation(None)  # ex. page d'accueil
    st.text_input("Pièce", value="2x6", key="piece")


def test_bouton_demande_la_reinitialisation_puis_recharge():
    # Le rechargement de la page (JavaScript) ne peut pas être fait par AppTest : vérifié avec
    # Playwright (description de la PR). Ici : le clic efface les entrées de l'outil, puis le passage
    # suivant affiche le composant de réinitialisation et s'arrête avant les champs.
    at = AppTest.from_function(_petite_app_avec_bouton, default_timeout=60)
    at.session_state["compte"] = "admin"
    at.run()
    [t for t in at.text_input if t.key == "piece"][0].input("2-2x10").run()
    [t for t in at.text_input if t.key == "note_client"][0].input("Client A").run()
    at.session_state["unites_dimensions"] = "Impérial"
    at.run()
    at.button(key="bouton_reinitialiser_les_entrees").click().run()
    assert not at.exception
    assert "piece" not in at.session_state
    assert at.session_state["unites_dimensions"] == "Impérial"  # préférence gardée
    assert at.session_state["note_client"] == "Client A"  # en-tête de la note gardé
    assert at.session_state["compte"] == "admin"  # toujours connecté
    assert not at.text_input  # passage arrêté (st.stop()) : la page va être rechargée
    assert memoire.CLE_REINITIALISATION_DEMANDEE not in at.session_state  # demande traitée une fois


def test_bouton_absent_avant_la_connexion():
    at = AppTest.from_function(_petite_app_avec_bouton, default_timeout=60)
    at.run()
    assert not at.exception
    assert not [b for b in at.button if b.key == "bouton_reinitialiser_les_entrees"]


def test_bouton_absent_hors_d_un_outil():
    at = AppTest.from_function(_petite_app_sans_outil, default_timeout=60)
    at.session_state["compte"] = "admin"
    at.run()
    assert not at.exception
    assert not [b for b in at.button if b.key == "bouton_reinitialiser_les_entrees"]


# --- Changement de page (issue #196) ---

# Mini-app à deux pages : AppTest n'exécute pas Accueil.py après un changement de page dans Datum (il voit
# le dossier pages/ et lance la page directement). Ici, les pages sont dans un autre dossier.
MINI_APP = """
import streamlit as st
import memoire_des_entrees as memoire
# Connecté, entrées du navigateur déjà relues (AppTest n'a pas de navigateur)
st.session_state["compte"] = "admin"
st.session_state.setdefault(memoire.CLE_DEJA_RESTAUREES, "admin")
memoire.restaurer()
page = st.navigation([st.Page("vues/a.py", title="A", default=True), st.Page("vues/b.py", title="B")])
memoire.garder_au_changement_de_page(st.session_state, page.title)
page.run()
memoire.garder()
"""
PAGE_A = """
import streamlit as st
st.selectbox("Bois", ["S-P-F", "N. Species"], key="bois")
st.radio("Durée", ["Courte", "Normale", "Continue"], index=1, key="duree")
if st.checkbox("Vert", key="vert"):
    st.number_input("n_F", value=None, min_value=1, step=1, key="n_F")
st.text_input("Client", key="note_client")
if st.session_state["note_client"] == "stop":
    st.stop()
"""
PAGE_B = """
import streamlit as st
st.text_input("Client", key="note_client")
st.text_input("Pièce", value="2x6", key="piece")
"""


def test_entrees_gardees_au_changement_de_page(tmp_path):
    """Aller à une autre page et revenir garde toutes les entrées ; un champ commun suit d'une page à l'autre."""
    (tmp_path / "vues").mkdir()
    (tmp_path / "app.py").write_text(MINI_APP, encoding="utf-8")
    (tmp_path / "vues" / "a.py").write_text(PAGE_A, encoding="utf-8")
    (tmp_path / "vues" / "b.py").write_text(PAGE_B, encoding="utf-8")
    at = AppTest.from_file(str(tmp_path / "app.py")).run()
    at.checkbox[0].check().run()
    at.number_input[0].set_value(6)
    at.selectbox[0].set_value("N. Species")
    at.radio[0].set_value("Continue")
    at.text_input[0].set_value("stop").run()  # la page s'arrête avant sa fin : entrées gardées quand même

    at.switch_page("vues/b.py").run()
    assert not at.exception
    assert [t.value for t in at.text_input] == ["stop", "2x6"]
    at.text_input[1].set_value("2x8")
    at.text_input[0].set_value("ABC").run()
    at.run()

    at.switch_page("vues/a.py").run()
    assert not at.exception
    assert (at.selectbox[0].value, at.radio[0].value, at.checkbox[0].value) == ("N. Species", "Continue", True)
    assert at.number_input[0].value == 6
    assert at.text_input[0].value == "ABC"  # changé dans l'autre page
    # Une entrée changée au retour n'est pas remplacée par la valeur gardée
    at.selectbox[0].set_value("S-P-F").run()
    at.run()
    assert at.selectbox[0].value == "S-P-F"
    at.switch_page("vues/b.py").run()
    assert at.text_input[1].value == "2x8"
    assert not at.warning


# --- Garde-fous sur le code des pages ---

PAGES = sorted((RACINE / "pages").glob("*.py"))
# Avec les modules qui créent des champs pour plusieurs pages
PAGES_ET_MODULES_COMMUNS = PAGES + [RACINE / "interface_commune.py", RACINE / "interface_note.py", RACINE / "interface_piece.py"]
# Tous les fichiers de l'app qui affichent des champs ou des boutons (pages et modules à la racine,
# ex. retours.py et acces.py)
FICHIERS_DE_L_APP = PAGES + sorted(RACINE.glob("*.py"))
CHAMPS = {
    "number_input", "text_input", "text_area", "selectbox", "radio", "checkbox", "toggle",
    "segmented_control", "pills", "multiselect", "slider", "select_slider",
}
BOUTONS = {"button", "download_button", "form_submit_button"}


def _appels(fichier):
    for noeud in ast.walk(ast.parse(fichier.read_text(encoding="utf-8"))):
        if isinstance(noeud, ast.Call) and isinstance(noeud.func, ast.Attribute):
            cle = next((mot.value for mot in noeud.keywords if mot.arg == "key"), None)
            desactive = any(
                mot.arg == "disabled" and isinstance(mot.value, ast.Constant) and mot.value.value is True
                for mot in noeud.keywords
            )
            yield noeud.func.attr, cle, desactive, noeud.lineno


@pytest.mark.parametrize("fichier", PAGES_ET_MODULES_COMMUNS, ids=lambda f: f.name)
def test_chaque_champ_d_entree_a_une_cle(fichier):
    # Un champ sans clé n'est pas gardé au rafraîchissement. Exception : un champ désactivé (affichage
    # seulement, ex. K_e du tableau A.4), qui n'est pas une entrée.
    sans_cle = [ligne for nom, cle, desactive, ligne in _appels(fichier) if nom in CHAMPS and cle is None
                and not desactive]
    assert not sans_cle, f"Champs sans key=… aux lignes {sans_cle}"


@pytest.mark.parametrize("fichier", FICHIERS_DE_L_APP, ids=lambda f: f.name)
def test_cle_des_boutons_commence_par_bouton(fichier):
    # Streamlit refuse qu'on donne une valeur à un bouton : leur clé doit être exclue par son préfixe
    for nom, cle, _, ligne in _appels(fichier):
        if nom in BOUTONS and cle is not None:
            texte = ast.unparse(cle)
            assert texte.lstrip("f").strip("\"'").startswith(memoire.PREFIXE_DES_BOUTONS), (ligne, texte)


