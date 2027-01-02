<!--
Modèle de PR de Datum (conventions : CLAUDE.md, section « Git et GitHub »).
Les PR faites par Claude commencent par leurs deux lignes d'attribution, placées au-dessus de ce modèle.
Ces commentaires ne s'affichent pas dans la PR. Supprimer les sections qui ne s'appliquent pas (ex. Norme).
Rappels : jamais de virgule devant « et » ; nombres avec un point décimal ; unités avec les chiffres.
-->

## Ce qui change

<!-- Le changement en quelques phrases ou puces : fichiers, fonctions, pages touchées. -->

## Pourquoi

<!-- Le besoin, le bogue ou l'issue (ex. « Règle #123 »). -->

## Norme et interprétations

<!--
Pour un changement de calcul : article, tableau ou équation de CSA O86:19, texte exact (français et
anglais au besoin) et page imprimée de la norme (page du PDF - 6 dans CSA O86-F19.pdf).
Toute nouvelle interprétation doit être validée par Gabriel avant le merge (CLAUDE.md).
-->

## Où regarder pour réviser

<!-- Les fichiers et les lignes à lire en premier et ce qu'il faut y vérifier. -->

## Tests

<!--
Commandes lancées et résultat (ex. « pytest -n auto : 1 240 réussis »).
Valeurs attendues calculées à la main à partir de la norme (ou du manuel CWC), pas recopiées du code.
Cas typiques, cas limites (ratio = 1.00), branches de chaque if. Page Streamlit testée avec AppTest.
Changement d'interface : vérifié aussi sur cellulaire (ex. Playwright, iPhone 13), captures au besoin.
-->

- [ ] `pytest -n auto` réussi
- [ ] Valeurs attendues calculées à la main
- [ ] Interface vérifiée sur ordinateur et sur cellulaire (si l'interface change)

## Version de Datum

<!--
VERSION (moteur/__init__.py) ne change pas dans une PR ordinaire : une petite PR à part regroupe les
changements (CLAUDE.md, Git et GitHub, point 7). Dire ici ce qu'elle devra faire : correctif (0.1.1), mineure
(0.2.0, nouvelle vérification) ou aucune (documentation, tests). Version majeure : Gabriel seulement.
-->

Pour la prochaine PR de version : **correctif**, **mineure** ou **aucune**

## Reboot de l'app Streamlit après le merge

<!--
« Oui » ou « Non », avec la raison. Le code est rechargé automatiquement après un merge
(rechargement.py), sauf si requirements.txt, rechargement.py ou .streamlit/config.toml changent :
dans ces cas, un reboot manuel est nécessaire.
-->

**Non** : ni `requirements.txt`, ni `rechargement.py`, ni `.streamlit/config.toml` ne changent.

## Revue de code

<!--
Résumé de /code-review --comment lancé sur la PR (CLAUDE.md, Git et GitHub, point 8 ; REVIEW.md) :
problèmes trouvés, corrigés ou non retenus (avec la raison).
-->

## Qui merge

<!--
CLAUDE.md, Git et GitHub, point 4. « Gabriel » pour tous les cas « Gabriel seulement » : résultat ou norme, cases
d'ACCES_GROUPE_LANTIER.md, Dependabot, reboot nécessaire, règle de merge changée, ou dans le doute.
« Claude » pour le reste : tests verts, revue sans commentaire ouvert, aucune question en attente et
captures approuvées par Gabriel si l'interface change.
-->

**Gabriel** ou **Claude**, avec la raison.

## Compte Groupe Lantier

<!--
Nouvelle fonction intégrée au nouveau moteur : ajoutée dans les deux listes de
ACCES_GROUPE_LANTIER.md, non cochée (seul Gabriel coche les cases). Sinon, supprimer cette section.
-->
