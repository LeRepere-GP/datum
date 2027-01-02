# Architecture de Datum

**Datum, par Le Repère Ingénierie** : application web de calcul de charpentes.

Ce document fixe la structure de l'application **avant** d'écrire de nouvelles fonctions. Une modification
de cette structure doit d'abord être discutée avec l'utilisateur, puis notée ici.

---

## 1. Vision et objectifs

- **Datum, par Le Repère Ingénierie** : une **application web** de calcul de charpentes, accessible en tout temps sur **ordinateur** et sur
  **mobile (iPhone)**.
- **CSA O86** (bois) d'abord, puis **CSA S16** (acier), **CSA A23.3** (béton) et le **CNB** (charges et
  combinaisons).
- **Plusieurs éditions** de chaque norme : on travaille dans l'édition choisie et les anciennes éditions
  restent utilisables.
- Des **images 2D** et des **modèles 3D interactifs en temps réel** (ex. assemblage boulonné). Les
  fonctions 3D les plus lourdes peuvent être réservées à l'ordinateur ; le mobile garde les calculs et la 2D.
- Des **notes de calcul en PDF**, complètes, simples et lisibles, pour l'archivage.
- **Projets enregistrés en fichiers `.datum`** chez l'utilisateur, sans copie gardée par Datum (section 9).
- Plus tard : **comptes clients** avec abonnement mensuel ou annuel, une **synchronisation chiffrée et
  temporaire** des projets entre appareils (section 11) et une **version gratuite de démonstration**.

## 2. Principes

1. **Le code suit la norme** : mêmes chapitres, mêmes articles, même ordre, mêmes symboles.
2. **Le moteur de calcul est indépendant de l'interface.** Il est en Python, sans aucune dépendance à
   l'interface. L'interface ne contient aucune logique de calcul.
3. **Fonctions simples d'abord** (un calcul de la norme chacune), puis des fonctions de vérification
   qui les combinent.
4. **Chaque vérification produit une trace** (article, formule, valeurs, résultat). Cette trace sert à
   l'affichage du détail, à la note de calcul PDF et aux tests.
5. **Chaque édition est autonome**, mais réutilise le code des éditions précédentes quand un article ne
   change pas.
6. **Tout est en français**, sans accents dans les noms de fichiers, de dossiers et de fonctions.

---

## 3. Vue d'ensemble du dépôt

```
moteur/                     ← moteur de calcul Python (aucune dépendance à l'interface)
  commun/                   ← outils partagés par toutes les normes
    resultat.py             ← trace d'une vérification (section 8)
    registre.py             ← catalogue des calculs offerts par édition (section 9)
    resume.py               ← résumé des vérifications faites (section 8, issue #85)
    unites.py               ← conversions d'affichage et saisie des champs (section 8)
    calculatrice.py         ← calculatrice d'unités, outil indépendant (section 8, issue #100)
    piece.py                ← lecture du texte de la boîte « Pièce » (section 8, datum-retours #20)
  normes/
    csa_o86_19/             ← bois, édition 2019 (section 5)
    csa_o86_24/             ← bois, édition suivante (plus tard)
    csa_s16_19/             ← acier (plus tard)
    csa_a23_3_19/           ← béton (plus tard)
    cnb_2020/               ← CNB : charges et combinaisons (plus tard)
api/                        ← API web (Starlette) qui expose le moteur
web/                        ← interface web (section 10)
tests/                      ← pytest, même arborescence que moteur/ et api/
  donnees/cwc/              ← tableaux du manuel CWC transcrits à la main (valeurs attendues des tests)
Accueil.py, pages/          ← interface Streamlit actuelle, conservée jusqu'au remplacement
bureau/                     ← calculatrice d'unités de bureau (Tkinter, exécutable Windows par PyInstaller)
ARCHITECTURE.md, CLAUDE.md, README.md, REVIEW.md   ← REVIEW.md : consignes de revue de code des PR
```

---

## 4. Nommage

### Fichiers et dossiers

Un nom Python ne peut pas commencer par un chiffre : on utilise des préfixes courts. Les accents sont
retirés des noms de fichiers (macOS et Linux n'encodent pas toujours les lettres accentuées de la même
façon).

| Élément de la norme | Préfixe | Exemple |
|---|---|---|
| Norme et édition | aucun | `csa_o86_19/` |
| Chapitre | `ch_` | `ch_6_bois_de_sciage/` |
| Article | `art_` | `art_6_5_5_resistance_a_la_compression_parallele_au_fil.py` |
| Annexe | `annexe_` | `annexe_A_renseignements_supplementaires_et_autres_methodes/` |
| Tableau | `tableau_` | `tableau_A_11_valeurs_de_densite.py` |

