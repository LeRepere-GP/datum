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
    ligne = lire("SELECT f_b_MPa, E_MPa FROM tableau_6_4_solives_madriers_et_montants "
                 "WHERE groupe_d_essences = 'Sapin de Douglas-mélèze' AND classe = 'SS'")[0]
    assert ligne["f_b_MPa"] == 16.5 and ligne["E_MPa"] == 12500
    # Tableau A.3 : 2 po nominal = 38 mm sec ; pas de gros bois vert de 2 po (cellule vide, NULL).
    lignes = lire("SELECT bois FROM dimensions_du_bois_d_oeuvre WHERE grande_face_milieu_sec_mm = 38")
    assert [ligne["bois"] for ligne in lignes] == ["Bois de dimension"]
    # 1re ligne du gros bois : 114 mm vert et « — » en milieu sec (cellule vide, NULL).
    ligne = lire("SELECT * FROM dimensions_du_bois_d_oeuvre WHERE bois = 'Gros bois' ORDER BY rowid")[0]
    assert ligne["grande_face_vert_mm"] == 114 and ligne["grande_face_milieu_sec_mm"] is None


def test_lecture_du_format_anglais(tmp_path, monkeypatch):
    # Un CSV enregistré avec la virgule comme séparateur et le point décimal (Excel en anglais) est lu
    # pareil : le format est reconnu à l'en-tête.
    dossier = tmp_path / "tableaux"
    shutil.copytree(construction.DOSSIER_DES_TABLEAUX, dossier)
    fichier = dossier / "tableau_6_4_solives_madriers_et_montants.csv"
    with fichier.open(encoding="utf-8-sig", newline="") as flux:
        lignes = list(csv.reader(flux, delimiter=";"))
    with fichier.open("w", encoding="utf-8-sig", newline="") as flux:
        csv.writer(flux, delimiter=",").writerows(
            [[cellule.replace(",", ".") for cellule in ligne] for ligne in lignes])
    monkeypatch.setattr(construction, "DOSSIER_DES_TABLEAUX", dossier)
    connexion = _base_neuve(tmp_path)
    assert connexion.execute("SELECT f_b_MPa FROM tableau_6_4_solives_madriers_et_montants "
                             "WHERE rowid = 1").fetchone()[0] == 16.5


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
    fichier = dossier / "tableau_6_4_solives_madriers_et_montants.csv"
    texte = fichier.read_text(encoding="utf-8-sig")
    assert ancien in texte
    fichier.write_text(texte.replace(ancien, nouveau, 1), encoding="utf-8-sig")
    monkeypatch.setattr(construction, "DOSSIER_DES_TABLEAUX", dossier)
    with pytest.raises(construction.ErreurDeTableau, match=message):
        construction.construire(tmp_path / "essai.db")
    # Aucune base à moitié construite n'est laissée.
    assert not (tmp_path / "essai.db").exists()


def test_tableau_A_3_valeurs_de_la_norme():
    # Tableau A.3 (p. 302-303), transcrit de la norme ligne par ligne, dans l'ordre : face étroite (milieu
    # sec, vert) et grande face (milieu sec, vert), mm. None : « — » dans la norme.
    bois_de_dimension = [
        (38, 40, 38, 40), (51, 53, 64, 66), (64, 66, 89, 91), (76, 78, 114, 117),  # p. 302
        (89, 91, 140, 143), (102, 104, 184, 190), (None, None, 235, 241), (None, None, 286, 292),  # p. 303
        (None, None, 337, 343), (None, None, 387, 393),
    ]
    gros_bois = [(None, vert, None, vert) for vert in (114, 140, 165, 191, 216, 241, 292, 343, 394)]
    lignes = lire("SELECT * FROM dimensions_du_bois_d_oeuvre ORDER BY rowid")
    # [:-1] : la dernière colonne est la reference
    assert [tuple(ligne)[:-1] for ligne in lignes] == (
        [("Bois de dimension", *valeurs) for valeurs in bois_de_dimension]
        + [("Gros bois", *valeurs) for valeurs in gros_bois])


@pytest.mark.parametrize("colonne", [
    "face_etroite_milieu_sec_mm", "face_etroite_vert_mm", "grande_face_milieu_sec_mm", "grande_face_vert_mm"])
