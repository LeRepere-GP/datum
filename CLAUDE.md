# CLAUDE.md : consignes pour travailler sur ce projet

**Datum, par Le Repère Ingénierie** : application de calcul de charpentes, en commençant par
le bois selon **CSA O86:19** (Python ; interface Streamlit, à remplacer par une interface web).
L'utilisateur est ingénieur en structure de bâtiment et utilisera ce logiciel dans sa pratique.
**Une erreur de calcul peut être dangereuse.** La fiabilité passe avant tout.

## Références techniques

- **CSA O86:19 est la référence ultime.** La suivre à la lettre : articles, tableaux, équations, notes.
  La norme est dans `pdf/` (`CSA O86-F19.pdf` en français, `CSA O86-19.pdf` en anglais).
- **Documents de référence** (index : `pdf/guides/README.md`) : CNB 2020 dans `pdf/cnb/`, guides cecobois et
  de fabricants dans `pdf/guides/`. Les consulter pour **comprendre** les calculs et les méthodes (exemples,
  explications). Ils ne remplacent pas la norme : plusieurs visent une édition antérieure de CSA O86, donc
  toujours valider dans la norme. Un nouveau document est classé et décrit dans l'index.
- **Manuel de calcul des charpentes en bois 2021 (CWC)** : dans le dépôt **privé** `datum-retours`
  (`references/cwc-manuel-de-calcul-2021/`), jamais dans ce dépôt public (« Do not distribute »). Ses
  tableaux et exemples de calcul servent à **valider les tests** (valeurs attendues indépendantes du code).
  Seul le **document original** (PDF, pages) reste privé : ses tableaux **transcrits à la main** vont dans
  ce dépôt, dans `tests/donnees/cwc/` (voir son `README.md`) : les tests les lisent là, sans jamais être
  sautés (décision de l'utilisateur, 10 déc. 2026).
- **Code national du bâtiment du Canada 2020 (CNB 2020)** : la référence lorsque la norme y renvoie
  (charges, combinaisons, critères de tenue en service, etc.).
- Si un article est ambigu ou si une interprétation est nécessaire, **poser la question à l'utilisateur.
  Ne jamais deviner.**
- **Justifier chaque choix par la norme** : citer l'article, le texte exact (français et anglais au
  besoin) et la page **de la norme** (numéro imprimé au bas de la page, pas celui du fichier PDF :
  page imprimée = page du PDF - 6 dans `CSA O86-F19.pdf`), puis expliquer le raisonnement (ex. conservateur ou non conservateur).
  Toujours **lire la norme dans `pdf/` pour valider** avant de coder, au lieu de se fier à sa mémoire
  ou au code existant. Le code existant peut contenir des erreurs.