- Les points du numéro deviennent des `_` (6.5.5 → `6_5_5`).
- Le **titre complet** de l'article est repris de la version française de la norme, sans accents, en
  minuscules, avec des `_` (« d'œuvre » → `d_oeuvre`).
- **Un article dont des sous-articles sont codés devient un dossier** du même nom, qui contient un
  fichier par sous-article. Exemple : `art_6_5_calcul_des_resistances/` contient
  `art_6_5_3_resistance_au_moment_de_flexion.py`.
- **Les chapitres ou articles sans formule n'ont pas de dossier** (ex. chapitres 1, 2 et 4).
- Les dossiers sont créés **au fur et à mesure** du développement, en suivant le plan de la section 5.

### Fonctions et variables : symboles de la norme

Les fonctions et variables portent **le symbole de la norme**, tel que défini à l'article **3.2**, en
respectant **les majuscules et les minuscules**. Le `_` sépare le symbole de son indice.

| Norme | Code | Note |
|---|---|---|
| f_c | `f_c` | résistance **prévue** (minuscule) |
| F_c | `F_c()` | résistance **corrigée** (majuscule) |
| K_Zc, K_C, C_C | `K_Zc()`, `K_C()`, `C_C()` | |
| P_r, Q_r, M_r, V_r | `P_r()`, `Q_r()`, `M_r()`, `V_r()` | |
| Q'_r, A'_b | `Q_r_prime()`, `A_b_prime()` | l'apostrophe est interdite en Python |
| E_05, A_b, L_e | `E_05`, `A_b`, `L_e` | |
| ϕ | `phi` | |

Quand un calcul n'a pas de symbole dans la norme, on utilise un nom descriptif en français sans
accents (ex. `categorie_de_bois()`).

---

## 5. Plan complet de CSA O86:19

Chapitres et articles de 2e niveau de la norme. Les articles marqués « dossier » seront découpés en un
fichier par sous-article. Les chapitres 1, 2 et 4 ne contiennent pas de formule et n'ont pas de dossier.

```
moteur/normes/csa_o86_19/
  base_de_donnees/                             ← tableaux de la norme (section 6, règle 7)
    tableaux/<table>.csv                       ← seule source des valeurs (un CSV par table, Excel)
    structure.sql                              ← colonnes, types et contraintes (aucune donnée)
    construction.py                            ← génère csa_o86_19.<empreinte>.db (pas dans git)
  element.py                                   ← structure partagée d'un élément (section 7)

  ch_3_definitions_symboles_espacements_et_dimensions/
    art_3_2_symboles.py
    art_3_3_espacements_et_dimensions.py

  ch_5_conception_generale/
    art_5_1_calculs_aux_etats_limites.py
    art_5_2_charges.py                         (lien avec le CNB)
    art_5_3_conditions_et_coefficients_influant_sur_la_resistance.py
    art_5_4_exigences_relatives_a_la_tenue_en_service/          (dossier : 5.4.1 à 5.4.6)
    art_5_5_effort_de_contreventement_lateral_sur_les_membrures_d_ame_en_compression_des_fermes_de_toit_en_bois.py
    art_5_6_resistance_au_feu.py

  ch_6_bois_de_sciage/
    art_6_2_materiaux.py
    art_6_3_resistances_prevues_et_modules_d_elasticite.py
    art_6_4_coefficients_de_correction.py
    art_6_5_calcul_des_resistances/                             (dossier : 6.5.1 à 6.5.12)
    art_6_6_etats_limites_de_tenue_en_service.py

  ch_7_bois_lamelle_colle/
    art_7_2_materiaux.py
    art_7_3_resistances_prevues_et_modules_d_elasticite.py
    art_7_4_coefficients_de_correction.py
    art_7_5_calcul_des_resistances/                             (dossier : 7.5.1 à 7.5.12, dont K_L en 7.5.6)
    art_7_6_etats_limites_de_tenue_en_service.py

  ch_8_bois_lamelle_croise/
    art_8_2_materiaux.py
    art_8_3_coefficients_de_correction.py
    art_8_4_calcul_des_resistances/                             (dossier : 8.4.1 à 8.4.8)
    art_8_5_etats_limites_de_tenue_en_service.py

  ch_9_panneaux_structuraux/
    art_9_2_materiaux.py
    art_9_3_resistances_prevues.py
    art_9_4_coefficients_de_correction.py
    art_9_5_calcul_des_resistances/                             (dossier : 9.5.1 à 9.5.8)

  ch_10_elements_de_charpente_composites/
    art_10_3_exigences_relatives_aux_joints_transmetteurs_de_contraintes.py
    art_10_4_coefficient_de_correction_pour_joints_x_j.py
    art_10_5_poutres_a_ames_en_contreplaque_et_en_panneaux_osb/  (dossier : 10.5.1 à 10.5.9)
    art_10_6_panneaux_a_revetement_travaillant.py

  ch_11_structures_resistantes_aux_charges_laterales/
    art_11_3_calcul_des_murs_de_refend_et_des_diaphragmes_a_ossature_legere/
    art_11_4_considerations_relatives_au_calcul_des_murs_de_refend_a_ossature_legere/
    art_11_5_coefficients_de_correction_de_resistance_pour_les_murs_de_refend_et_les_diaphragmes_a_ossature_legere/
    art_11_6_resistance_des_murs_de_refend_et_des_diaphragmes_a_ossature_legere.py
    art_11_7_fleche_des_murs_de_refend_et_des_diaphragmes_a_ossature_legere.py
    art_11_8_considerations_relatives_au_calcul_parasismique_des_murs_de_refend_et_des_diaphragmes_a_ossature_legere/
    art_11_9_calcul_des_murs_de_refend_et_des_diaphragmes_en_bois_lamelle_croise/

  ch_12_assemblages/
    art_12_2_exigences_generales.py
    art_12_3_anneaux_fendus_et_disques_de_cisaillement/
    art_12_4_boulons_et_goujons/
    art_12_5_goujons_forces/
    art_12_6_tire_fond/
    art_12_7_rivets_pour_bois/
    art_12_8_connecteurs_metalliques/
    art_12_9_clous_et_pointes/
    art_12_10_etriers_a_solives.py
    art_12_11_vis_a_bois/

  ch_13_ouvrages_en_pilots_de_bois/
    art_13_2_materiaux.py
    art_13_3_resistances_prevues_et_modules_d_elasticite.py
    art_13_4_coefficients_de_correction.py
    art_13_5_calcul_des_resistances/

  ch_14_ouvrages_en_poteaux/
    art_14_2_materiaux.py
    art_14_3_resistances_prevues.py
    art_14_4_coefficients_de_correction.py
    art_14_5_calcul_des_resistances/

  ch_15_produits_proprietaires_en_bois_de_charpente_calcul/
    art_15_2_solives_en_i_prefabriquees_en_bois.py
    art_15_3_bois_de_charpente_composite.py

  ch_16_produits_proprietaires_en_bois_de_charpente_materiaux_et_evaluation/
    (seulement si des calculs sont requis : il s'agit surtout d'évaluation de produits)

  annexe_A_renseignements_supplementaires_et_autres_methodes/
    art_A_5_…/  art_A_6_…/  art_A_8_…/  …       ← même arborescence que les chapitres
    tableaux/                                   ← tableaux de l'annexe (A.1, A.2, A.3, A.11, …)

  annexe_B_resistance_au_feu_des_elements_en_bois_de_grande_section_transversale/
```

Les **annexes sont à la fin**, comme dans la norme. L'annexe A reprend l'arborescence des chapitres,
puisque ses articles portent les mêmes numéros (A.6.5.5.1 complète 6.5.5).

---

## 6. Contenu d'un fichier `art_`

```python
"""
CSA O86:19 – 6.5.5 Résistance à la compression parallèle au fil.

    6.5.5.2.2 Élancement, C_C
    6.5.5.2.4 Résistance pondérée à la compression sous charge axiale (F_c, K_Zc, P_r)
    6.5.5.2.5 Coefficient d'élancement, K_C
"""

def C_C(L_e: float, d: float) -> float:
    """
    6.5.5.2.2 Élancement, C_C.

    C_C = L_e / d <= 50

    Args:
        L_e (float): Longueur effective associée à la dimension, mm.
        d (float): Dimension dans la direction du flambage, mm.

    Returns:
        float: C_C.
    """
```

1. La **docstring du fichier** donne le numéro et le titre de l'article, puis la liste de ses
   sous-articles, dans l'ordre.
2. Les fonctions sont **dans l'ordre d'apparition des formules dans la norme**, autant que possible.
3. La docstring de chaque fonction commence par **le numéro et le titre exacts**, puis donne **la formule**,
   les arguments avec leurs unités et la valeur retournée.
4. **Fonctions simples d'abord** (elles retournent un nombre), puis, **à la fin du fichier**, les
   **fonctions de vérification**, qui les combinent et retournent un `Resultat` (section 8).
5. Une fonction ne recopie jamais la formule d'une autre : elle l'appelle.
6. Une valeur invalide lève `ValueError` avec un message clair qui cite l'article.
7. Les **tableaux** sont lus dans la base de données de l'édition par une fonction du fichier de
   l'article (ou de l'annexe) qui contient le tableau.
   Les valeurs sont gardées dans un CSV par table (`base_de_donnees/tableaux/`), seule source ; la base
   SQLite lue par `lire()` en est générée automatiquement (`construction.py`, décision de Gabriel, 17 déc.
   2026) : chaque changement de valeur est révisable ligne par ligne dans GitHub.

