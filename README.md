# Datum, par Le Repère Ingénierie

Application de calcul de charpentes. Elle commence par le bois, selon la norme **CSA O86:19, _Règles de
calcul des charpentes en bois_**.

🌐 **Application en ligne : <https://datumcalc.streamlit.app>**

📘 Norme : [version française](./pdf/CSA%20O86-F19.pdf) · [English version](./pdf/CSA%20O86-19.pdf)

> ⚠️ **Avertissement** : cet outil aide à la conception. Il ne remplace pas le jugement d'un ingénieur.
> Les résultats doivent être vérifiés par un professionnel qualifié, qui reste responsable de la conception.

---

## Où en est le projet ?

**But** : une application web (ordinateur et iPhone) pour les calculs de la norme CSA O86, puis des normes
d'acier et de béton et du CNB, avec plusieurs éditions, des figures 2D et 3D interactives et des notes de
calcul en PDF.

| Étape | État |
|---|---|
| Planification de l'architecture | ✅ terminée |
| **Phase 1** : réorganiser le moteur de calcul pour qu'il suive la norme | 🔄 à commencer |
| **Phase 2** : API (le moteur accessible par le web) | ⏳ |
| **Phase 3** : nouvelle interface web (ordinateur et mobile, figures 2D), puis notes de calcul PDF | ⏳ |
| Plus tard : 3D, projets sauvegardés, abonnements, autres normes et éditions | ⏳ |

Pendant ce temps, l'application Streamlit actuelle reste en ligne et continue de fonctionner.

---

## Ce que l'application calcule aujourd'hui

**Bois de sciage (chapitre 6)** : bois classé visuellement, MSR et MEL, bois sec ou vert, dimensions du
tableau A.3, éléments de 1 à 5 plis. Les coefficients de correction (KD, KS, KT, KH, KZ) sont appliqués
automatiquement.

| Vérification | Article | État |
|---|---|---|
| Moment de flexion, Mr | 6.5.3 | ✅ (KL selon 7.5.6.4 : avec le chapitre 7) |
| Cisaillement, Vr et Fr | 6.5.4 | ✅ |
| Compression parallèle au fil, Pr | 6.5.5 | ✅ (1 à 5 plis, 6.5.5.4 ; cales d'espacement, 6.5.5.3 et annexe A.6.5.5.3) |
| Compression perpendiculaire au fil, Qr et Q'r | 6.5.6 | ✅ |
| Compression oblique par rapport au fil, Nr | 6.5.7 | ✅ (embrèvement simple ou double, pièce principale d'un seul pli, issue #122) |
| Traction parallèle au fil, Tr | 6.5.8 | ✅ (réduction de la section 5.3.8 en option ; MSR de moins de 64 mm refusé) |
| Flexion et charge axiale combinées | 6.5.9 | ✅ (annexe A.6.5.9 en option) |

Chaque vérification affiche le ratio charge pondérée / résistance pondérée : 🟢 respecté (≤ 1.00) ou
🔴 dépassé.

---

## Pour suivre en détail

| Document | Contenu |
|---|---|
| [`ARCHITECTURE.md`](./ARCHITECTURE.md) | Le plan : organisation du code selon la norme, éditions, interface web, feuille de route |
| [`CLAUDE.md`](./CLAUDE.md) | Les règles de travail et les décisions d'interprétation de la norme |
| [Pull requests](https://github.com/LeRepere-GP/datum/pulls?q=is%3Apr) | L'historique de chaque changement, avec ses justifications et ses vérifications |

---

## Lancer l'application sur son ordinateur

Prérequis : **Python 3.14** (même version que l'application en ligne).

```bash
git clone https://github.com/LeRepere-GP/datum.git
cd datum
pip install -r requirements-dev.txt
streamlit run Accueil.py
```

Tests (les valeurs attendues sont calculées à la main à partir de la norme) :

```bash
python general_design.py   # chapitre 5
pytest                     # nouveau moteur (dont le chapitre 6) et anciens modules
```

---

## Licence

Logiciel propriétaire de Gabriel Poulin, faisant affaire sous le nom Le Repère, tous droits réservés : voir [`LICENSE`](./LICENSE). Le dépôt est consultable, mais
son utilisation, sa copie, sa modification et sa distribution exigent une permission écrite. Les documents
et composants de tiers (dossier `pdf/`, skills de `.claude/skills/`, mitex, etc.) gardent leurs propres
conditions ou licences.

---

## Contact

Pour toute question (for any questions) : contact@lerepere.info
