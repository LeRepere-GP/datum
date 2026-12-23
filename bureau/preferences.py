"""
Préférence gardée d'une séance à l'autre par la calculatrice de bureau : le thème clair ou sombre.

Un petit fichier texte (un seul mot) dans le dossier de l'utilisateur (%APPDATA%\\Datum sous Windows). Aucun calcul ni
historique n'y est écrit. Si le fichier est absent, illisible ou impossible à écrire, la calculatrice
fonctionne quand même, avec le thème sombre par défaut.
"""

import os
from pathlib import Path

THEMES = ("sombre", "clair")  # le premier est le thème par défaut (demande de Gabriel : interface sombre)


def fichier_des_preferences() -> Path:
    """
    Chemin du fichier des préférences.

    Returns:
        Path: %APPDATA%\\Datum\\calculatrice-theme.txt sous Windows ; ~/.config/Datum/calculatrice-theme.txt ailleurs.
    """
    dossier = os.environ.get("APPDATA")
    return (Path(dossier) if dossier else Path.home() / ".config") / "Datum" / "calculatrice-theme.txt"


def lire_le_theme(fichier: Path) -> str:
    """
    Thème choisi à la dernière séance.

    Args:
        fichier (Path): Fichier des préférences.

    Returns:
        str: « sombre » ou « clair » ; « sombre » si rien de valide n'est écrit.
    """
    try:
        theme = fichier.read_text(encoding="utf-8").strip()
    except (OSError, UnicodeDecodeError):  # fichier absent ou illisible
        return THEMES[0]
    return theme if theme in THEMES else THEMES[0]


def ecrire_le_theme(fichier: Path, theme: str) -> None:
    """
    Garde le thème pour la prochaine séance. Une erreur d'écriture est ignorée : le choix vaut alors
    seulement pour la séance en cours.

    Args:
        fichier (Path): Fichier des préférences (son dossier est créé au besoin).
        theme (str): « sombre » ou « clair ».
    """
    try:
        fichier.parent.mkdir(parents=True, exist_ok=True)
        fichier.write_text(theme, encoding="utf-8")
    except OSError:
        pass
