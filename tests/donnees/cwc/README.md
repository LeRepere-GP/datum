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
| `clous-et-plaques-vol1-p374-384.json` | Tableaux de sélection de clous, plaque d'acier, contreplaqué ou OSB sur bois de sciage (vol. 1, p. 374 à 384, pages de pénétration maximale) : résistance d'un clou, 680 valeurs | `test_art_12_9_3_validation_manuel_cwc.py` |
| `vis-a-bois-arrachement-vol1-p401.json` | Vis à bois (vol. 1, p. 401) : phi y_w et P_pt, 56 valeurs | `test_art_12_11_validation_manuel_cwc.py` |
| `vis-a-bois-laterale-bois-vol1-p408.json`, `-osb-vol1-p411.json`, `-acier-mince-vol1-p412.json` | Tableaux de sélection de vis, cisaillement simple (vol. 1, p. 408, 411 et 412) : N'_r n_s, 248 valeurs | `test_art_12_11_validation_manuel_cwc.py` |
| `poteaux-au-feu-gros-bois-vol1-p852-860.json` | Tableaux de sélection de poteau pour la résistance au feu, gros bois d'œuvre, Douglas-mélèze n° 1 et n° 2 (vol. 1, p. 852 et 860) : P_r, 420 cases | `test_art_B_6_3_validation_manuel_cwc.py` |
| `poutres-au-feu-gros-bois-vol1-p820.json` | Tableau de sélection de poutre pour la résistance au feu, gros bois d'œuvre, 60 min (vol. 1, p. 820) : V_r, 34 valeurs | `test_art_B_6_3_validation_manuel_cwc.py` |

Les tests du chapitre 6 sont dans
`tests/moteur/normes/csa_o86_19/ch_6_bois_de_sciage/art_6_5_calcul_des_resistances/` ; ceux du chapitre 12, dans
le dossier de leur article, sous `tests/moteur/normes/csa_o86_19/ch_12_assemblages/` ;
ceux de la résistance au feu, dans `tests/moteur/normes/csa_o86_19/annexe_B_resistance_au_feu_des_elements_en_bois_de_grande_section_transversale/`.
