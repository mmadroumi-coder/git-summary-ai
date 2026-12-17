# Résultats de la recherche

## Le protocole en bref

- **Dépôt** : `alunavat/csc510-22-group-5`, projet de cinq étudiants (cours CSC510, NC State
  University, 2022), 180 commits dont 130 utiles après nettoyage.
- **Trois méthodes** produisent chacune un résumé par étudiant, avec les mêmes trois rubriques
  (nature, qualité, complexité) :

| Méthode | Principe |
|---|---|
| Baseline | Volume (commits, lignes) et six mots-clés TF-IDF des messages de commit |
| Méthode classique | Type de commit par règles, complexité cyclomatique et fonctions modifiées (lizard) |
| LLM | Lecture des diffs par l'analyste, affirmations vérifiées |

- **Un examinateur** (LLM-juge, Nemotron) note chaque résumé seul, sans savoir quelle méthode l'a
  produit, en voyant les commits réels. Il donne une note de 1 à 5 sur cinq critères :

| Critère | Question |
|---|---|
| Exactitude | Les faits énoncés sont-ils vrais d'après les commits ? |
| Complétude | Les contributions importantes sont-elles toutes mentionnées ? |
| Nature | Le type de travail et les parties du projet sont-ils bien décrits ? |
| Qualité | La qualité du travail est-elle jugée correctement ? |
| Complexité | La difficulté réelle des changements est-elle bien évaluée ? |

## Notes moyennes

| Méthode | Exactitude | Complétude | Nature | Qualité | Complexité | Moyenne |
|---|---|---|---|---|---|---|
| Baseline | 4,4 | 1,2 | 1,8 | 1,0 | 1,0 | 1,88 |
| Méthode classique | 2,6 | 2,8 | 2,6 | 2,8 | 3,4 | 2,84 |
| **LLM** | 4,4 | **4,8** | **4,8** | **5,0** | **5,0** | **4,80** |

![Notes moyennes par méthode et par critère](images/comparaison_methodes.png)

## Par contributeur (moyenne des cinq critères)

| Contributeur | Baseline | Classique | LLM |
|---|---|---|---|
| Aditya Khadse | 1,8 | 3,4 | 5,0 |
| Anmol Lunavat | 1,8 | 1,4 | 5,0 |
| DEEP MEHTA | 2,0 | 5,0 | 5,0 |
| Pritesh | 1,8 | 2,2 | 4,8 |
| Rohit Nair | 2,0 | 2,2 | 4,2 |

## Test statistique

Le **test de Wilcoxon apparié** compare deux méthodes étudiant par étudiant.

- LLM contre baseline : le LLM gagne pour les 5 étudiants, **p = 0,0625**.
- LLM contre classique : 4 victoires et 1 égalité, **p = 0,125**.

!!! warning "Pourquoi ce n'est pas « significatif »"
    Avec 5 étudiants, la plus petite valeur p possible est 2/2⁵ = 0,0625 : le test ne peut jamais
    descendre sous le seuil de 5 %, même si le LLM gagne partout. La différence est nette et
    constante, mais il faudrait 15 à 20 étudiants pour la prouver statistiquement.

## Vérification et score de confiance

Le vérificateur a confirmé **49 affirmations sur 55** (89 %).

| Contributeur | Affirmations rejetées | Score de confiance | Exactitude (examinateur) |
|---|---|---|---|
| Aditya Khadse | 3 sur 12 | 0,85 | 5 |
| Anmol Lunavat | 0 sur 10 | 1,00 | 5 |
| DEEP MEHTA | 1 sur 11 | 0,95 | 5 |
| Pritesh | 1 sur 10 | 0,94 | 4 |
| Rohit Nair | 1 sur 12 | 0,95 | 3 |

Le score global ne suit pas l'exactitude (corrélation de Spearman −0,11). Pourtant, l'erreur
relevée chez Rohit Nair par l'examinateur avait aussi été rejetée par le vérificateur : le
contrôle est utile **affirmation par affirmation**, d'où l'affichage en rouge dans l'application.

## Coût

| Rôle | Modèle | Appels | Tokens | Calcul |
|---|---|---|---|---|
| Analyste | gpt-oss-120b (Groq) | 20 | 82 800 | 76 s |
| Vérificateur | qwen3.8-27b (Groq) | 19 | 63 600 | 22 s |
| Examinateur (recherche seulement) | nemotron-3-ultra (OpenRouter) | 16 | 193 900 | 30 min |

Résumer et vérifier cinq étudiants demande environ **100 secondes de calcul**, pour un **coût
nul**. La durée réelle est plus longue à cause des pauses imposées par les offres gratuites.
