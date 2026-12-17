# Fonctionnement du pipeline

Le pipeline transforme l'historique d'un dépôt en un rapport par contributeur. Le même code sert
à la recherche et à l'application ; seule l'extraction diffère. Un principe guide sa
conception : **tout ce qui peut être calculé exactement par du code l'est**, et seuls la lecture
et le contrôle des diffs sont confiés à des LLM.

```mermaid
flowchart LR
    A[1. Extraction] --> B[2. Nettoyage]
    B --> C[3. Indicateurs]
    B --> D[4. Découpage]
    D --> E[5. Analyste LLM]
    E --> F[6. Vérificateur LLM]
    F --> G[7. Score de confiance]
    C --> H[Rapport]
    G --> H
```

## 1. Extraction

Un **commit** est un enregistrement de Git : auteur, date, message et **diff** (les lignes
ajoutées et supprimées dans chaque fichier).

| | Recherche | Application |
|---|---|---|
| Outil | PyDriller (clone le dépôt) | API REST de GitHub (sans cloner) |
| Requêtes | aucune (lecture locale) | 1 par page de 100 commits + 1 par commit pour son diff |
| Complexité lizard | oui | non (une requête de plus par fichier) |
| Compte GitHub de l'auteur | non | oui (sert à regrouper ses identités) |

Dans les deux cas, chaque commit est écrit au **même format** (un objet JSON par commit) : le
reste du pipeline est partagé.

## 2. Nettoyage

- **Identités** : les noms Git d'une même personne sont regroupés. Recherche : table écrite dans
  `config.yaml`. Application : même e-mail ou même compte GitHub.
- **Commits de fusion** retirés : ils répètent des changements déjà comptés.
- **Fichiers non humains** retirés : scripts recopiés, pages générées, données, licences.
- **Lignes vides** retirées des diffs.
- **Seuil** : 5 commits utiles au moins (recherche), 3 (application).

## 3. Indicateurs (sans LLM)

Nombre de commits, lignes ajoutées et supprimées, fichiers distincts, période, type de chaque
commit (par mots-clés du message) et répartition des lignes par catégorie de fichier.

## 4. Découpage adaptatif

Un LLM ne lit qu'une quantité limitée de texte par appel, mesurée en **tokens** (morceaux de
mots). Le budget est de **4 500 tokens par appel**, fixé par la limite gratuite de Groq (8 000
tokens par minute, réponse comprise). La taille est estimée par *nombre de caractères ÷ 3 + 1*.

| Cas | Traitement |
|---|---|
| Le travail tient dans le budget | Un seul appel |
| Il le dépasse | Lots chronologiques, un résumé partiel par lot, puis une **synthèse** |
| Les résumés partiels dépassent aussi | **Synthèse hiérarchique** par paquets |

Chaque fichier d'un commit est limité à 150 lignes ; si un commit seul dépasse le budget, cette
limite est divisée par deux jusqu'à ce qu'il tienne.

## 5. L'analyste

Il lit les commits et écrit des **affirmations**, chacune sur une dimension et liée à ses commits :

```json
{"dimension": "nature", "texte": "Ajout de la méthode add à la classe Num", "commits": ["16535a1"]}
```

## 6. Le vérificateur

Un modèle d'une **autre famille** reçoit chaque affirmation avec les seuls commits qu'elle cite,
et répond « confirmée » ou non, avec une raison. En cas de doute, l'affirmation n'est pas
confirmée. Une affirmation qui cite un commit d'un autre contributeur est rejetée par le code,
sans appel au modèle.

## 7. Le score de confiance

Calculé par le code, entre 0 et 1 :

\[
\text{confiance} = 0{,}6 \times \frac{\text{affirmations confirmées}}{\text{affirmations}}
+ 0{,}4 \times \frac{\text{lignes utiles envoyées}}{\text{lignes utiles du contributeur}}
\]

Exemple : 9 affirmations confirmées sur 10 et tout le travail lu donnent
0,6 × 0,9 + 0,4 × 1 = **0,94**. En dessous de 0,8, le résumé est « à vérifier en priorité ».

## Les modèles utilisés (tous gratuits)

| Rôle | Modèle | Service | Secours |
|---|---|---|---|
| Analyste | `openai/gpt-oss-120b` | Groq | `gpt-oss-20b`, puis Nemotron (application) |
| Vérificateur | `qwen/qwen3.8-27b` | Groq | Nemotron (application) |
| Examinateur (recherche seulement) | Gemma 4 31B, puis 26B, puis `nemotron-3-ultra-550b` | OpenRouter | — |

Si un service refuse une demande (code 429, « trop de requêtes »), le code attend le délai
indiqué ; après trois refus ou une attente de plus de 60 s, il passe au **modèle de secours**,
qui a son propre quota.

## Du clic sur « Analyser » au rapport

```mermaid
sequenceDiagram
    participant N as Navigateur
    participant S as Serveur FastAPI
    participant T as Tâche de fond
    participant B as Base SQLite
    N->>S: POST /analyses (dépôt, langue)
    S->>B: crée l'analyse
    S->>T: lance le pipeline en arrière-plan
    S-->>N: redirection vers /analyses/{id}
    loop toutes les 2 s (HTMX)
        N->>S: GET /analyses/{id}/progression
        S->>B: lit progression, étape, durée
        S-->>N: barre de progression
    end
    T->>B: écrit la progression après chaque appel
    T->>B: écrit résumés et affirmations, statut « terminée »
    S-->>N: HX-Redirect vers le rapport
```

La base SQLite est le point de rencontre : la tâche de fond **écrit** sa progression, la page de
suivi la **relit**.
