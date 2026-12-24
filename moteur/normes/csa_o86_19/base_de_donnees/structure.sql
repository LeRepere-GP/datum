-- Structure des tables de la base de données de CSA O86:19 (noms des colonnes, types et contraintes).
--
-- Les VALEURS des tableaux sont dans tableaux/<table>.csv (un fichier par table, seule source des
-- données). Ce fichier ne contient aucune donnée : il dit seulement à construction.py quelles colonnes
-- chaque table possède, avec leur type (TEXT, INTEGER ou REAL) et leurs contraintes (NOT NULL, UNIQUE,
-- CHECK). Les colonnes d'un CSV doivent être celles de sa table, dans le même ordre.
--
-- Ajouter une table : ajouter son CREATE TABLE ici et créer tableaux/<table>.csv.
-- Ajouter une colonne : l'ajouter ici et dans l'en-tête (et chaque ligne) du CSV.

-- Tableau A.1 Propriétés des panneaux de sous-plancher (p. 300) : mêmes colonnes, mêmes lignes et même ordre
-- que la norme (décision de Gabriel, 24 déc. 2026, issue #189). Noms des colonnes : symbole de la norme,
-- direction par rapport au fil extérieur (parallele : « || », 0° ; perpendiculaire : « ⊥ », 90°) et unité.
-- La clé primaire (type, t_s) interdit les doublons et sert d'index à la recherche.
CREATE TABLE "panneaux_de_sous_plancher" (
    "type"    TEXT NOT NULL CHECK("type" IN ('OSB', 'DFP', 'CSP')),
    "t_s_mm"    REAL NOT NULL CHECK("t_s_mm" > 0),
    "EI_s_parallele_N_m2_par_m"    INTEGER NOT NULL CHECK("EI_s_parallele_N_m2_par_m" > 0),
    "EI_s_perpendiculaire_N_m2_par_m"    INTEGER NOT NULL CHECK("EI_s_perpendiculaire_N_m2_par_m" > 0),
    "EA_s_parallele_N_par_m"    REAL NOT NULL CHECK("EA_s_parallele_N_par_m" > 0),
    "EA_s_perpendiculaire_N_par_m"    REAL NOT NULL CHECK("EA_s_perpendiculaire_N_par_m" > 0),
    "rho_s_kg_par_m3"    INTEGER NOT NULL CHECK("rho_s_kg_par_m3" > 0),
    "reference"    TEXT,
    PRIMARY KEY("type", "t_s_mm")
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

-- Tableau A.3 Dimensions minimales après rabotage du bois d'œuvre (p. 302-303). La norme ne donne pas de
-- symbole à ces grandeurs : les noms sont descriptifs, avec l'unité.
-- Cellule vide (NULL) : dimension absente du tableau A.3 (ex. 7 et 9 po : gros bois vert seulement).
-- CHECK accepte une valeur NULL : il refuse seulement un nombre nul ou négatif.
-- brute_milieu_sec_mm et brute_vert_mm ne viennent PAS du tableau A.3 : ce sont les dimensions du mode
-- « dimensions brutes », une convention de l'utilisateur conservée telle quelle (CLAUDE.md).
CREATE TABLE "dimensions_du_bois_d_oeuvre" (
    "dimension_nominale_po"    INTEGER NOT NULL UNIQUE,
    "milieu_sec_mm"    INTEGER CHECK("milieu_sec_mm" > 0),
    "vert_mm"    INTEGER CHECK("vert_mm" > 0),
    "gros_bois_vert_mm"    INTEGER CHECK("gros_bois_vert_mm" > 0),
    "brute_milieu_sec_mm"    INTEGER NOT NULL CHECK("brute_milieu_sec_mm" > 0),
    "brute_vert_mm"    INTEGER NOT NULL CHECK("brute_vert_mm" > 0),
    "reference"    TEXT,
    PRIMARY KEY("dimension_nominale_po")
);

CREATE TABLE "clous" (
    "id"    INTEGER NOT NULL UNIQUE,
    "fabricant"    TEXT NOT NULL,
    "norme_de_fabrication"    TEXT NOT NULL CHECK("norme_de_fabrication" IN ('CSA B111', 'ASTM F1667')),
    "type"    TEXT NOT NULL,
    "designation"    TEXT,
    "longueur_mm"    REAL NOT NULL CHECK("longueur_mm" > 0),
    "longueur_po"    TEXT NOT NULL,
    "d_F_mm"    REAL NOT NULL CHECK("d_F_mm" > 0),
    "d_F_po"    REAL,
    "reference"    TEXT NOT NULL,
    PRIMARY KEY("id" AUTOINCREMENT),
    UNIQUE("fabricant", "norme_de_fabrication", "type", "longueur_mm", "d_F_mm")
);

-- Index : la table est cherchée par catégorie, essence et classe (art_6_3_...py). Un index garde la
-- recherche rapide quand la table grossit (sans index, SQLite lit toutes les lignes).
CREATE INDEX "sawn_lumber_strengths_recherche" ON "sawn_lumber_strengths" ("category", "specie", "grade");
