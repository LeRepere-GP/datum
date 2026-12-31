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

-- Tableau 12.2 (p. 178) : coefficient d'action de groupe, J_G, plaques de jonction en bois. Mêmes lignes et mêmes
-- colonnes que la norme (« Nombre d'attaches dans la file », 2 à 12) ; le rapport des aires, écrit une fois pour
-- plusieurs lignes, est répété. art_12_2_exigences_generales.py lit les plages d'aires.
CREATE TABLE "tableau_12_2_coefficient_d_action_de_groupe_bois" (
    "rapport_des_aires"    REAL NOT NULL CHECK("rapport_des_aires" IN (0.5, 1.0)),
    "le_moindre_de_A_m_ou_A_s_mm2"    TEXT NOT NULL CHECK("le_moindre_de_A_m_ou_A_s_mm2" IN
        ('< 8000', '8001 à 12 000', '12 001 à 18 000', '18 001 à 26 000', '26 001 à 42 000', '> 42 000')),
    "J_G_2_attaches"    REAL NOT NULL CHECK("J_G_2_attaches" > 0 AND "J_G_2_attaches" <= 1),
    "J_G_3_attaches"    REAL NOT NULL CHECK("J_G_3_attaches" > 0 AND "J_G_3_attaches" <= 1),
    "J_G_4_attaches"    REAL NOT NULL CHECK("J_G_4_attaches" > 0 AND "J_G_4_attaches" <= 1),
    "J_G_5_attaches"    REAL NOT NULL CHECK("J_G_5_attaches" > 0 AND "J_G_5_attaches" <= 1),
    "J_G_6_attaches"    REAL NOT NULL CHECK("J_G_6_attaches" > 0 AND "J_G_6_attaches" <= 1),
    "J_G_7_attaches"    REAL NOT NULL CHECK("J_G_7_attaches" > 0 AND "J_G_7_attaches" <= 1),
    "J_G_8_attaches"    REAL NOT NULL CHECK("J_G_8_attaches" > 0 AND "J_G_8_attaches" <= 1),
    "J_G_9_attaches"    REAL NOT NULL CHECK("J_G_9_attaches" > 0 AND "J_G_9_attaches" <= 1),
    "J_G_10_attaches"    REAL NOT NULL CHECK("J_G_10_attaches" > 0 AND "J_G_10_attaches" <= 1),
    "J_G_11_attaches"    REAL NOT NULL CHECK("J_G_11_attaches" > 0 AND "J_G_11_attaches" <= 1),
    "J_G_12_attaches"    REAL NOT NULL CHECK("J_G_12_attaches" > 0 AND "J_G_12_attaches" <= 1),
    "reference"    TEXT NOT NULL,
    PRIMARY KEY("rapport_des_aires", "le_moindre_de_A_m_ou_A_s_mm2")
);

-- Tableau 12.3 (p. 179 et 180) : coefficient d'action de groupe, J_G, plaques de jonction en acier. Même remarque.
CREATE TABLE "tableau_12_3_coefficient_d_action_de_groupe_acier" (
    "rapport_des_aires"    TEXT NOT NULL CHECK("rapport_des_aires" IN
        ('2 à 12', '12 à 18', '18 à 24', '24 à 30', '30 à 35', '35 à 42')),
    "A_m_mm2"    TEXT NOT NULL CHECK("A_m_mm2" IN
        ('16 000 à 26 000', '26 001 à 42 000', '42 001 à 76 000', '76 001 à 130 000', '> 130 000')),
    "J_G_2_attaches"    REAL NOT NULL CHECK("J_G_2_attaches" > 0 AND "J_G_2_attaches" <= 1),
    "J_G_3_attaches"    REAL NOT NULL CHECK("J_G_3_attaches" > 0 AND "J_G_3_attaches" <= 1),
    "J_G_4_attaches"    REAL NOT NULL CHECK("J_G_4_attaches" > 0 AND "J_G_4_attaches" <= 1),
    "J_G_5_attaches"    REAL NOT NULL CHECK("J_G_5_attaches" > 0 AND "J_G_5_attaches" <= 1),
    "J_G_6_attaches"    REAL NOT NULL CHECK("J_G_6_attaches" > 0 AND "J_G_6_attaches" <= 1),
    "J_G_7_attaches"    REAL NOT NULL CHECK("J_G_7_attaches" > 0 AND "J_G_7_attaches" <= 1),
    "J_G_8_attaches"    REAL NOT NULL CHECK("J_G_8_attaches" > 0 AND "J_G_8_attaches" <= 1),
    "J_G_9_attaches"    REAL NOT NULL CHECK("J_G_9_attaches" > 0 AND "J_G_9_attaches" <= 1),
    "J_G_10_attaches"    REAL NOT NULL CHECK("J_G_10_attaches" > 0 AND "J_G_10_attaches" <= 1),
    "J_G_11_attaches"    REAL NOT NULL CHECK("J_G_11_attaches" > 0 AND "J_G_11_attaches" <= 1),
    "J_G_12_attaches"    REAL NOT NULL CHECK("J_G_12_attaches" > 0 AND "J_G_12_attaches" <= 1),
    "reference"    TEXT NOT NULL,
    PRIMARY KEY("rapport_des_aires", "A_m_mm2")
);

-- Tableau A.12 (p. 331) : coefficient J_Q relatif à la charge perpendiculaire au fil exercée sur les tire-fond.
-- Le diamètre est du texte, tel qu'écrit dans la norme (ex. « 3/16 ») ; CHECK refuse une date écrite par Excel.
CREATE TABLE "tableau_A_12_coefficient_J_Q_des_tire_fond" (
    "diametre_nominal_du_tire_fond_po"    TEXT NOT NULL CHECK("diametre_nominal_du_tire_fond_po" IN
        ('3/16', '1/4', '5/16', '3/8', '7/16', '1/2', '5/8', '3/4', '7/8', '1')),
    "J_Q"    REAL NOT NULL CHECK("J_Q" > 0 AND "J_Q" <= 1),
    "reference"    TEXT NOT NULL,
    PRIMARY KEY("diametre_nominal_du_tire_fond_po")
);
