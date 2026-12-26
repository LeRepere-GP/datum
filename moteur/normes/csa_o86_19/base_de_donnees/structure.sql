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

-- Résistances prévues et modules d'élasticité du bois de sciage : UNE TABLE PAR TABLEAU de la norme (6.4 à
-- 6.9), avec les mêmes colonnes, le même ordre et les mêmes libellés (décision de Gabriel, 24 déc. 2026,
-- issue #189). Chaque CSV se compare donc ligne par ligne à la page de la norme. Seules différences : une
-- valeur commune à toutes les classes d'un groupe d'essences (f_v, f_cp) est répétée sur chaque ligne ; la
-- colonne reference est ajoutée. art_6_3_...py fait le lien avec les codes du moteur (ex. « spf », « ss »).
-- La clé primaire interdit les doublons et sert d'index à la recherche.

-- Tableau 6.4 (p. 51) : solives et madriers, charpente légère de structure et montants (colombages).
CREATE TABLE "tableau_6_4_solives_madriers_et_montants" (
    "groupe_d_essences"    TEXT NOT NULL CHECK("groupe_d_essences" IN
        ('Sapin de Douglas-mélèze', 'Pruche-sapin', 'Épinette-pin-sapin', 'Essences nordiques')),
    "classe"    TEXT NOT NULL CHECK("classe" IN ('SS', 'n° 1/n° 2', 'n° 3/Stud')),
    "f_b_MPa"    REAL NOT NULL CHECK("f_b_MPa" > 0),
    "f_v_MPa"    REAL NOT NULL CHECK("f_v_MPa" > 0),
    "f_c_MPa"    REAL NOT NULL CHECK("f_c_MPa" > 0),
    "f_cp_MPa"    REAL NOT NULL CHECK("f_cp_MPa" > 0),
    "f_t_MPa"    REAL NOT NULL CHECK("f_t_MPa" > 0),
    "E_MPa"    INTEGER NOT NULL CHECK("E_MPa" > 0),
    "E_05_MPa"    INTEGER NOT NULL CHECK("E_05_MPa" > 0),
    "reference"    TEXT NOT NULL,
    PRIMARY KEY("groupe_d_essences", "classe")
);

-- Tableau 6.5 (p. 52) : bois de charpente légère (38 x 38 mm à 89 x 89 mm).
CREATE TABLE "tableau_6_5_charpente_legere" (
    "groupe_d_essences"    TEXT NOT NULL CHECK("groupe_d_essences" IN
        ('Sapin de Douglas-mélèze', 'Pruche-sapin', 'Épinette-pin-sapin', 'Essences nordiques')),
    "classe"    TEXT NOT NULL CHECK("classe" IN ('Const.', 'Stand.')),
    "f_b_MPa"    REAL NOT NULL CHECK("f_b_MPa" > 0),
    "f_v_MPa"    REAL NOT NULL CHECK("f_v_MPa" > 0),
    "f_c_MPa"    REAL NOT NULL CHECK("f_c_MPa" > 0),
    "f_cp_MPa"    REAL NOT NULL CHECK("f_cp_MPa" > 0),
    "f_t_MPa"    REAL NOT NULL CHECK("f_t_MPa" > 0),
    "E_MPa"    INTEGER NOT NULL CHECK("E_MPa" > 0),
    "E_05_MPa"    INTEGER NOT NULL CHECK("E_05_MPa" > 0),
    "reference"    TEXT NOT NULL,
    PRIMARY KEY("groupe_d_essences", "classe")
);

-- Tableau 6.6 (p. 53) : poutres et longerons. Coefficients de la note * (grande face, p. 54) : dans art_6_3.
CREATE TABLE "tableau_6_6_poutres_et_longerons" (
    "groupe_d_essences"    TEXT NOT NULL CHECK("groupe_d_essences" IN
        ('Sapin de Douglas-mélèze', 'Pruche-sapin', 'Épinette-pin-sapin', 'Essences nordiques')),
    "classe"    TEXT NOT NULL CHECK("classe" IN ('SS', 'n° 1', 'n° 2')),
    "f_b_MPa"    REAL NOT NULL CHECK("f_b_MPa" > 0),
    "f_v_MPa"    REAL NOT NULL CHECK("f_v_MPa" > 0),
    "f_c_MPa"    REAL NOT NULL CHECK("f_c_MPa" > 0),
    "f_cp_MPa"    REAL NOT NULL CHECK("f_cp_MPa" > 0),
    "f_t_MPa"    REAL NOT NULL CHECK("f_t_MPa" > 0),
    "E_MPa"    INTEGER NOT NULL CHECK("E_MPa" > 0),
    "E_05_MPa"    INTEGER NOT NULL CHECK("E_05_MPa" > 0),
    "reference"    TEXT NOT NULL,
    PRIMARY KEY("groupe_d_essences", "classe")
);

-- Tableau 6.7 (p. 55) : poteaux et bois carrés.
CREATE TABLE "tableau_6_7_poteaux_et_bois_carres" (
    "groupe_d_essences"    TEXT NOT NULL CHECK("groupe_d_essences" IN
        ('Sapin de Douglas-mélèze', 'Pruche-sapin', 'Épinette-pin-sapin', 'Essences nordiques')),
    "classe"    TEXT NOT NULL CHECK("classe" IN ('SS', 'n° 1', 'n° 2')),
    "f_b_MPa"    REAL NOT NULL CHECK("f_b_MPa" > 0),
    "f_v_MPa"    REAL NOT NULL CHECK("f_v_MPa" > 0),
    "f_c_MPa"    REAL NOT NULL CHECK("f_c_MPa" > 0),
    "f_cp_MPa"    REAL NOT NULL CHECK("f_cp_MPa" > 0),
    "f_t_MPa"    REAL NOT NULL CHECK("f_t_MPa" > 0),
    "E_MPa"    INTEGER NOT NULL CHECK("E_MPa" > 0),
    "E_05_MPa"    INTEGER NOT NULL CHECK("E_05_MPa" > 0),
    "reference"    TEXT NOT NULL,
    PRIMARY KEY("groupe_d_essences", "classe")
);

-- Tableau 6.8 (p. 57-58) : bois classé mécaniquement par résistance (MSR). Pas de f_v ni de E_05 dans ce
-- tableau : f_v vient du tableau 6.4 (6.3.2) et E_05 = 0,82 E (6.5.5.2.5), voir art_6_3.
-- f_t_plus_de_184_mm_MPa vide (NULL) : « — » dans la norme.
CREATE TABLE "tableau_6_8_bois_msr" (
    "classe"    TEXT NOT NULL,
    "f_b_MPa"    REAL NOT NULL CHECK("f_b_MPa" > 0),
    "E_MPa"    INTEGER NOT NULL CHECK("E_MPa" > 0),
    "f_t_64_a_184_mm_MPa"    REAL NOT NULL CHECK("f_t_64_a_184_mm_MPa" > 0),
    "f_t_plus_de_184_mm_MPa"    REAL CHECK("f_t_plus_de_184_mm_MPa" > 0),
    "f_c_MPa"    REAL NOT NULL CHECK("f_c_MPa" > 0),
    "f_cp_MPa"    REAL NOT NULL CHECK("f_cp_MPa" > 0),
    "reference"    TEXT NOT NULL,
    PRIMARY KEY("classe")
);

-- Tableau 6.9 (p. 59) : bois évalué par machine (MEL). Même remarque : f_v du tableau 6.4 et E_05 = 0,75 E.
CREATE TABLE "tableau_6_9_bois_mel" (
    "classe"    TEXT NOT NULL,
    "f_b_MPa"    REAL NOT NULL CHECK("f_b_MPa" > 0),
    "E_MPa"    INTEGER NOT NULL CHECK("E_MPa" > 0),
    "f_t_MPa"    REAL NOT NULL CHECK("f_t_MPa" > 0),
    "f_c_MPa"    REAL NOT NULL CHECK("f_c_MPa" > 0),
    "f_cp_MPa"    REAL NOT NULL CHECK("f_cp_MPa" > 0),
    "reference"    TEXT NOT NULL,
    PRIMARY KEY("classe")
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

-- Tableaux A.21 et A.22 : une table par tableau, avec les mêmes colonnes, les mêmes lignes et le même ordre que
-- la norme (décision de Gabriel, 24 déc. 2026, issue #189). Les noms sont ses titres de colonnes, avec l'unité.
-- Le code (tableau_A_21_et_A_22_...py) réunit les deux tables dans la liste des clous de l'application.
-- calibre, longueur en po et pennyweight sont du texte, tel qu'écrit dans la norme (ex. « 11 3/4 »).

-- Tableau A.21 Dimensions des clous et des pointes selon CSA B111 (p. 340-341). « Longueur-étalon » : calibre,
-- mm et po ; « Diamètre* » : mm et po (note * : diamètre effectif des clous vrillés).
CREATE TABLE "clous_et_pointes_selon_csa_b111" (
    "type"    TEXT NOT NULL CHECK("type" IN
        ('Clous ordinaires en fil d''acier', 'Pointes ordinaires', 'Clous ordinaires vrillés')),
    "calibre"    TEXT NOT NULL,
    "longueur_etalon_mm"    REAL NOT NULL CHECK("longueur_etalon_mm" > 0),
    "longueur_etalon_po"    TEXT NOT NULL,
    "diametre_mm"    REAL NOT NULL CHECK("diametre_mm" > 0),
    "diametre_po"    REAL NOT NULL CHECK("diametre_po" > 0),
    "reference"    TEXT NOT NULL,
    PRIMARY KEY("type", "longueur_etalon_mm")
);

-- Tableau A.22 Dimensions des clous selon ASTM F1667 (p. 341-342). La longueur est donnée en po seulement.
CREATE TABLE "clous_selon_astm_f1667" (
    "type"    TEXT NOT NULL CHECK("type" IN ('Ordinaire')),
    "longueur_po"    TEXT NOT NULL,
    "pennyweight"    TEXT NOT NULL,
    "diametre_mm"    REAL NOT NULL CHECK("diametre_mm" > 0),
    "reference"    TEXT NOT NULL,
    PRIMARY KEY("type", "longueur_po")
);