@pytest.mark.parametrize("valeur", ["0", "-38"])
def test_dimension_nulle_ou_negative_refusee(tmp_path, monkeypatch, colonne, valeur):
    # CHECK (> 0) de structure.sql : une dimension de 0 mm ou négative arrête la construction.
    dossier = tmp_path / "tableaux"
    shutil.copytree(construction.DOSSIER_DES_TABLEAUX, dossier)
    fichier = dossier / "dimensions_du_bois_d_oeuvre.csv"
    with fichier.open(encoding="utf-8-sig", newline="") as flux:
        lignes = list(csv.reader(flux, delimiter=";"))
    lignes[1][lignes[0].index(colonne)] = valeur
    with fichier.open("w", encoding="utf-8-sig", newline="") as flux:
        csv.writer(flux, delimiter=";").writerows(lignes)
    monkeypatch.setattr(construction, "DOSSIER_DES_TABLEAUX", dossier)
    with pytest.raises(construction.ErreurDeTableau, match=f"CHECK.*{colonne}"):
        construction.construire(tmp_path / "essai.db")


def _construire_avec_un_panneau_modifie(tmp_path, monkeypatch, colonne, valeur):
    """Construit une base après avoir changé une cellule de la 1re ligne (OSB de 12 mm) des panneaux."""
    dossier = tmp_path / "tableaux"
    shutil.copytree(construction.DOSSIER_DES_TABLEAUX, dossier)
    fichier = dossier / "panneaux_de_sous_plancher.csv"
    with fichier.open(encoding="utf-8-sig", newline="") as flux:
        lignes = list(csv.reader(flux, delimiter=";"))
    lignes[1][lignes[0].index(colonne)] = valeur
    with fichier.open("w", encoding="utf-8-sig", newline="") as flux:
        csv.writer(flux, delimiter=";").writerows(lignes)
    monkeypatch.setattr(construction, "DOSSIER_DES_TABLEAUX", dossier)
    construction.construire(tmp_path / "essai.db")


def test_tableau_A_1_colonnes_de_la_norme():
    # Tableau A.1 (p. 300) : Type, t_s, EI_s∥, EI_s⊥, EA_s∥, EA_s⊥, ρ_s, sans autre colonne que la
    # reference. Première ligne : OSB, 12 mm, 1100, 220, 5,5 x 10⁷, 3,6 x 10⁷, 600.
    ligne = lire("SELECT * FROM panneaux_de_sous_plancher ORDER BY rowid")[0]
    assert ligne.keys() == [
        "type", "t_s_mm", "EI_s_parallele_N_m2_par_m", "EI_s_perpendiculaire_N_m2_par_m",
        "EA_s_parallele_N_par_m", "EA_s_perpendiculaire_N_par_m", "rho_s_kg_par_m3", "reference"]
    assert tuple(ligne)[:-1] == ("OSB", 12, 1100, 220, 5.5e7, 3.6e7, 600)


@pytest.mark.parametrize("colonne", [
    "t_s_mm", "EI_s_parallele_N_m2_par_m", "EI_s_perpendiculaire_N_m2_par_m", "EA_s_parallele_N_par_m",
    "EA_s_perpendiculaire_N_par_m", "rho_s_kg_par_m3"])
@pytest.mark.parametrize("valeur", ["0", "-12"])
def test_panneau_propriete_nulle_ou_negative_refusee(tmp_path, monkeypatch, colonne, valeur):
    # CHECK (> 0) de structure.sql : une épaisseur, une rigidité ou une densité de 0 arrête la construction.
    with pytest.raises(construction.ErreurDeTableau, match=f"CHECK.*{colonne}"):
        _construire_avec_un_panneau_modifie(tmp_path, monkeypatch, colonne, valeur)


@pytest.mark.parametrize("colonne, valeur, message", [
    # Type absent du tableau A.1 (la casse compte).
    ("type", "osb", "CHECK.*type"),
    # Doublon : l'OSB de 15 mm est déjà à la 2e ligne du tableau A.1.
    ("t_s_mm", "15", "UNIQUE"),
])
def test_panneau_invalide_refuse(tmp_path, monkeypatch, colonne, valeur, message):
    with pytest.raises(construction.ErreurDeTableau, match=message):
        _construire_avec_un_panneau_modifie(tmp_path, monkeypatch, colonne, valeur)


def test_csv_manquant_refuse(tmp_path, monkeypatch):
    dossier = tmp_path / "tableaux"
    shutil.copytree(construction.DOSSIER_DES_TABLEAUX, dossier)
    (dossier / "dimensions_du_bois_d_oeuvre.csv").unlink()
    monkeypatch.setattr(construction, "DOSSIER_DES_TABLEAUX", dossier)
    with pytest.raises(construction.ErreurDeTableau, match="un CSV par table"):
        construction.construire(tmp_path / "essai.db")


