-- Table « clous » de csa_o86_19.db : liste des clous et des pointes offerts dans le calcul de 12.9.
--
-- Ce fichier est la source lisible de la table (la base de données est un fichier binaire, difficile à
-- réviser). Le test tests/moteur/normes/csa_o86_19/base_de_donnees/test_table_clous.py vérifie que la
-- table de csa_o86_19.db contient exactement ces lignes.
--
-- 12.9.1 (p. 253) : les règles de 12.9 « ne s'appliquent qu'aux clous et pointes ronds ordinaires en fil
-- d'acier et aux clous ordinaires vrillés jusqu'à la tête définis dans CSA B111 ou ASTM F1667, y compris
-- les clous ordinaires utilisés dans les cloueuses ». Un clou d'un autre fabricant ajouté plus tard doit
-- donc respecter CSA B111 ou ASTM F1667 (colonne norme_de_fabrication).
--
-- Colonnes :
--   fabricant            : « Générique » pour les dimensions des tableaux A.21 et A.22 de la norme ;
--                          le nom du fabricant pour les clous ajoutés plus tard
--   norme_de_fabrication : CSA B111 ou ASTM F1667 (12.9.1)
--   type                 : type de clou, tel qu'écrit dans le tableau de la norme ou du fabricant
--   calibre              : calibre du tableau A.21 (vide pour ASTM F1667)
--   pennyweight          : pennyweight du tableau A.22 (vide pour CSA B111)
--   longueur_mm          : longueur du clou, mm
--   longueur_po          : longueur du clou, po, telle qu'écrite dans le tableau (ex. « 2 1/2 »)
--   d_F_mm               : diamètre de l'attache d_F (3.2), mm ; pour les clous vrillés, le diamètre
--                          effectif (note * du tableau A.21)
--   d_F_po               : d_F, po, tel qu'écrit dans le tableau A.21 (vide pour le tableau A.22, qui
--                          ne le donne pas)
--   reference            : source de la ligne (tableau et page)

CREATE TABLE "clous" (
	"id"	INTEGER NOT NULL UNIQUE,
	"fabricant"	TEXT NOT NULL,
	"norme_de_fabrication"	TEXT NOT NULL CHECK("norme_de_fabrication" IN ('CSA B111', 'ASTM F1667')),
	"type"	TEXT NOT NULL,
	"calibre"	TEXT,
	"pennyweight"	TEXT,
	"longueur_mm"	REAL NOT NULL CHECK("longueur_mm" > 0),
	"longueur_po"	TEXT NOT NULL,
	"d_F_mm"	REAL NOT NULL CHECK("d_F_mm" > 0),
	"d_F_po"	REAL,
	"reference"	TEXT NOT NULL,
	PRIMARY KEY("id" AUTOINCREMENT),
	UNIQUE("fabricant", "norme_de_fabrication", "type", "longueur_mm", "d_F_mm")
);

