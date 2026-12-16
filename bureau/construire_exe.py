"""
Construit l'exécutable de la calculatrice d'unités de bureau avec PyInstaller.

Sous Windows, donne dist/Datum-Calculatrice.exe : un seul fichier, sans Python à installer (Python et
Tkinter sont inclus). L'exécutable est construit automatiquement sur GitHub
(.github/workflows/calculatrice-bureau.yml) ; ce script sert aussi à le construire soi-même.

À lancer à la racine du dépôt :
    pip install -r requirements-bureau.txt
    python bureau/construire_exe.py
"""

import os
import sys
from pathlib import Path

import PyInstaller.__main__

RACINE = Path(__file__).resolve().parent.parent  # racine du dépôt
BUREAU = RACINE / "bureau"
NOM = "Datum-Calculatrice"  # nom de l'exécutable : Datum-Calculatrice.exe sous Windows


def arguments_de_pyinstaller() -> list[str]:
    """
    Arguments de PyInstaller pour l'exécutable.

    - --onefile : un seul fichier à copier où on veut (il se décompresse dans un dossier temporaire au
      lancement, ce qui prend une ou deux secondes).
    - --windowed : pas de console noire derrière la fenêtre.
    - --paths : racine du dépôt, pour trouver le moteur (moteur.commun.calculatrice) et bureau/.
    - --add-data : icônes de la fenêtre (icone.png) et de l'en-tête (icone_entete.png), lues par
      _fichier_inclus() ; --icon : icône du fichier .exe dans l'Explorateur et la barre des tâches
      (icone.ico). Le séparateur source et destination de --add-data est celui du système (os.pathsep :
      « ; » sous Windows, « : » ailleurs).
    - --distpath, --workpath, --specpath : fichiers produits dans dist/ et build/ à la racine (ignorés par
      git).

    Returns:
        list[str]: Arguments, dans l'ordre.
    """
    return [
        str(BUREAU / "calculatrice_unites.py"),
        "--name", NOM,
        "--onefile",
        "--windowed",
        "--noconfirm",
        "--clean",
        "--paths", str(RACINE),
        "--icon", str(BUREAU / "icone.ico"),
        "--add-data", f"{BUREAU / 'icone.png'}{os.pathsep}.",
        "--add-data", f"{BUREAU / 'icone_entete.png'}{os.pathsep}.",
        "--distpath", str(RACINE / "dist"),
        "--workpath", str(RACINE / "build"),
        "--specpath", str(RACINE / "build"),
    ]


if __name__ == "__main__":
    PyInstaller.__main__.run(arguments_de_pyinstaller() + sys.argv[1:])
