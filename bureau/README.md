# Calculatrice d'unités de bureau

Petite fenêtre de la calculatrice d'unités de Datum, à garder ouverte pendant le travail. Mêmes calculs et
même affichage que la page « Calculatrice d'unités » de l'application en ligne : le calcul vient du
moteur (`moteur/commun/calculatrice.py`). Aucune connexion ni Internet nécessaire.

<img src="apercu/resultat.png" width="300" alt="Résultat confirmé, thème sombre"> <img src="apercu/clair.png" width="300" alt="Résultat confirmé, thème clair"> <img src="apercu/erreur.png" width="300" alt="Message d'erreur">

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

Petite fenêtre de taille fixe, au **premier plan** par défaut (elle reste visible au-dessus des
autres logiciels ; la case « Premier plan » en haut à droite l'enlève).

- Écrire l'expression (ex. `8" x 600 mm en m²`) : le résultat s'affiche **pendant la frappe**, atténué.
  **Entrée** le confirme (couleur pleine) et l'ajoute à l'historique ; une erreur n'est affichée qu'à
  Entrée. L'unité voulue s'écrit à la fin avec « en » ou « -> ».
- **Copier la valeur** (ou **Ctrl+C**, si aucun texte n'est sélectionné dans le champ) : copie le nombre
  seul du résultat principal (ex. `0.122`).
- **Ch. significatifs** : chiffres significatifs, de 1 à 10 (3 par défaut), appliqués au résultat et à l'historique.
- Historique de la séance (20 calculs) : double-clic sur une ligne pour la reprendre. Dans le champ, les
  flèches haut et bas parcourent l'historique ; **Échap** vide le champ.
- **Clair ou sombre** : l'interrupteur soleil et lune en haut à droite. La fenêtre est sombre la première
  fois ; le choix est ensuite gardé pour les prochaines ouvertures, dans
  `%APPDATA%\Datum\calculatrice-theme.txt` (un seul mot ; rien d'autre n'est écrit).
- Animations courtes et discrètes (boutons qui s'enfoncent, confirmation du résultat et de « Copié »,
  petite secousse après une erreur, fondu entre le clair et le sombre). Aucune ne retarde un résultat. Elles suivent le réglage de Windows « Afficher les animations dans
  Windows » : désactivé, la fenêtre n'anime rien.

## Pour le développement

```bash
python -m bureau.calculatrice_unites                 # lancer depuis le code (racine du dépôt)
python -m bureau.calculatrice_unites --verification  # vérification automatique (code de sortie 0 = OK)
pip install -r requirements-bureau.txt               # PyInstaller
python bureau/construire_exe.py                      # construit dist/Datum-Calculatrice.exe
```

Fichiers : `calculatrice_unites.py` (fenêtre, Tkinter), `composants.py` (boutons, case à cocher,
champ, compteur et interrupteur dessinés, avec leurs animations), `relief.py` (images des ombres douces et
des icônes, calculées en Python sans dépendance), `theme.py` (couleurs claires et sombres), `animation.py`
(fondus de couleur, adoucissement, secousse), `preferences.py` (thème gardé) et `historique.py` (historique
de la séance) ; tous sauf les deux premiers sont testés dans `tests/bureau/` ; `construire_exe.py` (PyInstaller) ; `icone.ico` et `icone.png` (symbole de Datum,
tiré de `marque/logos/LeRepere_symbole_gris.png`).
