"""
CSA O86:19 - Construction de la base de données SQLite à partir des fichiers CSV.

Les tableaux de la norme sont gardés dans des fichiers CSV, un par table (dossier tableaux/). Ce sont les
SEULES sources des valeurs : on les modifie dans Excel et GitHub montre chaque ligne changée dans une PR.
La base SQLite lue par lire() (__init__.py) est GÉNÉRÉE par ce module : elle n'est pas dans git
(.gitignore). Son nom contient l'empreinte du contenu des sources (ex. csa_o86_19.3f9a0c1d2e4b5a67.db,
voir assurer_base()) : dès que le contenu d'un CSV ou de structure.sql change, une nouvelle base est
construite sous un nouveau nom. Une base déjà ouverte par une séance de l'app n'est donc jamais remplacée
(ce que Windows refuse). Il ne faut jamais modifier le .db à la main : la modification serait perdue.

structure.sql sert seulement à construire la base (types et contraintes des colonnes, index de
recherche) ; l'app lit toujours la base SQLite directement.

Format des CSV (choisi pour qu'Excel en français, sous Windows, les ouvre et les réenregistre tels quels) :
- encodage UTF-8 avec BOM (le BOM indique à Excel que le fichier est en UTF-8, pour les accents) ;
- séparateur de colonnes SEPARATEUR et séparateur décimal DECIMALE (voir plus bas) ;
- première ligne : noms des colonnes, les mêmes et dans le même ordre que dans structure.sql ;
- cellule vide : valeur absente (NULL), par exemple une dimension qui n'existe pas au tableau A.3.

Lecture stricte : chaque valeur d'une colonne INTEGER ou REAL doit être un nombre. Une valeur qu'Excel
aurait transformée (ex. « 1,5 » devenu la date « 01-mai ») arrête la construction avec un message qui
donne le fichier, la ligne et la colonne. Rien n'est deviné : une erreur dans un tableau de la norme
ne doit jamais passer en silence.

Utilisation manuelle (facultative, la reconstruction est automatique) :
    python -m moteur.normes.csa_o86_19.base_de_donnees.construction
"""

import csv
import hashlib
import os
import sqlite3
import tempfile
import threading
import time
from pathlib import Path

DOSSIER = Path(__file__).resolve().parent

# Structure des tables (CREATE TABLE seulement, aucune donnée).
STRUCTURE = DOSSIER / "structure.sql"

# Dossier des CSV : un fichier <nom de la table>.csv par table de structure.sql.
DOSSIER_DES_TABLEAUX = DOSSIER / "tableaux"

# Début du nom de la base générée (ignorée par git) : csa_o86_19.<empreinte>.db.
NOM_DE_LA_BASE = "csa_o86_19"

# Nombre de caractères de l'empreinte gardés dans le nom de la base (16 caractères hexadécimaux, 64 bits :
# deux contenus différents n'ont pratiquement aucune chance d'avoir le même nom).
LONGUEUR_DE_L_EMPREINTE = 16

# Séparateurs écrits dans les CSV. Réglage par défaut d'Excel avec Windows en français (fr-CA) :
# point-virgule entre les colonnes et virgule décimale. La lecture accepte aussi le format anglais
# (virgule entre les colonnes et point décimal), reconnu à l'en-tête du fichier.
SEPARATEUR = ";"
DECIMALE = ","

# Encodage UTF-8 avec BOM (« utf-8-sig » en Python) : Excel lit alors les accents correctement.
ENCODAGE = "utf-8-sig"

# Un seul fil d'exécution à la fois reconstruit la base (l'app Streamlit a un fil par séance).
_verrou = threading.Lock()


class ErreurDeTableau(ValueError):
    """Valeur ou en-tête invalide dans un CSV des tableaux de la norme."""


def fichiers_sources() -> list[Path]:
    """
    Fichiers dont la base est tirée : structure.sql et tous les CSV de tableaux/.

    Returns:
        list[Path]: Chemins des fichiers sources, triés.
    """
    return [STRUCTURE, *sorted(DOSSIER_DES_TABLEAUX.glob("*.csv"))]


