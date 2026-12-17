# Rejouer la recherche

La recherche compare trois méthodes de résumé sur le dépôt
[`alunavat/csc510-22-group-5`](https://github.com/alunavat/csc510-22-group-5). Elle se lance en
**quatre scripts**, depuis le dossier `git-summary-ai`, environnement activé, dans l'ordre :

| Commande | Ce qu'elle fait | LLM |
|---|---|---|
| `python recherche\etape1_preparation.py` | Extrait les commits (PyDriller), les nettoie, calcule les indicateurs | non |
| `python recherche\etape2_llm.py` | Résumé de chaque contributeur par l'analyste, vérification, score de confiance | oui (Groq) |
| `python recherche\etape3_evaluation.py` | Résumés de la baseline et de la méthode classique, notes de l'examinateur | oui (OpenRouter) |
| `python recherche\etape4_resultats.py` | Tableau et graphique des notes, test de Wilcoxon, confiance contre examinateur, coût | non |

!!! note "Reprise automatique"
    Chaque script enregistre son travail au fur et à mesure. S'il est coupé (fermeture de cmd,
    limite journalière d'un service gratuit), relancez la même commande : il reprend là où il
    s'était arrêté.

## Les réglages : `recherche/config.yaml`

Tout ce qui peut changer est dans ce fichier, pas dans le code :

| Réglage | Rôle |
|---|---|
| `depot` | Dépôt étudié (adresse et nom court) |
| `identites` | Noms Git d'une même personne, à regrouper (ex. `Rohit Nair: [Rohit, rohit97n]`) |
| `min_commits` | Nombre minimal de commits utiles pour résumer un contributeur (5) |
| `nettoyage.exclus` | Motifs des fichiers qui ne sont pas un travail humain (`get-pip.py`, `*.html`, …) |
| `nettoyage.max_lignes_diff_par_fichier`, `budget_tokens` | Découpage : 150 lignes par fichier, 4 500 tokens par appel |
| `services`, `roles` | Adresse et clé de chaque service ; modèle de chaque rôle, avec ses secours |

Pour étudier un autre dépôt, changez `depot`, adaptez `identites` et `nettoyage.exclus`, puis relancez les
quatre étapes.

## Les fichiers produits

| Fichier | Contenu |
|---|---|
| `donnees/extraits/*_brut.jsonl` | Tous les commits extraits (non publié, recréable) |
| `donnees/extraits/*_propre.jsonl` | Commits utiles après nettoyage (non publié, recréable) |
| `resultats/indicateurs.csv` | Indicateurs calculés sans LLM |
| `resultats/resumes_llm.json` | Affirmations du LLM, commits cités, verdicts, taux et score |
| `resultats/resumes_trois_methodes.json` | Les trois résumés de chaque contributeur |
| `resultats/notes_examinateur.csv` | Notes et justifications de l'examinateur |
| `resultats/journal_appels.jsonl` | Un enregistrement par appel : rôle, modèle, durée, tokens |
| `resultats/comparaison_methodes.png` | Graphique des notes moyennes |

!!! warning "Résultats non strictement identiques"
    Les réponses des LLM varient légèrement d'une exécution à l'autre. Les résultats décrits dans
    cette documentation et dans le rapport sont ceux conservés dans `recherche/resultats/`.
