"""
Tests de la page d'accueil (pages/0_Accueil des outils.py, issue #128), en partant d'Accueil.py avec la connexion.

L'accueil montre l'écran de connexion, puis, une fois connecté, la présentation, l'avertissement et une
tuile par outil offert au compte (ACCES_GROUPE_LANTIER.md). Chaque tuile ouvre son outil.
"""

import importlib.util
from pathlib import Path
from unittest import mock

import acces
from tests.test_acces import MOTS_DE_PASSE, _accueil, _connecte_a_l_accueil

RACINE = Path(__file__).resolve().parent.parent


def _module_de_l_accueil():
    """
    Classe Outil et liste OUTILS de pages/0_Accueil des outils.py, sans exécuter la page.

    Le fichier commence par un chiffre (ordre des pages) : il ne peut pas être importé par son nom. On
    lit seulement la partie avant « # ---- en-tête ---- » (les définitions), pour ne pas lancer la page.
    """
    texte = (RACINE / "pages" / "0_Accueil des outils.py").read_text(encoding="utf-8")
    definitions = texte.split("# ---- en-tête ----")[0]
    spec = importlib.util.spec_from_loader("accueil_pour_les_tests", loader=None)
    module = importlib.util.module_from_spec(spec)
    exec(compile(definitions, "pages/0_Accueil des outils.py", "exec"), module.__dict__)
    return module


def _liens(at):
    """Titres des tuiles (liens vers les outils) affichés dans la page."""
    return [lien.label for lien in at.get("page_link")]


def test_avant_la_connexion_seulement_l_ecran_de_connexion():
    at = _accueil(MOTS_DE_PASSE)
    assert not at.exception
    assert [t.label for t in at.text_input] == ["Mot de passe"]
    assert not at.subheader  # pas de tuiles avant la connexion
    assert not _liens(at)


def test_admin_voit_tous_les_outils():
    at = _connecte_a_l_accueil("mot-admin")
    assert _liens(at) == ["**Bois de sciage**", "**Assemblages**", "**Résistance au feu**", "**Tenue en service**", "**Calculatrice d'unités**"]
    assert any("ne remplace pas le jugement d'un ingénieur" in w.value for w in at.warning)
    assert [s.value for s in at.subheader] == ["Choisir un outil"]


def test_lantier_sans_la_calculatrice_voit_une_seule_tuile():
    # Case « calculatrice_unites » non cochée : une seule tuile, mais l'accueil est quand même affiché
    with mock.patch.dict(acces.ACCES, {acces.LANTIER: frozenset({"flexion"})}):
        at = _connecte_a_l_accueil("mot-lantier")
    assert not at.exception
    assert _liens(at) == ["**Bois de sciage**"]


def test_lantier_avec_la_calculatrice_voit_les_deux_tuiles():
    with mock.patch.dict(acces.ACCES, {acces.LANTIER: frozenset({"flexion", "calculatrice_unites"})}):
        at = _connecte_a_l_accueil("mot-lantier")
    assert not at.exception
    assert _liens(at) == ["**Bois de sciage**", "**Calculatrice d'unités**"]


def test_outils_offerts_selon_le_compte():
    module = _module_de_l_accueil()
    assert [o.titre for o in module.outils_offerts(acces.ADMIN)] == [
        "Bois de sciage", "Assemblages", "Résistance au feu", "Tenue en service", "Calculatrice d'unités",
    ]
    with mock.patch.dict(acces.ACCES, {acces.LANTIER: frozenset()}):
        assert [o.titre for o in module.outils_offerts(acces.LANTIER)] == ["Bois de sciage"]


def test_chaque_tuile_mene_a_une_page_du_menu():
    # Les pages des tuiles existent et sont celles d'Accueil.py (même chemin, sinon le lien est brisé)
    module = _module_de_l_accueil()
    accueil = (RACINE / "Accueil.py").read_text(encoding="utf-8")
    for outil in module.OUTILS:
        assert (RACINE / outil.page).is_file(), outil.page
        assert f'"{outil.page}"' in accueil, outil.page
        assert set(outil.fonctions) <= set(acces.FONCTIONS)


def test_chaque_outil_s_ouvre_depuis_l_accueil():
    at = _connecte_a_l_accueil("mot-admin")
    at.switch_page("pages/1_Bois de sciage.py").run()
    assert not at.exception
    assert [h.value for h in at.header][0] == "Bois de sciage"
    at.switch_page("pages/3_Assemblages.py").run()
    assert not at.exception
    assert [h.value for h in at.header] == ["Assemblages"]
    at.switch_page("pages/4_Tenue en service.py").run()
    assert not at.exception
    assert [h.value for h in at.header] == ["Tenue en service"]
    at.switch_page("pages/2_Calculatrice d unites.py").run()
    assert not at.exception
    assert [h.value for h in at.header] == ["Calculatrice d'unités"]
    at.switch_page("pages/0_Accueil des outils.py").run()
    assert not at.exception
    assert "Choisir un outil" in [s.value for s in at.subheader]