def empreinte_des_sources() -> str:
    """
    Empreinte du contenu des fichiers sources (structure.sql et CSV) : SHA-256 de leurs noms et octets.

    On compare le contenu et non la date de modification des fichiers : une date fausse (horloge d'un
    autre ordinateur, fichier copié) ne peut donc jamais faire lire d'anciennes valeurs. Les fichiers
    sont petits (quelques Ko) : les lire à chaque appel de lire() reste rapide.

    Returns:
        str: Empreinte hexadécimale.
    """
    empreinte = hashlib.sha256()
    for source in fichiers_sources():
        empreinte.update(source.name.encode("utf-8") + b"\0")
        empreinte.update(source.read_bytes() + b"\0")
    return empreinte.hexdigest()


def chemin_de_la_base(empreinte: str, dossier: Path = DOSSIER) -> Path:
    """
    Chemin de la base construite à partir des sources dont l'empreinte est donnée.

    Args:
        empreinte (str): Empreinte des sources (empreinte_des_sources()).
        dossier (Path): Dossier de la base.

    Returns:
        Path: Ex. <dossier>/csa_o86_19.3f9a0c1d2e4b5a67.db.
    """
    return dossier / f"{NOM_DE_LA_BASE}.{empreinte[:LONGUEUR_DE_L_EMPREINTE]}.db"


def _colonnes(connexion: sqlite3.Connection, table: str) -> list[tuple[str, str]]:
    """Colonnes d'une table, dans l'ordre : liste de (nom, type déclaré en majuscules)."""
    return [(nom, type_declare.upper()) for _, nom, type_declare, *_ in
            connexion.execute(f'PRAGMA table_info("{table}")')]


def _separateurs(entete: str) -> tuple[str, str]:
    """
    Séparateur de colonnes et séparateur décimal d'un CSV, reconnus à sa première ligne.

    Un point-virgule dans l'en-tête veut dire le format d'Excel en français (« ; » et virgule
    décimale) ; sinon, le format anglais (« , » et point décimal). Les noms de colonnes ne contiennent
    ni l'un ni l'autre, donc il n'y a pas d'ambiguïté.
    """
    return (";", ",") if ";" in entete else (",", ".")


def _convertir(texte: str, type_declare: str, decimale: str, endroit: str):
    """
    Convertit le texte d'une cellule dans le type de sa colonne (structure.sql).

    Args:
        texte (str): Contenu de la cellule.
        type_declare (str): Type de la colonne : INTEGER, REAL ou TEXT.
        decimale (str): Séparateur décimal du fichier (« , » ou « . »).
        endroit (str): Fichier, ligne et colonne, pour le message d'erreur.

    Returns:
        int | float | str | None: Valeur à insérer (None pour une cellule vide).

    Raises:
        ErreurDeTableau: Si un nombre attendu n'en est pas un.
    """
    texte = texte.strip()
    if texte == "":
        # Cellule vide : valeur absente (NULL). Une colonne NOT NULL la refusera à l'insertion.
        return None
    if type_declare == "TEXT":
        return texte
    # Nombre : seul le séparateur décimal du fichier est accepté (ex. « 1.5 » dans un fichier à
    # virgule décimale est refusé, plutôt que d'être lu peut-être à tort).
    autre_decimale = "." if decimale == "," else ","
    if autre_decimale in texte:
        raise ErreurDeTableau(f"{endroit} : « {texte} » n'est pas un nombre écrit avec « {decimale} » "
                              "comme séparateur décimal.")
    texte_python = texte.replace(decimale, ".")
    try:
        if type_declare == "INTEGER":
            return int(texte_python)
        if type_declare == "REAL":
            return float(texte_python)
    except ValueError:
        raise ErreurDeTableau(f"{endroit} : « {texte} » n'est pas un nombre ({type_declare}).") from None
    raise ErreurDeTableau(f"{endroit} : type de colonne inconnu « {type_declare} » dans structure.sql.")