- Citer l'article de la norme dans la docstring de chaque fonction (le style actuel est à conserver).
- **La norme dicte le nom des variables** (PR #87) : un symbole de la norme (3.2 ou défini dans un article)
  désigne **seulement** la grandeur que la norme lui donne, dans le code, la trace, la note et les figures
  (ex. L_b = longueur d'appui, 6.5.6 ; jamais l'entraxe des appuis latéraux). Une grandeur sans symbole
  dans la norme n'a **pas de symbole** (colonne Symbole vide, description seulement ; ex. nombre de plis).
  Pour distinguer un même symbole selon l'axe de flambage, l'axe est **entre parenthèses** à l'affichage
  (ex. L_(b), K_e(b), L_e(b), P_r(b)) et en toutes lettres dans le code (ex. `L_selon_b`, `K_e_selon_b`).

## Conventions de calcul et d'affichage

- **Jamais de virgule devant « et »**, partout : textes de l'application, note de calcul, code,
  commentaires, documentation, issues et PR (ex. « la pièce et le matériau », pas « la pièce, et le
  matériau »). Exception : une citation exacte de la norme garde sa ponctuation.
- **Nombres affichés avec un point décimal** (ex. `45.56%`), pas de virgule.
- **Calculs de base : valeurs positives seulement** (charges, moments, efforts). Ne pas gérer les valeurs
  négatives (soulèvement, moments négatifs) pour l'instant ; elles viendront éventuellement dans des
  fonctions plus avancées.
- S'en tenir **uniquement aux formules et aux calculs de la norme**.
- **Unités** : **tous les calculs se font en métrique**, comme les normes (mm, N, MPa). L'impérial sert
  **uniquement à l'affichage des entrées et des résultats**, avec une bascule en tout temps pour toutes
  les grandeurs (dimensions, forces, moments…). Dans l'application, charges, résistances et
  contraintes : **l'unité choisie seulement**, sans conversion entre parenthèses (Gabriel, 1er janv. 2027). La note
  de calcul PDF indique **les deux unités** pour les
  données et les résultats (ex. `b = 38 mm (1.50 po)`).
- **Toujours écrire les unités avec les chiffres** : dans le code, les commentaires, les tests, les
  messages et la documentation (ex. `# 12 620 N / 4,448 N/lb = 2837 lb`).
- **Vocabulaire** : on compare une **charge pondérée** (P_f, T_f, V_f, M_f…) à une **résistance
  pondérée**. Ne pas utiliser « effet ».
- **Formules en LaTeX** dans la trace des calculs ; chaque vérification a une **figure schématique**
  (SVG, pas à l'échelle). Format de la note de calcul : voir `ARCHITECTURE.md`, section 8.
- **Groupe de clous centré** (règle de Gabriel, 24 déc. 2026) : le groupe de clous est toujours centré sur l'axe
  neutre de l'élément (des deux pièces si elles sont à un angle), dans le calcul comme dans les figures
  (`moteur/commun/groupe_centre.py`). Si un nombre de clous ne peut pas l'être, un clou de plus est proposé.
- **Lignes des figures en noir** (règle de Gabriel, 17 déc. 2026) : les traits des figures schématiques
  (éléments, attaches, appuis) sont noirs, pas verts. Une nouvelle figure ou icône est montrée à Gabriel
  avant d'être commitée ; il peut fournir des exemples concrets à suivre.

## Décisions sur les données (validées avec l'utilisateur)

- **Dimensions (tableau A.3)** : dimensions nominales offertes : 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 14 et 16 po.
  7 et 9 po : seulement pour le gros bois vert (165 et 216 mm, seules valeurs du tableau A.3) ;
  11, 13 et 15 po n'existent pas en dimensions nominales.
  Gros bois (face étroite >= 5 po nominal) vert : dimensions du gros bois du tableau A.3.
- **KZ (tableau 6.13)** (issue #45) : la **dimension réelle** (sèche, verte ou brute) choisit la ligne.
  Une grande face absente du tableau (ex. 143, 165 ou 216 mm) prend la ligne de la dimension
  **supérieure** (KZ diminue avec la dimension, donc conservateur). Une face étroite entre deux colonnes
  (65 à 88 mm, 103 à 113 mm) prend la **plus petite** valeur des deux colonnes voisines.
- **KT (tableau 6.11)** (issue #45) : bois traité et incisé de plus de 89 mm d'épaisseur (absent du
  tableau) : KT = 1,00. « Bois incisé » coché sans « Bois traité » : le bois est considéré comme traité
  (décision de Gabriel, 27 déc. 2026, issue #210).
- **Pièce par défaut de la page Bois de sciage** (issue #209, décisions de Gabriel, 29 déc. 2026) : **2-2x6** ; en
  compression parallèle, L, L_(b) et L_(d) vides = 8 pi (2438 mm), sans appui latéral. En flexion, les plis d'une poutre
  composée sont **fixés par défaut** à au plus 4 d (6.5.3.2.4), marqués « valeur par défaut » dans la page et dans la
  note tant que l'utilisateur ne l'a pas confirmé (Gabriel, 1er janv. 2027).
- **Pièce entrée à plat** (largeur d'un pli plus grande que la hauteur, ex. 12x6, 6x2 ; PR #208, décision de
  Gabriel, 29 déc. 2026) : calculée directement dans cette orientation, sans rien à cocher. « Flexion à plat »
  n'est pas offerte et la correction du tableau 6.6 (note *) est appliquée d'office aux poutres et longerons.
- **Page Tenue en service** (décision de Gabriel, 1er janv. 2027) : la page Bois de sciage est réservée au chapitre 6 ;
  la flèche (5.4, chapitre 5) a sa propre page, sans entrée en commun. L'ingénieur entre la flèche ; seule la portée a
  une valeur par défaut (8 pi).
- **Mode « dimensions brutes »** : convention de l'utilisateur (hors tableau A.3), à conserver telle quelle.
- **Résistance au feu = une case à cocher** (décisions de Gabriel, 1er janv. 2027) : dans chaque calcul que l'annexe B permet
  (`interface_feu.py`), jamais une page ni un calcul à part ; donne la durée en heures (B.1.3 et B.7). La charge est
  **D + L spécifiées**, entrées à part et non pondérées (B.1.4) ; un même champ sert pour **L ou S** (neige), l'une ou l'autre : ne jamais se rabattre sur la charge pondérée. Calcul
  impossible dans le contexte : la case n'est pas proposée ; donnée manquante : la page dit laquelle. À reprendre pour le
  bois lamellé-collé et le bois lamellé-croisé.
- **Traction du MSR de plus de 184 mm (tableau 6.8)** (issue #31) : pour les classes sans valeur dans la
  colonne « > 184 mm », utiliser le f_t de la colonne « 64 à 184 mm ». Note * du tableau 6.8 (p. 58) : les
  valeurs des petites hauteurs « peuvent être attribuées à ces dimensions si le bois est classé au niveau
  de qualification approprié et fait l'objet de contrôles de la qualité quotidiens » ; le bois utilisé
  dans l'industrie suit ces contrôles (décision de l'utilisateur).
- **MSR et MEL de plus de 38 mm de largeur (tableaux 6.8 et 6.9)** (issue #214, décision de Gabriel, 27 déc.
  2026) : **calcul refusé** dans toute la page Bois de sciage, au mm près ; les deux tableaux valent pour
  « 38 mm de largeur et toutes hauteurs ». La largeur est celle d'un pli : les plis de 38 mm restent permis.

## Architecture du code : suivre la norme

**Lire [`ARCHITECTURE.md`](./ARCHITECTURE.md) avant d'écrire ou de déplacer du code.** En résumé :

- Moteur Python indépendant de l'interface : `moteur/normes/<norme_edition>/` (ex. `csa_o86_19/`),
  une API (`api/`) et une interface web (`web/`) ; Streamlit reste en place jusqu'au remplacement.
- Le code suit la norme : `ch_6_bois_de_sciage/art_6_5_calcul_des_resistances/art_6_5_5_...py`.
  Un article dont des sous-articles sont codés devient un dossier. Titres complets en français
  **sans accents**. Pas de dossier pour les chapitres sans formule. Annexes à la fin.
- Fonctions et variables nommées avec **les symboles de 3.2**, majuscules et minuscules respectées
  (`f_c` prévue, `F_c()` corrigée, `K_Zc()`, `P_r()`, `Q_r_prime()`).
- Fonctions dans l'ordre d'apparition des formules ; fonctions de vérification à la fin, qui retournent
  un `Resultat` (trace utilisée pour l'affichage, la note de calcul PDF et les tests).
- Éditions : un dossier par édition ; un article inchangé importe celui de l'édition précédente.
- Tout en français. Aucune logique de calcul dans l'interface.
- Une modification de la structure doit d'abord être discutée avec l'utilisateur, puis notée dans
  `ARCHITECTURE.md`.

## Rapidité

- **L'application doit réagir très rapidement** pour l'utilisateur (règle générale de Gabriel, 17 déc.
  2026). Streamlit limite cette rapidité pour l'instant ; la **future interface web** doit ouvrir très
  vite et donner le sentiment le plus rapide possible.
- **Ce qu'on mesure : le temps entre le lancement de l'application et le résultat voulu, du premier coup** (définition
  de Gabriel, 1er janv. 2027). Devoir refaire le calcul 10 fois parce que les données n'étaient pas bien comprises
  n'est pas rapide, même si l'application l'est : des entrées claires, dans l'ordre, font partie de la rapidité.
- **La fluidité du parcours compte plus que quelques ms** (principe de Gabriel, 1er janv. 2027) : une interface fluide
  et logique, où les choses importantes s'affichent à la bonne place, paraît plus rapide qu'une interface
  mathématiquement plus rapide. Optimiser les ms quand même, sans jamais sacrifier le parcours pour un gain infime.
- L'architecture reste rapide même avec beaucoup de données et de fonctions : aucune vérification ou
  lecture de fichier répétée à chaque appel (vérifier une fois, garder en mémoire), index SQLite sur les
  colonnes cherchées, mesurer avant et après un changement qui touche un chemin souvent appelé.
- **Une application proactive** (principe de Gabriel, 17 déc. 2026) : les résultats vont à la rencontre
  de l'utilisateur, pas l'inverse. L'approche est « qu'est-ce que tu veux calculer ? » puis « voici ce
  qu'on peut faire », et non « donne-moi tous les intrants avant que je fasse quoi que ce soit ». Dès
  qu'un calcul est choisi, un résultat est **déjà affiché avec des valeurs par défaut sensées** (ex. un
  assemblage cloué courant) ; l'utilisateur ajuste seulement ce qui diffère (ex. le nombre de clous).

## Fonctions simples d'abord

- Écrire des **fonctions simples** qui font **un seul calcul de la norme** (une équation, un coefficient,
  un tableau). Par exemple, une fonction pour KZc, une pour Cc, une pour Kc, puis une pour Pr.
- Chaque fonction simple est **testée seule** avec des valeurs calculées à la main.
- Les calculs plus complexes sont construits ensuite **en combinant ces fonctions simples**, sans
  recopier leurs formules.

## Documenter, commenter et expliquer le code

L'utilisateur révise chaque ligne : le code doit être facile à comprendre et à vérifier.

- **Noms de variables clairs.** Un symbole de la norme garde son nom de la norme (PR #87, voir plus
  haut). Les autres variables ont un nom en français qui dit ce qu'elles contiennent (ex.
  `largeur_d_un_pli`, pas `w` ou `tmp`).
- **Commentaires libres dans le code** : ajouter autant de commentaires que nécessaire pour aider
  l'utilisateur à comprendre et à réviser. Expliquer surtout le **pourquoi** : l'article ou le tableau
  appliqué, le sens d'un symbole de la norme, une condition (`if`) et le cas de la norme qu'elle couvre,
  une interprétation validée, un choix conservateur, une unité.
- **Docstrings complètes** : article de la norme (style actuel), ce que fait la fonction, chaque
  paramètre avec son unité, la valeur retournée avec son unité.
- **Description de PR qui explique** : ce qui change, pourquoi et où regarder pour réviser.
- **Reboot de l'app** : chaque description de PR indique clairement, dans une section « Reboot de l'app
  Streamlit après le merge », si un reboot manuel sera nécessaire (« Oui » ou « Non », avec la raison).
  Le code est rechargé automatiquement après un merge (`rechargement.py`), sauf dans ces cas, qui exigent
  un reboot : `requirements.txt` modifié, `rechargement.py` modifié, `.streamlit/config.toml` modifié.
- La règle vaut pour tout code écrit ou modifié, y compris une résolution de conflit ou un petit ajout.

## Interprétations de la norme validées avec l'utilisateur

- **KZc (6.5.5.2.4)** : L = longueur de l'élément, pas la longueur effective ni la longueur entre les
  appuis latéraux (voir aussi A.6.5.5.2.4 b) : L = L1 + L2). KZc est calculé pour toutes les
  catégories, y compris la charpente légère (6.4.5.2) et le MSR/MEL (6.4.5.3).
- **KT dans KC (6.5.5.2.5)** : KT des « autres propriétés » (tableau 6.11), le même que dans Fc. Le KT
  du module d'élasticité ne sert qu'au calcul du module d'élasticité.
- **K_C au feu (B.3.8, B.6.3, B.6.4)** (issue #30, 23 déc. 2026) : seul E_05 est remplacé par le module
  d'élasticité moyen E ; K_SE et K_T restent dans K_C (6.5.5.2.5).
- **Une seule de deux faces opposées exposée au feu (B.6.2)** (PR #204, 26 déc. 2026) : en compression et en
  traction, le calcul est fait pour une charge centrée sur la section effective et une **note** donne le
  déplacement du centre et dit que la flexion causée n'est pas calculée ; le calcul n'est pas refusé.
- **KD (5.3.2)** (issue #58) : KD vient du **tableau 5.1** la plupart du temps ; il peut être calculé
  par 5.3.2.2 si l'utilisateur entre les charges. **P_s = max(S ; L ; S + 0,5 L ; 0,5 S + L)**, calculée
  à partir de la neige S et des surcharges L entrées. Si P_L <= P_s, KD = 1,00 (KD va de 0,65 quand
  P_L domine à 1,00 quand P_s domine).
- **KH (6.4.4, tableau 6.12)** (issue #7) : un élément composé de 2 plis ou plus prend **toujours** la
  colonne « Poutres composées » (cas 1, cas 2, MSR compris). La colonne MSR (1,20) est une sous-colonne
  du **cas 2** ; au cas 1, le MSR prend 1,10. Traction au cas 2 (« — » au tableau) : KH = 1,00.
- **L_b1 et L_b2 (6.5.6.3.2, p. 72)** (PR #80) : L_b1 = longueur d'appui **la plus petite**, L_b2 = **la
  plus grande**, selon le texte, peu importe la position (dessus ou dessous). La figure 6.2 (L_b1 sur le
  dessus) est un exemple. À longueurs égales, L_b1 est celle de la charge (sur le dessus).
- **K_B dans Q'_r (6.5.6.3, 6.5.6.5)** (PR #160) : un seul K_B, celui de la **longueur d'appui moyenne**
  A'_b / b, comme l'exemple 2 du manuel CWC 2021 (vol. 1, p. 340) ; les conditions a) et b) de 6.5.6.5
  sont celles de la surface de **L_b1** (la plus petite longueur d'appui).
- **b des éléments composés (3.2, p. 35)** (issue #95) : b = « largeur de l'élément », donc la
  **largeur totale**, tous les plis compris. Un pli est un « élément individuel » (6.5.3.2.4) : sa largeur
  et le nombre de plis n'ont **pas de symbole** (pas de `n`). Exception de la norme : en 6.5.6, b = largeur
  d'appui.
- **Éléments composés en compression (6.5.5.4)** (issue #32, PR #114) : réduction (60, 75 ou 80 %) selon
  b seulement (6.5.5.4.6), toujours. P_r(b) = la valeur **la plus permissive** entre l'élément composé
  réduit et la somme des plis calculés seuls (6.5.5.4.1) ; si un pli seul a C_C > 50, seule la valeur de
  l'élément composé est possible. Assemblage non vérifié (exigences en notes) ; hors de 6.5.5.4.1 :
  calcul refusé ; K_H = 1,00.
- **Éléments avec cales d'espacement (6.5.5.3, A.6.5.5.3)** (issue #115) : deux options, l'annexe A.6.5.5.3 et
  les pièces calculées seules par 6.5.5.2 (sans gain des cales). Annexe : condition A ou B **déduite de la
  position des connecteurs** entrée (A si <= L/20, B si <= L/10, refus au-delà ; L de la figure A.2 = L_(b)) ;
  d de K_Zc (A.6.5.5.3.5.2) = **dimension hors tout, cales comprises** ; pièces seules (A.6.5.5.3.5.5) avec le
  K_H du tableau 6.12 ; cales et connecteurs non vérifiés (exigences en notes, constante du tableau A.5 affichée).
- **Clous et pointes (12.9)** (PR #184) : assemblages de **2 ou 3 éléments seulement** (les seuls que donne
  12.9.3.2) ; plus de 3 éléments : calcul refusé. Le clou est choisi dans une **liste de clous de la base de
  données**, conçue pour recevoir plus tard les clous d'autres fabricants ; si le clou voulu n'y est pas,
  l'utilisateur peut entrer ses caractéristiques à la main.
- **Plaques clouées (12.9.3.2, figure 12.17)** (datum-retours #32, décision de Gabriel, 23 déc. 2026) : acier doux
  (CSA S16), acier formé à froid (CSA S136) et panneaux structuraux, **côté tête d'un assemblage à deux éléments
  seulement** (la seule position de l'acier à la figure 12.17). La résistance de la plaque elle-même n'est **pas
  vérifiée** : un avertissement le dit dans la page et une note le dit dans la note de calcul.
- **Clouage et vissage en biais (12.9.3.1, 12.11.3.1)** (issue #217, décision de Gabriel, 30 déc. 2026) : pose
  normale (éléments superposés) avec une attache inclinée de **30° par rapport à la perpendiculaire à la face** (60°
  avec le fil). t_1 = épaisseur côté tête ; pénétration = longueur x cos 30° - épaisseur côté tête. Deux éléments
  en bois seulement. Espacements et distances du tableau 12.25 mesurés à la
  **tête** du clou, même incliné (PR #218). Bout d'une pièce sur l'autre (issue #221) : distance de bout = a
  (tableau 12.25), clou à 30° du fil de la pièce de bout, **t_1 = a x tan 30°** (perpendiculaire à la face où le clou
  est planté) et t_2 = longueur x cos 30° - a.
- **Espacement des clous (12.9.2.1, tableau 12.25)** (PR #186) : l'espacement dépend de la densité du bois,
  pas des groupes d'essences des propriétés (tableau 6.1). Le calcul des clous offre **deux catégories
  seulement**, les colonnes du tableau : « Sapin de Douglas-mélèze, pruche-sapin et thuya géant » et
  « Épinette-pin-sapin et essences nordiques ». Ne pas proposer les 4 groupes d'essences.
  Essences nordiques : la **2e colonne** est proposée par défaut (décision de Gabriel, 23 déc. 2026) ; le thuya
  géant demande la 1re colonne, à choisir à la main.
- **Symbole de la charge pondérée des clous et des vis à bois (12.9, 12.11)** (issue #61, décisions de Gabriel, 17 et
  30 déc. 2026) : la norme n'en donne pas. Charge latérale : **N_f**, comparée à N_r (symbole de 12.4.4.2 a), p. 201).
  Charge d'arrachement : **P_fw**, comparée à P_rw ou à P_pt (P_f est déjà la charge parallèle au fil, 12.4.4.2 b)).
- **Arrachement à deux éléments seulement (12.9.4, 12.11.4)** (issue #61, décision de Gabriel, 1er janv. 2027) :
  l'arrachement ne se vérifie pas à trois éléments, même si 12.9.4 et 12.11.4.2 en parlent. L'application le dit.
- **Déformation des clous (12.9.3.3, A.12.9.3.3)** (PR #187) : la formule ne vaut que pour P <= n_u / 3 ;
  au-delà, **calcul refusé** (ni estimation ni avertissement).
- **K_T des assemblages (12.2.1.7.3)** (PR #190) : la norme ne donne pas de valeur ; K_T = 1,00 avec une
  note dans la trace. Si « Bois traité » est coché, un **avertissement** visible rappelle que les éléments
  traités par ignifugation ou avec un produit qui réduit la résistance demandent des essais ; le calcul
  n'est **pas refusé** (décision de Gabriel, 17 déc. 2026).
- **K_SF des boulons et goujons entre 0° et 90° (tableau 12.1, 12.4.4.3.3.1)** (issue #61, 23 déc. 2026) :
  la norme ne donne pas de K_SF entre 0° et 90° (détail B, bois vert). Chaque direction garde le K_SF de sa
  ligne : Hankinson combine f_iP x K_SF(0°) et f_iQ x K_SF(90°), puis K_D et K_T. Aucune vérification par
  composante en plus. Ruptures fragiles : 12.4.4.2 b), c) et d) tel quel.
- **Détail du tableau 12.1 des boulons bois sur bois en bois vert** (PR #212, « Suivre la norme », 27 déc. 2026) :
  les critères de la légende (p. 175) s'appliquent aux files vues dans chaque élément, même entre pièces
  perpendiculaires (une file, ou deux files à 127 mm ou moins : détail B ; sinon C). Un seul boulon sans plaque
  d'acier : détail B (le détail A demande des plaques de jonction en acier).
- **a_cri d'un élément en compression (12.4.4.4)** (issue #61, 24 déc. 2026) : pas d'extrémité chargée
  (figure 12.5 b), p. 197), donc a_cri = la moindre de S_P et de la distance d'extrémité a (choix prudent).
- **Espacements des boulons sous charge oblique (12.4.3)** (issue #61, 25 déc. 2026, « Suit la norme ») :
  12.4.3.1 et 12.4.3.2 visent chacun une **composante** de charge (« load component », tableaux 12.15 et
  12.16). Une charge oblique a les deux composantes : les minimums des deux tableaux s'appliquent.
- **Boulons et goujons bois sur bois (12.4.4.4 à 12.4.4.7)** (issue #61, décision de Gabriel, 26 déc. 2026) : N_f
  est comparée à la résistance de l'élément principal **seul**, puis à la **somme** des deux éléments latéraux,
  chacun avec son propre angle ; on n'additionne jamais les trois (manuel CWC 2021, vol. 2, p. 1162 et 1163).
- **Groupe de boulons à un angle (12.4.3, 12.4.4.2, 12.2.2.3.3)** (issue #61, décisions de Gabriel, 31 déc. 2026) :
  le groupe **suit l'angle des deux pièces** (ou de la plaque d'acier et du bois), comme les clous de la figure 12.16.
  Chaque pièce en bois a ses files parallèles à son fil : S_P d'une pièce = S_Q de l'autre / sin θ. La composante
  parallèle au fil s'applique aux deux pièces, chacune selon **son propre fil** ; la composante perpendiculaire,
  seulement à la pièce concernée. Files décalées trop rapprochées (12.2.2.3.3) : calcul refusé.
- **Boulons et goujons dans du bois MSR ou MEL (12.4.4.5)** (issue #61, décision de Gabriel, 26 déc. 2026) :
  f_t du déchirement de groupe vient des tableaux 6.8 (MSR) et 6.9 (MEL), sans facteur, même si 12.4.4.5
  (p. 206) nomme seulement les tableaux 6.4 à 6.7 et 7.2 ; une note le dit dans la trace. f_v vient du
  tableau 6.4 (6.3.2, p. 50 ; 12.4.4.4, p. 204).
- **K_T du bois incisé dans les ruptures fragiles des boulons (12.4.4.4 à 12.4.4.6)** (issue #61, décision de Gabriel,
  31 déc. 2026) : K_T du **tableau 6.11** sur f_v et f_t (0,75 sec, 0,85 humide, 89 mm ou moins). K_T = 1,00 dans
  la rupture ductile et le fendage.
- **Essence du bois MSR et MEL (6.3.2, note † du tableau 6.8, note * du tableau 6.9)** (issue #180, décision de
  Gabriel, 26 déc. 2026) : le groupe d'essences est un **choix** de la page Bois de sciage (É-P-S par défaut). f_v
  vient toujours du tableau 6.4 ; f_cp vient des tableaux 6.8 et 6.9 pour l'É-P-S et pour le pruche-sapin de
  E >= 10 300 MPa, sinon du tableau 6.4. G du tableau A.11 : classe E pour l'É-P-S, valeur du bois classé
  visuellement pour les autres essences (note *).
- **Tire-fond (12.6, 12.2.2.3.4, A.12.6.5.4)** (issue #61, décisions de Gabriel, 29 et 30 déc. 2026) :
  « t » du tableau 12.19 = t_1 pour l'élément latéral et t_2 (pénétration) pour l'élément principal, chacun
  pour lui-même. Tableau 12.3 : un rapport A_m/A_s à la limite de deux plages prend la **première** plage, comme le
  manuel CWC 2021. J_Y = 1,0 avec une plaque de jonction en bois (la norme donne seulement 1,5 pour l'acier).
- **Tire-fond, suite (12.2.2.3.4, 12.6.2.2, 12.6.4.1, 12.6.6.1)** (issue #61, décisions de Gabriel, 1er janv. 2027) :
  - K_SF à l'arrachement : **détail réel** A, B ou C du tableau 12.1, comme pour la charge latérale (90° dans la face,
    0° dans le bois de bout) ; jamais la ligne « Charges d'arrachement » des clous et des vis.
  - J_G hors du tableau 12.3 (ex. A_m < 16 000 mm² avec 3 attaches ou plus dans la file) : **calcul refusé**.
  - A_m sous une charge perpendiculaire au fil : épaisseur x largeur du groupe (une seule file : S_P **minimum** comme
    largeur), manuel CWC 2021, vol. 1, p. 543 et 544. **A_s suit la même règle** (épaisseur de la plaque x largeur du
    groupe) : une plaque d'acier plus longue ne change pas J_G.
    Deux éléments en bois, une seule file : le plus grand des deux S_P minimums, pour les deux aires.
  - « S_P de l'élément attaché » (tableau 12.19) : l'espacement **minimum**, pas le réel (4 d_F si l'élément attaché est
    chargé parallèlement au fil, sinon S_P du tableau 12.19, jusqu'à 5 d_F).
  - 3/4 po dans un élément latéral de 38 mm (2 d_F = 38,1 mm) : **accepté** avec une note, comme le manuel CWC 2021 ; le
    reste de la limite de 2 d_F ne change pas.
- **K_SF de plusieurs tire-fond dans le bois de bout (tableau 12.1, p. 175)** (issue #61, décision de Gabriel, 2 janv.
  2027) : à l'arrachement, aucune file n'est parallèle au fil, donc **détail C** dès 2 tire-fond (0,40 en bois vert).
- **Rondelle d'un tire-fond à l'arrachement (12.2.2.4.3, p. 177)** (issue #61, décision de Gabriel, 2 janv. 2027) : une
  rondelle en acier plus mince que le dixième de son diamètre ou de son côté = **calcul refusé**, même si elle est dans
  le tableau 12.4 (ex. 65 x 5 mm).
- **Ke** : une fonction simple reçoit Le (ou Ke) en chiffre. Une fonction séparée déduira Ke des
  conditions d'appui (annexe A, informative).

## Façon de travailler

- **Faire de petits changements**, un sujet à la fois.
- **Poser les questions au fur et à mesure.** L'utilisateur répond rapidement (cellulaire ou ordinateur),
  donc il vaut mieux demander que supposer.
- Communiquer en français.
- **Skills** (essai) : des skills d'Agent Skills sont dans `.claude/skills/` (voir son `README.md`). Les
  utiliser quand ils s'appliquent ; **ce fichier a priorité** sur un skill qui dit autre chose.

## Git et GitHub

Dépôt : **`LeRepere-GP/datum`** (organisation Le Repère).

1. **Une nouvelle branche par changement**, créée à partir de `main` à jour, avec un nom clair
   (`feature/...`, `fix/...`, `docs/...`). Ne jamais committer directement sur `main`.
2. **Pas de PR automatique.** Créer une PR seulement quand c'est pertinent (travail prêt à être révisé,
   correctif à appliquer, décision à faire valider). Sinon, pousser la branche et en parler à l'utilisateur.
3. **Abonnement à l'activité des PR** : laisser GitHub abonner Claude automatiquement à la PR qu'il crée
   (ne pas se désabonner). Les résultats des tests automatiques et les commentaires arrivent alors dans la
   conversation : corriger un test qui échoue et répondre aux commentaires. Qui merge : voir le point 4.
4. **Qui merge** (décision de Gabriel, 2 janv. 2027 : « Tout, sauf nouveaux calculs » ; dans ce dépôt seulement).
   - **Gabriel seulement** : toute PR qui touche un résultat ou la norme : `moteur/normes/` (formules, tableaux,
     interprétations), une valeur attendue dans un test, la lecture des entrées et des unités (une valeur mal
     lue donne un résultat faux), une valeur par défaut d'un calcul, les règles de calcul de ce fichier.
     Aussi : les cases d'`ACCES_GROUPE_LANTIER.md`, les PR de Dependabot, celles qui demandent un reboot et celles qui
     changent cette règle.
   - **Claude** : le reste (documentation, tests ajoutés, conflits, petits correctifs, interface une fois les captures
     approuvées par Gabriel), si **toutes** ces conditions sont remplies : tests automatiques verts sur la dernière
     version, revue de code faite sans commentaire ouvert, aucune question en attente pour Gabriel.
   - **Dans le doute, Gabriel merge.** La description de la PR dit qui merge et pourquoi. Après un merge fait par Claude :
     le dire à Gabriel, avec le lien. Si un problème apparaît, annuler par une PR « Revert », jamais en
     réécrivant `main`.
5. **Assigner l'utilisateur (`GabPoulin`)** à chaque issue et PR créée, pour qu'il soit notifié.
6. **Issues** : créer des issues pour les bogues, les écarts avec la norme et les améliorations repérés,
   avec une **solution proposée**. Ne pas les régler sans accord quand elles touchent une interprétation
   de la norme.
7. **Version de Datum** (`VERSION` dans `moteur/__init__.py`, format MAJEUR.MINEUR.CORRECTIF) : changée
   **seulement dans une petite PR à part**, jamais dans une PR ordinaire (décision de Gabriel, 2 janv. 2027 : 27 des
   34 conflits entre PR venaient de ce numéro). Une PR ordinaire dit dans sa description ce qu'elle demande : correctif
   (ex. 0.1.1), mineure (ex. 0.2.0, nouvelle vérification) ou aucune. La PR de version regroupe les PR mergées
   depuis la dernière version, les nomme et suit **le jour même** un merge qui change un résultat, car le numéro est
   imprimé dans la note PDF. Claude l'ouvre ; le point 4 dit qui la merge. Les versions **majeures** (1.0.0, 2.0.0…)
   sont décidées par l'utilisateur seulement : Claude peut proposer le moment où elles seraient
   pertinentes (PR #109).
8. **Revue de code** : après avoir ouvert une PR (et après chaque push important, c'est-à-dire qui
   change un calcul ou une règle, pas une simple correction de texte), lancer `/code-review --comment`
   sur la PR. Le réviseur suit [`REVIEW.md`](./REVIEW.md) (quoi vérifier pour Datum). Corriger les vrais
   problèmes trouvés avant de signaler la PR prête à Gabriel et résumer la revue dans la section
   « Revue de code » de la description de la PR.
   **Les commentaires non résolus bloquent le merge** : chaque commentaire de la revue qui ne demande pas
   l'intervention de Gabriel est corrigé, reçoit une réponse (ce qui a été fait, avec le commit) et est
   **résolu** avant de dire que la PR est prête. Seule une question ou un choix pour Gabriel reste ouvert,
   et il lui est posé directement (demande de Gabriel, PR #188).

## Être proactif

- Travailler de façon autonome dans des **branches à part**, en suivant la feuille de route
  (`ARCHITECTURE.md`, section 14) et **proposer les avancées de temps en temps** à l'utilisateur.
- **Séance planifiée** : en semaine, une fois par jour à 17 h 10, dans une nouvelle conversation : lire les
  nouveaux commentaires des issues et des PR, vérifier les PR ouvertes, puis faire avancer la feuille de route.
- **Petites séances** (règle générale de Gabriel, 2 janv. 2027) : travailler en petites séances et surveiller
  l'utilisation de Claude, pour qu'il en reste à Gabriel pour ses autres tâches. Séance planifiée : **un seul petit
  sujet**, puis arrêt ; le reste attend la prochaine séance.
- **Économiser l'utilisation** : pas de rappels planifiés (l'abonnement automatique aux PR est permis,
  voir Git et GitHub, point 3) ; captures d'écran seulement pour les changements d'interface.
- **Plusieurs PR à la fois sont permises** si ce sont de **petits avancements qui ne se chevauchent
  pas** (fichiers ou parties de fichiers différents, sans dépendance entre elles). Chaque branche part
  de `main` à jour. Si un nouveau travail dépend d'une PR ouverte ou touche les mêmes lignes, attendre
  son merge. Rappeler à l'utilisateur les PR qu'il doit merger lui-même (Git et GitHub, point 4).
- Les décisions d'interprétation de la norme et les changements de structure restent **toujours
  soumis à l'utilisateur** avant d'être appliqués.
- **Image de marque** : seul le nom du logiciel, **Datum - Calculatrice Structurale**, est affiché (application et note PDF), jamais
  le nom « Le Repère ». Le **symbole de Le Repère** (sans le nom) sert de logo à Datum (connexion, onglet
  du navigateur, note sans logo de compte). Une fois connecté, l'interface et la note prennent l'image du
  compte (`marque/comptes/<compte>/`).
- **Compte Groupe Lantier** (`ACCES_GROUPE_LANTIER.md`, lu par l'application, issue #56) : quand une
  fonction est intégrée au nouveau moteur, l'ajouter dans les deux listes **non cochée**. Seul
  l'utilisateur coche les cases (offerte à Groupe Lantier ; testée, sans avertissement « en test »).

## Tests : tester et retester

Chaque changement de calcul doit être vérifié dans **plusieurs scénarios** avant d'être présenté :

- cas typiques, cas limites (valeurs exactement au seuil, ratio = 1,00), valeurs nulles ou vides ;
- toutes les branches de la logique (chaque `if` de la norme : catégories, coefficients, conditions) ;
- les valeurs attendues sont calculées à la main à partir de la norme, pas recopiées de la sortie du code ;
- la page Streamlit est testée (pas d'exception, bon affichage) avec `streamlit.testing.v1.AppTest`
  en partant d'`Accueil.py` (point d'entrée, ouvre la page d'accueil, issue #128 ; `_connecte()` de `tests/test_acces.py` ouvre ensuite Bois de sciage). La connexion est exigée (`acces.py`) : dans les
  tests, définir `at.secrets["mots_de_passe"]` et se connecter (voir `tests/test_acces.py`).
- **Rendu sur cellulaire** : tout changement d'interface est vérifié aussi sur un écran de cellulaire
  (ex. Playwright avec `devices['iPhone 13']`), en plus de l'ordinateur : rien de coupé, pas de
  défilement horizontal, éléments alignés (ex. une icône centrée au-dessus de son bouton). Éviter
  `st.columns` pour une rangée de plusieurs petits éléments (les colonnes s'empilent sur un cellulaire) :
  préférer `st.container(horizontal=True, wrap=True)`, qui passe à la ligne.
- **Clés des champs** : chaque champ d'entrée d'une page a une clé (`key=…`), sinon il n'est pas
  retrouvé après un rafraîchissement de la page ; la clé d'un bouton commence par `bouton_` (jamais
  gardée). Voir `memoire_des_entrees.py`.
- **Secrets** (mots de passe, jetons) : dans les secrets de Streamlit Cloud ou dans
  `.streamlit/secrets.toml` en local (ignoré par git). Jamais dans le code, une issue ou un commentaire.

Commandes :

```bash
pip install -r requirements-dev.txt   # outils de développement (pytest et pytest-xdist)
pytest                                # tous les tests (moteur et application)
pytest -n auto                        # les mêmes tests, en parallèle sur tous les processeurs (plus rapide)
streamlit run Accueil.py              # lancer l'application
```

Les tests roulent aussi automatiquement sur GitHub à chaque PR (`.github/workflows/tests.yml`), sur
Python 3.14 et 3.15, en parallèle (`pytest -n auto`) et sans télécharger le dossier `pdf/`.

## Environnement et versions

- **Python 3.14** : version de l'application en ligne (Streamlit Cloud) et de l'environnement de
  développement (`.devcontainer`). Les tests automatiques roulent aussi sur Python 3.15.
- **Versions exactes** dans `requirements.txt` et `requirements-dev.txt` (`==`), pour que l'app en ligne,
  les tests et l'ordinateur de l'utilisateur utilisent exactement les mêmes versions.
- **Dependabot** (`.github/dependabot.yml`) propose chaque semaine des PR de mise à jour (paquets
  Python, actions GitHub, `.devcontainer`). Pendant les séances, vérifier ces PR : tests automatiques,
  notes de version (changements qui pourraient toucher les calculs), puis les signaler à l'utilisateur.
  Ne jamais les merger soi-même.

## Structure

Migration en cours vers la structure de `ARCHITECTURE.md` (feuille de route : section 14, suivi dans
l'issue #30). Moteur : `moteur/` (tests dans `tests/`). Les anciens modules `sawn_lumber.py` (PR #173)
et `general_design.py` sont retirés : les pages appellent directement le moteur.

- `pages/` : pages Streamlit ; `Accueil.py` : point d'entrée et menu ; `pages/0_Accueil des outils.py` : page d'accueil (connexion, puis une tuile par outil offert au compte, issue #128)
- `interface_commune.py`, `interface_note.py` : affichages communs aux pages de calcul (Bois de sciage, Assemblages, Tenue en service) ; résumé et note PDF
- `interface_feu.py` : case « Résistance au feu » d'un calcul (annexe B), réutilisable pour d'autres produits
- `interface_parcours.py` : parcours guidé (étapes repliables, grille des calculs, résultat toujours visible), pages Bois de sciage et Assemblages ;
  Tenue en service a la même disposition sans étapes (quelques champs, tous à l'écran) ;
  le même principe ira à **tous les outils** (Gabriel, 1er janv. 2027) ;
  rien d'important caché (pas d'onglets à faire défiler), calculs classés selon les chapitres de la norme (Gabriel, 1er janv. 2027).
  Des boutons pour les choix, peu de boîtes de texte, mais les **dimensions des pièces restent en saisie libre**
  (`moteur/commun/piece.py` et `interface_unites.py` lisent les calculs et les unités) : jamais une liste de formats (Gabriel, 1er janv. 2027)
- `bureau/` : calculatrice d'unités de bureau (fenêtre Tkinter, exécutable Windows construit sur GitHub ; voir `bureau/README.md`)
- `rechargement.py` : recharge le code après un merge, sans reboot de l'app (appelé au début d'`Accueil.py`)
- `moteur/normes/csa_o86_19/base_de_donnees/` : tableaux de la norme. **Les CSV de `tableaux/` sont la
  seule source des valeurs** (un fichier par table, modifiable dans Excel ; UTF-8 avec BOM, point-virgule
  et virgule décimale) ; `structure.sql` donne les colonnes, leur type et leurs contraintes (aucune
  donnée). La base SQLite (`csa_o86_19.<empreinte>.db`) est **générée** par `construction.py` (pas dans
  git) : `base_de_donnees.lire()` la vérifie une fois au démarrage et en construit une nouvelle quand un
  CSV change ; l'app lit toujours la base SQLite directement (`structure.sql` ne sert qu'à la construire). Ne jamais modifier le .db à la main.
  Une valeur ajoutée ou modifiée dans un tableau se révise dans le diff du CSV de la PR (décision de
  l'utilisateur, 17 déc. 2026 ; remplace le .db seule source de la PR #187).
  **Toutes les tables suivent la norme à la lettre** (décision de Gabriel, 24 déc. 2026, issue #189) : une
  table par tableau de la norme, avec ses colonnes, leur ordre, ses lignes et ses libellés, sans colonne
  ajoutée sauf `reference`. Une valeur que la norme écrit une fois pour plusieurs lignes est répétée. Ce que
  la norme ne donne pas dans le tableau (codes du moteur, dimensions nominales, conventions) reste dans le
  code de l'article.

## Graphe du code (graphify, essai)

Pour une tâche qui touche plusieurs modules (ex. trouver tout ce qui appelle une fonction, suivre un
calcul du moteur jusqu'à la page et la note de calcul), construire le graphe du code au début de la
séance au lieu de fouiller les fichiers un à un :

```bash
pip install graphifyy==0.9.124        # outil seulement, pas dans requirements (environ 3 min au total)
graphify update .                     # analyse du code seulement (AST) : aucun appel à un modèle, aucun token
graphify query "<question>"           # parcourt le graphe ; aussi : graphify explain "<nom>", graphify path "<A>" "<B>"
```

- Le graphe va dans `graphify-out/` (ignoré par git). `graphify-out/GRAPH_REPORT.md` résume les modules.
- **Ne jamais lancer `/graphify` ni l'extraction sémantique** : elle enverrait les PDF de `pdf/` (norme
  sous droits d'auteur) à un modèle et coûterait des tokens. `graphify update .` lit le code seulement.
- Le graphe aide à **trouver** le code ; il ne remplace jamais la lecture du code ni de la norme.
- Pour une petite tâche dans un seul fichier, ne pas le construire.
