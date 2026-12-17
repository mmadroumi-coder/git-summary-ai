# Git-Summary AI

**Qui a fait quoi dans un dépôt GitHub ?** Git-Summary AI lit l'historique d'un dépôt Git et
rédige, pour chaque contributeur, un résumé de la **nature**, de la **qualité** et de la
**complexité** de son travail.

- Chaque affirmation du résumé est **liée aux commits** qui la prouvent.
- Un second modèle **vérifie** chaque affirmation ; un **score de confiance** signale les résumés
  à contrôler en priorité.
- Un enseignant **valide, corrige ou rejette** chaque résumé ; chaque décision est enregistrée
  dans un **registre d'erreurs**.

!!! info "Contexte"
    Projet d'initiation 4A, ENSAM Meknès, filière Intelligence Artificielle et Technologie des
    Données (IATD), projet n° 12. Réalisé par **MADROUMI Mohammed** et **KHADIRI Yasser**.
    Encadrant : Pr. Hosni ; co-encadrant : Pr. Menaoui.

## Les deux volets du projet

| Volet | Rôle | Dossier |
|---|---|---|
| **Recherche** | Montrer par des mesures qu'un LLM résume mieux les contributions qu'une baseline et qu'une méthode classique | `recherche/` |
| **Application** | Mettre le pipeline à la disposition d'un enseignant : connexion GitHub, rapport, validation | `application/` |

## Le résultat principal

Sur un projet réel de cinq étudiants (130 commits utiles), un examinateur LLM qui ignore la
méthode évaluée a noté les résumés de 1 à 5 :

| Méthode | Note moyenne |
|---|---|
| Baseline (volume + mots-clés TF-IDF) | 1,88 |
| Méthode classique (règles + complexité lizard) | 2,84 |
| **LLM** | **4,80** |

Le LLM est le seul à évaluer la qualité et la complexité du travail, pour un coût nul (offres
gratuites). Voir [Résultats de la recherche](resultats.md).

## Par où commencer

| Je veux… | Page |
|---|---|
| Installer le projet sur mon ordinateur | [Installation](installation.md) |
| Analyser un dépôt avec l'application | [Utiliser l'application](application.md) |
| Refaire les expériences de la recherche | [Rejouer la recherche](recherche.md) |
| Comprendre comment le système est construit | [Architecture](architecture.md) et [Fonctionnement du pipeline](pipeline.md) |
| Lire le code d'une fonction | [Référence du code](reference/recherche.md) |

## Documents complémentaires

Le dépôt contient aussi le rapport complet du projet (`rapport/main.pdf`) et deux explications
simplifiées du code : `docs/Explication_application.pdf` et `docs/Explication_recherche.pdf`.
