# Architecture de Git-Summary AI

Ce document décrit, par des diagrammes Mermaid (affichés directement par GitHub), comment les
parties du projet s'enchaînent : le pipeline partagé, l'évaluation de la recherche, l'application
et sa base de données.

## 1. Le pipeline partagé

Le même pipeline sert à la recherche et à l'application. Seule l'extraction change :
PyDriller (dépôt cloné) dans la recherche, API GitHub (sans clonage) dans l'application.
Le LLM n'intervient qu'aux étapes « analyste » et « vérificateur ».

```mermaid
flowchart TB
    A[Dépôt Git] --> B["Extraction<br/>PyDriller (recherche)<br/>API GitHub (application)"]
    B --> C["Nettoyage<br/>fusions, fichiers générés,<br/>identités fusionnées"]
    C --> D["Indicateurs<br/>commits, lignes, types,<br/>complexité lizard"]
    C --> E{"Découpage adaptatif<br/>budget 4 500 tokens"}
    E -->|tient dans le budget| F1[Un seul appel]
    E -->|dépasse| F2[Lots puis synthèse]
    E -->|résumés partiels trop longs| F3[Synthèse hiérarchique]
    F1 --> G["Analyste (LLM)<br/>affirmations liées aux commits"]
    F2 --> G
    F3 --> G
    G --> H["Vérificateur (LLM)<br/>contrôle chaque affirmation"]
    H --> I["Score de confiance<br/>0,6 × vérification + 0,4 × lecture"]
    D --> J[Rapport par contributeur]
    I --> J
```

## 2. L'évaluation de la recherche

Trois méthodes produisent un résumé par contributeur ; l'examinateur les note sans savoir
quelle méthode a écrit chaque résumé.

```mermaid
flowchart TB
    P[Commits nettoyés d'un contributeur] --> B1["Baseline<br/>lignes + mots-clés TF-IDF"]
    P --> B2["Méthode classique<br/>règles + lizard"]
    P --> B3["LLM<br/>analyste + vérificateur"]
    B1 --> X["Examinateur (LLM-juge, autre famille)<br/>méthode cachée, ordre tiré au hasard"]
    B2 --> X
    B3 --> X
    P --> X
    X --> N["Notes de 1 à 5 : exactitude, complétude,<br/>nature, qualité, complexité"]
    N --> S["etape4_resultats.py<br/>moyennes, graphique, Wilcoxon,<br/>confiance contre examinateur, coût"]
```

## 3. L'application

FastAPI produit les pages HTML (Jinja2). L'analyse tourne en arrière-plan ; elle écrit sa
progression dans SQLite et la page la relit toutes les 2 secondes (HTMX).

```mermaid
flowchart LR
    N["Navigateur<br/>Jinja2, Bootstrap,<br/>HTMX, Chart.js"] <-->|HTTP| F["FastAPI<br/>auth (F1), depots (F2),<br/>analyses (F3-F7),<br/>validations (F8-F9)"]
    F <-->|OAuth, dépôts| G[GitHub]
    F -->|BackgroundTasks| T["Tâche de fond<br/>extraction, pipeline,<br/>score de confiance"]
    T -->|commits| G
    T -->|analyste, vérificateur| L["Groq<br/>secours : OpenRouter"]
    T -->|résultats, progression| D[(SQLite)]
    F <--> D
```

## 4. Le déroulement d'une analyse

```mermaid
sequenceDiagram
    actor E as Enseignant
    participant P as Page (navigateur)
    participant A as FastAPI
    participant T as Tâche de fond
    participant G as API GitHub
    participant L as LLM (Groq)
    participant D as SQLite
    E->>P: choisit un dépôt et la langue
    P->>A: POST /analyses
    A->>D: crée l'analyse (en attente)
    A-->>T: lance l'analyse en arrière-plan
    A->>P: redirige vers la page de progression
    T->>G: lit les commits et leurs diffs
    loop pour chaque contributeur
        T->>L: lots, synthèse, vérification
        T->>D: progression, résumé, affirmations
    end
    loop toutes les 2 s
        P->>A: GET /analyses/{id}/progression
        A->>D: lit la progression
    end
    A->>P: analyse terminée : affichage du rapport
    E->>P: valide, corrige ou rejette
    P->>A: POST /resumes/{id}/validation
    A->>D: écrit la décision dans le registre d'erreurs
```

## 5. La base de données

```mermaid
erDiagram
    UTILISATEUR ||--o{ ANALYSE : lance
    ANALYSE ||--o{ RESUME : contient
    RESUME ||--o{ AFFIRMATION : contient
    RESUME ||--o{ CORRECTION : "est validé dans"
    UTILISATEUR {
        int id
        string login
        string token
    }
    ANALYSE {
        int id
        string depot
        string langue
        string statut
        int progression
        string configuration
    }
    RESUME {
        int id
        string contributeur
        float score_confiance
        float taux_verification
        float taux_lecture
        string statut_validation
    }
    AFFIRMATION {
        int id
        string dimension
        string texte
        string commits
        bool confirmee
        string raison
    }
    CORRECTION {
        int id
        string decision
        string type_erreur
        string resume_origine
        string resume_corrige
        float score_confiance
        string configuration
    }
```

Le registre d'erreurs (`correction`) est conservé quand une analyse est supprimée : il garde le
nom du dépôt, le contributeur et les deux versions du résumé.
