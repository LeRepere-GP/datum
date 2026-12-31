"""
Page Bois de sciage : groupe d'essences du bois MSR et MEL (6.3.2, p. 50 ; note † du tableau 6.8, p. 58 ;
note * du tableau 6.9, p. 59 ; décision de Gabriel, 26 déc. 2026, issue #180).

Valeurs de la norme : f_v et f_cp du tableau 6.4 (p. 51), f_cp des tableaux 6.8 et 6.9, G du tableau A.11
(p. 330). Pièce par défaut : 2x6 (38 mm x 140 mm), MSR 1800Fb-1,6E (E = 11 000 MPa), tous les K = 1.00 sauf
K_Zv = 1.4 (tableau 6.13).
"""

import re
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from tests.test_acces import _connecte_2x6


def _page(classement="MSR", essence=None, avant=None):
    """Page avec le bois classé mécaniquement ; « avant » : essence choisie avant le classement."""
    at = _connecte_2x6("admin", "mot-admin")
    if avant:
        at.segmented_control(key="materiau_groupe_d_essences").set_value(avant).run()
    at.segmented_control(key="materiau_msr_mel").set_value(classement).run()
    if essence:
        at.segmented_control(key="materiau_groupe_d_essences").set_value(essence).run()
    assert not at.exception
    return at


def _MPa(at, symbole):
    """Résistance prévue affichée, MPa (ex. « $f_v$ $= \\text{1.50 MPa (218 psi)}$ » -> 1.5)."""
    texte = next(m.value for m in at.markdown if m.value.startswith(f"${symbole}$"))
    return float(re.search(r"text\{([\d.]+) MPa", texte).group(1))


def _kN(at, symbole):
    """Résistance pondérée affichée, kN."""
    texte = next(m.value for m in at.markdown if m.value.startswith(f"${symbole} = "))
    return float(re.search(r"text\{([\d.]+) kN", texte).group(1))


@pytest.mark.parametrize(
    "classement, essence, f_v, f_cp",
    [
        ("MSR", None, 1.5, 5.3),  # É-P-S par défaut : résultats inchangés
        ("MSR", "D Fir-L (N)", 1.9, 7.0),
        ("MSR", "Hem-Fir (N)", 1.6, 5.3),  # E = 11 000 MPa >= 10 300 MPa : tableau 6.8
        ("MSR", "N. Species", 1.3, 3.5),
        ("MEL", None, 1.5, 5.3),
        ("MEL", "N. Species", 1.3, 3.5),
    ],
)
def test_f_v_et_f_cp_selon_l_essence(classement, essence, f_v, f_cp):
    at = _page(classement, essence)
    assert (_MPa(at, "f_v"), _MPa(at, "f_{cp}")) == (f_v, f_cp)


def test_essence_gardee_du_bois_classe_visuellement_au_msr():
    # Un seul champ : l'essence choisie avant le MSR reste choisie, jamais remise à S-P-F en silence
    at = _page(avant="N. Species")
    assert at.segmented_control(key="materiau_groupe_d_essences").value == "N. Species"
    assert _MPa(at, "f_{cp}") == 3.5


def test_resistances_ponderees_du_msr_d_essences_nordiques():
    """
    V_r = 0.9 x (1.3 MPa x 1.00) x (2 x 5320 mm² / 3) x 1.4 = 5809 N -> 5.81 kN ;
    Q_r = 0.8 x 3.5 MPa x (38 mm x 89 mm = 3382 mm²) = 9470 N -> 9.47 kN.
    """
    at = _page(essence="N. Species")
    at.text_input(key="cp_support_length").set_value("89 mm").run()
    assert (_kN(at, "V_r"), _kN(at, "Q_r")) == (5.81, 9.47)


