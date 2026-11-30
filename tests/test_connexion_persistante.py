"""Tests de la connexion gardée au rafraîchissement de la page (jeton signé dans un cookie, acces.py)."""

import time
from unittest import mock

import pytest
from streamlit.testing.v1 import AppTest

import acces

MOTS_DE_PASSE = {"admin": "mot-admin", "lantier": "mot-lantier"}
MAINTENANT = 1_800_000_000.0  # s depuis le 1er janvier 1970 (UTC), une heure fixe pour les tests
JOUR = 24 * 3600  # s


def test_duree_de_7_jours():
    # Décision de l'utilisateur : 7 jours x 24 h x 3600 s = 604 800 s
    assert acces.DUREE_DE_LA_CONNEXION == 604_800


@pytest.mark.parametrize("compte", [acces.ADMIN, acces.LANTIER])
def test_jeton_valide(compte):
    jeton = acces.creer_jeton(compte, MOTS_DE_PASSE, MAINTENANT)
    assert jeton.startswith(f"{compte}.{int(MAINTENANT) + 604_800}.")
    assert "mot-" not in jeton  # le mot de passe n'est jamais dans le jeton
    assert acces.compte_du_jeton(jeton, MOTS_DE_PASSE, MAINTENANT) == compte
    # Encore valide 1 s avant la fin des 7 jours
    assert acces.compte_du_jeton(jeton, MOTS_DE_PASSE, MAINTENANT + 7 * JOUR - 1) == compte


def test_jeton_expire():
    jeton = acces.creer_jeton(acces.ADMIN, MOTS_DE_PASSE, MAINTENANT)
    # Exactement à l'expiration (7 jours plus tard) : refusé
    assert acces.compte_du_jeton(jeton, MOTS_DE_PASSE, MAINTENANT + 7 * JOUR) is None
    assert acces.compte_du_jeton(jeton, MOTS_DE_PASSE, MAINTENANT + 30 * JOUR) is None


def test_mot_de_passe_change_invalide_le_jeton():
    jeton = acces.creer_jeton(acces.ADMIN, MOTS_DE_PASSE, MAINTENANT)
    nouveaux = {**MOTS_DE_PASSE, "admin": "nouveau-mot"}
    assert acces.compte_du_jeton(jeton, nouveaux, MAINTENANT) is None
    # Le jeton de l'autre compte reste valide
    jeton_lantier = acces.creer_jeton(acces.LANTIER, MOTS_DE_PASSE, MAINTENANT)
    assert acces.compte_du_jeton(jeton_lantier, nouveaux, MAINTENANT) == acces.LANTIER


def test_jeton_modifie_refuse():
    jeton = acces.creer_jeton(acces.LANTIER, MOTS_DE_PASSE, MAINTENANT)
    compte, expiration, signature = jeton.split(".")
    # Changer le compte (lantier -> admin) avec la même signature : refusé
    assert acces.compte_du_jeton(f"admin.{expiration}.{signature}", MOTS_DE_PASSE, MAINTENANT) is None
    # Repousser l'expiration d'une journée : refusé (signature) ; 1 jour de plus dépasse aussi la durée
    plus_tard = int(expiration) - JOUR
    assert acces.compte_du_jeton(f"{compte}.{plus_tard}.{signature}", MOTS_DE_PASSE, MAINTENANT) is None
    # Signature changée d'un seul caractère : refusé
    autre = ("0" if signature[0] != "0" else "1") + signature[1:]
    assert acces.compte_du_jeton(f"{compte}.{expiration}.{autre}", MOTS_DE_PASSE, MAINTENANT) is None


def test_jeton_plus_long_que_la_duree_refuse():
    # Jeton correctement signé, mais d'une durée de 8 jours (ex. créé avant que la durée soit raccourcie)
    expiration = int(MAINTENANT) + 8 * JOUR
    signature = acces._signature("admin", expiration, "mot-admin")
    assert acces.compte_du_jeton(f"admin.{expiration}.{signature}", MOTS_DE_PASSE, MAINTENANT) is None


@pytest.mark.parametrize(
    "jeton",
    [None, "", "admin", "admin.123", "a.b.c.d", "admin.abc.def", "admin.-5.def", "pirate.1800000100.abc"],
)
def test_jeton_mal_forme_refuse(jeton):
    assert acces.compte_du_jeton(jeton, MOTS_DE_PASSE, MAINTENANT) is None


