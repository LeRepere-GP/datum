# REVIEW.md : consignes de revue de code pour Datum

Ce fichier dit au réviseur (Claude, avec `/code-review --comment`, ou une personne) **quoi vérifier**
dans une PR de Datum. Il reprend les règles de [`CLAUDE.md`](./CLAUDE.md) et
d'[`ARCHITECTURE.md`](./ARCHITECTURE.md) : en cas de différence, **`CLAUDE.md` a priorité**.

Datum calcule des charpentes en bois selon **CSA O86:19**. L'utilisateur est ingénieur en structure et
s'en sert dans sa pratique : **une erreur de calcul peut être dangereuse**. Un écart avec la norme est
donc toujours un problème réel, jamais un détail de style.

## Comment réviser

- Lire le diff **et** le code autour (fonctions appelées, tests, page qui affiche le résultat).
- **Vérifier dans la norme** (`pdf/CSA O86-F19.pdf`, `pdf/CSA O86-19.pdf`) l'article cité, au lieu de se
  fier à sa mémoire ou au code existant (qui peut contenir des erreurs). Page imprimée = page du PDF - 6
  dans `CSA O86-F19.pdf`.
- Ne pas trancher une **interprétation de la norme** : la signaler et demander la décision de Gabriel.
  Vérifier d'abord qu'elle n'est pas déjà réglée (section « Interprétations de la norme validées » de
  `CLAUDE.md`, issues et PR).
- Commenter en français, sur la ligne en cause, avec l'article ou la règle de `CLAUDE.md` qui s'applique
  et une correction proposée.
- Classer chaque commentaire : **Bloquant** (calcul faux, écart avec la norme, test manquant pour un
  calcul, règle de `CLAUDE.md` non respectée) ou **Suggestion** (clarté, nom, commentaire à améliorer).
  Avec `/code-review`, qui a ses propres niveaux : Bloquant = « Important » et Suggestion = « Nit ».
  Un écart avec la norme ou une règle de `CLAUDE.md` non respectée reste « Important » à Datum.

## 1. Conformité à CSA O86:19 (priorité absolue)

Pour chaque formule, coefficient ou tableau ajouté ou modifié :

- [ ] L'**article cité** dans la docstring est le bon et la formule codée est **exactement** celle de la
      norme (équation, exposants, constantes, conditions, limites comme C_C <= 50).
- [ ] Les **coefficients** (K_D, K_H, K_S, K_T, K_Z, K_L, K_C…) viennent du bon tableau, de la bonne
      colonne et de la bonne ligne, avec les notes du tableau appliquées.
