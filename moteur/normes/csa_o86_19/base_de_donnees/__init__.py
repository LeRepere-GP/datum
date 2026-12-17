"""
CSA O86:19 - Base de données des tableaux de la norme (SQLite).

Accès unique, en lecture seule, avec un chemin absolu (indépendant du dossier de lancement).

Les valeurs des tableaux sont dans les CSV du dossier tableaux/ (seule source, modifiable dans Excel).
La base SQLite (csa_o86_19.<empreinte>.db) en est générée automatiquement par construction.py : elle
n'est pas dans git.

Rapidité (demande de Gabriel : l'application doit être la plus rapide possible) :
- la base est vérifiée (empreinte du contenu des CSV, reconstruction au besoin) UNE seule fois par
  démarrage de ce module, au premier appel de lire() ;
- chaque fil d'exécution (une séance de l'app Streamlit) garde sa connexion ouverte : on n'ouvre plus le
  fichier à chaque lecture.
Après un merge qui change un CSV, rechargement.py (qui surveille les .csv et structure.sql) retire ce
module de la mémoire : il est relu au prochain import et la base est donc vérifiée de nouveau. La
nouvelle base porte un nouveau nom : les connexions encore ouvertes sur l'ancienne ne gênent rien.
"""

import sqlite3
import threading

from .construction import assurer_base

# Chemin de la base à jour, connu après la vérification (premier appel de lire()).
CHEMIN = None

# Un seul fil vérifie la base au démarrage.
_verrou = threading.Lock()

# True une fois la base vérifiée (et reconstruite au besoin) pour ce chargement du module.
_base_verifiee = False

# Connexion en lecture seule propre à chaque fil d'exécution : une connexion SQLite ne doit pas être
# partagée entre fils sans verrou, et un verrou ralentirait les séances simultanées.
_connexions = threading.local()


def _connexion() -> sqlite3.Connection:
    """Connexion en lecture seule du fil courant (ouverte au premier appel, puis réutilisée)."""
    global _base_verifiee, CHEMIN
    if not _base_verifiee:
        with _verrou:
            if not _base_verifiee:
                CHEMIN = assurer_base()
                _base_verifiee = True
    connexion = getattr(_connexions, "connexion", None)
    if connexion is None:
        connexion = sqlite3.connect(f"file:{CHEMIN}?mode=ro", uri=True)
        connexion.row_factory = sqlite3.Row
        _connexions.connexion = connexion
    return connexion


def lire(requete: str, parametres: tuple = ()) -> list[sqlite3.Row]:
    """
    Exécute une requête de lecture et retourne les lignes.

    Au premier appel, la base est vérifiée et reconstruite à partir des CSV si elle manque ou si le
    contenu d'un CSV a changé (assurer_base(), construction.py).

    Args:
        requete (str): Requête SQL (SELECT).
        parametres (tuple, optional): Paramètres de la requête.

    Returns:
        list[sqlite3.Row]: Lignes, accessibles par nom de colonne.
    """
    return _connexion().execute(requete, parametres).fetchall()