-- Tableau A.21 Dimensions des clous et des pointes selon CSA B111 (annexe A, p. 340 et 341)
-- Les longueurs en mm sont celles du tableau (longueur-étalon).
INSERT INTO "clous" ("fabricant", "norme_de_fabrication", "type", "calibre", "pennyweight", "longueur_mm", "longueur_po", "d_F_mm", "d_F_po", "reference") VALUES
	('Générique', 'CSA B111', 'Clous ordinaires en fil d''acier', '15', NULL, 25.40, '1', 1.83, 0.072, 'CSA O86:19, tableau A.21, p. 340'),
	('Générique', 'CSA B111', 'Clous ordinaires en fil d''acier', '15', NULL, 28.58, '1 1/8', 1.83, 0.072, 'CSA O86:19, tableau A.21, p. 340'),
	('Générique', 'CSA B111', 'Clous ordinaires en fil d''acier', '14', NULL, 31.75, '1 1/4', 2.03, 0.083, 'CSA O86:19, tableau A.21, p. 340'),
	('Générique', 'CSA B111', 'Clous ordinaires en fil d''acier', '13', NULL, 38.10, '1 1/2', 2.34, 0.092, 'CSA O86:19, tableau A.21, p. 340'),
	('Générique', 'CSA B111', 'Clous ordinaires en fil d''acier', '12', NULL, 44.45, '1 3/4', 2.64, 0.109, 'CSA O86:19, tableau A.21, p. 340'),
	('Générique', 'CSA B111', 'Clous ordinaires en fil d''acier', '11 3/4', NULL, 50.80, '2', 2.84, 0.112, 'CSA O86:19, tableau A.21, p. 340'),
	('Générique', 'CSA B111', 'Clous ordinaires en fil d''acier', '11', NULL, 57.15, '2 1/4', 2.95, 0.116, 'CSA O86:19, tableau A.21, p. 340'),
	('Générique', 'CSA B111', 'Clous ordinaires en fil d''acier', '10', NULL, 63.50, '2 1/2', 3.25, 0.128, 'CSA O86:19, tableau A.21, p. 340'),
	('Générique', 'CSA B111', 'Clous ordinaires en fil d''acier', '10', NULL, 69.85, '2 3/4', 3.25, 0.128, 'CSA O86:19, tableau A.21, p. 340'),
	('Générique', 'CSA B111', 'Clous ordinaires en fil d''acier', '9', NULL, 76.20, '3', 3.66, 0.144, 'CSA O86:19, tableau A.21, p. 340'),
	('Générique', 'CSA B111', 'Clous ordinaires en fil d''acier', '9', NULL, 82.55, '3 1/4', 3.66, 0.144, 'CSA O86:19, tableau A.21, p. 340'),
	('Générique', 'CSA B111', 'Clous ordinaires en fil d''acier', '8', NULL, 88.90, '3 1/2', 4.06, 0.160, 'CSA O86:19, tableau A.21, p. 340'),
	('Générique', 'CSA B111', 'Clous ordinaires en fil d''acier', '6', NULL, 101.6, '4', 4.88, 0.192, 'CSA O86:19, tableau A.21, p. 340'),
	('Générique', 'CSA B111', 'Clous ordinaires en fil d''acier', '5', NULL, 114.3, '4 1/2', 5.38, 0.220, 'CSA O86:19, tableau A.21, p. 341'),
	('Générique', 'CSA B111', 'Clous ordinaires en fil d''acier', '4', NULL, 127.0, '5', 5.89, 0.238, 'CSA O86:19, tableau A.21, p. 341'),
	('Générique', 'CSA B111', 'Clous ordinaires en fil d''acier', '3', NULL, 139.7, '5 1/2', 6.40, 0.250, 'CSA O86:19, tableau A.21, p. 341'),
	('Générique', 'CSA B111', 'Clous ordinaires en fil d''acier', '2', NULL, 152.4, '6', 7.01, 0.275, 'CSA O86:19, tableau A.21, p. 341'),
	('Générique', 'CSA B111', 'Pointes ordinaires', '3', NULL, 101.6, '4', 6.40, 0.250, 'CSA O86:19, tableau A.21, p. 341'),
	('Générique', 'CSA B111', 'Pointes ordinaires', '1', NULL, 152.4, '6', 7.62, 0.300, 'CSA O86:19, tableau A.21, p. 341'),
	('Générique', 'CSA B111', 'Pointes ordinaires', '1', NULL, 177.8, '7', 7.62, 0.300, 'CSA O86:19, tableau A.21, p. 341'),
	('Générique', 'CSA B111', 'Pointes ordinaires', '0', NULL, 203.2, '8', 8.23, 0.324, 'CSA O86:19, tableau A.21, p. 341'),
	-- 0.325 po tel qu'écrit au tableau (FR et EN), même si la ligne précédente (même d_F = 8.23 mm) donne 0.324 po
	('Générique', 'CSA B111', 'Pointes ordinaires', '0', NULL, 228.6, '9', 8.23, 0.325, 'CSA O86:19, tableau A.21, p. 341'),
	('Générique', 'CSA B111', 'Pointes ordinaires', '0', NULL, 254.0, '10', 8.84, 0.348, 'CSA O86:19, tableau A.21, p. 341'),
	('Générique', 'CSA B111', 'Pointes ordinaires', '0', NULL, 304.8, '12', 8.84, 0.348, 'CSA O86:19, tableau A.21, p. 341'),
	-- Clous vrillés : d_F = « diamètre effectif lié à leur largeur de projection latérale » (note * du tableau A.21)
	('Générique', 'CSA B111', 'Clous ordinaires vrillés', '10 1/2', NULL, 63.50, '2 1/2', 2.77, 0.109, 'CSA O86:19, tableau A.21, p. 341'),
	('Générique', 'CSA B111', 'Clous ordinaires vrillés', '9 3/4', NULL, 76.20, '3', 3.10, 0.122, 'CSA O86:19, tableau A.21, p. 341'),
	('Générique', 'CSA B111', 'Clous ordinaires vrillés', '9 3/4', NULL, 82.55, '3 1/4', 3.10, 0.122, 'CSA O86:19, tableau A.21, p. 341'),
	('Générique', 'CSA B111', 'Clous ordinaires vrillés', '8', NULL, 88.90, '3 1/2', 3.86, 0.152, 'CSA O86:19, tableau A.21, p. 341'),
	('Générique', 'CSA B111', 'Clous ordinaires vrillés', '7', NULL, 101.6, '4', 4.33, 0.170, 'CSA O86:19, tableau A.21, p. 341'),
	('Générique', 'CSA B111', 'Clous ordinaires vrillés', '5', NULL, 127.0, '5', 4.88, 0.192, 'CSA O86:19, tableau A.21, p. 341');

