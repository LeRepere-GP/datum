"""
Connexion par mot de passe de la page web : mêmes comptes et mêmes jetons que l'application Streamlit (comptes.py).

- Le mot de passe du compte « admin » vient de la variable d'environnement DATUM_MOT_DE_PASSE_ADMIN, remplie par les
  secrets de l'hébergeur, jamais du code. C'est le seul compte admis pour l'instant : ouvrir la page à un autre compte
  (ex. Groupe Lantier) est une décision de Gabriel.
- **Fermé par défaut** : sans mot de passe configuré, rien n'est servi. Sur son propre ordinateur seulement,
  DATUM_SANS_CONNEXION=1 ouvre la page sans mot de passe ; cette variable est ignorée sur Google Cloud Run.
- Tout est protégé, sauf l'écran de connexion et les fichiers de /web (apparence et code de la page, déjà publics).
"""

import asyncio
import os
import time
from collections import deque
from urllib.parse import parse_qs

from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse, RedirectResponse, Response

from comptes import ADMIN, DUREE_DE_LA_CONNEXION, compte_du_jeton, compte_pour, creer_jeton

# « __session » est le seul cookie que Firebase Hosting transmet à Cloud Run. Firebase servira à brancher datum-calc.com
# sur Montréal, où Cloud Run n'offre pas le branchement direct d'un domaine.
NOM_DU_COOKIE = "__session"
TAILLE_MAXIMALE = 2_000  # octets du formulaire de connexion

# Contre les essais automatisés : après ESSAIS_PERMIS échecs en DUREE_DES_ESSAIS, tous visiteurs confondus, plus aucun
# mot de passe n'est lu jusqu'à ce que les échecs vieillissent. Un appareil déjà connecté n'est pas touché.
ESSAIS_PERMIS = 10
DUREE_DES_ESSAIS = 5 * 60  # s
_echecs: deque[float] = deque()  # heures des échecs récents, en s (time.monotonic())


def mots_de_passe() -> dict[str, str]:
    """Compte -> mot de passe (vide si rien n'est configuré). Les espaces et le saut de ligne de la fin sont retirés."""
    mot_de_passe = os.environ.get("DATUM_MOT_DE_PASSE_ADMIN", "").strip()
    return {ADMIN: mot_de_passe} if mot_de_passe else {}


def sans_connexion() -> bool:
    """True si la page est ouverte sans mot de passe (ordinateur personnel ; jamais sur Cloud Run, qui définit K_SERVICE)."""
    return os.environ.get("DATUM_SANS_CONNEXION") == "1" and "K_SERVICE" not in os.environ


def connecte(requete: Request) -> bool:
    """True si la requête porte un jeton valide (ou si la connexion n'est pas exigée)."""
    return sans_connexion() or compte_du_jeton(
        requete.cookies.get(NOM_DU_COOKIE), mots_de_passe(), time.time()) is not None


def refus() -> JSONResponse:
    """Réponse de l'API à une requête sans connexion valide : la page se recharge et montre l'écran de connexion."""
    return JSONResponse({"message": "connexion requise"}, 401)


def ecran(modele: str, message: str = "", statut: int = 200) -> HTMLResponse:
    """Écran de connexion, avec un message d'erreur au besoin (textes fixes de ce fichier, jamais ce que le visiteur écrit)."""
    if not mots_de_passe():
        message, statut = "Connexion non configurée : aucun mot de passe n'est défini sur le serveur.", 503
    return HTMLResponse(modele.replace("__MESSAGE__", message), statut, {"Cache-Control": "no-store"})


async def se_connecter(requete: Request, modele: str) -> Response:
    """POST /connexion : bon mot de passe -> cookie de 7 jours et retour à la page ; sinon, l'écran avec un message."""
    corps = b""
    async for morceau in requete.stream():
        corps += morceau
        if len(corps) > TAILLE_MAXIMALE:
            return ecran(modele, "Mot de passe incorrect.", 413)
    acces = mots_de_passe()
    if not acces:
        return ecran(modele)
    maintenant = time.monotonic()
    while _echecs and maintenant - _echecs[0] > DUREE_DES_ESSAIS:
        _echecs.popleft()
    if len(_echecs) >= ESSAIS_PERMIS:
        return ecran(modele, "Trop d'essais. Réessayez dans 5 minutes.", 429)
    entre = parse_qs(corps.decode("utf-8", "replace")).get("mot_de_passe", [""])[0].strip()
    compte = compte_pour(entre, acces)
    if compte is None:
        _echecs.append(maintenant)
        await asyncio.sleep(0.5)  # s ; ralentit les essais sans bloquer les autres requêtes
        return ecran(modele, "Mot de passe incorrect.", 401)
    reponse = RedirectResponse("/", 303)
    # HttpOnly : illisible par le JavaScript. Secure : en HTTPS seulement. Lax : un lien vers la page garde la connexion,
    # mais un autre site ne peut pas envoyer de requête POST avec ce cookie.
    reponse.set_cookie(NOM_DU_COOKIE, creer_jeton(compte, acces, time.time()), max_age=DUREE_DE_LA_CONNEXION,
                       httponly=True, secure=True, samesite="lax")
    return reponse


async def se_deconnecter(_: Request) -> Response:
    """POST /deconnexion : efface le cookie et revient à l'écran de connexion."""
    reponse = RedirectResponse("/", 303)
    reponse.delete_cookie(NOM_DU_COOKIE, httponly=True, secure=True, samesite="lax")
    return reponse