---

## 7. Structure partagée : `element.py`

Une petite structure (`dataclass`) regroupe les données d'un élément qui reviennent dans plusieurs
articles (ex. `b`, `d`, nombre de plis, bois vert). Son contenu exact sera fixé pendant la migration,
selon ce dont les articles ont réellement besoin. Les fonctions simples gardent des arguments explicites
(symboles de la norme). Seules les fonctions de vérification reçoivent l'élément.

---

## 8. Trace des calculs et notes de calcul PDF

### La trace : `Resultat`

Chaque fonction de vérification retourne un `Resultat` (`moteur/commun/resultat.py`) :

- les **entrées** (avec symboles et unités) ;
- une liste d'**étapes**. Chaque étape contient : l'article, une description, la **formule en LaTeX**
  (symboles), la **formule avec les valeurs remplacées** (en LaTeX), le **résultat** et son unité ;
- la **vérification** finale : charge pondérée, résistance pondérée, ratio, respecté ou dépassé ;
- des **notes** facultatives : texte de la norme sans valeur calculée, affiché sous le calcul dans
  l'interface et après les étapes dans la note PDF (ex. exigences d'assemblage de 6.5.5.4, que Datum ne
  vérifie pas : décision de l'utilisateur, issue #32) ;
- la **figure** de l'élément (voir plus bas) ;
- l'**édition de la norme** utilisée.

Cette trace est la **source unique** pour :

1. le détail affiché dans l'interface (« Voir plus ») ;
2. la **note de calcul PDF** ;
3. les tests.

### La note de calcul PDF (format validé avec l'utilisateur)

**En-tête, sur chaque page** :

| Champ | |
|---|---|
| Datum, par Le Repère Ingénierie (logo) | |
| Nom du client | |
| Nom du projet | |
| Adresse du projet | |
| Numéro de dossier (ou de projet) | |
| Date | |
| Norme et édition (ex. CSA O86:19) | |
| Nom de l'ingénieur et numéro de membre OIQ | |
| **Zone pour les initiales et le sceau** | sur chaque page |
| Numéro de page | |

**Contenu de chaque vérification** :

1. le titre (ex. « Compression parallèle au fil — Poteau P-1 ») ;
2. une **figure schématique** de l'élément (pas à l'échelle) ;
3. un tableau des **données** (section, dimensions, résistances prévues, coefficients, charges), en
   colonnes : symbole, valeur, description, source ;
4. **toutes les étapes de calcul**, chacune avec : l'article, la description, **la formule**, **la formule
   avec les valeurs**, puis **le résultat** ;
5. la vérification finale (ratio en %, respecté ou dépassé).

Un calcul de plus d'une page a son résultat (et les commentaires de l'ingénieur, à côté) **seulement sur sa
dernière page** (demande de Gabriel, 2 janv. 2027) ; les pages d'avant servent au calcul au complet. Le
gabarit mesure les étapes pour trouver celles qui vont sur chaque page.

**Page résumé** (issue #85, simplifiée par datum-retours #22), au début de la note s'il y a 2
vérifications faites ou plus : une ligne par vérification **offerte au compte**, faite ou non, dans
l'ordre des onglets. Colonnes : article, charge pondérée, résistance pondérée (métrique seulement, pour
garder le tableau compact), ratio et statut. Statuts : « Conforme », « Non conforme », « Charge
manquante » (résistance calculée et affichée, charge et ratio « — » ; « Flèche manquante » pour 5.4) et « Non calculé » (tout à « — »).
Une vérification non offerte au compte est absente ; une vérification faite mais exclue de la note
(décochée) est absente du résumé de la note. La vérification qui gouverne (ratio le plus élevé) est en
gras et chaque article renvoie à sa page. Les lignes viennent de `moteur/commun/resume.py`
(`resume_des_verifications_offertes()`, aucun nouveau calcul) ; le même tableau est affiché dans
l'interface, au-dessus de la note de calcul. Les commentaires généraux de l'ingénieur vont sur la page
résumé seulement (sinon, sur la page de la vérification).