- [ ] Chaque `if` correspond à un **cas de la norme** (catégorie, condition d'application) et aucun cas
      de la norme n'est oublié ; les valeurs au seuil (`<` ou `<=`) suivent le texte de la norme.
- [ ] Les **interprétations validées** de `CLAUDE.md` sont respectées (ex. L de K_Zc = longueur de
      l'élément ; b d'un élément composé = largeur totale ; L_b1 = plus petite longueur d'appui).
- [ ] Seules les **formules de la norme** sont utilisées (aucune méthode inventée ou tirée d'un guide
      sans validation dans la norme).
- [ ] Une valeur invalide lève `ValueError` avec un message clair qui cite l'article
      (`ARCHITECTURE.md`, section 6, point 6).
- [ ] Calculs de base : **valeurs positives seulement** (pas de gestion des valeurs négatives).

## 2. Unités

- [ ] **Tous les calculs en métrique** (mm, N, MPa, N·mm). L'impérial sert seulement à l'affichage.
- [ ] Aucune conversion oubliée ou en double (ex. kN contre N, m contre mm, kN·m contre N·mm).
- [ ] Chaque paramètre et chaque valeur retournée ont **leur unité** dans la docstring.
- [ ] Les **unités sont écrites avec les chiffres** dans le code, les commentaires, les tests et les
      messages (ex. `# 12 620 N / 4.448 N/lb = 2837 lb`).
- [ ] La note de calcul affiche **les deux unités** pour les données et les résultats
      (ex. `b = 38 mm (1.50 po)`).

## 3. Architecture et noms

- [ ] Le code suit la norme : `moteur/normes/csa_o86_19/ch_.../art_...py`, fonctions dans l'ordre des
      formules, fonctions de vérification à la fin, qui retournent un `Resultat`.
- [ ] Une fonction simple fait **un seul calcul de la norme** ; une fonction plus complexe **appelle**
      les fonctions simples au lieu de recopier leurs formules.
- [ ] **Les symboles de la norme** (3.2 ou définis dans un article) nomment seulement la grandeur que la
      norme leur donne (PR #87). Une grandeur sans symbole dans la norme n'a pas de symbole. L'axe de
      flambage est en toutes lettres dans le code (`L_selon_b`) et entre parenthèses à l'affichage (L_(b)).
- [ ] **Aucune logique de calcul dans l'interface** (`pages/`, `Accueil.py`, futur `web/`).
- [ ] Un changement de structure a été discuté avec Gabriel et noté dans `ARCHITECTURE.md`.

## 4. Tests

- [ ] Tout calcul ajouté ou modifié dans le moteur a **ses tests** (un fichier de tests par fichier `art_`,
      même arborescence que `moteur/`).
- [ ] Les valeurs attendues sont **calculées à la main** à partir de la norme (ou du manuel CWC), avec le
      calcul et les unités en commentaire, **pas recopiées de la sortie du code**.
- [ ] Cas typiques, **cas limites** (valeur exactement au seuil, ratio = 1.00), valeurs nulles ou vides,
      valeurs invalides (`ValueError`) et **chaque branche** des `if`.
- [ ] Page Streamlit modifiée : testée avec `streamlit.testing.v1.AppTest` en partant d'`Accueil.py`,
      avec connexion (voir `tests/test_acces.py`).
- [ ] Interface modifiée : vérifiée aussi sur cellulaire (rien de coupé, pas de défilement horizontal).
      Chaque champ a une clé (`key=…`) ; la clé d'un bouton commence par `bouton_`.

## 5. Commentaires et documentation du code

Gabriel révise chaque ligne : le code doit être facile à comprendre et à vérifier.

- [ ] Docstring complète : article de la norme (style actuel), ce que fait la fonction, chaque paramètre
      avec son unité, la valeur retournée avec son unité.
- [ ] Commentaires qui expliquent le **pourquoi** : article ou tableau appliqué, sens d'un symbole, cas
      de la norme couvert par un `if`, interprétation validée, choix conservateur, unité.
- [ ] Noms de variables clairs, en français (ex. `largeur_d_un_pli`, pas `w` ou `tmp`).
- [ ] La trace contient les formules en **LaTeX** et chaque vérification a sa **figure** schématique (SVG).

## 6. Style français

- [ ] **Jamais de virgule devant « et »**, partout : textes de l'application, note de calcul, code,
      commentaires, documentation et description de la PR (exception : citation exacte de la norme).
- [ ] **Nombres affichés avec un point décimal** (ex. `45.56%`), pas de virgule.
- [ ] Vocabulaire : on compare une **charge pondérée** à une **résistance pondérée** ; pas « effet ».
- [ ] Image de marque : seul « Datum - Calculatrice Structurale » est affiché, jamais « Le Repère ».

## 7. Version et description de la PR

- [ ] **Version** : `VERSION` dans `moteur/__init__.py` ajustée en 0.x.y (ex. 0.1.1 pour un correctif,
      0.2.0 pour une nouvelle vérification ; `CLAUDE.md`, point 7) et les tests de version mis à jour (`tests/test_version.py`,
      `tests/moteur/commun/test_projet.py`). Documentation seule : version inchangée, raison donnée.
      Jamais de version majeure (1.0.0…) sans décision de Gabriel.
- [ ] La description suit le modèle (`.github/pull_request_template.md`) : ce qui change, pourquoi, norme
      et interprétations (article, texte exact, page imprimée), où regarder, tests, revue de code.
- [ ] Section **« Reboot de l'app Streamlit après le merge »** présente, avec « Oui » ou « Non » et la
      raison. « Oui » si `requirements.txt`, `rechargement.py` ou `.streamlit/config.toml` changent.
- [ ] Section **« Qui merge »** juste : « Gabriel » dans tous les cas « Gabriel seulement » de `CLAUDE.md` (Git et
      GitHub, point 4) : résultat ou norme, cases d'`ACCES_GROUPE_LANTIER.md`, Dependabot, reboot, règle de merge.
      Écrire « Claude » pour une telle PR est **Bloquant**.
- [ ] Nouvelle fonction intégrée au nouveau moteur : ajoutée **non cochée** dans les deux listes
      d'`ACCES_GROUPE_LANTIER.md` (seul Gabriel coche les cases).
- [ ] Dépendances : versions exactes (`==`) dans `requirements.txt` et `requirements-dev.txt`.
- [ ] Aucun secret (mot de passe, jeton) dans le code ; aucun document « Do not distribute » (ex. manuel
      CWC) dans ce dépôt.

## Ce qu'il ne faut pas signaler

- Des préférences de style qui ne touchent aucune règle ci-dessus.
- Des commentaires « trop nombreux » : Datum veut des commentaires abondants.
- Une simplification qui fusionnerait des fonctions simples de la norme ou retirerait un commentaire.
