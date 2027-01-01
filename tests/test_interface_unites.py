"""
interface_unites.depasse() : une dimension entrée dépasse-t-elle vraiment une limite, au-delà de
l'arrondi de l'unité par défaut ? En impérial : 1/32 po (25.4 mm/po / 32 = 0.79375 mm) au-dessus de la
limite. En métrique : arrondi au mm près (décision de Gabriel, 11 déc. 2026).
"""

import pytest
from streamlit.testing.v1 import AppTest

import interface_unites as iu


def test_tolerance_d_un_trente_deuxieme_de_pouce():
    assert iu.TOLERANCE_DES_DIMENSIONS == pytest.approx(0.79375)  # mm


@pytest.mark.parametrize(
    "valeur_entree, limite, attendu",
    [
        (38.0, 38.0, False),        # égale à la limite
        (37.0, 38.0, False),        # plus petite
        (1.5 * 25.4, 38.0, False),  # 1.5 po = 38.1 mm sur un 2x de 38 mm : arrondi seulement
        (38.79375, 38.0, False),    # exactement au seuil (38 mm + 1/32 po) : pas de dépassement
        (38.8, 38.0, True),         # 0.8 mm de plus : dépassement
        (2 * 25.4, 38.0, True),     # 2 po = 50.8 mm
        (3 * 25.4, 76.0, False),    # 3 po = 76.2 mm sur 2 plis de 38 mm = 76 mm
    ],
)
def test_depasse_en_imperial(valeur_entree, limite, attendu):
    assert iu.depasse(valeur_entree, limite, imperial=True) is attendu


@pytest.mark.parametrize(
    "valeur_entree, limite, attendu",
    [
        (38.0, 38.0, False),        # égale à la limite
        (37.0, 38.0, False),        # plus petite
        (1.5 * 25.4, 38.0, False),  # 38.1 mm -> 38 mm
        (38.49, 38.0, False),       # 38.49 mm -> 38 mm
        (38.5, 38.0, True),         # exactement au seuil : 38.5 mm -> 39 mm (0.5 vers le haut)
        (39.0, 38.0, True),         # 1 mm de plus
        (76.4, 76.0, False),        # 2 plis de 38 mm = 76 mm ; 76.4 mm -> 76 mm
    ],
)
def test_depasse_en_metrique(valeur_entree, limite, attendu):
    assert iu.depasse(valeur_entree, limite, imperial=False) is attendu


def test_texte_du_minimum_arrondi_vers_le_haut():
    """180 mm = 113.4/16 po -> 114/16 = 7 1/8 po ; 87.25 mm = 54.96/16 po -> 55/16 = 3 7/16 po."""
    assert iu.texte_du_minimum(180) == "180 mm (7 1/8 po)"
    assert iu.texte_du_minimum(87.25) == "87.3 mm (3 7/16 po)"
    assert iu.texte_du_minimum(88.9) == "88.9 mm (3 1/2 po)"  # déjà exact : rien ne change


# --- Valeur gardée avant une correction de la saisie (PR #230) ---

def _page_avec_un_champ():
    import streamlit as st

    import interface_unites as iu

    st.session_state["resultat"] = iu.champ("N_f", "force", "nf")


def _champ_avec(texte: str, valeur_gardee: float) -> AppTest:
    """Champ remis avec le texte et la valeur gardés dans le navigateur."""
    at = AppTest.from_function(_page_avec_un_champ)
    at.session_state["nf"] = at.session_state["_nf__texte_lu"] = texte
    at.session_state["_nf__metrique"] = valeur_gardee
    return at.run()


@pytest.mark.parametrize(
    ("texte", "ancienne", "attendu"),
    [
        ("40 000/2 N", 0.04, 20.0),  # lu 40 N avant la correction
        ("10 kN + 10%", 10.1, 11.0),
        ("5 kN", 5.0, 5.0),
        # Sans unité écrite : 5 lb x 4.4482 N/lb = 0.022241 kN, gardé même si l'unité par défaut est le kN
        ("5", 0.0222411081, 0.0222411081),
        ("5", 5.0, 5.0),
    ],
)
def test_valeur_gardee_relue_si_elle_n_est_plus_celle_du_texte(texte, ancienne, attendu):
    at = _champ_avec(texte, ancienne)
    assert not at.exception and not at.error
    assert at.session_state["resultat"] == pytest.approx(attendu)


def test_valeur_gardee_sans_unite_a_corriger():
    """« 10 + 10% » gardé comme 10.1 : en kN ou en lb ? L'unité est demandée, jusqu'à la correction."""
    at = _champ_avec("10 + 10%", 10.1)
    for _ in range(2):
        assert at.session_state["resultat"] is None
        assert "Ajouter l'unité" in at.error[0].value
        at.run()
    at.text_input(key="nf").set_value("10 + 10% kN").run()
    assert not at.error and at.session_state["resultat"] == pytest.approx(11.0)


def test_valeur_gardee_dont_le_texte_est_maintenant_refuse():
    at = _champ_avec("10% + 10 kN", 10.1)
    assert at.session_state["resultat"] is None
    assert "pourcentage devant une valeur" in at.error[0].value
