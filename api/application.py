"""
Application web de Datum (première page : assemblages). Lancer en local : uvicorn api.application:application

Starlette et uvicorn sont déjà installés avec Streamlit : aucune dépendance de plus. La page est envoyée **avec** le
résultat de l'assemblage par défaut : il s'affiche à l'ouverture, sans attendre une deuxième requête (rapidité).

**Pas encore de connexion** : ne pas mettre en ligne avant que les comptes de acces.py soient exigés ici aussi.
"""

import functools
import json
from pathlib import Path

from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.middleware import Middleware
from starlette.middleware.gzip import GZipMiddleware
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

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


async def page(_: Request) -> HTMLResponse:
    return HTMLResponse(page_des_assemblages())


async def assemblages(requete: Request) -> JSONResponse:
    """POST /api/assemblages : champs de la page en JSON -> résultats de toutes les attaches."""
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
        Route("/api/assemblages", assemblages, methods=["POST"]),
        Mount("/web", StaticFiles(directory=WEB)),
    ],
    middleware=[Middleware(GZipMiddleware, minimum_size=1000)],
)
