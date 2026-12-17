"""
Tests de la base de données des tableaux de CSA O86:19 (base_de_donnees/construction.py).

Les CSV de tableaux/ sont la seule source des valeurs ; la base SQLite en est générée. Ces tests
vérifient que la base générée contient exactement les valeurs des CSV, avec le bon type (un nombre
reste un nombre), et qu'une valeur invalide (ex. transformée par Excel) arrête la construction.
"""

import csv
import os
import shutil
import sqlite3

import pytest

from moteur.normes.csa_o86_19.base_de_donnees import construction, lire


def _base_neuve(tmp_path):
    """Construit une base neuve dans un dossier temporaire et retourne une connexion."""
    base = construction.construire(tmp_path / "essai.db")
    return sqlite3.connect(base)


def test_base_generee_identique_aux_csv(tmp_path):
    # Chaque cellule de chaque CSV se retrouve dans la base, dans le même ordre et avec le type de sa
    # colonne : texte pour TEXT, entier pour INTEGER, réel pour REAL, NULL pour une cellule vide.
    connexion = _base_neuve(tmp_path)
    for fichier in sorted(construction.DOSSIER_DES_TABLEAUX.glob("*.csv")):
        with fichier.open(encoding="utf-8-sig", newline="") as flux:
            lignes_csv = [ligne for ligne in csv.reader(flux, delimiter=";") if any(ligne)]
        colonnes = [(nom, type_declare) for _, nom, type_declare, *_ in
                    connexion.execute(f'PRAGMA table_info("{fichier.stem}")')]
        assert lignes_csv[0] == [nom for nom, _ in colonnes]
        lignes_base = connexion.execute(f'SELECT * FROM "{fichier.stem}" ORDER BY rowid').fetchall()
        assert len(lignes_base) == len(lignes_csv) - 1
        for ligne_csv, ligne_base in zip(lignes_csv[1:], lignes_base):
            for texte, valeur, (_, type_declare) in zip(ligne_csv, ligne_base, colonnes):
                if texte == "":
                    assert valeur is None
                elif type_declare == "TEXT":
                    assert valeur == texte
                elif type_declare == "INTEGER":
                    assert type(valeur) is int and valeur == int(texte)
                else:
                    assert type(valeur) is float and valeur == float(texte.replace(",", "."))


def test_valeurs_connues():
    # Quelques valeurs de la base d'avant le passage aux CSV, lues par lire() (base reconstruite au
    # besoin). Tableau 6.4, sapin de Douglas-mélèze, Select structural : f_b = 16,5 MPa, E = 12 500 MPa.
    ligne = lire("SELECT fb, e FROM sawn_lumber_strengths WHERE category = 'Lumber' AND specie = 'df' "
                 "AND grade = 'ss'")[0]
    assert ligne["fb"] == 16.5 and ligne["e"] == 12500
    # Tableau A.3 : 2 po nominal = 38 mm sec ; pas de gros bois vert de 2 po (cellule vide, NULL).
    ligne = lire("SELECT dry, green_timber FROM lumber_sizes WHERE nominal = 2")[0]
    assert ligne["dry"] == 38 and ligne["green_timber"] is None


def test_lecture_du_format_anglais(tmp_path, monkeypatch):
    # Un CSV enregistré avec la virgule comme séparateur et le point décimal (Excel en anglais) est lu
    # pareil : le format est reconnu à l'en-tête.
    dossier = tmp_path / "tableaux"
    shutil.copytree(construction.DOSSIER_DES_TABLEAUX, dossier)
    fichier = dossier / "sawn_lumber_strengths.csv"
    with fichier.open(encoding="utf-8-sig", newline="") as flux:
        lignes = list(csv.reader(flux, delimiter=";"))
    with fichier.open("w", encoding="utf-8-sig", newline="") as flux:
        csv.writer(flux, delimiter=",").writerows(
            [[cellule.replace(",", ".") for cellule in ligne] for ligne in lignes])
    monkeypatch.setattr(construction, "DOSSIER_DES_TABLEAUX", dossier)
    connexion = _base_neuve(tmp_path)
    assert connexion.execute("SELECT fb FROM sawn_lumber_strengths WHERE \"index\" = 1").fetchone()[0] == 16.5


@pytest.mark.parametrize("ancien, nouveau, message", [
    # Excel a transformé « 16,5 » en date : la construction s'arrête au lieu de deviner.
    (";16,5;", ";16-mai;", "n'est pas un nombre"),
    # Point décimal dans un fichier à virgule décimale : refusé (pas de lecture peut-être erronée).
    (";16,5;", ";16.5;", "séparateur décimal"),
    # Valeur obligatoire (NOT NULL de structure.sql) effacée.
    (";16,5;", ";;", "NOT NULL"),
])
def test_valeur_invalide_refusee(tmp_path, monkeypatch, ancien, nouveau, message):
    dossier = tmp_path / "tableaux"
    shutil.copytree(construction.DOSSIER_DES_TABLEAUX, dossier)
    fichier = dossier / "sawn_lumber_strengths.csv"
    texte = fichier.read_text(encoding="utf-8-sig")
    assert ancien in texte
    fichier.write_text(texte.replace(ancien, nouveau, 1), encoding="utf-8-sig")
    monkeypatch.setattr(construction, "DOSSIER_DES_TABLEAUX", dossier)
    with pytest.raises(construction.ErreurDeTableau, match=message):
        construction.construire(tmp_path / "essai.db")
    # Aucune base à moitié construite n'est laissée.
    assert not (tmp_path / "essai.db").exists()


def test_csv_manquant_refuse(tmp_path, monkeypatch):
    dossier = tmp_path / "tableaux"
    shutil.copytree(construction.DOSSIER_DES_TABLEAUX, dossier)
    (dossier / "lumber_sizes.csv").unlink()
    monkeypatch.setattr(construction, "DOSSIER_DES_TABLEAUX", dossier)
    with pytest.raises(construction.ErreurDeTableau, match="un CSV par table"):
        construction.construire(tmp_path / "essai.db")


def test_reconstruction_quand_un_csv_change(tmp_path, monkeypatch):
    # La base est reconstruite seulement si un CSV est plus récent qu'elle.
    dossier = tmp_path / "tableaux"
    shutil.copytree(construction.DOSSIER_DES_TABLEAUX, dossier)
    monkeypatch.setattr(construction, "DOSSIER_DES_TABLEAUX", dossier)
    base = tmp_path / "essai.db"
    assert not construction.base_a_jour(base)
    construction.assurer_base(base)
    assert construction.base_a_jour(base)
    fichier = dossier / "lumber_sizes.csv"
    date = base.stat().st_mtime_ns + 1_000_000_000  # 1 s après la base
    os.utime(fichier, ns=(date, date))
    assert not construction.base_a_jour(base)
    construction.assurer_base(base)
    assert construction.base_a_jour(base)


def test_longueur_des_clous_en_pouces_concorde():
    # Garde-fou contre une transformation par Excel : « 1 1/8 » (texte) pourrait devenir une date ou un
    # nombre décimal. La longueur en pouces (texte des tableaux A.21 et A.22) doit égaler la longueur en
    # millimètres / 25,4 mm/po, à 0,5 mm près (arrondi des tableaux).
    from fractions import Fraction
    for ligne in lire("SELECT id, longueur_mm, longueur_po FROM clous"):
        pouces = sum(Fraction(partie) for partie in ligne["longueur_po"].split())
        assert abs(float(pouces) * 25.4 - ligne["longueur_mm"]) <= 0.5, ligne["id"]
