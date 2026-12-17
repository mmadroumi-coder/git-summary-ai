# Git-Summary AI

**Qui a fait quoi dans un dépôt GitHub ?** Git-Summary AI lit l'historique d'un dépôt et rédige,
pour chaque contributeur, un résumé de la **nature**, de la **qualité** et de la **complexité**
de son travail. Chaque affirmation est liée au commit qui la prouve, vérifiée par un second
modèle, et accompagnée d'un **score de confiance**. Le résumé est ensuite validé, corrigé ou
rejeté par un enseignant, et chaque décision alimente un **registre d'erreurs**.

Projet d'initiation 4A, ENSAM Meknès, filière IATD, projet n° 12 (thème « Automatisation
intelligente »). Encadrant : Pr. Hosni ; co-encadrant : Pr. Menaoui.

Le projet a deux volets :

| Volet | Rôle | Dossier |
|---|---|---|
| **Recherche** | Montrer par des mesures qu'un LLM résume mieux les contributions qu'une baseline et qu'une méthode classique | `recherche/` |
| **Application** | Mettre le pipeline à la disposition d'un enseignant (connexion GitHub, rapport, validation) | `application/` |

Les diagrammes d'architecture (Mermaid) sont dans [`docs/architecture.md`](docs/architecture.md).

**Documentation complète** : https://git-summary-ai.readthedocs.io (installation, utilisation,
fonctionnement du pipeline, résultats, référence du code). Pour la consulter en local :
`pip install -r docs/requirements.txt`, puis `mkdocs serve`.

## Structure du dépôt

```
git-summary-ai/
├── README.md
├── requirements.txt          dépendances (recherche et application)
├── .env.example              modèle du fichier des clés (le vrai .env n'est jamais publié)
├── docs/architecture.md      diagrammes Mermaid
├── recherche/
│   ├── config.yaml           dépôt étudié, nettoyage, budget, modèles par rôle
│   ├── pipeline/             extraction, nettoyage, indicateurs, découpage, prompts, llm, analyse, confiance
│   ├── evaluation/           baseline, méthode classique, examinateur, statistiques
│   ├── etape1_preparation.py … etape4_resultats.py
│   ├── donnees/              dépôt cloné et commits extraits (non publiés, recréables)
│   └── resultats/            résumés, notes, graphiques, coûts
├── application/
│   └── app/                  FastAPI : routes, services, modèles, gabarits, pipeline (copie)
└── rapport/                  rapport du projet
```

## Installation (Windows, une seule fois)

Prérequis : Python 3.12 (case « Add python.exe to PATH » cochée), Git, VS Code.

```
git clone https://github.com/mmadroumi-coder/git-summary-ai.git
cd git-summary-ai
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Copier ensuite `.env.example` en `.env` (à la racine) et remplir les quatre clés, au format
`NOM=valeur`, sans guillemets :

| Clé | Où l'obtenir | Utilisée par |
|---|---|---|
| `GROQ_API_KEY` | console.groq.com (offre gratuite) | analyste et vérificateur |
| `OPENROUTER_API_KEY` | openrouter.ai (modèles `:free`) | examinateur (recherche), secours (application) |
| `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET` | GitHub → Settings → Developer settings → OAuth Apps, adresse de retour `http://localhost:8000/auth/callback` | connexion à l'application |

Le script `python recherche\test_cles.py` vérifie que les clés fonctionnent, sans afficher leurs valeurs.

## Lancer la recherche

Depuis la racine, environnement activé, dans l'ordre :

| Commande | Ce qu'elle fait | LLM |
|---|---|---|
| `python recherche\etape1_preparation.py` | Extrait les commits (PyDriller), les nettoie, calcule les indicateurs | non |
| `python recherche\etape2_llm.py` | Résumé de chaque contributeur par l'analyste, vérification, score de confiance | oui (Groq) |
| `python recherche\etape3_evaluation.py` | Résumés de la baseline et de la méthode classique, notes de l'examinateur | oui (OpenRouter) |
| `python recherche\etape4_resultats.py` | Tableau et graphique des notes, Wilcoxon, confiance contre examinateur, coût | non |

