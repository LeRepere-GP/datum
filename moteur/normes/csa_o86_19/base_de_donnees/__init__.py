"""
CSA O86:19 - Base de données des tableaux de la norme (SQLite).

Accès unique, en lecture seule, avec un chemin absolu (indépendant du dossier de lancement).

Les valeurs des tableaux sont dans les CSV du dossier tableaux/ (seule source, modifiable dans Excel).
La base SQLite csa_o86_19.db en est générée automatiquement par construction.py, au premier appel de
lire() et après chaque modification d'un CSV ou de structure.sql : elle n'est pas dans git.
"""

import sqlite3

from .construction import BASE, assurer_base

CHEMIN = BASE


def lire(requete: str, parametres: tuple = ()) -> list[sqlite3.Row]:
    """
    Exécute une requête de lecture et retourne les lignes.

    La base est d'abord reconstruite à partir des CSV si elle manque ou si le contenu d'un CSV a changé
    (assurer_base(), construction.py).

    Args:
        requete (str): Requête SQL (SELECT).
        parametres (tuple, optional): Paramètres de la requête.

    Returns:
        list[sqlite3.Row]: Lignes, accessibles par nom de colonne.
    """
    assurer_base()
    with sqlite3.connect(f"file:{CHEMIN}?mode=ro", uri=True) as connexion:
        connexion.row_factory = sqlite3.Row
        return connexion.execute(requete, parametres).fetchall()
