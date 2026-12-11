# Documents de référence

Normes, codes et guides techniques consultés pour **comprendre** les calculs et les méthodes de conception.
Les guides ne remplacent pas la norme : **CSA O86:19 (dans `pdf/`) reste la référence ultime** (voir `CLAUDE.md`).

## Où sont les documents

| Dossier | Contenu |
|---|---|
| `pdf/` | Norme CSA O86:19 (français et anglais) |
| `pdf/cnb/` | Code national du bâtiment – Canada 2020 et ses guides de l'utilisateur (voir plus bas) |
| `pdf/guides/cecobois/` | Guides cecobois (conception, en français) |
| `pdf/guides/fabricants/<fabricant>/` | Guides de conception et catalogues de fabricants (produits propriétaires) |
| Dépôt **privé** `LeRepere-GP/datum-retours`, `references/cwc-manuel-de-calcul-2021/` | Manuel de calcul des charpentes en bois 2021 du CWC (voir plus bas) |

## Mises en garde

- Plusieurs guides ont été écrits pour une **édition antérieure** de CSA O86 (O86-01, O86-09) ou du CNB
  (1995, 2005, 2015). Les numéros d'articles, les équations et les valeurs peuvent différer de CSA O86:19.
  Toujours valider dans la norme avant de coder.
- Les guides proposent parfois des méthodes **hors norme** (ex. embrèvements selon la norme suisse SIA).
  Une telle méthode n'est jamais codée sans l'accord de l'utilisateur (interprétation à valider).
- **Pages** : citer la page **imprimée** du guide. Dans chaque fichier, page imprimée = page du PDF - décalage
  (colonne « Décalage » ci-dessous).

## Éditions des normes utilisées par chaque document

Relevé le 30 nov. 2026 dans le texte de chaque document. **Ancienne** = antérieure à CSA O86:19 ou au CNB 2020.

| Document | CSA O86 | CNB | Ancienne ? |
|---|---|---|---|
| Cecobois, fermes de toit légères (2012) | O86-01 (réimpr. 2007), TPIC 2007 | CNBC 2005 (et 1995) | **Oui** |
| Cecobois, poutres et colonnes en gros bois (2015) | O86-09 | CNBC 2005 | **Oui** |
| Cecobois, bonnes pratiques en gros bois (2012) | O86 (2001) en référence ; pas de calcul | — | **Oui** (sans effet : aucun calcul) |
| Cecobois, poutrelles de bois en I (2022) | O86-19 | CNB 2015 | **Oui** pour le CNB |
| Cecobois, poutrelles ajourées (2023) | O86-19 | CNB 2015 | **Oui** pour le CNB |
| Cecobois, assemblages (2e éd., 2020) | O86 (2019) | non précisé | Non |
| Boise Cascade, Versa-Lam (2019) | O86-14 | CNBC 2015 | **Oui** |
| Simpson, supplément des attaches C-F-2017CANADD | O86-14 | — | **Oui** |
| Simpson, connecteurs Canada C-C-CAN2025CF | O86:19 (quelques renvois à O86-14) | CNB 2020 et 2015 | Non (vérifier les renvois à O86-14) |
| Nordic Joist NS-GT3 (2022) | O86:19 (un renvoi à O86-14) | non précisé | Non |
| Weyerhaeuser TJ-9000 (2023) | — (américain : NDS) | — | Hors Canada |
| Simpson, connecteurs C-C-2026 | — (américain : NDS 2018 et 2024) | — | Hors Canada |
| MyTiCon, livre blanc vis à filetage complet | — (européen : DIN EN 1995-1-1 2010) | — | Hors Canada |
| CNB 2020 et ses guides de l'utilisateur (partie 4, partie 9) | — | CNB 2020 | Non |
| Manuel CWC 2021 (dépôt privé) | Reproduit **O86:19** (vol. 2), mais la préface dit que les informations sont basées sur **O86-14 (mise à jour n° 2) et le CNB 2015** | 2015 selon la préface | **À vérifier** exemple par exemple |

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

## CNB 2020 (`pdf/cnb/`)