def _remplir_table(connexion: sqlite3.Connection, table: str, fichier: Path) -> None:
    """Insère les lignes d'un CSV dans sa table, dans l'ordre du fichier (ordre des lignes gardé)."""
    colonnes = _colonnes(connexion, table)
    with fichier.open(encoding=ENCODAGE, newline="") as flux:
        premiere_ligne = flux.readline()
        separateur, decimale = _separateurs(premiere_ligne)
        flux.seek(0)
        # Le BOM est retiré par l'encodage utf-8-sig, même après le retour au début (seek(0)).
        lignes = csv.reader(flux, delimiter=separateur)
        entete = [nom.strip() for nom in next(lignes)]
        noms_attendus = [nom for nom, _ in colonnes]
        if entete != noms_attendus:
            raise ErreurDeTableau(f"{fichier.name} : colonnes {entete}, attendues {noms_attendus} "
                                  "(structure.sql).")
        marqueurs = ", ".join("?" for _ in colonnes)
        liste_des_colonnes = ", ".join(f'"{nom}"' for nom in noms_attendus)
        for numero, cellules in enumerate(lignes, start=2):
            if not any(cellule.strip() for cellule in cellules):
                continue  # ligne vide (souvent ajoutée par Excel à la fin du fichier)
            if len(cellules) != len(colonnes):
                raise ErreurDeTableau(f"{fichier.name}, ligne {numero} : {len(cellules)} cellules, "
                                      f"{len(colonnes)} attendues.")
            valeurs = [_convertir(cellule, type_declare, decimale, f"{fichier.name}, ligne {numero}, "
                                  f"colonne {nom}")
                       for cellule, (nom, type_declare) in zip(cellules, colonnes)]
            try:
                connexion.execute(f'INSERT INTO "{table}" ({liste_des_colonnes}) VALUES ({marqueurs})',
                                  valeurs)
            except sqlite3.IntegrityError as erreur:
                # Contrainte de structure.sql non respectée (NOT NULL, UNIQUE, CHECK).
                raise ErreurDeTableau(f"{fichier.name}, ligne {numero} : {erreur}") from None


def construire(base: Path) -> Path:
    """
    Construit la base SQLite à partir de structure.sql et des CSV de tableaux/.

    La base est écrite dans un fichier temporaire du même dossier, puis mise en place d'un coup
    (os.replace) : un lecteur voit toujours l'ancienne base complète ou la nouvelle complète, jamais
    une base à moitié écrite (ex. tests en parallèle, plusieurs séances de l'app).

    Args:
        base (Path): Chemin de la base à écrire.

    Returns:
        Path: Chemin de la base écrite.

    Raises:
        ErreurDeTableau: Si un CSV manque, est en trop ou contient une valeur invalide.
    """
    descripteur, chemin_temporaire = tempfile.mkstemp(dir=base.parent, suffix=".db.tmp")
    os.close(descripteur)
    # mkstemp crée un fichier lisible par son seul propriétaire : la base doit être lisible par tous
    # (ex. l'app lancée par un autre compte), comme un fichier ordinaire.
    os.chmod(chemin_temporaire, 0o644)
    temporaire = Path(chemin_temporaire)
    connexion = sqlite3.connect(temporaire)
    try:
        # « with connexion » valide la transaction ; le close() du finally ferme le fichier même en cas
        # d'erreur (sinon, sous Windows, le fichier temporaire ouvert ne pourrait pas être supprimé et
        # cette erreur cacherait le message clair d'ErreurDeTableau).
        with connexion:
            connexion.executescript(STRUCTURE.read_text(encoding="utf-8"))
            tables = [nom for (nom,) in connexion.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table' AND name != 'sqlite_sequence' "
                "ORDER BY rowid")]
            fichiers = {fichier.stem: fichier for fichier in DOSSIER_DES_TABLEAUX.glob("*.csv")}
            if sorted(fichiers) != sorted(tables):
                raise ErreurDeTableau(f"CSV présents {sorted(fichiers)}, tables de structure.sql "
                                      f"{sorted(tables)} : il faut un CSV par table.")
            for table in tables:
                _remplir_table(connexion, table, fichiers[table])
        connexion.close()
        _remplacer(temporaire, base)
    finally:
        connexion.close()
        temporaire.unlink(missing_ok=True)
    return base


