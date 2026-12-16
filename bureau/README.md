# Calculatrice d'unités de bureau

Petite fenêtre de la calculatrice d'unités de Datum, à garder ouverte pendant le travail. Mêmes calculs et
même affichage que la page « Calculatrice d'unités » de l'application en ligne : le calcul vient du
moteur (`moteur/commun/calculatrice.py`). Aucune connexion ni Internet nécessaire.

## Obtenir l'exécutable (Windows)

L'exécutable `Datum-Calculatrice.exe` est construit automatiquement sur GitHub à chaque changement de la
calculatrice (`.github/workflows/calculatrice-bureau.yml`) :

1. Onglet **Actions** du dépôt, puis **Calculatrice de bureau** et la dernière exécution réussie (on peut
   aussi en lancer une avec **Run workflow**).
2. En bas de la page, section **Artifacts** : télécharger **Datum-Calculatrice-windows** (un fichier .zip).
3. Extraire `Datum-Calculatrice.exe` et le placer où on veut (ex. sur le bureau). Clic droit sur l'icône
   dans la barre des tâches, puis **Épingler** pour l'avoir toujours sous la main.

Au premier lancement, Windows peut afficher « Windows a protégé votre ordinateur » (l'exécutable n'est
pas signé) : **Informations complémentaires**, puis **Exécuter quand même**.

## Utilisation

- Écrire l'expression, puis **Entrée** (ex. `8" x 600 mm en m²`). L'unité voulue s'écrit à la fin avec
  « en » ou « -> ».
- **Copier la valeur** : copie le nombre seul du résultat principal (ex. `0.122`).
- **Chiffres significatifs** : de 1 à 10 (3 par défaut), appliqué au résultat et à l'historique.
- **Toujours visible** : la fenêtre reste au-dessus des autres.
- Historique de la séance (20 calculs) : double-clic sur une ligne pour la reprendre. Dans le champ, les
  flèches haut et bas parcourent l'historique ; **Échap** vide le champ.

## Pour le développement

```bash
python -m bureau.calculatrice_unites                 # lancer depuis le code (racine du dépôt)
python -m bureau.calculatrice_unites --verification  # vérification automatique (code de sortie 0 = OK)
pip install -r requirements-bureau.txt               # PyInstaller
python bureau/construire_exe.py                      # construit dist/Datum-Calculatrice.exe
```

Fichiers : `calculatrice_unites.py` (fenêtre, Tkinter), `historique.py` (logique sans fenêtre, testée
dans `tests/bureau/`), `construire_exe.py` (PyInstaller), `icone.ico` et `icone.png` (symbole de Datum,
tiré de `marque/logos/LeRepere_symbole_gris.png`).
