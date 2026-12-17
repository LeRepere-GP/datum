"""
CSA O86:19 - Construction de la base de données SQLite à partir des fichiers CSV.

Les tableaux de la norme sont gardés dans des fichiers CSV, un par table (dossier tableaux/). Ce sont les
SEULES sources des valeurs : on les modifie dans Excel et GitHub montre chaque ligne changée dans une PR.
Le fichier csa_o86_19.db (SQLite, lu par lire() dans __init__.py) est GÉNÉRÉ par ce module : il n'est
pas dans git (.gitignore) et il est reconstruit automatiquement dès que le contenu d'un CSV ou de
structure.sql change (voir base_a_jour()). Il ne faut donc jamais modifier le .db à la main : la modification
serait perdue à la prochaine reconstruction.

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

# Base générée (ignorée par git).
BASE = DOSSIER / "csa_o86_19.db"

# Fichier écrit à côté de la base (ignoré par git) : empreinte du contenu des sources lues pour la
# construire (voir empreinte_des_sources()).
SUFFIXE_DE_L_EMPREINTE = ".empreinte"

# Séparateurs écrits dans les CSV. Réglage par défaut d'Excel avec Windows en français (fr-CA) :
# point-virgule entre les colonnes et virgule décimale. La lecture accepte aussi le format anglais
# (virgule entre les colonnes et point décimal), reconnu à l'en-tête du fichier.
SEPARATEUR = ";"
DECIMALE = ","

# Encodage UTF-8 avec BOM (« utf-8-sig » en Python) : Excel lit alors les accents correctement.
ENCODAGE = "utf-8-sig"

# Un seul fil d'exécution à la fois reconstruit la base (l'app Streamlit a un fil par séance).
_verrou = threading.Lock()

# Signature des fichiers (sources et base) à la dernière vérification réussie, gardée en mémoire par
# base : {chemin de la base : signature}. Tant qu'aucun fichier n'a changé (même date et même taille),
# assurer_base() n'a pas à relire les CSV pour calculer leur empreinte (voir _signature()).
_signatures_verifiees: dict[Path, tuple] = {}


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


def _fichier_de_l_empreinte(base: Path) -> Path:
    """Chemin du fichier qui garde l'empreinte des sources de la base (ex. csa_o86_19.db.empreinte)."""
    return base.with_name(base.name + SUFFIXE_DE_L_EMPREINTE)


def _signature(base: Path) -> tuple:
    """
    Signature rapide des fichiers : (nom, date de modification en ns, taille en octets) de chaque source,
    de la base et de son empreinte. Lire ces renseignements du système de fichiers (sans ouvrir les
    fichiers) prend quelques microsecondes, alors que l'empreinte SHA-256 doit lire tous les CSV.

    Elle sert seulement à éviter de recalculer l'empreinte : on compare l'égalité, jamais l'ordre des
    dates, donc une date fausse ou dans le futur ne peut pas cacher une modification.
    """
    fichiers = [*fichiers_sources(), base, _fichier_de_l_empreinte(base)]
    signature = []
    for fichier in fichiers:
        try:
            etat = fichier.stat()
            signature.append((fichier.name, etat.st_mtime_ns, etat.st_size))
        except FileNotFoundError:
            signature.append((fichier.name, None, None))
    return tuple(signature)


def base_a_jour(base: Path = BASE) -> bool:
    """
    Indique si la base générée existe et a été construite à partir des sources actuelles.

    Un git pull (merge d'une PR) ou un enregistrement dans Excel change le contenu d'un CSV, donc son
    empreinte : la base est alors reconstruite.

    Args:
        base (Path): Chemin de la base générée.

    Returns:
        bool: True si la base existe et que l'empreinte gardée à côté d'elle est celle des sources.
    """
    fichier = _fichier_de_l_empreinte(base)
    if not (base.exists() and fichier.exists()):
        return False
    return fichier.read_text(encoding="utf-8") == empreinte_des_sources()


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


def construire(base: Path = BASE) -> Path:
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
    # Empreinte prise AVANT de lire les sources : si un CSV est enregistré pendant la construction,
    # l'empreinte gardée ne sera pas la sienne et la base sera reconstruite à la lecture suivante.
    empreinte = empreinte_des_sources()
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
        # L'empreinte est écrite après la base : si le programme s'arrête entre les deux, l'empreinte
        # manque ou est l'ancienne, et la base est simplement reconstruite à la lecture suivante.
        _fichier_de_l_empreinte(base).write_text(empreinte, encoding="utf-8")
    finally:
        connexion.close()
        temporaire.unlink(missing_ok=True)
    return base


def _remplacer(temporaire: Path, base: Path, essais: int = 20) -> None:
    """
    Met la base neuve en place (os.replace), en réessayant si le fichier est occupé.

    Sous Windows, un fichier ouvert par un lecteur (lire() d'une autre séance de l'app) ne peut pas être
    remplacé (PermissionError). La lecture dure quelques millisecondes : on réessaie jusqu'à `essais`
    fois, aux 0.05 s (1 s au total), avant d'abandonner.
    """
    for essai in range(essais):
        try:
            os.replace(temporaire, base)
            return
        except PermissionError:
            if essai == essais - 1:
                raise
            time.sleep(0.05)


def assurer_base(base: Path = BASE) -> Path:
    """
    Reconstruit la base si elle manque ou si le contenu d'une source a changé (appelée par lire()).

    Args:
        base (Path): Chemin de la base générée.

    Returns:
        Path: Chemin de la base, à jour.
    """
    # Chemin rapide (presque tous les appels) : aucun fichier n'a changé depuis la dernière vérification.
    if _signatures_verifiees.get(base) == _signature(base):
        return base
    with _verrou:
        if not base_a_jour(base):  # un autre fil a peut-être reconstruit la base pendant l'attente
            construire(base)
        _signatures_verifiees[base] = _signature(base)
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
    print(f"Base reconstruite : {construire()}")