def test_densite_G_suit_l_essence():
    # Tableau A.11 : É-P-S, E = 11 000 MPa : 0.42 ; autres essences : bois classé visuellement (note *)
    at = _page()
    at.checkbox(key="cp_use_density").check().run()
    for essence, G in (("S-P-F", 0.42), ("N. Species", 0.35), ("D Fir-L (N)", 0.49), ("Hem-Fir (N)", 0.46)):
        at.segmented_control(key="materiau_groupe_d_essences").set_value(essence).run()
        assert at.number_input(key="cp_density").value == G, essence
    # Bois classé visuellement : la densité suit aussi l'essence
    at.segmented_control(key="materiau_msr_mel").set_value(None).run()
    at.segmented_control(key="materiau_groupe_d_essences").set_value("N. Species").run()
    assert at.number_input(key="cp_density").value == 0.35


def test_densite_G_entree_a_la_main_gardee():
    at = _page()
    at.checkbox(key="cp_use_density").check().run()
    at.number_input(key="cp_density").set_value(0.40).run()
    at.segmented_control(key="materiau_groupe_d_essences").set_value("Hem-Fir (N)").run()
    assert at.number_input(key="cp_density").value == 0.40


# --- Densité G et changement de page (issue #196, memoire_des_entrees.py) ---

# AppTest n'exécute pas Accueil.py après un changement de page dans Datum (voir test_memoire_des_entrees.py).
# Cette mini-app affiche la vraie page Bois de sciage, avec la mémoire des entrées appelée comme dans Accueil.py ;
# le paramètre « page » de l'adresse choisit la page ouverte.
MINI_APP = """
import runpy
import streamlit as st
import memoire_des_entrees as memoire
# Connecté, entrées du navigateur déjà relues (AppTest n'a pas de navigateur)
st.session_state["compte"] = "admin"
st.session_state.setdefault(memoire.CLE_DEJA_RESTAUREES, "admin")
memoire.restaurer()
page = st.query_params.get("page", "Bois de sciage")
memoire.garder_au_changement_de_page(st.session_state, page)
if page == "Bois de sciage":
    runpy.run_path({page_bois_de_sciage!r})
memoire.garder()
"""
PAGE_BOIS_DE_SCIAGE = Path(__file__).parents[1] / "pages" / "1_Bois de sciage.py"


def _mini_app():
    script = MINI_APP.replace("{page_bois_de_sciage!r}", repr(str(PAGE_BOIS_DE_SCIAGE)))
    at = AppTest.from_string(script, default_timeout=60).run()
    assert not at.exception
    return at


def _aller_retour(at):
    """Ouvre une autre page, puis revient à la page Bois de sciage."""
    for page in ("Autre page", "Bois de sciage"):
        at.query_params["page"] = page
        at.run()
    assert not at.exception


def test_ancienne_densite_G_jamais_remise_apres_un_changement_de_page():
    # Trouvé par la revue de code de la PR #206 : G = 0.42 (S-P-F) revenait pour les essences nordiques
    at = _mini_app()
    at.checkbox(key="cp_use_density").check().run()
    assert at.number_input(key="cp_density").value == 0.42
    at.checkbox(key="cp_use_density").uncheck().run()
    at.segmented_control(key="materiau_groupe_d_essences").set_value("N. Species").run()
    _aller_retour(at)
    assert at.segmented_control(key="materiau_groupe_d_essences").value == "N. Species"
    at.checkbox(key="cp_use_density").check().run()
    assert at.number_input(key="cp_density").value == 0.35
    at.segmented_control(key="materiau_groupe_d_essences").set_value("Hem-Fir (N)").run()
    assert at.number_input(key="cp_density").value == 0.46


def test_densite_G_entree_a_la_main_gardee_apres_un_changement_de_page():
    at = _mini_app()
    at.checkbox(key="cp_use_density").check().run()
    at.number_input(key="cp_density").set_value(0.40).run()
    _aller_retour(at)
    assert at.number_input(key="cp_density").value == 0.40
    # Option décochée puis cochée : la densité du bois choisi est proposée de nouveau
    at.checkbox(key="cp_use_density").uncheck().run()
    at.checkbox(key="cp_use_density").check().run()
    assert at.number_input(key="cp_density").value == 0.42
