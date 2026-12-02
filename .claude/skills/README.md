# Skills de Claude Code (essai)

Ces skills viennent du pack **Agent Skills** d'Addy Osmani :
<https://github.com/addyosmani/agent-skills> (version 0.6.18, commit `e997ac5`, licence MIT :
voir `LICENSE-agent-skills`). Ils sont copiés tels quels, en anglais, pour que chaque séance de
Claude Code sur Datum les trouve sans rien installer.

Seuls les skills utiles à Datum sont gardés :

| Skill | Sert à |
|---|---|
| `test-driven-development` | écrire le test qui échoue avant de changer un calcul |
| `debugging-and-error-recovery` | trouver la cause d'un test qui échoue, au lieu de deviner |
| `incremental-implementation` | avancer par petites tranches vérifiées |
| `code-review-and-quality` | réviser une PR (la sienne ou une PR de Dependabot) avant de la proposer |
| `source-driven-development` | appuyer chaque choix sur une source officielle (pour Datum : la norme dans `pdf/`) |
| `doubt-driven-development` | faire contre-vérifier une décision importante ; à garder pour les changements de calcul, car il lance des sous-agents (plus d'utilisation) |

Non retenus : les skills de déploiement, de Git (Datum a ses propres règles dans `CLAUDE.md`) et de
simplification du code (Datum veut des commentaires abondants).

**À ajouter plus tard** : les skills d'interface web (`frontend-ui-engineering`,
`accessibility-engineering`, `browser-testing-with-devtools` et `api-and-interface-design`), au moment
d'implémenter la nouvelle interface web de Datum (`web/` et `api/`, voir `ARCHITECTURE.md`).

**`CLAUDE.md` a toujours priorité.** Si un skill dit autre chose que `CLAUDE.md` (Git, PR, version,
commentaires, unités, norme), suivre `CLAUDE.md`.

Pour retirer l'essai : supprimer ce dossier et la ligne « Skills » de `CLAUDE.md`.
