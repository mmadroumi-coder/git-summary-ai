# Installation

Ces étapes sont à faire **une seule fois**, sous Windows, dans l'**Invite de commandes** (cmd).

## Prérequis

| Outil | Pourquoi | Où l'obtenir |
|---|---|---|
| Python 3.11 ou plus récent | Tout le projet est écrit en Python | python.org (cocher « Add python.exe to PATH » à l'installation) |
| Git | Pour copier le dépôt | git-scm.com |
| VS Code (conseillé) | Pour lire et modifier le code | code.visualstudio.com |

## 1. Copier le dépôt et installer les bibliothèques

Dans cmd, placez-vous dans le dossier où vous voulez mettre le projet, puis :

```
git clone https://github.com/mmadroumi-coder/git-summary-ai.git
cd git-summary-ai
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

!!! note "Environnement virtuel"
    La commande `python -m venv .venv` crée un **environnement virtuel** : un dossier `.venv` qui
    contient les bibliothèques du projet, séparées du reste de l'ordinateur. Il faut l'**activer**
    (`.venv\Scripts\activate`) à chaque nouvelle fenêtre cmd ; `(.venv)` apparaît alors au début
    de la ligne.

## 2. Fournir les clés d'accès

Le projet utilise des services externes qui demandent une clé. Les clés ne sont **jamais**
écrites dans le code ni publiées sur GitHub : elles sont lues dans un fichier `.env`.

1. Dans le dossier `git-summary-ai`, copiez le fichier `.env.example` et nommez la copie `.env`.
2. Ouvrez `.env` avec VS Code et remplissez les quatre valeurs, au format `NOM=valeur`, sans
   guillemets ni espaces.

| Clé | Où l'obtenir | Utilisée par |
|---|---|---|
| `GROQ_API_KEY` | console.groq.com (offre gratuite) | Analyste et vérificateur |
| `OPENROUTER_API_KEY` | openrouter.ai (modèles `:free`) | Examinateur (recherche), secours (application) |
| `GITHUB_CLIENT_ID` et `GITHUB_CLIENT_SECRET` | GitHub → Settings → Developer settings → OAuth Apps | Connexion à l'application |

Pour l'application OAuth sur GitHub, indiquez :

- *Homepage URL* : `http://localhost:8000`
- *Authorization callback URL* : `http://localhost:8000/auth/callback`

## 3. Vérifier les clés

```
python recherche\test_cles.py
```

Le script appelle chaque service et affiche « valide » ou l'erreur, **sans jamais afficher la
valeur des clés**.

!!! warning "Fichiers à ne jamais publier"
    `.env` (les clés) et `application/donnees/git_summary.db` (la base, qui contient le jeton
    GitHub de l'utilisateur connecté) sont exclus de Git par le fichier `.gitignore`. Ne les
    retirez pas de ce fichier.
