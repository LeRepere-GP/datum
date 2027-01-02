# Mettre la page web en ligne (Google Cloud Run, Montréal)

À faire une seule fois, par Gabriel, sur un ordinateur. Ensuite, chaque merge dans `main` met la page à jour. Les noms des boutons
peuvent varier un peu : ces étapes n'ont pas encore été essayées dans la console de Google.

1. Créer un compte sur https://console.cloud.google.com (carte de crédit demandée) et un projet, ex. `datum`.
2. **Facturation > Budgets et alertes** : un budget de 5 $ par mois, avec une alerte par courriel (une alerte n'arrête rien).
3. **Secret Manager** : créer le secret `datum-mot-de-passe-admin`. Y mettre un mot de passe long, différent des autres. Jamais dans
   GitHub ni dans une conversation.
4. **Cloud Run > Connecter un dépôt** : GitHub, `LeRepere-GP/datum`, branche `^main$`, type **Dockerfile**, emplacement `/Dockerfile`.
5. Réglages du service :
   - région `northamerica-northeast1` (Montréal) ;
   - accès public permis (Datum demande lui-même le mot de passe) ;
   - facturation selon les requêtes, 512 Mio de mémoire, 1 processeur ;
   - instances : minimum 0 (gratuit sans visite), **maximum 1** (limite la facture ; la limite d'essais de connexion en dépend) ;
   - variable d'environnement `DATUM_MOT_DE_PASSE_ADMIN` : référence au secret de l'étape 3, version `latest`. Donner au compte de
     service le rôle « Accesseur de secrets Secret Manager » si la console le propose.
6. Ouvrir l'adresse en `run.app` et se connecter. Sur iPhone : Partager > Sur l'écran d'accueil.

**Changer le mot de passe** : ajouter une version au secret, puis déployer une nouvelle révision du service. Tous les appareils sont alors
déconnectés.

**Domaine datum-calc.com** : Cloud Run n'offre pas le branchement direct à Montréal ; passer par Firebase Hosting (plus tard).

**Sur une autre machine** : `docker build -t datum-web .`, puis
`docker run -p 8080:8080 -e DATUM_MOT_DE_PASSE_ADMIN=... datum-web`, derrière un serveur HTTPS (le cookie exige HTTPS).