def test_compte_sans_mot_de_passe_refuse():
    jeton = acces.creer_jeton(acces.LANTIER, MOTS_DE_PASSE, MAINTENANT)
    assert acces.compte_du_jeton(jeton, {"admin": "mot-admin"}, MAINTENANT) is None  # lantier retiré
    assert acces.compte_du_jeton(jeton, {**MOTS_DE_PASSE, "lantier": ""}, MAINTENANT) is None


# --- Page : connexion par le cookie (le cookie lu par Streamlit est simulé) ---

def _accueil_avec_cookie(jeton):
    at = AppTest.from_file("../Accueil.py", default_timeout=60)
    at.secrets["mots_de_passe"] = MOTS_DE_PASSE
    with mock.patch.object(acces, "_jeton_du_cookie", return_value=jeton):
        at.run()
    return at


def test_cookie_valide_connecte_sans_mot_de_passe():
    jeton = acces.creer_jeton(acces.LANTIER, MOTS_DE_PASSE, time.time())
    at = _accueil_avec_cookie(jeton)
    assert not at.exception
    assert at.session_state["compte"] == acces.LANTIER
    assert at.session_state["jeton"] == jeton
    assert any("Groupe Lantier" in c.value for c in at.sidebar.caption)


@pytest.mark.parametrize("jeton", [None, "admin.1.abc", "faux"])
def test_cookie_absent_ou_invalide_demande_le_mot_de_passe(jeton):
    at = _accueil_avec_cookie(jeton)
    assert not at.exception
    assert "compte" not in at.session_state
    assert [b for b in at.button if b.label == "Se connecter"]


def test_connexion_cree_un_jeton_puis_deconnexion_l_oublie():
    at = AppTest.from_file("../Accueil.py", default_timeout=60)
    at.secrets["mots_de_passe"] = MOTS_DE_PASSE
    at.run()
    at.text_input[0].input("mot-admin")
    at.button[0].click().run()
    assert not at.exception
    jeton = at.session_state["jeton"]
    assert acces.compte_du_jeton(jeton, MOTS_DE_PASSE, time.time()) == acces.ADMIN
    # Déconnexion : le cookie lu à l'ouverture de la séance (encore valide) ne reconnecte pas
    with mock.patch.object(acces, "_jeton_du_cookie", return_value=jeton):
        [b for b in at.sidebar.button if b.label == "Se déconnecter"][0].click().run()
        assert not at.exception
        assert "compte" not in at.session_state and "jeton" not in at.session_state
        assert at.session_state["deconnecte"] is True
        assert [b for b in at.button if b.label == "Se connecter"]
        at.run()  # un autre passage : toujours déconnecté
        assert "compte" not in at.session_state


# --- Jeton relu dans le navigateur (Streamlit Community Cloud : le cookie n'arrive pas au serveur) ---

def _accueil_avec_jeton_du_navigateur(jeton):
    """Nouvelle séance : pas de cookie côté serveur, mais le composant renvoie le jeton du navigateur."""
    at = AppTest.from_file("../Accueil.py", default_timeout=60)
    at.secrets["mots_de_passe"] = MOTS_DE_PASSE
    with mock.patch.object(acces, "_jeton_du_cookie", return_value=None), \
            mock.patch.object(acces, "_jeton_du_navigateur", return_value=jeton):
        at.run()
    return at


def test_jeton_du_navigateur_valide_connecte():
    jeton = acces.creer_jeton(acces.LANTIER, MOTS_DE_PASSE, time.time())
    at = _accueil_avec_jeton_du_navigateur(jeton)
    assert not at.exception
    assert at.session_state["compte"] == acces.LANTIER
    assert at.session_state["jeton"] == jeton


@pytest.mark.parametrize("jeton", [None, "", "admin.1.abc", "faux"])
def test_jeton_du_navigateur_absent_ou_invalide(jeton):
    at = _accueil_avec_jeton_du_navigateur(jeton)
    assert not at.exception
    assert "compte" not in at.session_state
    assert [b for b in at.button if b.label == "Se connecter"]


def test_jeton_du_navigateur_ignore_apres_deconnexion():
    jeton = acces.creer_jeton(acces.ADMIN, MOTS_DE_PASSE, time.time())
    at = AppTest.from_file("../Accueil.py", default_timeout=60)
    at.secrets["mots_de_passe"] = MOTS_DE_PASSE
    at.session_state["deconnecte"] = True
    with mock.patch.object(acces, "_jeton_du_cookie", return_value=None), \
            mock.patch.object(acces, "_jeton_du_navigateur", return_value=jeton):
        at.run()
    assert "compte" not in at.session_state
