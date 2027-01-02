"""
Application web de Datum (première page : assemblages).

Starlette et uvicorn sont déjà installés avec Streamlit : aucune dépendance de plus. La page est envoyée **avec** le
résultat de l'assemblage par défaut : il s'affiche à l'ouverture, sans attendre une deuxième requête (rapidité).

Un mot de passe est exigé (api/connexion.py). En local : DATUM_SANS_CONNEXION=1 uvicorn api.application:application
"""

import functools
import json
from pathlib import Path

from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.middleware import Middleware
from starlette.middleware.gzip import GZipMiddleware
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse, Response
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from api import connexion
from api.assemblages import calculer, choix_offerts

WEB = Path(__file__).resolve().parent.parent / "web"
TAILLE_MAXIMALE = 10_000  # octets d'une requête : quelques champs courts suffisent


@functools.cache
def page_des_assemblages() -> str:
    """Page HTML, avec les listes de choix et le résultat par défaut déjà calculé."""
    donnees = json.dumps({"choix": choix_offerts(), "resultat": calculer({})}, ensure_ascii=False, allow_nan=False)
    # « < » est échappé : aucun texte ne peut fermer la balise <script> qui contient les données
    return (WEB / "assemblages" / "index.html").read_text(encoding="utf-8").replace(
        "__DONNEES__", donnees.replace("<", "\\u003c"))


@functools.cache
def ecran_de_connexion() -> str:
    """Modèle de l'écran de connexion (__MESSAGE__ : message d'erreur)."""
    return (WEB / "connexion" / "index.html").read_text(encoding="utf-8")


async def page(requete: Request) -> Response:
    """GET / : la page si le visiteur est connecté, sinon l'écran de connexion."""
    if not connexion.connecte(requete):
        return connexion.ecran(ecran_de_connexion())
    # no-store : après la déconnexion, le bouton « précédent » du navigateur ne montre plus la page
    return HTMLResponse(page_des_assemblages(), headers={"Cache-Control": "no-store"})


async def se_connecter(requete: Request) -> Response:
    return await connexion.se_connecter(requete, ecran_de_connexion())


async def assemblages(requete: Request) -> JSONResponse:
    """POST /api/assemblages : champs de la page en JSON -> résultats de toutes les attaches."""
    if not connexion.connecte(requete):
        return connexion.refus()
    corps = b""
    async for morceau in requete.stream():
        corps += morceau
        if len(corps) > TAILLE_MAXIMALE:
            return JSONResponse({"message": "requête trop longue"}, 413)
    try:
        entrees = json.loads(corps)
    except ValueError:
        entrees = None
    if not isinstance(entrees, dict):
        return JSONResponse({"message": "requête illisible"}, 400)
    return JSONResponse(await run_in_threadpool(calculer, entrees))


application = Starlette(
    routes=[
        Route("/", page),
        Route("/connexion", se_connecter, methods=["POST"]),
        Route("/deconnexion", connexion.se_deconnecter, methods=["POST"]),
        Route("/api/assemblages", assemblages, methods=["POST"]),
        Mount("/web", StaticFiles(directory=WEB)),
    ],
    middleware=[Middleware(GZipMiddleware, minimum_size=1000)],
)