def _remplacer(temporaire: Path, base: Path, essais: int = 20) -> None:
    """
    Met la base neuve en place (os.replace), en réessayant si le fichier est occupé.

    Le nom de la base change avec son contenu : en usage normal, aucun fichier ouvert n'est remplacé.
    Seul cas possible : deux processus (ex. tests en parallèle) construisent la même base en même temps ;
    sous Windows, le second remplacement est refusé (PermissionError) si le premier fichier est déjà
    ouvert. On réessaie jusqu'à `essais` fois, aux 0.05 s (1 s au total), avant d'abandonner.
    """
    for essai in range(essais):
        try:
            os.replace(temporaire, base)
            return
        except PermissionError:
            if essai == essais - 1:
                raise
            time.sleep(0.05)


def assurer_base(dossier: Path = DOSSIER) -> Path:
    """
    Retourne la base qui correspond au contenu actuel des sources, en la construisant au besoin.

    Appelée par lire() une seule fois par chargement du module base_de_donnees. L'empreinte est prise
    AVANT la construction : si un CSV est enregistré pendant celle-ci, la base porte l'ancienne
    empreinte et la vérification suivante, qui calcule la nouvelle, construit une nouvelle base.
    Les anciennes bases du dossier sont ensuite supprimées si possible (une base encore ouverte par une
    autre séance, sous Windows, est laissée là et supprimée à une prochaine reconstruction).

    Args:
        dossier (Path): Dossier de la base.

    Returns:
        Path: Chemin de la base à jour.
    """
    with _verrou:
        base = chemin_de_la_base(empreinte_des_sources(), dossier)
        if not base.exists():
            construire(base)
        for ancienne in dossier.glob(f"{NOM_DE_LA_BASE}.*.db"):
            if ancienne != base:
                try:
                    ancienne.unlink()
                except OSError:
                    pass  # encore ouverte (Windows) : elle sera supprimée une autre fois
    return base


def ecrire_csv(lignes: list[sqlite3.Row] | list[tuple], colonnes: list[tuple[str, str]],
               fichier: Path) -> None:
    """
    Écrit des lignes dans un CSV au format des tableaux (UTF-8 avec BOM, SEPARATEUR, DECIMALE).

    Sert à créer le CSV d'une nouvelle table à partir d'une base SQLite existante. Un nombre réel est
    écrit sans « ,0 » inutile (ex. 12.0 donne « 12 »), comme Excel l'enregistre, pour qu'une sauvegarde
    dans Excel ne change pas toutes les lignes.

    Args:
        lignes: Lignes de la table, dans l'ordre.
        colonnes: Liste de (nom, type déclaré) des colonnes.
        fichier (Path): CSV à écrire.
    """
    def texte(valeur, type_declare: str) -> str:
        if valeur is None:
            return ""
        if type_declare == "REAL":
            ecrit = repr(float(valeur))
            if ecrit.endswith(".0"):
                ecrit = ecrit[:-2]
            return ecrit.replace(".", DECIMALE)
        return str(valeur)

    with fichier.open("w", encoding=ENCODAGE, newline="") as flux:
        sortie = csv.writer(flux, delimiter=SEPARATEUR, lineterminator="\r\n")
        sortie.writerow([nom for nom, _ in colonnes])
        for ligne in lignes:
            sortie.writerow([texte(valeur, type_declare)
                             for valeur, (_, type_declare) in zip(ligne, colonnes)])


if __name__ == "__main__":
    print(f"Base à jour : {assurer_base()}")
