"""
API de la page web des assemblages (api/assemblages.py).

Valeurs attendues, indépendantes du code :
- vis de calibre 10 et de 3 po, deux pièces de 38 mm en É-P-S : 1.15 kN par vis (manuel CWC 2021, vol. 1, p. 408) ;
- boulons de 1/2 po, 2 files de 2 à 38 mm, S_P de 2 po, trois éléments de 38 mm x 140 mm en É-P-S n° 1/n° 2 : 8.29 kN (manuel
  CWC 2021, vol. 1, p. 445), l'élément central seul gouverne.

Les autres scénarios sont comparés à la page Streamlit, déjà validée : mêmes entrées, même résultat.
"""

import asyncio
import json
import re

import pytest

from api.application import application
from api.assemblages import ATTACHES, calculer, texte, texte_du_minimum
from tests import test_page_boulons, test_page_vis


def requete(methode: str, chemin: str, corps: bytes = b"") -> tuple[int, str]:
    """Une requête envoyée directement à l'application (ASGI), sans serveur ni dépendance de plus : (statut, texte)."""
    recu, a_lire = [], [corps]

    async def recevoir():
        if not a_lire:
            await asyncio.Event().wait()  # le client reste branché : rien d'autre à recevoir
        a_lire.pop()
        return {"type": "http.request", "body": corps, "more_body": False}

    async def envoyer(message):
        recu.append(message)

    asyncio.run(application({
        "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": methode, "path": chemin,
        "raw_path": chemin.encode(), "root_path": "", "scheme": "http", "query_string": b"", "headers": [],
        "client": ("test", 1), "server": ("test", 80),
    }, recevoir, envoyer))
    return recu[0]["status"], b"".join(m.get("body", b"") for m in recu[1:]).decode()


def attache(nom, **entrees):
    return calculer({"attache": nom} | entrees)["attache"]


def kN(reponse) -> float:
    return float(re.match(r"([\d ]+\.\d+) kN", reponse["resistance"]).group(1).replace(" ", ""))


# --- Valeurs du manuel CWC ---

def test_vis_du_manuel_cwc():
    assert kN(attache("vis")) == pytest.approx(4 * 1.15, rel=0.005)  # 4 vis par défaut


def test_boulons_du_manuel_cwc():
    reponse = attache("boulons", nombre_d_elements=3)
    assert (reponse["par_file"], reponse["files"]) == (2, 2)
    assert kN(reponse) == pytest.approx(8.29, rel=0.005)


# --- Mêmes résultats que la page Streamlit ---

def _n_r(at, onglet):
    """N_r (kN) et nombre proposé, lus dans la page Streamlit."""
    textes = [m.value for t in at.tabs if t.label == onglet for m in t.markdown]
    return float(next(re.search(r"\\text\{([\d.]+) kN", x).group(1) for x in textes if x.startswith("$N_r = ")))


SCENARIOS = {
    "parallele": ({}, {}),
    "perpendiculaire humide": (dict(angle=90, milieu_humide=True), dict(angle="90", humide=True)),
    "courte duree, bois vert": (dict(duree_de_la_charge="Courte (≤ 7 jours)", vert=True), dict(duree="courte", vert=True)),
}


@pytest.mark.parametrize("nom, onglet", [("clous", "Clous"), ("vis", "Vis")])
@pytest.mark.parametrize("scenario", SCENARIOS)
def test_clous_et_vis_comme_la_page_streamlit(nom, onglet, scenario):
    streamlit, web = SCENARIOS[scenario]
    at = test_page_vis._page(attache=nom, **{f"{nom}_{cle}": valeur for cle, valeur in ({"nf": "10 kN"} | streamlit).items()})
    reponse = attache(nom, N_f="10 kN", **web)
    propose = next(n for n in at.number_input if n.key == f"{nom}_n_F_entre").placeholder
    assert propose == f"Proposé : {reponse['nombre']}"
    assert kN(reponse) == pytest.approx(_n_r(at, onglet), rel=0.005)  # 3 chiffres significatifs dans Streamlit


@pytest.mark.parametrize("streamlit, web", [
    (dict(boulons_angle=0), {}),
    (dict(boulons_angle=45, boulons_milieu_humide=True), dict(angle="45", humide=True)),
    (dict(boulons_angle=90, boulons_bois_incise=True), dict(angle="90", incise=True)),
])
@pytest.mark.parametrize("sens", ["Traction", "Compression"])
def test_boulons_comme_la_page_streamlit(streamlit, web, sens):
    at = test_page_boulons._page(boulons_assemblage="Deux éléments en bois", boulons_sens=sens,
                                 boulons_principal_piece="2x10", boulons_nf="5 kN", **streamlit)
    reponse = attache("boulons", piece_principale="2x10", N_f="5 kN", sens=sens.lower(), **web)
    assert test_page_boulons._proposes(at) == (f"Proposé : {reponse['par_file']}", f"Proposé : {reponse['files']}")
    assert kN(reponse) == pytest.approx(test_page_boulons._maximale(at), rel=0.005)