-- Tableau A.22 Dimensions des clous selon ASTM F1667 (annexe A, p. 341 et 342)
-- Le tableau donne la longueur en po seulement : longueur_mm = po x 25.4 mm/po (valeurs exactes,
-- ex. 2 1/2 po x 25.4 mm/po = 63.50 mm). Il ne donne pas le diamètre en po (d_F_po vide).
INSERT INTO "clous" ("fabricant", "norme_de_fabrication", "type", "calibre", "pennyweight", "longueur_mm", "longueur_po", "d_F_mm", "d_F_po", "reference") VALUES
	('Générique', 'ASTM F1667', 'Ordinaire', NULL, '6d', 50.80, '2', 2.87, NULL, 'CSA O86:19, tableau A.22, p. 341'),
	('Générique', 'ASTM F1667', 'Ordinaire', NULL, '7d', 57.15, '2 1/4', 2.87, NULL, 'CSA O86:19, tableau A.22, p. 341'),
	('Générique', 'ASTM F1667', 'Ordinaire', NULL, '8d', 63.50, '2 1/2', 3.33, NULL, 'CSA O86:19, tableau A.22, p. 341'),
	('Générique', 'ASTM F1667', 'Ordinaire', NULL, '10d', 76.20, '3', 3.76, NULL, 'CSA O86:19, tableau A.22, p. 341'),
	('Générique', 'ASTM F1667', 'Ordinaire', NULL, '12d', 82.55, '3 1/4', 3.76, NULL, 'CSA O86:19, tableau A.22, p. 341'),
	('Générique', 'ASTM F1667', 'Ordinaire', NULL, '16d', 88.90, '3 1/2', 4.11, NULL, 'CSA O86:19, tableau A.22, p. 341'),
	('Générique', 'ASTM F1667', 'Ordinaire', NULL, '20d', 101.6, '4', 4.88, NULL, 'CSA O86:19, tableau A.22, p. 342'),
	('Générique', 'ASTM F1667', 'Ordinaire', NULL, '30d', 114.3, '4 1/2', 5.26, NULL, 'CSA O86:19, tableau A.22, p. 342'),
	('Générique', 'ASTM F1667', 'Ordinaire', NULL, '40d', 127.0, '5', 5.72, NULL, 'CSA O86:19, tableau A.22, p. 342'),
	('Générique', 'ASTM F1667', 'Ordinaire', NULL, '50d', 139.7, '5 1/2', 6.20, NULL, 'CSA O86:19, tableau A.22, p. 342'),
	('Générique', 'ASTM F1667', 'Ordinaire', NULL, '60d', 152.4, '6', 6.68, NULL, 'CSA O86:19, tableau A.22, p. 342');