Chaque script reprend là où il s'est arrêté (coupure, limite de débit des offres gratuites).
Les résultats sont écrits dans `recherche/resultats/`.

## Lancer l'application

```
cd application
uvicorn app.main:app --reload
```

Ouvrir http://localhost:8000. La documentation de l'API (Swagger) est sur http://localhost:8000/docs.
La base SQLite est créée automatiquement dans `application/donnees/git_summary.db` (non publiée :
elle contient le jeton GitHub de l'utilisateur).

| N° | Fonctionnalité |
|---|---|
| F1 | Connexion avec GitHub (OAuth) |
| F2 | Liste des dépôts de l'utilisateur, ou URL d'un dépôt public |
| F3 | Langue du rapport (français par défaut) |
| F4 | Analyse en arrière-plan, progression et durée estimée |
| F5 | Rapport par contributeur, en affirmations liées aux commits |
| F6 | Indicateurs chiffrés et graphiques |
| F7 | Score de confiance, badge « à vérifier en priorité », affirmations non confirmées en rouge |
| F8 | Validation : valider, corriger ou rejeter, avec le type d'erreur |
| F9 | Registre d'erreurs consultable, export CSV |

Une analyse peut être supprimée (le registre d'erreurs est conservé). Une analyse coupée par
l'arrêt de l'application est marquée « interrompue » au redémarrage.

## Résultats de la recherche

Dépôt étudié : `alunavat/csc510-22-group-5` (5 étudiants, 130 commits utiles). Notes moyennes de
l'examinateur, de 1 à 5 :

| Méthode | Exactitude | Complétude | Nature | Qualité | Complexité | Moyenne |
|---|---|---|---|---|---|---|
| Baseline (lignes + TF-IDF) | 4,4 | 1,2 | 1,8 | 1,0 | 1,0 | 1,88 |
| Méthode classique (règles + lizard) | 2,6 | 2,8 | 2,6 | 2,8 | 3,4 | 2,84 |
| **LLM** | 4,4 | **4,8** | **4,8** | **5,0** | **5,0** | **4,80** |

Le LLM fait au moins aussi bien que les autres méthodes pour chacun des cinq contributeurs ; avec
cinq contributeurs, le test de Wilcoxon ne peut pas conclure (p = 0,0625 et 0,125). Le vérificateur
confirme 49 des 55 affirmations. Résumé et vérification : 39 appels, environ 100 secondes de calcul,
coût nul (offres gratuites). Détails : `recherche/resultats/` et le rapport (`rapport/main.pdf`).

## Choix techniques

| Sujet | Choix | Raison |
|---|---|---|
| Appels aux LLM | Bibliothèque `openai`, services compatibles (Groq, OpenRouter) | Seuls l'adresse, la clé et le modèle changent, dans le YAML |
| Modèles (gratuits) | Analyste `openai/gpt-oss-120b`, vérificateur `qwen/qwen3.8-27b` (Groq) ; examinateur sur OpenRouter (Gemma, secours Nemotron) | Trois familles différentes pour limiter les biais |
| Secours | Changement automatique de modèle en cas de limite atteinte (application) | Les quotas gratuits sont comptés par modèle |
| Évaluation | Examinateur LLM (méthode cachée, grille stricte) ; ROUGE-L écarté | Pas de résumé de référence possible ; ROUGE-L compare des mots, pas des faits |
| Score de confiance | 0,6 × taux de vérification + 0,4 × taux de lecture | Calculé à partir de vérifications, pas de l'auto-évaluation du modèle |
| Application | FastAPI + Jinja2 + HTMX + Bootstrap + Chart.js, SQLite (SQLModel) | Un seul langage, rien à installer pour la base |

## Limites

Un seul dépôt de 5 contributeurs (le test de Wilcoxon ne peut pas conclure) ; un seul modèle
d'examinateur ; quotas des offres gratuites ; le code envoyé à un modèle gratuit peut être
conservé par le fournisseur ; complexité lizard non calculée par l'application (API GitHub).
**Perspectives** (non réalisées, détaillées dans le rapport) : étendre l'étude à trois dépôts
pour atteindre 15 à 20 contributeurs, expériences d'ablation, boucle de rétroaction, export du
rapport, PostgreSQL.