| Fichier | Contenu |
|---|---|
| `cnb-2020-fr.pdf` | Code national du bâtiment – Canada 2020, volumes 1 et 2 (1623 p., CNRC, première impression) |
| `commentaires-calcul-structures-partie-4-cnb-2020.txt` | Commentaires sur le calcul des structures (guide de l'utilisateur, partie 4 de la division B), 5e éd., 2025 : **texte extrait** du PDF |
| `guide-illustre-partie-9-cnb-2020.txt` | Guide illustré de l'utilisateur, maisons et petits bâtiments (partie 9 de la division B), 3e éd., 2025 : **texte extrait** du PDF |

Repères dans `cnb-2020-fr.pdf` (pages du PDF) : division A p. 22 ; division B p. 72 ; **partie 4 (calcul des
structures) p. 452** (page 4-1 imprimée à la p. 454) ; tableau 4.1.3.2.-A (combinaisons de charges) p. 458 ;
partie 5 p. 590 ; annexe C (données climatiques) p. 678 ; division C p. 770 ; index p. 788 ;
volume 2 dès la p. 843 (partie 9 p. 847). Les pages imprimées sont numérotées par partie (ex. 4-5).

## Manuel de calcul des charpentes en bois 2021 (CWC), dépôt privé

Conseil canadien du bois, 2021, volumes 1 et 2 (1640 p.) : éléments fléchis, comprimés, tendus, charges
combinées, appuis, assemblages, murs de refend et diaphragmes, applications, sécurité incendie (vol. 1) ;
commentaire de CSA O86 et **texte de CSA O86:19** (vol. 2).

- **Usage : valider les tests.** Ses nombreux tableaux de sélection et exemples de calcul donnent des
  valeurs attendues indépendantes du code de Datum. Citer le tableau ou l'exemple dans le test.
- **Dépôt privé seulement** : la copie porte « Do not duplicate or distribute ». Ne jamais la copier, ni
  des pages, dans ce dépôt public (décision de l'utilisateur, 30 nov. 2026). Ses tableaux **transcrits à
  la main** peuvent toutefois être publics : ils sont dans `tests/donnees/cwc/` (décision de
  l'utilisateur, 10 déc. 2026).
- Découpé en 5 parties de moins de 100 Mo ; le texte n'est pas extractible (afficher les pages en image).
  Détails : `references/cwc-manuel-de-calcul-2021/README.md` dans `datum-retours`.

## Fabricants (`fabricants/`)

Produits propriétaires : leurs propriétés viennent des rapports d'évaluation (CCMC) des fabricants, pas
des tableaux de CSA O86. Utiles pour de futures vérifications de bois d'ingénierie et d'assemblages.

| Fichier | Contenu | Base |
|---|---|---|
| `boise-cascade/versa-lam-2.1e-3100-est-du-canada-guide-concepteur-2019.pdf` | Guide du concepteur, LVL Versa-Lam 2.1E 3100 (Est du Canada), calcul aux états limites : propriétés, tableaux de charges, appuis | CSA O86-14, CCMC 12472-R |
| `weyerhaeuser/tj-9000-poutres-linteaux-colonnes-lsl-lvl-psl-2023.pdf` | Guide TJ-9000 (anglais) : poutres, linteaux et colonnes TimberStrand LSL, Microllam LVL, Parallam PSL | **États-Unis (NDS)** : valeurs non canadiennes |
| `nordic/nordic-joist-guide-technique-ns-gt3-2022.pdf` | Guide technique Nordic Joist (poutrelles en I) : structure, détails de construction, physique du bâtiment | CSA O86:19 |
| `myticon/livre-blanc-renforcement-vis-filetage-complet.pdf` | Livre blanc (anglais) : renforcement du bois par vis à filetage complet (traction et compression perpendiculaires au fil, entailles, ouvertures) | CCMC 13677-R, littérature européenne |
| `simpson-strong-tie/c-c-can2025cf-connecteurs-canada-fr.pdf` | Catalogue Connecteurs pour constructions en bois, Canada, en français (2025) : étriers, ancrages, résistances pondérées | CSA O86:19 |
| `simpson-strong-tie/c-f-2017canadd-attaches-supplement-canada.pdf` | Supplément technique canadien des systèmes de fixation (anglais) : vis, clous, ancrages | CSA O86-14 |
| `simpson-strong-tie/c-c-2026-connecteurs-etats-unis.pdf` | Catalogue Wood Construction Connectors 2026 (anglais) | **États-Unis** : valeurs non canadiennes |
