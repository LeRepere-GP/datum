# Guides de référence

Guides techniques consultés pour **comprendre** les calculs et les méthodes de conception.
Ils ne remplacent pas la norme : **CSA O86:19 (dans `pdf/`) reste la référence ultime** (voir `CLAUDE.md`).

## Mises en garde

- Plusieurs guides ont été écrits pour une **édition antérieure** de CSA O86 (O86-01, O86-09) ou du CNB
  (1995, 2005, 2015). Les numéros d'articles, les équations et les valeurs peuvent différer de CSA O86:19.
  Toujours valider dans la norme avant de coder.
- Les guides proposent parfois des méthodes **hors norme** (ex. embrèvements selon la norme suisse SIA).
  Une telle méthode n'est jamais codée sans l'accord de l'utilisateur (interprétation à valider).
- **Pages** : citer la page **imprimée** du guide. Dans chaque fichier, page imprimée = page du PDF - décalage
  (colonne « Décalage » ci-dessous).

## Cecobois (`cecobois/`)

Guides du Centre d'expertise sur la construction commerciale en bois (cecobois), en français.

| Fichier | Guide | Édition | Base | Décalage |
|---|---|---|---|---|
| `assemblages-charpentes-bois-2e-edition-2020.pdf` | Guide de conception des assemblages pour les charpentes en bois | 2e éd., 2020 (120 p.) | CSA O86:19 | 8 |
| `poutres-colonnes-gros-bois-2015.pdf` | Guide technique sur la conception de poutres et colonnes en gros bois | 2015 (80 p.) | CSA O86-09, CNBC 2005 | 8 |
| `poutrelles-bois-en-i-2022.pdf` | Guide technique sur les poutrelles de bois en I pour la construction commerciale | 2022, corrigé (52 p.) | CSA O86-19, CNB 2015 | 6 |
| `poutrelles-ajourees-2023.pdf` | Guide technique sur les poutrelles ajourées pour la construction commerciale | 2023 (54 p.) | CSA O86-19, CNB 2015 | 8 |
| `fermes-de-toit-legeres-2012.pdf` | Guide technique sur les fermes de toits légères pour la construction commerciale | 2012 (72 p.) | CSA O86-01 (réimpr. 2007), TPIC 2007, CNBC 2005 | 8 |
| `bonnes-pratiques-gros-bois-2e-edition-2012.pdf` | Guide de bonnes pratiques pour la construction commerciale en gros bois d'œuvre ou d'ingénierie | 2e éd., 2012 (40 p.) | (pas de calcul) | 6 |

### Assemblages (2e édition, 2020)

Le plus utile pour les **assemblages** (chapitre 12 de CSA O86:19) et la **compression oblique**.

- Ch. 2 : propriétés du bois (compression parallèle et perpendiculaire au fil, traction perpendiculaire,
  coefficients K_D, K_SF, K_T).
- Ch. 3 : propriétés d'un bon assemblage (résistance, géométrie, espacements, humidité, feu, principes).
- Ch. 4 : assemblages mécaniques avec exemples de calcul complets : boulons et goujons (4.1, 3 exemples),
  tire-fonds et vis (4.2, 4 exemples), rivets (4.3), clous et pointes (4.4, 2 exemples), goujons forcés
  (4.5), nouveaux connecteurs (4.6 : vis auto-taraudeuses, tiges collées, bois-béton, etc.).
- **Ch. 5.1 : embrèvements** (p. 89 à 92 imprimées, p. 97 à 100 du PDF) : embrèvement simple, arrière,
  double ; angle de coupe optimal (bissectrice) ; compression oblique transférée bois sur bois ; longueur
  d'extrémité v contre le cisaillement. **Référence pour l'issue #122** (6.5.7, compression oblique
  par rapport au fil). Le guide précise que CSA O86 ne traite pas directement des embrèvements : il
  présente des concepts généraux (modèle de la norme suisse SIA).
- Ch. 6 : exemple de calcul complet (p. 93 à 107).

### Poutres et colonnes en gros bois (2015)

Bois massif, bois de charpente composite (SCL : LVL, PSL, LSL) et bois lamellé-collé.

- Ch. 7 : normes de calcul : K_H, K_Z, K_N du bois massif (7.1, éléments composés comprimés en 7.1.4) ;
  SCL (7.2) ; lamellé-collé : K_H, K_Zbg, K_X, C_v, K_N (7.3) ; stabilité latérale des éléments fléchis (7.4).
  Articles 6.4, 6.5.4 à 6.5.6 et chapitre 7 de CSA O86:19 (numérotation de O86-09 dans le guide).
- Ch. 8 : flèche (module d'élasticité réel et apparent), systèmes poutres-poteaux, résistance au feu.
- Ch. 9 : traction perpendiculaire, retrait, support latéral aux appuis, entailles et coupes en biseau.

### Poutrelles de bois en I (2022)

Produits propriétaires (rapports d'évaluation CCMC) : utiles pour une future vérification de poutrelles.

- Normalisation, résistances génériques pondérées (tableaux 3 et 4), flèches (tableau 5), performance des
  systèmes (vibrations), charges près des appuis, ouvertures dans l'âme, résistances aux appuis,
  installation (supports latéraux, raidisseurs, porte-à-faux), tables de portées, exemples (6.3 par calculs).

### Poutrelles ajourées (2023)

Poutrelles à connecteurs métalliques, à âme métallique et à âme de bois dentée et collée.

- Normes de calcul, flexion, cisaillement, flèche (4.3), résistances génériques (tableaux 5 et 6),
  installation, tables de portées, exemple de faisabilité par calculs (7.2).

### Fermes de toit légères (2012)

Basé sur CSA O86-01 et le TPIC 2007 : vérifier chaque valeur dans CSA O86:19.

- Ch. 5 : membrures (supérieure, inférieure, d'âme), cisaillement, K_H (5.2.4), largeurs d'appui (5.3),
  flèches (5.4), support latéral et liens continus (5.5), appui à la membrure supérieure (5.6.2).
- Ch. 6 et 7 : ancrages, étriers, contreventement temporaire et permanent.

### Bonnes pratiques en gros bois (2e édition, 2012)

Pas de calcul : détails de conception adaptés au bois.

- Propriétés du bois, humidité, retrait et gonflement, durabilité (ch. 3).
- Ch. 5 : éviter la traction perpendiculaire au fil, assemblages permettant le retrait, entailles,
  encoches et ouvertures (5.1.3), protection contre la pourriture (5.2).
