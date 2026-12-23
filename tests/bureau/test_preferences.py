"""Tests de bureau/preferences.py : thème gardé d'une séance à l'autre."""

from pathlib import Path

from bureau.preferences import ecrire_le_theme, fichier_des_preferences, lire_le_theme


def test_theme_garde(tmp_path):
    fichier = tmp_path / "Datum" / "calculatrice-theme.txt"
    assert lire_le_theme(fichier) == "sombre"  # première ouverture : aucun fichier
    ecrire_le_theme(fichier, "clair")  # crée aussi le dossier
    assert lire_le_theme(fichier) == "clair"


def test_fichier_illisible(tmp_path):
    fichier = tmp_path / "theme.txt"
    for contenu in (b"", b"bleu", b"\xff\xfe\x00"):
        fichier.write_bytes(contenu)
        assert lire_le_theme(fichier) == "sombre"


def test_ecriture_impossible_ignoree(tmp_path):
    (tmp_path / "Datum").write_text("un fichier à la place du dossier")
    ecrire_le_theme(tmp_path / "Datum" / "theme.txt", "clair")  # aucune erreur


def test_emplacement(monkeypatch):
    monkeypatch.setenv("APPDATA", "/profil")
    assert fichier_des_preferences() == Path("/profil/Datum/calculatrice-theme.txt")