**Commentaire par calcul** (datum-retours #21) : chaque onglet a sa boîte « Commentaires pour la note »
(un commentaire par onglet). Il est imprimé en bas de la page de la première vérification de cet onglet,
sous le titre « Commentaires », à gauche de la vérification. C'est une donnée de la note, pas du calcul :
il n'entre pas dans la trace (`Resultat`). L'en-tête de la note est dans une section repliable,
à la fin de chaque page de calcul, juste avant la note (moins de défilement avant le calcul).

**Parcours guidé** (choix de Gabriel, 1er janv. 2027 ; `interface_parcours.py`) : la page Bois de sciage suit des
étapes dans l'ordre logique (calcul, pièce, conditions, données et charge), une seule ouverte à la fois. Une étape
faite est repliée en une ligne modifiable ; le résultat reste visible, à droite avec la figure sur un ordinateur
(l'usage principal) et au bas de l'écran sur un cellulaire ; à la fin, les autres
résistances de la pièce sont en liste. Tous les calculs sont visibles dans une grille, par partie de la norme. Les
champs repliés sont cachés par le CSS, jamais retirés : Streamlit remettrait leur valeur par défaut.

Les **formules sont écrites en LaTeX** dans la trace. Elles sont affichées avec KaTeX dans l'interface
et rendues proprement dans le PDF.

**Production du PDF** (décision de l'utilisateur, issue #50) : **Typst** (paquet Python `typst`), avec
l'extension **mitex** pour rendre les formules LaTeX de la trace. Le module est
`moteur/commun/note_de_calcul/` : `produire_pdf()` reçoit des `Resultat` et l'en-tête et le gabarit
`gabarit.typ` fait la mise en page. Format **Lettre (8.5 × 11 po)**. Les vérifications à inclure sont
choisies par cases à cocher. mitex 0.2.7 (licence Apache-2.0) est inclus dans le dépôt
(`note_de_calcul/mitex/`), pour ne dépendre d'aucun téléchargement.

### Figures schématiques

Chaque vérification a une **figure schématique**, pas à l'échelle, qui montre l'élément et la charge.
Exemple : pour la compression parallèle au fil, une colonne de bois comprimée dans le sens du fil, avec
la charge P_f, la longueur L et la section b × d.

- Les figures sont des **SVG**, dessinées à partir des données de l'élément (dimensions, charge…).
- La même figure sert dans l'interface et dans la note de calcul PDF.
- Module : `moteur/commun/figures.py`. `figure(resultat, principale, accent)` lit les valeurs dans la
  trace (`Resultat`) et retourne le SVG (None si la vérification n'a pas encore de figure) :
  éléments, attaches et appuis en noir pour tous les comptes, charges et cotes dans l'accent du compte.
  Les cotes donnent les **symboles** des variables du calcul, **sans valeurs** : les valeurs sont dans le
  tableau des données (issue #62).
- Dans l'interface, la figure est affichée **dès l'ouverture de l'onglet**, avant d'entrer les valeurs :
  `figure_avant_le_calcul(article, plis, principale, accent)` la dessine sans trace (seul le nombre de
  plis est nécessaire). Une fois la vérification faite, la figure tirée de la trace la remplace.
- **Section de l'élément** (retour datum-retours#12) : dans l'interface, la section (plis, b, d) est
  affichée **une seule fois, dans « Matériaux »** (`section_de_l_element(plis, principale, accent)`, cote b
  sur toute la largeur : b = « largeur de l'élément », 3.2). Les onglets montrent l'élévation seulement
  (`figure(..., avec_section=False)`). Les figures de 6.5.6 gardent leur section, qui montre la largeur
  d'appui b. La **note PDF** garde la section dans chaque vérification (chaque page reste complète).
  Dans l'interface, toutes les figures sont à la même échelle (`largeur_de_la_vue(svg)`).
- Petites icônes des types de calcul (sans texte) : `marque/icones/`.
- Convention de dessin : une pièce de bois **vue en bout** (fil d'extrémité) porte un **X** (figure 6.1 de
  la norme) ; vue de côté, un rectangle simple. Les **appuis** sont hachurés (appui quelconque, pas
  nécessairement une pièce de bois).

### Unités : métriques et impériales

- **Tous les calculs se font en unités métriques**, comme dans les normes (mm, N, MPa, kN, kN·m).
  Aucune conversion à l'intérieur du moteur ni des formules.
- Les unités impériales servent **uniquement à l'affichage pour l'utilisateur** : les **entrées** et les
  **résultats**. La conversion se fait à l'entrée (impérial → métrique) et à l'affichage
  (métrique → impérial), jamais ailleurs.
- **Bascule métrique / impérial en tout temps** pour toutes les grandeurs : dimensions (mm / po),
  longueurs (mm ou m / pi), forces (kN / lb), moments (kN·m / lb·po), contraintes (MPa / psi), etc.
- La **note de calcul indique les deux unités** pour les données et les résultats, par exemple
  `b = 38 mm (1.50 po)` et `P_r = 12.62 kN (2837 lb)`. Les étapes intermédiaires restent en métrique,
  comme dans la norme.
- **Saisie des valeurs : calculatrice avec unités** (retour datum-retours#10, PR #99) : une fonction
  générale du moteur, `moteur/commun/unites.lire_grandeur(texte, grandeur, imperial_par_defaut)`, reçoit
  le texte entré et rend la valeur métrique utilisée dans les calculs (mm, kN, kN·m). Unités mélangées,
  pieds, pouces et fractions (« 8' 6" », « 3 pi 2 1/4 po », « 8 pi 38 mm »), forces et moments (« 1124 lb »,
  « 40 000 lb·po »), opérations + - * / ^ % et parenthèses (« (2+3)/2 po », « 8 pieds + 36 po - 50 mm »,
  « 50% de 4 po » : « de » après un pourcentage veut dire « fois »).
  « - » est toujours une soustraction. Notation scientifique acceptée (« 1e3 mm », « 1.5E-3 m ») ; pas de
  plafond, mais un nombre infini est refusé. Décimales avec un point ou une virgule ; la virgule est toujours
  décimale (« 1,500 » = 1.5) ; milliers avec une espace (« 40 000 »). Une unité à la toute fin s'applique au résultat si le reste n'a
  pas d'unité ; un nombre sans unité dans une somme prend l'unité voisine ; un résultat sans unité prend
  l'unité par défaut. Multiplication : la même unité des deux côtés n'est comptée qu'une fois
  (« 2 po * 3 po » = 6 po) ; deux unités différentes sont refusées. Les unités sont vérifiées (des kN dans
  un champ de longueur sont refusés). Un refus donne un message court avec la raison.
  Analyse par descente récursive, sans `eval()`. `ecrire_pouces()` et `ecrire_pieds_pouces()` écrivent les
  longueurs au 1/16 po près, sans tiret (« 8 pi 6 1/2 po »). Ces fonctions ne dépendent pas de
  l'interface : la future interface web et une future calculatrice d'unités les utiliseront aussi.
- **Calculatrice d'unités** (issue #100) : `moteur/commun/calculatrice.calculer(texte)`, outil indépendant des
  calculs de la norme. Mêmes règles de saisie que les champs, avec une analyse dimensionnelle complète
  (exposants de longueur et de force ; unités de base mm et N) : aires, volumes, moments d'inertie, forces,
  moments, charges réparties, pressions et contraintes, poids volumiques. Les produits sont permis
  (« 3 pi * 4 pi » = 12 pi²), « sur » divise par tout le produit qui suit (« 400 lb sur 3 po x 3 1/4 po »),
  l'unité de sortie s'écrit à la fin (« en kPa », « -> m² ») et sa dimension est vérifiée. Les champs des
  calculs gardent `lire_grandeur()` et ses vérifications. Page Streamlit : `pages/2_Calculatrice d unites.py`
  (résultat dans les unités proposées pour la dimension, avec 3 chiffres significatifs par défaut (datum-retours #24), au choix
  de 1 à 10 ; historique de la séance), au menu seulement pour un compte qui y a accès (`calculatrice_unites`, ACCES_GROUPE_LANTIER.md).
  Les textes du résultat (`textes_du_resultat()`) sont dans le moteur, partagés avec la **calculatrice de
  bureau** (`bureau/calculatrice_unites.py`) : petite fenêtre Tkinter à garder ouverte pendant le travail,
  avec les mêmes calculs et le même affichage que la page (thème sombre aux couleurs de la marque, taille
  fixe, premier plan par défaut, résultat affiché pendant la frappe). Composants
  dessinés et animations discrètes dans `bureau/composants.py` ; calculs des animations (`bureau/animation.py`),
  images des reliefs (`bureau/relief.py`), couleurs (`bureau/couleurs.py`) et logique sans fenêtre
  (historique, `bureau/historique.py`) testés seuls. L'exécutable Windows (`Datum-Calculatrice.exe`) est construit par
  PyInstaller (`bureau/construire_exe.py`, `requirements-bureau.txt`) sur GitHub
  (`.github/workflows/calculatrice-bureau.yml`), vérifié (`--verification`) et publié en artefact.
- **Page d'accueil** (issue #128) : `pages/0_Accueil des outils.py`, page d'ouverture de l'application
  (`default=True` dans `Accueil.py`). La connexion s'y fait ; une fois connecté, une présentation de Datum,
  l'avertissement du README et **une tuile par outil offert au compte** (liste `OUTILS` de la page : un
  nouvel outil s'y ajoute et dans `PAGES` d'`Accueil.py`). Le menu de la barre latérale est caché avant la
  connexion, puis affiché pour changer d'outil. Le fichier ne s'appelle pas `0_Accueil.py` : Streamlit
  réserve déjà l'adresse `/Accueil` au point d'entrée.
- **Page Tenue en service** (demande de Gabriel du 1er janv. 2027) : `pages/4_Tenue en service.py`, la flèche (5.4.2
  et 5.4.3). À part de la page Bois de sciage, réservée au chapitre 6 ; aucune entrée en commun avec elle.
  Même disposition que le parcours guidé (résultat toujours visible), mais sans étapes à replier : quelques champs
  seulement, tous à l'écran (`commencer_sans_etapes()` et `resultat_sans_etapes()`).
- **Résistance au feu** (décisions de Gabriel du 1er janv. 2027) : une case à cocher dans les calculs de la page Bois de
  sciage (`interface_feu.py`), pas une page. Le moteur cherche la durée, minute par minute
  (`art_B_7.degre_de_resistance_au_feu()`) ; rien n'est calculé si la case n'est pas cochée. Le module ne connaît que la
  section, D, L et une fonction du moteur : il servira au bois lamellé-collé et au bois lamellé-croisé.
- **Page Assemblages** (datum-retours #30, accord de l'utilisateur du 22 déc. 2026) : `pages/3_Assemblages.py`,
  chapitre 12, un onglet par type d'attache (clous, vis, boulons et tire-fond), avec sa tuile. Chaque élément a ses propres
  entrées (épaisseur, bois), indépendantes de la page Bois de sciage. Les deux pages partagent
  `interface_commune.py` (résistance et vérification, titre d'onglet, charges de K_D) et `interface_note.py`
  (en-tête, résumé, commentaires et note PDF).
- **Interface Streamlit** : `interface_unites.py` (à la racine, couche d'interface). Chaque champ est un
  texte libre (`champ()`), qui garde le texte entré et affiche dessous la valeur
  retenue. Deux bascules dans la barre latérale (« Unités » : dimensions, en impérial au départ ;
  charges, en métrique au départ) donnent l'unité des nombres sans unité ; une valeur déjà entrée garde son
  sens si on les change. Les charges, les résistances et les contraintes sont affichées
  **dans l'unité choisie seulement** (Gabriel, 1er janv. 2027 ; la note PDF garde les deux) et les dimensions dans
  les deux (`texte()` ; `latex()` dans
  `\text{}` pour garder les espaces), avec une espace insécable entre les milliers, ex.
  « 14.34 kN », « 38 mm (1-1/2 po) ».
  Les dimensions nominales (« 2x6 ») et les dimensions brutes restent en po.
- **Boîte « Pièce »** (datum-retours #20) : une seule boîte de texte libre remplace les champs bois vert,
  dimensions brutes, b, d et nombre de plis (retirés). Ex. « 2x10 », « 2 2x6 » ou « 2-2x6 » (plis),
  « 4x4 vert », « 5 1/4 x 8 7/16 », « 2x6 brut », « 89 x 140 mm ». Deux étapes, sans logique dans
  l'interface : `moteur/commun/piece.lire_piece()` lit le texte seulement (plis, nombres, unité, mots-clés
  « vert », « sec », « brut » ; tout autre mot est refusé), puis
  `tableau_A_3.dimensions_de_la_piece()` donne les dimensions nettes. Lecture (décisions de l'utilisateur) :
  en mm, dimensions réelles ; avec « brut », brutes ; sinon nominales du tableau A.3 si les deux
  dimensions y sont pour ce bois (sec ou vert) ; sinon (non entière ou absente du tableau) brutes, sans
  mot-clé. L'ordre est celui du texte (largeur d'un pli, puis hauteur). Plis : 1 à 5. L'interface affiche
  toujours sous la boîte ce qu'elle a compris (« Compris : 2 plis de 2x6, sec, dimensions nominales
  (tableau A.3) : b = 2 × 38 mm = 76 mm, d = 140 mm »).

## 9. Éditions de la norme

- **Chaque édition est un dossier autonome** (`csa_o86_19/`, `csa_o86_24/`…), avec sa propre base de
  données.
- **Article inchangé** : le fichier de la nouvelle édition importe les fonctions de l'édition précédente,
  sans copier le code.
- **Article modifié** (marqué Δ dans la norme) : il a sa propre version dans la nouvelle édition.
- **Chapitre ou article nouveau** : il n'existe que dans la nouvelle édition.
- **Chapitre ou article retiré** : il est simplement absent de la nouvelle édition.
- **Registre** (`moteur/commun/registre.py`) : chaque édition déclare la liste des calculs qu'elle offre
  (identifiant, article, titre, entrées). L'interface n'affiche que les calculs de l'édition choisie.
- **Tests par édition** : chaque édition a ses propres tests. Les anciennes éditions restent testées.
- Un **projet sauvegardé** garde l'édition utilisée, ainsi que les **entrées** (pas les résultats) : les
  résultats sont recalculés avec la même édition.
- **Fichier `.datum`** (issue #85, étape 2, option A) : `moteur/commun/projet.py`. Un `Projet` (en-tête de
  la note, liste d'`Element`) est écrit en JSON (`vers_json()`) avec un numéro de format et relu
  (`depuis_json()`) avec validation complète : un fichier invalide est refusé au complet. Chaque `Element`
  garde son nom, son édition et ses données d'entrée seulement. `resume_du_projet()` donne une ligne par
  élément (sa vérification qui gouverne), à partir des traces recalculées.
  **Entrées gardées** (décision de l'utilisateur, PR #105) : les choix tels qu'entrés dans la page
  (essence, classe, dimensions nominales, plis, durée, milieu humide, charges, appuis…), **jamais les
  coefficients déduits** (K_D, K_H, K_Z…) : ils sont recherchés de nouveau dans les tableaux à
  l'ouverture, pour qu'un correctif profite aux projets rouverts. Une valeur entrée par l'ingénieur
  lui-même (ex. K_e avec « Autre ») est gardée telle quelle. Le fichier note aussi la version de Datum
  (`moteur.VERSION`, PR #106), pour information seulement : les calculs sont toujours refaits.
  **Confidentialité** (décision de l'utilisateur, PR #105) : le fichier est **téléchargé** sur l'ordinateur
  de l'utilisateur, à l'endroit qu'il choisit et **rouvert** à partir de là. L'application **ne garde
  aucune copie** des projets ni de leurs données, qui peuvent être confidentielles : le fichier téléversé
  n'est lu qu'en mémoire, le temps de refaire les calculs.

---

## 10. Interface web

**Technologie** : API en Python (`api/`, avec **Starlette**, déjà installé avec Streamlit : aucune dépendance de plus) et
pages en **HTML, CSS et JavaScript simples** (`web/`), sans React ni étape de construction (décision de Gabriel, 24 déc.
2026 : « notre méthode plus rapide et plus adaptable »). Première page : assemblages (`web/assemblages/`,
`api/assemblages.py`). En local : `DATUM_SANS_CONNEXION=1 uvicorn api.application:application`. Mot de passe exigé en ligne
(`api/connexion.py`).

**Disposition des pages de calcul** (Gabriel, 2 janv. 2027) : une seule attache à la fois (vis, puis clous, puis boulons) et trois
colonnes : à gauche, les intrants qui changent peu pendant la séance (charge, pièces, conditions) ; au centre, ce qu'on fait
varier pour concevoir (calibre, longueur, nombre) et la figure **à l'échelle** (`moteur/commun/figure_a_l_echelle.py`), dont
les cotes se modifient directement ; à droite, les résultats et le calcul. Un espacement choisi change la disposition, jamais la
résistance des vis. Affichage clair ou sombre, au choix.
Dans la figure, les cotes sont des nombres sans unité (une seule note donne l'unité) et les pièces s'appellent **pièce 1**,
**pièce 2** (et **pièce 3**), partout dans la page, comme t_1 et t_2 ; à un angle, le numéro de la pièce est entre parenthèses
dans l'indice, ex. e_(2). Bout de la pièce 1 : elle dépasse la pièce 2 ou s'arrête à son bord (à 90°, a de la pièce 1 et e de
la pièce 2 sont alors une seule cote, qui respecte le plus grand des deux minimums).

| Besoin | Outil |
|---|---|
| Pages et formulaires, ordinateur et mobile (responsive) | HTML et CSS simples, allure de la maquette « Clous, allure Neu » |
| Installation sur l'écran d'accueil de l'iPhone | application web progressive (PWA) |
| Formules | KaTeX |
| Figures 2D en temps réel | SVG |
| Modèles 3D interactifs en temps réel | three.js, sur ordinateur d'abord |

- La géométrie (2D ou 3D) est dessinée **instantanément dans le navigateur** à chaque changement. Les
  calculs sont faits par l'API.
- Le **moteur reste sur le serveur**, ce qui protège le code et permet de contrôler l'accès selon
  l'abonnement.
- L'**interface Streamlit actuelle reste en ligne** jusqu'à ce que la nouvelle interface offre au moins
  les mêmes fonctions.

---

## 11. Hébergement, comptes et abonnements

**Maintenant (gratuit)** :

- interface web : hébergement statique gratuit (ex. Cloudflare Pages ou Vercel) ;
- API : offre gratuite qui se met en veille (ex. Google Cloud Run ou Render). Le premier calcul après
  une pause peut prendre quelques secondes.

**Page web des assemblages** (décision de Gabriel, 2 janv. 2027) : **Google Cloud Run à Montréal** (électricité presque sans
carbone, s'éteint sans visite), dans un conteneur standard (`Dockerfile`) qui pourra aller ailleurs, ex. une machine
personnelle. Étapes : `MISE_EN_LIGNE.md`. Comptes et jetons partagés avec Streamlit : `comptes.py`.

**Comptes d'essai (Streamlit, issue #56)** : deux comptes protégés par mot de passe, en attendant les
vrais comptes :

- `acces.py` : connexion (mots de passe dans les secrets de Streamlit Cloud, section `[mots_de_passe]`,
  jamais dans le code), comptes `admin` (tout) et `lantier` (Groupe Lantier : seulement les fonctions
  choisies par l'utilisateur) et état « en test » de chaque fonction (avertissement affiché tant que
  la fonction n'est pas testée convenablement). Les deux listes sont des **cases à cocher dans
  `ACCES_GROUPE_LANTIER.md`**, lues par l'application ;
- `retours.py` : formulaire « Commentaire » qui crée une issue dans un dépôt GitHub privé (secrets
  `[retours]` : `jeton` et `depot`).
- **Connexion gardée au rafraîchissement** (`acces.py`) : après la connexion, le navigateur garde un
  jeton signé (HMAC, clé tirée du mot de passe du compte par PBKDF2) dans le cookie `datum_connexion`,
  relu par `st.context.cookies` à l'ouverture d'une séance. Sur Streamlit Community Cloud, ce cookie
  n'arrive pas au serveur : une copie du jeton est donc gardée dans le `localStorage` et relue par un
  composant sur l'écran de connexion (`_jeton_du_navigateur()`). Valide **7 jours** (décision de
  l'utilisateur) ; un changement de mot de passe dans les secrets l'invalide aussitôt ; « Se
  déconnecter » l'efface. Le serveur ne garde rien : la connexion survit aux mises à jour et aux reboots ;
- **Entrées gardées dans le navigateur** (`memoire_des_entrees.py`) : à chaque passage, les valeurs des
  champs (clés `key=…`, valeurs simples) sont écrites dans le `localStorage` du navigateur, une clé par
  compte et remises dans les champs après un rafraîchissement. Rien n'est gardé sur le serveur
  (confidentialité, section 9) ; tout est effacé à la déconnexion. **Chaque champ d'entrée d'une page a
  une clé** et **la clé d'un bouton commence par `bouton_`** (vérifié par `tests/test_memoire_des_entrees.py`).

**Plus tard** :

- **comptes** : authentification (ex. Supabase) ;
- **projets entre appareils** (décision de l'utilisateur, PR #105 : commencer au chantier sur le
  téléphone, reprendre au bureau). **Maintenant** : le fichier `.datum` est enregistré dans le nuage de
  l'utilisateur (OneDrive, iCloud, Google Drive) ou le dossier du bureau et rouvert sur l'autre
  appareil ; Datum ne garde rien. **Phase 3, si l'usage au chantier se confirme** : synchronisation
  automatique par compte, **chiffrée dans le navigateur** avec une clé que seul l'utilisateur connaît
  (le serveur ne garde qu'un bloc illisible), **effacée automatiquement** après une période sans
  activité (ex. 30 jours) et en tout temps sur demande. Le fichier `.datum` reste la copie permanente ;
- **abonnements mensuels ou annuels** : paiement en ligne (ex. Stripe) ;
- **version gratuite de démonstration** : le registre indique, pour chaque calcul, s'il est offert en
  démonstration ou réservé aux abonnés. **Par défaut, un calcul est réservé aux abonnés** (validé avec
  l'utilisateur) ; les calculs offerts en démonstration sont marqués un par un ;
- un hébergement payant de quelques dollars par mois évite la mise en veille de l'API.

---

## 12. Tests

- **pytest**, dans `tests/`, avec la même arborescence que `moteur/` et `api/`.
- Un fichier de tests par fichier `art_` et par édition.
- Valeurs attendues **calculées à la main à partir de la norme**, avec le calcul en commentaire.
- Cas typiques, cas limites (valeur exactement au seuil), valeurs invalides, toutes les branches.
- L'interface Streamlit est testée avec `streamlit.testing.v1.AppTest` tant qu'elle existe ; la nouvelle
  interface aura ses propres tests.

---

## 13. Correspondance avec le code actuel

| Code actuel | Nouvel emplacement (dans `moteur/normes/csa_o86_19/`) | Nouveau nom |
|---|---|---|
| `general_design.limit_states_design` | `ch_5/art_5_1` (règle de 5.1.2) + `Verification` dans `commun/resultat.py` | `verifier_etat_limite_ultime()` ; ancienne fonction retirée, la page lit la vérification du moteur |
| `general_design.load_duration` | `ch_5/art_5_3` | `K_D()` (tableau 5.1), `K_D_charge_continue()` (5.3.2.2) et `K_D_selon_les_charges()` (K_D de l'élément, appelé par la page) ; ancienne fonction retirée (questions : #58) |
| `general_design.cross_section` | `ch_5/art_5_3` | `verifier_section_nette()` (5.3.8.2) ; ancienne fonction retirée avec `general_design.py` |
| `general_design.elasticity`, `elastic_deflection`, `permanent_deformation`, `ponding` | `ch_5/art_5_4_…/art_5_4_1` à `art_5_4_4` | déplacés : `E_S()`, `fleche_elastique_maximale()` (ℓ / 180), `fleche_elastique_maximale_charges_continues()` (ℓ / 360), `somme_Delta_sur_w()` et `accumulation_d_eau_sans_analyse_rationnelle()` (ΣΔ / w < 65) ; anciennes fonctions retirées (PR #153) ; page Tenue en service : 5.4.2 et 5.4.3 (flèche entrée par l'ingénieur) |
| `general_design.moisture` | `annexe_A/art_A_5_…/art_A_5_4_6` (5.4.6 n'a pas de formule ; elle est à A.5.4.6) | `M_i()`, `c()`, `S()` (valeur absolue) et `sens_du_mouvement()` ; ancienne fonction retirée (elle plafonnait aussi M_f à 28 % par erreur, PR #140) |
| `general_design.Vibration` | `annexe_A/art_A_5_…/art_A_5_4_5_…` + `annexe_A/tableaux/tableau_A_1_et_A_2_…` (5.4.5 n'a pas de formule ; elle est à A.5.4.5) | fonctions simples de A.5.4.5 (PR #148) : `l_v()`, `EI_eff()`, `K_tss()`, `m_L()`, etc. ; tableaux A.1 et A.2 ; ancienne classe retirée avec `general_design.py` (sa partie bois lamellé-croisé, A.8.5.3, sera écrite à partir de la norme avec le chapitre 8) |
| `general_design.lateral_brace` | `ch_5/art_5_5` | déplacé : `effort_de_contreventement_lateral()` (1,25 % de la force de compression axiale, sans symbole à 5.5) ; ancienne fonction retirée (PR #153) |
| `general_design.FireResistance` | `annexe_B` (5.6 n'a pas de formule ; elle renvoie à l'annexe B) | B.3 (`phi()`, `K_D()`, `K_H()`, `K_fi()`), B.4 (`beta_o()`, `beta_n()`, `x_c_0()`, `x_c_n()`), B.5 (`x_t()`) et B.6.2 (`dimension_effective()`, PR #176 ; `dimensions_initiales_minimales()` et `plus_petite_piece_nominale()` inutilisées par l'interface depuis la 0.46.0), B.6.3 (`verifier_flexion_au_feu()`, `verifier_cisaillement_au_feu()`, `verifier_compression_au_feu()` et `verifier_traction_au_feu()`) et B.7 (`degre_de_resistance_au_feu()` : durée) ; ancienne classe retirée avec `general_design.py` |
| `sawn_lumber.lumber_category` | `ch_6/art_6_2` | `categorie_de_bois()` |
| `sawn_lumber.specified_strengths` | `ch_6/art_6_3` | `resistances_prevues()` → `ResistancesPrevues` (`f_b`, `f_v`, `f_c`, `f_cp`, `f_t`, `E`, `E_05`), `classes()` |
| `sawn_lumber.modification_factors` | `ch_6/art_6_4` | découpé : `K_S()`, `K_T()`, `cas_de_systeme()`, `K_H()`, `K_Z()` (tableaux 6.10 à 6.13) ; la page les appelle directement et `sawn_lumber.py` est retiré (PR #173) |
| `sawn_lumber.sizes`, `nominal_sizes`, `is_timber` | `annexe_A/tableaux/tableau_A_3` | `dimension_nette()`, `dimensions_nominales()`, `est_gros_bois()` |
| `Resistances.bending_moment` | `art_6_5/art_6_5_3` | découpé et validé : `F_b()`, `S()`, `rapport_hauteur_largeur_maximal()`, `K_L()`, `M_r()`, `verifier_flexion()` |
| `Resistances.shear` | `art_6_5/art_6_5_4` | découpé et validé : `F_v()`, `V_r()`, `F_f()`, `F_r()`, `alpha()`, `eta()`, `K_N()`, `verifier_cisaillement()`, `verifier_cisaillement_par_fissuration()` |
| `compression_strength`, `slenderness_ratio`, `compression_size_factor`, `slenderness_factor`, `compression_resistance`, `compression_parallel_axis` | `art_6_5/art_6_5_5` | `F_c()`, `C_C()`, `K_Zc()`, `K_C()`, `P_r()`, vérification |
| `bearing_strength`, `bearing_size_factor`, `bearing_length_factor`, `average_bearing_area`, `bearing_resistance`, `bearing_resistance_near_support` | `art_6_5/art_6_5_6` | `F_cp()`, `K_Zcp()`, `K_B()`, `A_b_prime()`, `Q_r()`, `Q_r_prime()` |
| `bearing_strength_from_density` | `annexe_A/art_A_6_…/art_A_6_5_6` | `f_cp()` à partir de G |
| `density_table_a11` | `annexe_A/tableaux/tableau_A_11` | `G()` |
| `comp_angle` | `art_6_5/art_6_5_7` | `N_r()` ; `verifier_compression_oblique_embrevement()` (embrèvements, issue #122) |
| `Resistances.tensile_parallel` | `art_6_5/art_6_5_8` | `F_t()`, `T_r()`, `verifier_traction()` ; validé avec les tableaux de sélection du manuel CWC 2021 (vol. 1, p. 240 et 241) |
| `combined_bending_axial` | `art_6_5/art_6_5_9` | (à valider) |
| `Resistances.comp_parallel`, `Resistances.comp_perpendicular` | **retirées** | remplacées par 6.5.5 et 6.5.6 |
| `decking`, `foundations`, `truss` (vides) | **retirées** | recréées lors de leur développement |

---

## 14. Feuille de route

**Ordre décidé par Gabriel (2 janv. 2027)** :
1. finir l'onglet Tire-fond (issue #61) ;
2. essayer Datum sur trois vrais dossiers avec un collègue ;
3. commencer l'interface web par une page de **calcul d'assemblages**, avec la partie de l'API (phase 2) dont elle a
   besoin : c'est le calcul que les autres outils informatiques de son bureau ne font pas. Les phases 2 et 3
   ci-dessous avancent donc ensemble et le bois de sciage vient après les assemblages.

Chaque étape est une ou plusieurs petites PR. **Aucun résultat ne doit changer** pendant un déplacement :
les tests le prouvent. L'application en ligne doit fonctionner après chaque PR.

**Phase 1 : moteur dans la nouvelle structure**
1. Squelette : `moteur/`, `commun/` (`resultat.py`, `registre.py`, `unites.py`), 5.1.2, pytest,
   `requirements-dev.txt`, `art_3_2_symboles.py`.
2. Déplacer 6.5.5 et 6.5.6 (déjà en fonctions simples), avec les symboles et la trace.
3. Tableau A.3, 6.2 et 6.3.
4. 6.4 : découper `modification_factors` et valider.
5. 6.5.3 et 6.5.4 : découper en fonctions simples et valider avec la norme.
6. Chapitre 5 et annexes A et B.
7. Retirer `sawn_lumber.py` (fait, PR #173) et `general_design.py` (fait), devenus vides. Streamlit utilise alors le
   nouveau moteur.

**Fin de la phase 1 : revue complète du code** (demande de l'utilisateur, 25 novembre 2026), une fois
toutes les fonctions à jour avec la nouvelle architecture, avant la phase 2 et **avant le chapitre 12**
(décision de l'utilisateur, 16 décembre 2026). Plan en 10 blocs et suivi dans l'issue #180 :
- refaire une vérification complète du code et le réviser en détail ;
- valider que tout est bien documenté (docstrings, commentaires, noms clairs), bien présenté et bien
  formaté et que l'ensemble se tient comme un code professionnel ;
- puis mettre à jour au complet les directives et les documents `.md` (`CLAUDE.md`, `ARCHITECTURE.md`,
  etc.) pour continuer sur ces bonnes bases.

**Phase 2 : API**
8. API (`api/`) : catalogue des calculs par édition et un appel par vérification. Tests.

**Phase 3 : nouvelle interface web**
9. Interface web : les assemblages d'abord, puis le bois de sciage, avec au moins les fonctions de
   Streamlit, sur ordinateur et mobile, avec figures 2D. Mise en ligne gratuite, chez un hébergeur qui accepte le domaine
   personnalisé `datum-calc.com` avec HTTPS (issue #86 ; d'ici là, le domaine redirige vers l'app
   Streamlit).
10. Note de calcul PDF.
11. Retrait de Streamlit.

**Après le chapitre 6** (issue #61), écrit directement dans la nouvelle structure
(`ch_12_assemblages/...`), avant la phase 2 :
- 12.9 Clous et pointes (fonctions simples terminées : 12.9.2 configuration, 12.9.3 résistance latérale,
  12.9.3.3 déformation (A.12.9.3.3, tableau A.23), 12.9.4 arrachement et liste de clous des tableaux A.21
  et A.22 dans la base de données ; vérification bois sur bois avec trace et onglet Clous de la page
  Assemblages (bois au choix pour chaque élément), avec K_SF du tableau 12.1 dans art_12_2_exigences_generales.py ; nombre de
  clous proposé selon N_f ; plaque d'acier ou panneau
  structural côté tête, sans vérifier la plaque elle-même ; à venir : arrachement et déformation dans l'onglet) ;
- 12.11 Vis à bois (fonctions simples terminées et validées avec le manuel CWC ; vérifications
  avec trace : arrachement à deux éléments seulement (12.11.4) et résistance latérale à deux ou trois éléments, plaque d'acier
  ou panneau côté tête (12.11.3), dont les étapes communes avec les clous sont écrites dans 12.9.3 ; figures et
  onglet Vis de la page Assemblages, vis, nombre de vis et disposition proposés (12.11.2.2, même calcul que les clous)) ;
- 12.4 Boulons et goujons (avec 12.2.2) ;
  fonctions simples terminées : 12.4.3 disposition et 12.4.4 exigences, rupture ductile et ruptures fragiles ;
  vérifications avec trace : élément en bois fixé à une ou deux plaques d'acier et bois sur bois à deux ou trois
  éléments ; figures et onglet Boulons de la page Assemblages, disposition proposée selon N_f, charge à
  un angle ; à venir : goujons dans l'onglet ;
- 12.6 Tire-fond ;
  fonctions simples terminées : 12.6.2 à 12.6.6, J_G (12.2.2.3.4, tableaux 12.2 et 12.3) et déformation
  (A.12.6.5.4) ; vérifications latérales avec trace d'une plaque d'acier sur un élément en bois et de
  deux éléments en bois de même direction de fil (12.6.5) ; arrachement avec trace (12.6.6), appui de la
  rondelle compris (12.2.2.4.3) ; figures et onglet Tire-fond de la page Assemblages, longueur et disposition proposées ;
  à venir : éléments en bois à un angle et bois de bout dans l'onglet ;
- puis le reste du chapitre 12.

**Plus tard** : sélecteur d'édition, autres chapitres et nouvelles normes, 3D interactive, projets
sauvegardés, comptes et abonnements, version de démonstration.

Les nouvelles fonctionnalités de calcul (6.5.7, 6.5.8, 6.5.9…) sont écrites directement dans la nouvelle
structure.
