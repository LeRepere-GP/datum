"""
Rechargement automatique du code de Datum après un merge (sans reboot de l'app Streamlit).

Le problème : après le merge d'une PR, Streamlit Community Cloud récupère le nouveau code (git pull),
mais le processus Python reste en marche. Streamlit réexécute bien Accueil.py et les pages à chaque
interaction, mais les modules déjà importés (moteur/, acces.py, sawn_lumber.py, etc.) restent dans
sys.modules : Python ne relit jamais un module déjà importé. L'app mélange alors l'ancien moteur et la
nouvelle interface, d'où les erreurs qui obligeaient à faire un reboot manuel.

La solution : au début de chaque exécution d'Accueil.py, on calcule une « empreinte » des fichiers du
projet (chemin, date de modification et taille de chaque fichier). Si elle a changé depuis la dernière
exécution, on retire de sys.modules tous les modules du projet et on vide les caches de Streamlit
(st.cache_data, st.cache_resource). Les « import » qui suivent dans Accueil.py et les pages relisent
alors le nouveau code sur le disque.

Limites (un reboot manuel reste nécessaire) :
- un changement de requirements.txt (nouveau paquet ou nouvelle version) : les paquets sont installés
  seulement au démarrage de l'app ;
- un changement de ce fichier (rechargement.py) : il n'est jamais rechargé lui-même, puisque c'est lui
  qui garde l'empreinte en mémoire ;
- un changement de .streamlit/config.toml (thème, options du serveur), lu au démarrage seulement ;
- un changement des secrets dans Streamlit Cloud (Streamlit les relit déjà de lui-même en général).
"""

import importlib
import os
import sys
import threading
from pathlib import Path

import streamlit as st

# Dossier du projet (celui d'Accueil.py et de ce fichier).
RACINE = Path(__file__).resolve().parent

# Fichiers surveillés : le code Python, les sources des tableaux de la norme (CSV et structure.sql, d'où
# la base SQLite est générée ; un module base_de_donnees relu vérifie la base de nouveau) et les fichiers
# Markdown lus par l'application (ex. ACCES_GROUPE_LANTIER.md, lu à l'import d'acces.py). La base .db
# elle-même n'est plus surveillée : elle est générée par l'app (PR #188).
EXTENSIONS_SURVEILLEES = {".py", ".csv", ".sql", ".md"}

# Dossiers ignorés : les tests (jamais importés par l'app), git, la norme en PDF, les caches Python et
# un éventuel environnement virtuel local (paquets installés, qui ne changent pas avec un merge).
DOSSIERS_IGNORES = {"tests", ".git", "pdf", "__pycache__", ".venv", "venv", ".pytest_cache"}

# Empreinte du code vue à la dernière exécution, gardée en mémoire pour toute la durée du processus
# (partagée par toutes les séances des utilisateurs). None : pas encore calculée (démarrage de l'app).
_empreinte_connue: tuple | None = None

# Plusieurs utilisateurs peuvent exécuter l'app en même temps (un fil d'exécution par séance) : le
# verrou évite que deux séances purgent sys.modules en même temps.
_verrou = threading.Lock()


def _est_ignore(chemin: Path) -> bool:
    """True si le chemin (relatif à RACINE) passe par un dossier ignoré (DOSSIERS_IGNORES)."""
    return any(partie in DOSSIERS_IGNORES for partie in chemin.parts)


def empreinte_du_code(racine: Path = RACINE) -> tuple:
    """
    Empreinte des fichiers surveillés du projet.

    Paramètres :
        racine : dossier du projet.

    Retourne un tuple trié de (chemin relatif, date de modification en ns, taille en octets), un par
    fichier surveillé. Un git pull réécrit les fichiers modifiés (nouvelle date de modification) et un
    fichier ajouté ou supprimé change la liste : dans tous ces cas, l'empreinte change. La date et la
    taille suffisent (pas besoin de lire le contenu), ce qui garde la vérification rapide à chaque
    interaction.
    """
    fichiers = []
    # Parcours avec os.scandir et du texte, sans objet Path par fichier : cette fonction est appelée à chaque
    # passage de chaque page, donc le temps compte (même résultat, environ 4 fois plus vite qu'avec Path).
    # Chaque élément : dossier à lire et début du chemin relatif de ses fichiers (« moteur/commun/ »).
    a_parcourir = [(os.fspath(racine), "")]
    while a_parcourir:
        dossier, prefixe = a_parcourir.pop()
        try:
            with os.scandir(dossier) as elements:
                for element in elements:
                    nom = element.name
                    if element.is_dir():
                        # Dossiers ignorés jamais ouverts (ex. .git, qui contient beaucoup de fichiers) ; un lien
                        # vers un dossier n'est pas suivi, comme os.walk
                        if nom not in DOSSIERS_IGNORES and not element.is_symlink():
                            a_parcourir.append((element.path, f"{prefixe}{nom}/"))
                    elif os.path.splitext(nom)[1] in EXTENSIONS_SURVEILLEES:
                        try:
                            etat = os.stat(element.path)
                        except FileNotFoundError:
                            # Fichier supprimé pendant le parcours (ex. git pull en cours) : il ne compte pas
                            continue
                        fichiers.append((f"{prefixe}{nom}", etat.st_mtime_ns, etat.st_size))
        except FileNotFoundError:
            # Dossier supprimé pendant le parcours : il ne compte pas
            continue
    return tuple(sorted(fichiers))


def modules_du_projet(racine: Path = RACINE) -> list[str]:
    """
    Noms des modules importés (sys.modules) dont le fichier est dans le projet.

    Paramètres :
        racine : dossier du projet.

    Retourne les noms des modules à retirer pour forcer leur relecture. Sont exclus : les modules hors
    du projet (Python, Streamlit et les autres paquets), les modules des dossiers ignorés (ex. tests/),
    ce module-ci (il garde l'empreinte en mémoire) et __main__.
    """
    noms = []
    for nom, module in list(sys.modules.items()):
        fichier = getattr(module, "__file__", None)
        if nom in (__name__, "__main__") or not fichier:
            continue
        chemin = Path(fichier).resolve()
        if not chemin.is_relative_to(racine) or _est_ignore(chemin.relative_to(racine)):
            continue
        noms.append(nom)
    return noms


def recharger_si_le_code_a_change() -> bool:
    """
    Retire les modules du projet de sys.modules et vide les caches de Streamlit si le code a changé.

    À appeler au tout début d'Accueil.py, avant les autres imports du projet : les « import » qui suivent
    relisent alors le nouveau code.

    Retourne True si le code a changé depuis la dernière exécution (modules retirés), sinon False. La
    première exécution après le démarrage de l'app retient seulement l'empreinte (False) : les modules
    viennent d'être importés à partir du code à jour.
    """
    global _empreinte_connue
    with _verrou:
        empreinte = empreinte_du_code(RACINE)
        if _empreinte_connue is None:
            _empreinte_connue = empreinte
            return False
        if empreinte == _empreinte_connue:
            return False

        # Le code a changé (ex. merge d'une PR) : retirer les modules du projet pour qu'ils soient relus.
        for nom in modules_du_projet(RACINE):
            del sys.modules[nom]
        # Oublier les dossiers et fichiers que Python a déjà repérés (ex. un nouveau fichier ajouté par
        # la PR), pour que l'import le trouve.
        importlib.invalidate_caches()
        # Les résultats gardés en cache par Streamlit ont pu être calculés avec l'ancien code.
        st.cache_data.clear()
        st.cache_resource.clear()
        _empreinte_connue = empreinte
        return True
