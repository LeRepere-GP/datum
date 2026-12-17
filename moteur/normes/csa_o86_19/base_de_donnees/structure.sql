-- Structure des tables de la base de données de CSA O86:19 (noms des colonnes, types et contraintes).
--
-- Les VALEURS des tableaux sont dans tableaux/<table>.csv (un fichier par table, seule source des
-- données). Ce fichier ne contient aucune donnée : il dit seulement à construction.py quelles colonnes
-- chaque table possède, avec leur type (TEXT, INTEGER ou REAL) et leurs contraintes (NOT NULL, UNIQUE,
-- CHECK). Les colonnes d'un CSV doivent être celles de sa table, dans le même ordre.
--
-- Ajouter une table : ajouter son CREATE TABLE ici et créer tableaux/<table>.csv.
-- Ajouter une colonne : l'ajouter ici et dans l'en-tête (et chaque ligne) du CSV.

CREATE TABLE "subfloor_properties" (
    "panel"    TEXT NOT NULL UNIQUE,
    "ts"    REAL NOT NULL,
    "EIs_par"    INTEGER NOT NULL,
    "EIs_perp"    INTEGER NOT NULL,
    "EAs_par"    REAL NOT NULL,
    "EAs_perp"    REAL NOT NULL,
    "rho_s"    INTEGER NOT NULL,
    "reference"    TEXT,
    PRIMARY KEY("panel")
);

CREATE TABLE "sawn_lumber_strengths" (
    "index"    INTEGER NOT NULL UNIQUE,
    "category"    TEXT NOT NULL,
    "specie"    TEXT NOT NULL,
    "grade"    TEXT NOT NULL,
    "fb"    REAL NOT NULL,
    "fv"    REAL NOT NULL,
    "fc"    REAL NOT NULL,
    "fcp"    REAL NOT NULL,
    "ft"    REAL NOT NULL,
    "e"    INTEGER NOT NULL,
    "e05"    INTEGER NOT NULL,
    "reference"    TEXT,
    PRIMARY KEY("index" AUTOINCREMENT)
);

CREATE TABLE "lumber_sizes" (
    "nominal"    INTEGER NOT NULL UNIQUE,
    "dry"    INTEGER,
    "green"    INTEGER,
    "green_timber"    INTEGER,
    "dry_brut"    INTEGER NOT NULL,
    "green_brut"    INTEGER NOT NULL,
    "reference"    TEXT,
    PRIMARY KEY("nominal")
);
