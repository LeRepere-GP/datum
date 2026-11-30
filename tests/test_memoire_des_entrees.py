"""Tests des entrées gardées dans le navigateur (memoire_des_entrees.py)."""

import ast
from pathlib import Path
from unittest import mock

import pytest
from streamlit.testing.v1 import AppTest

import memoire_des_entrees as memoire

RACINE = Path(__file__).resolve().parent.parent
MOTS_DE_PASSE = {"admin": "mot-admin", "lantier": "mot-lantier"}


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
        "compte": "lantier",  # la connexion ne vient jamais du navigateur
        "mauvais": {"a": 1},  # pas une valeur simple
    }
    assert memoire.entrees_simples(gardees) == {"piece": "2-2x10", "kd_s": 2.5}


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


# --- Page : entrées remises après un rafraîchissement (réponse du navigateur simulée) ---

def _connecte():
    """
    Séance déjà connectée au compte admin, pas encore lancée.

    AppTest ne réexécute Accueil.py qu'au premier passage (les suivants n'exécutent que la page) : la
    réponse du navigateur est donc simulée dès le premier passage, comme le passage d'une nouvelle
    séance (rafraîchissement) qui reçoit cette réponse.
    """
    at = AppTest.from_file("../Accueil.py", default_timeout=60)
    at.secrets["mots_de_passe"] = MOTS_DE_PASSE
    at.session_state["compte"] = "admin"
    return at


def test_restaurer_remet_les_entrees_dans_les_champs():
    at = _connecte()
    # Le navigateur répond (état « lu » du composant) avec le travail gardé avant le rafraîchissement
    reponse = (
        {
            "cle": "datum_entrees_admin",
            "entrees": {
                "piece": "2-2x10",
                "coef_bois_traite": True,
                "coef_duree_de_la_charge": "Continue (permanente)",
                "note_client": "Client test",
                "compte": "lantier",  # ignoré : la connexion ne vient jamais du navigateur
                "coef_cas_1": "pas un booléen",  # ignoré : mauvais genre pour une case à cocher
            },
            "heure": 1,
        }
    )
    with mock.patch.object(memoire, "_reponse_du_navigateur", return_value=reponse):
        at.run()
    assert not at.exception
    assert at.session_state[memoire.CLE_DEJA_RESTAUREES] == "admin"
    assert at.session_state["compte"] == "admin"
    assert [t.value for t in at.text_input if t.key == "piece"] == ["2-2x10"]
    assert [c.value for c in at.checkbox if c.key == "coef_bois_traite"] == [True]
    assert [c.value for c in at.checkbox if c.key == "coef_cas_1"] == [False]
    assert [r.value for r in at.radio if r.key == "coef_duree_de_la_charge"] == ["Continue (permanente)"]
    assert [t.value for t in at.text_input if t.key == "note_client"] == ["Client test"]
    # 2 plis lus dans la boîte « Pièce » : l'onglet Compression montre le type d'élément composé
    assert [r for r in at.radio if r.key == "cpa_type_d_element"]


def test_restaurer_une_seule_fois_par_seance():
    at = _connecte()
    reponse = (
        {"cle": "datum_entrees_admin", "entrees": {"note_client": "A"}, "heure": 1}
    )
    with mock.patch.object(memoire, "_reponse_du_navigateur", return_value=reponse):
        at.run()
        [t for t in at.text_input if t.key == "note_client"][0].input("B").run()
        at.run()  # un autre passage : la valeur entrée depuis reste (pas de retour à « A »)
    assert [t.value for t in at.text_input if t.key == "note_client"] == ["B"]


def test_restaurer_ignore_les_entrees_d_un_autre_compte():
    at = _connecte()
    reponse = (
        {"cle": "datum_entrees_lantier", "entrees": {"note_client": "Autre"}, "heure": 1}
    )
    with mock.patch.object(memoire, "_reponse_du_navigateur", return_value=reponse):
        at.run()
    assert not at.exception
    assert [t.value for t in at.text_input if t.key == "note_client"] == [""]
    assert memoire.CLE_DEJA_RESTAUREES not in at.session_state


def test_option_disparue_ne_plante_pas():
    # Ex. une mise à jour renomme une option : le champ revient à sa valeur par défaut, sans erreur
    at = _connecte()
    reponse = (
        {
            "cle": "datum_entrees_admin",
            "entrees": {"coef_duree_de_la_charge": "Option disparue", "materiau_msr_mel": "XYZ"},
            "heure": 1,
        }
    )
    with mock.patch.object(memoire, "_reponse_du_navigateur", return_value=reponse):
        at.run()
    assert not at.exception


# --- Garde-fous sur le code des pages ---

PAGES = sorted((RACINE / "pages").glob("*.py"))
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


@pytest.mark.parametrize("fichier", PAGES, ids=lambda f: f.name)
def test_chaque_champ_d_entree_a_une_cle(fichier):
    # Un champ sans clé n'est pas gardé au rafraîchissement. Exception : un champ désactivé (affichage
    # seulement, ex. K_e du tableau A.4), qui n'est pas une entrée.
    sans_cle = [ligne for nom, cle, desactive, ligne in _appels(fichier) if nom in CHAMPS and cle is None
                and not desactive]
    assert not sans_cle, f"Champs sans key=… aux lignes {sans_cle}"


@pytest.mark.parametrize("fichier", PAGES, ids=lambda f: f.name)
def test_cle_des_boutons_commence_par_bouton(fichier):
    # Streamlit refuse qu'on donne une valeur à un bouton : leur clé doit être exclue par son préfixe
    for nom, cle, _, ligne in _appels(fichier):
        if nom in BOUTONS and cle is not None:
            texte = ast.unparse(cle)
            assert texte.lstrip("f").strip("\"'").startswith(memoire.PREFIXE_DES_BOUTONS), (ligne, texte)


def test_champ_conditionnel_remis_apres_sa_case():
    # Deux niveaux : la case « Calculer K_D à partir des charges » n'apparaît qu'en durée continue, et
    # « P_L » qu'une fois la case cochée. Chaque entrée attend le passage qui suit l'affichage de son
    # champ, puis elle est remise.
    at = _connecte()
    reponse = {
        "cle": "datum_entrees_admin",
        "entrees": {
            "coef_duree_de_la_charge": "Continue (permanente)",
            "kd_charges": True,
            "kd_p_l": 1.5,
            "kd_s": 2.0,
        },
        "heure": 1,
    }
    with mock.patch.object(memoire, "_reponse_du_navigateur", return_value=reponse):
        at.run()
    assert not at.exception
    assert [c.value for c in at.checkbox if c.key == "kd_charges"] == [True]
    assert [n.value for n in at.number_input if n.key == "kd_p_l"] == [1.5]
    assert [n.value for n in at.number_input if n.key == "kd_s"] == [2.0]
    assert at.session_state[memoire.CLE_EN_ATTENTE] == {}
