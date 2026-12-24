-- Structure des tables de la base de données de CSA O86:19 (noms des colonnes, types et contraintes).
--
-- Les VALEURS des tableaux sont dans tableaux/<table>.csv (un fichier par table, seule source des
-- données). Ce fichier ne contient aucune donnée : il dit seulement à construction.py quelles colonnes
-- chaque table possède, avec leur type (TEXT, INTEGER ou REAL) et leurs contraintes (NOT NULL, UNIQUE,
-- CHECK). Les colonnes d'un CSV doivent être celles de sa table, dans le même ordre.
--
-- Ajouter une table : ajouter son CREATE TABLE ici et créer tableaux/<table>.csv.
-- Ajouter une colonne : l'ajouter ici et dans l'en-tête (et chaque ligne) du CSV.

-- Tableau A.1 Propriétés des panneaux de sous-plancher (p. 300). Noms des colonnes : symbole de la norme,
-- direction par rapport au fil extérieur (parallele : « || », 0° ; perpendiculaire : « ⊥ », 90°) et unité.
-- epaisseur_nominale_po ne vient PAS du tableau A.1, qui donne seulement t_s en mm : c'est le nom courant
-- du panneau. Sa liste fermée protège d'Excel, qui change « 1/2 » en date (ex. « 01-févr ») quand il ouvre
-- le CSV : une date arrête la construction de la base.
-- La clé primaire (type, t_s) interdit les doublons et sert d'index à la recherche.
CREATE TABLE "panneaux_de_sous_plancher" (
    "type_de_panneau"    TEXT NOT NULL CHECK("type_de_panneau" IN ('OSB', 'DFP', 'CSP')),
    "epaisseur_nominale_po"    TEXT NOT NULL CHECK("epaisseur_nominale_po" IN
        ('1/2', '5/8', '3/4', '13/16', '7/8', '1', '1 1/8', '1 1/4')),
    "t_s_mm"    REAL NOT NULL CHECK("t_s_mm" > 0),
    "EI_s_parallele_N_m2_par_m"    INTEGER NOT NULL CHECK("EI_s_parallele_N_m2_par_m" > 0),
    "EI_s_perpendiculaire_N_m2_par_m"    INTEGER NOT NULL CHECK("EI_s_perpendiculaire_N_m2_par_m" > 0),
    "EA_s_parallele_N_par_m"    REAL NOT NULL CHECK("EA_s_parallele_N_par_m" > 0),
    "EA_s_perpendiculaire_N_par_m"    REAL NOT NULL CHECK("EA_s_perpendiculaire_N_par_m" > 0),
    "rho_s_kg_par_m3"    INTEGER NOT NULL CHECK("rho_s_kg_par_m3" > 0),
    "reference"    TEXT,
    PRIMARY KEY("type_de_panneau", "t_s_mm")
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

-- Tableau A.3 Dimensions minimales après rabotage du bois d'œuvre (p. 302-303) : mêmes colonnes, mêmes lignes
-- et même ordre que la norme (décision de Gabriel, 24 déc. 2026, issue #189). La norme ne donne pas de symbole
-- à ces grandeurs : les noms sont ses titres de colonnes, avec l'unité.
-- Cellule vide (NULL) : « — » dans la norme. CHECK accepte NULL : il refuse seulement un nombre <= 0.
-- 'Gros bois' : la version française imprime seulement « bois » (p. 303), mais la version anglaise dit
-- « Timbers », le gros bois.
-- Les dimensions nominales en po et les dimensions brutes ne sont pas au tableau A.3 : elles sont dans le code
-- (tableau_A_3_...py). La clé primaire interdit les doublons.
CREATE TABLE "dimensions_du_bois_d_oeuvre" (
    "bois"    TEXT NOT NULL CHECK("bois" IN ('Bois de dimension', 'Gros bois')),
    "face_etroite_milieu_sec_mm"    INTEGER CHECK("face_etroite_milieu_sec_mm" > 0),
    "face_etroite_vert_mm"    INTEGER CHECK("face_etroite_vert_mm" > 0),
    "grande_face_milieu_sec_mm"    INTEGER CHECK("grande_face_milieu_sec_mm" > 0),
    "grande_face_vert_mm"    INTEGER NOT NULL CHECK("grande_face_vert_mm" > 0),
    "reference"    TEXT NOT NULL,
    PRIMARY KEY("bois", "grande_face_vert_mm")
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