def test_reconstruction_quand_un_csv_change(tmp_path, monkeypatch):
    # Une nouvelle base (nouveau nom) est construite seulement si le contenu d'un CSV change. La date du
    # fichier ne compte pas : un CSV daté dans le futur puis modifié est quand même relu.
    dossier = tmp_path / "tableaux"
    shutil.copytree(construction.DOSSIER_DES_TABLEAUX, dossier)
    monkeypatch.setattr(construction, "DOSSIER_DES_TABLEAUX", dossier)
    base = construction.assurer_base(tmp_path)
    assert base.exists() and base.name.startswith("csa_o86_19.")
    fichier = dossier / "dimensions_du_bois_d_oeuvre.csv"
    futur = base.stat().st_mtime_ns + 365 * 24 * 3600 * 10**9  # 1 an plus tard, en ns
    os.utime(fichier, ns=(futur, futur))
    assert construction.assurer_base(tmp_path) == base  # même contenu : même base
    # Une connexion reste ouverte sur l'ancienne base (comme une séance de l'app) pendant le changement.
    ancienne_connexion = sqlite3.connect(base)
    texte = fichier.read_text(encoding="utf-8-sig")
    fichier.write_text(texte.replace("Bois de dimension;38;", "Bois de dimension;39;", 1), encoding="utf-8-sig")
    nouvelle = construction.assurer_base(tmp_path)
    assert nouvelle != base
    ligne = sqlite3.connect(nouvelle).execute(
        "SELECT face_etroite_milieu_sec_mm FROM dimensions_du_bois_d_oeuvre WHERE rowid = 1").fetchone()
    assert ligne[0] == 39
    ancienne_connexion.close()
    # Une seule base reste dans le dossier (l'ancienne est supprimée si elle n'est plus ouverte).
    construction.assurer_base(tmp_path)
    assert list(tmp_path.glob("csa_o86_19.*.db")) == [nouvelle]
    # La base est lisible par tous (pas seulement par le compte qui l'a construite).
    assert nouvelle.stat().st_mode & 0o044 == 0o044


def test_lire_reutilise_la_connexion_du_fil():
    # Rapidité : la base est vérifiée une seule fois, puis chaque fil garde sa connexion ouverte.
    from moteur.normes.csa_o86_19 import base_de_donnees
    lire("SELECT 1")
    assert base_de_donnees._base_verifiee
    assert base_de_donnees._connexion() is base_de_donnees._connexion()


def test_ecrire_csv_aller_retour(tmp_path, monkeypatch):
    # Les tables écrites par ecrire_csv() redonnent une base identique (mêmes valeurs, mêmes types, même
    # ordre). Le texte du CSV peut différer : « 1,00 » est réécrit « 1 ».
    connexion = _base_neuve(tmp_path)
    copies = tmp_path / "copies"
    copies.mkdir()
    tables = {}
    for fichier in sorted(construction.DOSSIER_DES_TABLEAUX.glob("*.csv")):
        colonnes = [(nom, type_declare) for _, nom, type_declare, *_ in
                    connexion.execute(f'PRAGMA table_info("{fichier.stem}")')]
        tables[fichier.stem] = connexion.execute(f'SELECT * FROM "{fichier.stem}" ORDER BY rowid').fetchall()
        construction.ecrire_csv(tables[fichier.stem], colonnes, copies / fichier.name)
    monkeypatch.setattr(construction, "DOSSIER_DES_TABLEAUX", copies)
    relue = sqlite3.connect(construction.construire(tmp_path / "relue.db"))
    for table, lignes in tables.items():
        assert relue.execute(f'SELECT * FROM "{table}" ORDER BY rowid').fetchall() == lignes


def test_type_de_colonne_inconnu_refuse():
    with pytest.raises(construction.ErreurDeTableau, match="type de colonne inconnu"):
        construction._convertir("38", "BLOB", ",", "essai.csv, ligne 2")


def test_base_occupee_reessayee_puis_abandonnee(tmp_path, monkeypatch):
    # Windows : os.replace refusé tant que l'ancien fichier est ouvert. Deux refus, puis la réussite
    temporaire, base = tmp_path / "neuve.tmp", tmp_path / "essai.db"
    temporaire.write_text("neuve")
    vrai_remplacement, refus = os.replace, [PermissionError, PermissionError]

    def remplacer(source, destination):
        if refus:
            raise refus.pop()
        vrai_remplacement(source, destination)

    monkeypatch.setattr(construction.os, "replace", remplacer)
    monkeypatch.setattr(construction.time, "sleep", lambda secondes: None)  # test sans attente
    construction._remplacer(temporaire, base)
    assert base.read_text() == "neuve"
    # Toujours occupée : l'erreur est levée après le dernier essai
    refus.extend([PermissionError] * 3)
    with pytest.raises(PermissionError):
        construction._remplacer(temporaire, base, essais=3)
