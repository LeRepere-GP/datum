"""Connexion par mot de passe de la page web (api/connexion.py)."""

import asyncio
import subprocess
import sys
import time
from http.cookies import SimpleCookie
from pathlib import Path
from urllib.parse import urlencode

import pytest

from api import connexion
from api.application import application
from comptes import ADMIN, DUREE_DE_LA_CONNEXION, LANTIER, creer_jeton

MOT_DE_PASSE = "un mot de passe é & long"


@pytest.fixture(autouse=True)
def serveur(monkeypatch):
    """Serveur configuré comme en ligne : mot de passe défini, aucun essai raté ; la pause après un échec est retirée."""
    monkeypatch.setenv("DATUM_MOT_DE_PASSE_ADMIN", MOT_DE_PASSE + "\n")  # un secret collé finit souvent par un saut de ligne
    monkeypatch.delenv("DATUM_SANS_CONNEXION", raising=False)
    monkeypatch.delenv("K_SERVICE", raising=False)
    connexion._echecs.clear()

    async def sans_pause(_):
        pass
    monkeypatch.setattr(connexion.asyncio, "sleep", sans_pause)
    yield
    connexion._echecs.clear()


def requete(methode, chemin, corps=b"", cookie=None):
    """Requête ASGI directe : (statut, en-têtes, texte)."""
    recu = []

    async def recevoir():
        return {"type": "http.request", "body": corps, "more_body": False}

    async def envoyer(message):
        recu.append(message)

    entetes = [(b"cookie", f"{connexion.NOM_DU_COOKIE}={cookie}".encode())] if cookie else []
    asyncio.run(application({
        "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": methode, "path": chemin,
        "raw_path": chemin.encode(), "root_path": "", "scheme": "http", "query_string": b"", "headers": entetes,
        "client": ("test", 1), "server": ("test", 80),
    }, recevoir, envoyer))
    return (recu[0]["status"], {c.decode(): v.decode() for c, v in recu[0]["headers"]},
            b"".join(m.get("body", b"") for m in recu[1:]).decode())


def entrer(mot_de_passe):
    return requete("POST", "/connexion", urlencode({"compte": "admin", "mot_de_passe": mot_de_passe}).encode())


def test_rien_sans_connexion():
    """Ni page, ni résultat, ni calcul : seulement l'écran de connexion."""
    statut, _, texte = requete("GET", "/")
    assert statut == 200 and 'type="password"' in texte and 'id="donnees"' not in texte and "__MESSAGE__" not in texte
    assert requete("POST", "/api/assemblages", b"{}")[0] == 401


def test_connexion_puis_calcul():
    statut, entetes, _ = entrer(MOT_DE_PASSE)
    assert statut == 303 and entetes["location"] == "/"
    cookie = SimpleCookie(entetes["set-cookie"])[connexion.NOM_DU_COOKIE]
    assert cookie["httponly"] and cookie["secure"] and cookie["samesite"] == "lax"
    assert int(cookie["max-age"]) == 7 * 24 * 3600  # s
    statut, entetes, texte = requete("GET", "/", cookie=cookie.value)
    assert 'id="donnees"' in texte and entetes["cache-control"] == "no-store"
    assert requete("POST", "/api/assemblages", b"{}", cookie.value)[0] == 200


@pytest.mark.parametrize("entre", ["", "autre", MOT_DE_PASSE.upper(), "<script>"])
def test_mauvais_mot_de_passe(entre):
    statut, entetes, texte = entrer(entre)
    assert statut == 401 and "set-cookie" not in entetes and "Mot de passe incorrect." in texte
    assert "<script>" not in texte.split("<body")[1]  # ce que le visiteur écrit n'est jamais réaffiché


def test_jetons_refuses(monkeypatch):
    acces, maintenant = connexion.mots_de_passe(), time.time()
    expire = creer_jeton(ADMIN, acces, maintenant - DUREE_DE_LA_CONNEXION - 1)
    autre_compte = creer_jeton(LANTIER, {LANTIER: "x"}, maintenant)  # seul « admin » est admis pour l'instant
    bon = creer_jeton(ADMIN, acces, maintenant)
    for jeton in (expire, autre_compte, bon[:-1] + ("0" if bon[-1] != "0" else "1"), "n'importe quoi"):
        assert requete("POST", "/api/assemblages", b"{}", jeton)[0] == 401
    assert requete("POST", "/api/assemblages", b"{}", bon)[0] == 200
    monkeypatch.setenv("DATUM_MOT_DE_PASSE_ADMIN", "nouveau")  # changer le mot de passe déconnecte tous les appareils
    assert requete("POST", "/api/assemblages", b"{}", bon)[0] == 401


def test_trop_d_essais(monkeypatch):
    bon = creer_jeton(ADMIN, connexion.mots_de_passe(), time.time())
    for _ in range(connexion.ESSAIS_PERMIS):
        assert entrer("autre")[0] == 401
    assert entrer(MOT_DE_PASSE)[0] == 429  # même le bon mot de passe attend
    assert requete("POST", "/api/assemblages", b"{}", bon)[0] == 200  # un appareil déjà connecté continue
    plus_tard = time.monotonic() + connexion.DUREE_DES_ESSAIS + 1
    monkeypatch.setattr(connexion.time, "monotonic", lambda: plus_tard)
    assert entrer(MOT_DE_PASSE)[0] == 303


@pytest.mark.parametrize("valeur", [None, "", "  \n"])
def test_ferme_si_rien_n_est_configure(monkeypatch, valeur):
    if valeur is None:
        monkeypatch.delenv("DATUM_MOT_DE_PASSE_ADMIN")
    else:
        monkeypatch.setenv("DATUM_MOT_DE_PASSE_ADMIN", valeur)
    statut, _, texte = requete("GET", "/")
    assert statut == 503 and "non configurée" in texte
    assert entrer("")[0] == 503
    assert requete("POST", "/api/assemblages", b"{}")[0] == 401


def test_sans_connexion_jamais_sur_cloud_run(monkeypatch):
    monkeypatch.setenv("DATUM_SANS_CONNEXION", "1")
    assert requete("POST", "/api/assemblages", b"{}")[0] == 200
    monkeypatch.setenv("K_SERVICE", "datum")  # défini par Cloud Run
    assert requete("POST", "/api/assemblages", b"{}")[0] == 401


def test_deconnexion_et_formulaire_trop_long():
    statut, entetes, _ = requete("POST", "/deconnexion")
    assert statut == 303 and "Max-Age=0" in entetes["set-cookie"]
    assert requete("POST", "/connexion", b"x" * 3_000)[0] == 413


def test_page_web_sans_streamlit():
    """L'image du Dockerfile n'a ni Streamlit ni Typst : la page ne doit jamais les importer."""
    code = ("import sys; sys.modules.update(streamlit=None, typst=None); "
            "from api.application import page_des_assemblages; page_des_assemblages()")
    subprocess.run([sys.executable, "-c", code], cwd=Path(__file__).resolve().parents[2], check=True)
