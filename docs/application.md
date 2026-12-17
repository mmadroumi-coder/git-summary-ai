# Utiliser l'application

## Lancer l'application

Dans cmd, depuis le dossier `git-summary-ai`, environnement activé :

```
cd application
uvicorn app.main:app --reload
```

Ouvrez ensuite **http://localhost:8000** dans votre navigateur. Pour arrêter l'application,
revenez dans cmd et tapez ++ctrl+c++.

!!! note "Ce que fait cette commande"
    `uvicorn` est le serveur web qui fait tourner l'application FastAPI. `app.main:app` désigne
    l'objet `app` du fichier `app/main.py`. `--reload` relance le serveur automatiquement quand le
    code change. La base SQLite est créée automatiquement au premier lancement.

## Les fonctionnalités

| N° | Fonctionnalité |
|---|---|
| F1 | Connexion avec GitHub (OAuth) |
| F2 | Liste de ses dépôts, privés compris, ou adresse d'un dépôt public |
| F3 | Langue du rapport : français, anglais, arabe ou espagnol |
| F4 | Analyse en arrière-plan, progression et durée restante estimée |
| F5 | Rapport par contributeur, en affirmations liées aux commits |
| F6 | Indicateurs chiffrés et graphiques |
| F7 | Score de confiance, badge « à vérifier en priorité », affirmations non confirmées en rouge |
| F8 | Validation : valider, corriger ou rejeter, avec le type d'erreur |
| F9 | Registre d'erreurs consultable et exportable en CSV |

## 1. Se connecter et choisir un dépôt (F1, F2, F3)

Cliquez sur **« Se connecter avec GitHub »** : GitHub vous demande d'autoriser l'application, puis
vous ramène à la liste de vos dépôts. Sans connexion, vous pouvez aussi coller l'adresse d'un
dépôt **public**. Choisissez la langue du rapport, puis cliquez sur **« Analyser »**.

![Page d'accueil](images/capture_connexion.png)

## 2. Suivre l'analyse (F4)

L'analyse dure de quelques minutes à une quinzaine de minutes, surtout à cause des pauses imposées
par les offres gratuites des LLM. La page se met à jour seule toutes les deux secondes ; vous
pouvez la fermer et revenir plus tard, l'analyse continue sur le serveur.

![Suivi de la progression](images/capture_progression.png)

## 3. Lire le rapport (F5, F6, F7)

Le rapport commence par une vue d'ensemble du groupe et trois graphiques (commits, lignes, score de
confiance), puis une carte par contributeur.

![Rapport d'une analyse](images/capture_rapport.png)

Dans chaque carte :

- les **indicateurs** sont calculés par le code, sans IA (commits, lignes, fichiers, types) ;
- les **affirmations** sont rangées en trois colonnes : nature, qualité, complexité ;
- sous chaque affirmation, les **identifiants de commits** sont des liens vers GitHub ;
- une affirmation **en rouge** n'a pas été confirmée par le vérificateur ; sa raison est affichée.

!!! tip "Le score de confiance"
    Un score inférieur à **0,8** affiche le badge « à vérifier en priorité ». Le score ne prouve
    pas qu'un résumé est juste : il indique par où commencer la vérification. Commencez toujours
    par les affirmations en rouge.

## 4. Valider, corriger ou rejeter (F8)

Sous chaque carte, choisissez **Valider**, **Corriger** ou **Rejeter**. Pour corriger, modifiez le
texte proposé (retirez ou reformulez les affirmations erronées), choisissez le type d'erreur et
ajoutez un commentaire si besoin.

![Carte d'un contributeur et formulaire de validation](images/capture_carte.png){ width="70%" }

## 5. Consulter le registre d'erreurs (F9)

Le menu **Registre** liste toutes les décisions : dépôt, contributeur, décision, type d'erreur,
score de confiance et commentaire. Le bouton **Exporter en CSV** produit un fichier lisible par
Excel.

![Registre d'erreurs](images/capture_registre.png)

## Supprimer une analyse

Le bouton **Supprimer** retire une analyse et ses résumés. Le registre d'erreurs est conservé.
Une analyse en cours, ou lancée par un autre utilisateur, ne peut pas être supprimée.

## La documentation de l'API

FastAPI publie automatiquement la liste de toutes les routes, avec une page pour les essayer, à
l'adresse **http://localhost:8000/docs** (Swagger UI).

![Swagger UI](images/capture_swagger.png)

## En cas de problème

| Message | Cause | Solution |
|---|---|---|
| « Aucun contributeur n'a au moins 3 commits utiles » | Dépôt trop petit après nettoyage | Choisir un dépôt plus actif |
| Analyse « interrompue » | L'application a été arrêtée pendant l'analyse | Relancer l'analyse |
| Erreur 404 sur un dépôt | Dépôt privé sans connexion, ou adresse fausse | Se connecter avec GitHub, vérifier l'adresse |
| Analyse très lente | Limites des offres gratuites : le code attend, puis passe au modèle de secours | Patienter ; c'est normal |
