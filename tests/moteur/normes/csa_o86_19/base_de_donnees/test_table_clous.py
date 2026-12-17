"""La table « clous » de csa_o86_19.db contient exactement les lignes de base_de_donnees/tables/clous.sql
(la source lisible, révisée ligne par ligne)."""

import sqlite3

from moteur.normes.csa_o86_19.base_de_donnees import CHEMIN

SQL = CHEMIN.parent / "tables" / "clous.sql"


def _lignes(connexion: sqlite3.Connection) -> list[tuple]:
    return connexion.execute("SELECT * FROM clous ORDER BY id").fetchall()


def test_table_clous_identique_au_fichier_sql():
    attendu = sqlite3.connect(":memory:")
    attendu.executescript(SQL.read_text(encoding="utf-8"))
    with sqlite3.connect(f"file:{CHEMIN}?mode=ro", uri=True) as base:
        assert _lignes(base) == _lignes(attendu)
        # Même structure aussi (colonnes, contraintes)
        structure = "SELECT sql FROM sqlite_master WHERE name = 'clous'"
        assert base.execute(structure).fetchone() == attendu.execute(structure).fetchone()