# --- Jamais « conforme » à tort ---

def test_attaches_qui_n_entrent_pas():
    """3 rangées de 5 clous demandent 323 mm : dans 100 mm, la résistance suffit, mais le résultat n'est pas conforme."""
    reponse = attache("clous", N_f="10 kN", nombre_clous=15, chevauchement="100 mm")
    assert reponse["ratio"] < 1 and reponse["empechement"] and reponse["conforme"] is False


def test_charge_au_dela_de_toutes_les_dispositions():
    reponse = attache("boulons", N_f="60 kN")
    assert reponse["conforme"] is False and "Aucune disposition" in reponse["avertissements"][0]


def test_sans_charge_rien_n_est_conforme():
    for nom in ATTACHES:
        reponse = attache(nom)
        assert reponse["conforme"] is None and reponse["ratio"] is None


def test_clou_trop_court_refuse():
    court = next(i for i, nom in json.loads(_donnees())["choix"]["clous"] if nom.startswith("1 1/2 po"))
    assert "refus" in attache("clous", clou=court)


# --- Entrées ---

@pytest.mark.parametrize("entrees, champ", [
    ({"piece_laterale": "abc"}, "piece_laterale"),
    ({"piece_principale": "2 2x6"}, "piece_principale"),  # 2 plis
    ({"N_f": "5 mm"}, "N_f"),
    ({"N_f": "-5"}, "N_f"),
    ({"N_f": "9000 kN"}, "N_f"),
    ({"angle": "91"}, "angle"),
    ({"angle": "nan"}, "angle"),
    ({"chevauchement": "0"}, "chevauchement"),
    ({"essence_laterale": "pin"}, "essence_laterale"),
    ({"clou": 9999}, "clou"),
    ({"nombre_clous": 0}, "nombre_clous"),
    ({"nombre_vis": "4"}, "nombre_vis"),
    ({"attache": "rivets"}, "attache"),
    ({"essence_laterale": ["spf"]}, "essence_laterale"),
])
def test_entree_refusee(entrees, champ):
    """Une entrée refusée donne son champ et aucun résultat (jamais la valeur par défaut à sa place)."""
    reponse = calculer(entrees)
    assert reponse["erreur"]["champ"] == champ and "attache" not in reponse


def test_unite_de_la_charge():
    """2000 lb x 4.4482 N/lb = 8896 N = 8.90 kN ; une unité écrite l'emporte sur l'unité choisie."""
    assert calculer({"N_f": "2000", "unite": "imperial"})["N_f"] == "2 000 lb"
    assert calculer({"N_f": "2000 lb"})["N_f"] == "8.90 kN"
    assert attache("vis", N_f="8.9 kN", unite="imperial")["nombre"] == attache("vis", N_f="8.9")["nombre"]


def test_bois_vert_de_la_piece():
    """« 2x6 vert » compte comme « Bois vert » : K_SF plus petit, donc moins de résistance à pièce égale."""
    assert kN(attache("clous", piece_laterale="38 x 140 mm vert")) < kN(attache("clous", piece_laterale="38 x 140 mm"))


def test_classe_non_offerte_signalee():
    reponse = attache("boulons", classe_laterale="inconnue")
    assert any("inconnue" in texte_affiche for texte_affiche in reponse["avertissements"])


def test_textes():
    assert texte(38, "dimension", True) == "38 mm (1 1/2 po)"
    assert texte_du_minimum(180) == "180 mm (7 1/8 po)"  # 7 1/16 po = 179.4 mm ne suffirait pas


# --- Serveur ---

@pytest.fixture(autouse=True)
def sans_connexion(monkeypatch):
    """Page ouverte sans mot de passe : la connexion a ses propres tests (test_connexion.py)."""
    monkeypatch.setenv("DATUM_SANS_CONNEXION", "1")
    monkeypatch.delenv("K_SERVICE", raising=False)


def _donnees():
    _, page = requete("GET", "/")
    return re.search(r'id="donnees">(.*?)</script>', page, re.S).group(1)


def test_page_avec_le_resultat_par_defaut():
    donnees = json.loads(_donnees())
    assert donnees["resultat"]["attache"]["titre"] == "4 vis"
    assert requete("GET", "/web/assemblages/page.js")[0] == 200


def test_requetes():
    statut, reponse = requete("POST", "/api/assemblages", b'{"N_f": "10"}')
    assert statut == 200 and json.loads(reponse)["attache"]["conforme"] is True
    assert requete("POST", "/api/assemblages", b"pas du json")[0] == 400
    assert requete("POST", "/api/assemblages", b"[1]")[0] == 400
    assert requete("POST", "/api/assemblages", b"x" * 20_000)[0] == 413
