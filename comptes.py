"""
Comptes et jeton de connexion de Datum, sans Streamlit : les mêmes règles servent à l'application Streamlit (acces.py)
et à la page web (api/connexion.py), qui démarre ainsi sans charger Streamlit (rapidité).

Le serveur ne garde rien : le jeton signé, gardé par le navigateur, se vérifie avec le mot de passe du compte. Voir
acces.py pour ce qui met fin à une connexion. Les mots de passe viennent toujours des secrets, jamais du code.
"""

import functools
import hashlib
import hmac

ADMIN = "admin"
LANTIER = "lantier"
NOMS_DES_COMPTES = {ADMIN: "Administrateur", LANTIER: "Groupe Lantier"}


def compte_pour(mot_de_passe: str, mots_de_passe: dict[str, str]) -> str | None:
    """
    Compte correspondant à un mot de passe, ou None.

    Compare tous les mots de passe en temps constant (hmac.compare_digest), sans s'arrêter au premier,
    pour ne rien révéler par le temps de réponse.

    Args:
        mot_de_passe (str): Mot de passe entré.
        mots_de_passe (dict[str, str]): Compte -> mot de passe (secrets).

    Returns:
        str | None: ADMIN, LANTIER ou None.
    """
    trouve = None
    for compte, attendu in mots_de_passe.items():
        if compte in NOMS_DES_COMPTES and attendu and hmac.compare_digest(
            mot_de_passe.encode(), str(attendu).encode()
        ):
            trouve = compte
    return trouve


# Durée de la connexion, en secondes : 7 jours (choix de l'utilisateur), comptés à partir de la
# connexion par mot de passe. Après, le mot de passe est redemandé. 7 jours x 24 h x 3600 s = 604 800 s.
DUREE_DE_LA_CONNEXION = 7 * 24 * 3600

NOM_DU_COOKIE = "datum_connexion"

# Nombre d'itérations de PBKDF2 pour la clé de signature. Une clé lente à calculer protège le mot de
# passe : quelqu'un qui volerait le cookie ne peut pas essayer rapidement des millions de mots de passe
# pour retrouver celui qui produit la même signature. Le calcul (environ 0.1 s) est fait une seule fois
# par mot de passe et gardé en mémoire (functools.cache).
ITERATIONS_DE_LA_CLE = 200_000


@functools.cache
def _cle_de_signature(mot_de_passe: str) -> bytes:
    """
    Clé secrète qui signe les jetons d'un compte, tirée de son mot de passe (PBKDF2-SHA256).

    Args:
        mot_de_passe (str): Mot de passe du compte (secrets).

    Returns:
        bytes: Clé de 32 octets. Elle change quand le mot de passe change, ce qui invalide les jetons.
    """
    return hashlib.pbkdf2_hmac(
        "sha256", mot_de_passe.encode(), b"datum-jeton-de-connexion", ITERATIONS_DE_LA_CLE
    )


def _signature(compte: str, expiration: int, mot_de_passe: str) -> str:
    """Signature HMAC-SHA256 (texte hexadécimal) de « compte.expiration »."""
    message = f"{compte}.{expiration}".encode()
    return hmac.new(_cle_de_signature(mot_de_passe), message, hashlib.sha256).hexdigest()


def creer_jeton(compte: str, mots_de_passe: dict[str, str], maintenant: float) -> str:
    """
    Jeton de connexion d'un compte, gardé dans un cookie du navigateur.

    Format : « compte.expiration.signature » (ex. « admin.1765000000.3fa4… »), où expiration est
    l'heure de fin en secondes depuis le 1er janvier 1970 (UTC) et signature, le HMAC de
    « compte.expiration » avec la clé du mot de passe du compte. Le jeton ne contient pas le mot de passe.

    Args:
        compte (str): Compte connecté (ADMIN ou LANTIER).
        mots_de_passe (dict[str, str]): Compte -> mot de passe (secrets).
        maintenant (float): Heure actuelle, en s (time.time()).

    Returns:
        str: Jeton valide pendant DUREE_DE_LA_CONNEXION (s).
    """
    expiration = int(maintenant) + DUREE_DE_LA_CONNEXION
    return f"{compte}.{expiration}.{_signature(compte, expiration, mots_de_passe[compte])}"


def compte_du_jeton(jeton: str | None, mots_de_passe: dict[str, str], maintenant: float) -> str | None:
    """
    Compte d'un jeton de connexion valide, ou None.

    Un jeton est refusé (None) s'il est vide ou mal formé, si son compte est inconnu ou sans mot de
    passe dans les secrets, s'il est expiré, si son expiration dépasse la durée permise à partir de
    maintenant (ex. jeton créé avant que la durée soit raccourcie) ou si sa signature ne correspond
    pas (jeton modifié à la main, ou mot de passe changé depuis).

    Args:
        jeton (str | None): Contenu du cookie.
        mots_de_passe (dict[str, str]): Compte -> mot de passe (secrets).
        maintenant (float): Heure actuelle, en s (time.time()).

    Returns:
        str | None: ADMIN, LANTIER ou None.
    """
    if not jeton:
        return None
    parties = jeton.split(".")
    if len(parties) != 3:
        return None
    compte, expiration_texte, signature = parties
    if compte not in NOMS_DES_COMPTES or not mots_de_passe.get(compte):
        return None
    if not expiration_texte.isdigit():
        return None
    expiration = int(expiration_texte)
    # Expiré, ou plus long que la durée permise (borne si DUREE_DE_LA_CONNEXION est raccourcie)
    if not maintenant < expiration <= maintenant + DUREE_DE_LA_CONNEXION:
        return None
    # Comparaison en temps constant (comme compte_pour()) : ne rien révéler par le temps de réponse
    attendue = _signature(compte, expiration, str(mots_de_passe[compte]))
    if not hmac.compare_digest(signature.encode(), attendue.encode()):
        return None
    return compte
