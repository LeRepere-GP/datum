# Tableaux du manuel CWC transcrits à la main

Valeurs attendues des tests de validation de Datum, tirées du **Manuel de calcul des charpentes en bois
2021** du Conseil canadien du bois (CWC), vol. 1. Elles sont indépendantes du code de Datum (CLAUDE.md).

**Transcriptions seulement** : ces fichiers sont un travail de transcription à la main, pas le document
original. Ils peuvent donc être dans ce dépôt public (décision de l'utilisateur, 10 déc. 2026). Le manuel
lui-même (PDF, pages) porte « Do not distribute » et reste dans le dépôt privé `datum-retours`
(`references/cwc-manuel-de-calcul-2021/`).

Chaque fichier JSON décrit sa source (`source`), son format (`format`) et le test qui le lit
(`utilise_par`). Les tests lisent ces fichiers directement : ils roulent partout, y compris dans les tests
automatiques de GitHub (aucun test sauté).

| Fichier | Contenu | Test |
|---|---|---|
| `solives-bois-de-sciage-vol1-p48-50.json` | Tableaux de sélection de solive, bois de sciage (vol. 1, p. 48 à 50) : M_r et V_r, 576 valeurs | `test_art_6_5_3_et_6_5_4_validation_manuel_cwc.py` |
| `poteaux-gros-bois-vol1-p190-201.json` | Tableaux de sélection de poteau, gros bois d'œuvre (vol. 1, p. 190 à 201) : P_r, 2568 cases | `test_art_6_5_5_validation_manuel_cwc.py` |
| `appuis-bois-de-sciage-vol1-p344.json` | Tableau de sélection des appuis, bois de sciage (vol. 1, p. 344) : 32 + 4 valeurs | `test_art_6_5_6_validation_manuel_cwc.py` |
| `elements-tendus-vol1-p240-241.json` | Tableaux de sélection d'élément tendu (vol. 1, p. 240 et 241) : T_r, 112 valeurs | `test_art_6_5_8_validation_manuel_cwc.py` |
| `murs-d-ossature-vol1-p263-270.json` | Tableaux de mur d'ossature, charges combinées (vol. 1, p. 263 et 270) : 192 lignes | `test_art_6_5_9_validation_manuel_cwc.py` |
| `boulons-bois-sur-plaque-d-acier-vol1-p462.json` | Boulons et goujons, bois d'œuvre sur plaque d'acier (vol. 1, p. 462) : N'_r ductile et mode qui gouverne, 240 valeurs | `test_art_12_4_4_3_validation_manuel_cwc.py` |
| `boulons-paralleles-bois-sur-plaque-d-acier-vol1-p454.json` | Boulons de 1/2 po, É-P-S sur plaque d'acier (vol. 1, p. 454) : P'_r parallèle au fil et mode qui gouverne (cisaillement de file, déchirement de groupe, traction nette ou ductile), 180 valeurs | `test_art_12_4_4_ruptures_fragiles_validation_manuel_cwc.py` |
| `boulons-paralleles-bois-entre-plaques-d-acier-vol1-p469.json` | Boulons de 1/2 po, É-P-S entre deux plaques d'acier (vol. 1, p. 469) : P'_r parallèle au fil et mode qui gouverne, 180 valeurs | `test_verifier_bois_sur_plaques_d_acier.py` |
| `boulons-bois-sur-bois-type-1-vol1-p436.json`, `-type-3-vol1-p442.json`, `-type-4-vol1-p445.json`, `-type-5-vol1-p448.json` | Boulons de 1/2 po, bois É-P-S sur bois É-P-S, cisaillement simple et double, éléments parallèles ou perpendiculaires (vol. 1, p. 436, 442, 445 et 448) : P'_r et mode qui gouverne, 1659 valeurs | `test_verifier_bois_sur_bois.py` |
| `fendage-bois-de-sciage-vol1-p483.json` | Fendage du bois de sciage (vol. 1, p. 483) : QS'_ri par mm d'épaisseur, 48 valeurs | `test_art_12_4_4_ruptures_fragiles_validation_manuel_cwc.py` |
| `clous-et-plaques-vol1-p374-384.json` | Tableaux de sélection de clous, plaque d'acier, contreplaqué ou OSB sur bois de sciage (vol. 1, p. 374 à 384, pages de pénétration maximale) : résistance d'un clou, 680 valeurs | `test_art_12_9_3_validation_manuel_cwc.py` |
| `vis-a-bois-arrachement-vol1-p401.json` | Vis à bois (vol. 1, p. 401) : phi y_w et P_pt, 56 valeurs | `test_art_12_11_validation_manuel_cwc.py` |
| `vis-a-bois-laterale-bois-vol1-p408.json`, `-osb-vol1-p411.json`, `-acier-mince-vol1-p412.json` | Tableaux de sélection de vis, cisaillement simple (vol. 1, p. 408, 411 et 412) : N'_r n_s, 248 valeurs | `test_art_12_11_validation_manuel_cwc.py` |
| `tire-fond-lateral-bois-vol1-p502.json`, `-acier-vol1-p503.json` | Tableaux de sélection de tire-fond, cisaillement simple (vol. 1, p. 502 et 503) : P'_r et Q'_r, 400 valeurs | `test_art_12_6_validation_manuel_cwc.py` |
| `tire-fond-arrachement-vol1-p494-499.json` | Tire-fond à l'arrachement (vol. 1, p. 494 à 499) : pénétration maximale (20 valeurs), longueur de la pointe et exemple 1 | `test_verifier_arrachement_des_tire_fond.py` |
| `action-de-groupe-vol1-p543-544.json` | Tableaux 7.21 et 7.22 (vol. 1, p. 543 et 544) : nombre effectif d'attaches par file, n_Fe = n x J_G, 396 valeurs | `test_art_12_2_2_3_4_action_de_groupe.py` |
| `poteaux-au-feu-gros-bois-vol1-p852-860.json` | Tableaux de sélection de poteau pour la résistance au feu, gros bois d'œuvre, Douglas-mélèze n° 1 et n° 2 (vol. 1, p. 852 et 860) : P_r, 420 cases | `test_art_B_6_3_validation_manuel_cwc.py` |
| `poutres-au-feu-gros-bois-vol1-p820.json` | Tableau de sélection de poutre pour la résistance au feu, gros bois d'œuvre, 60 min (vol. 1, p. 820) : V_r, 34 valeurs | `test_art_B_6_3_validation_manuel_cwc.py` |

Les tests du chapitre 6 sont dans
`tests/moteur/normes/csa_o86_19/ch_6_bois_de_sciage/art_6_5_calcul_des_resistances/` ; ceux du chapitre 12, dans
le dossier de leur article, sous `tests/moteur/normes/csa_o86_19/ch_12_assemblages/` ;
ceux de la résistance au feu, dans `tests/moteur/normes/csa_o86_19/annexe_B_resistance_au_feu_des_elements_en_bois_de_grande_section_transversale/`.
