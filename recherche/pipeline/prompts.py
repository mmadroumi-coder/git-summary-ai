"""Brique 5 : textes des consignes (prompts) envoyées aux LLM. Un seul prompt paramétré par la langue."""

GRILLE = """Les trois dimensions à couvrir :
- nature : quel type de travail (code, tests, documentation, configuration / intégration continue) et sur quelles parties du projet ;
- qualite : clarté des messages de commit, présence de tests, bonnes pratiques, corrections de bugs ;
- complexite : difficulté réelle des changements (logique ou algorithme nouveau, ou simples modifications)."""

FORMAT = """Réponds UNIQUEMENT avec un objet JSON de la forme :
{"affirmations": [{"dimension": "nature" | "qualite" | "complexite", "texte": "...", "commits": ["abc1234"]}]}
Chaque affirmation cite le ou les identifiants courts (7 caractères) des commits qui la prouvent."""


def analyste_lot(auteur, lot, langue):
    systeme = ("Tu es un expert en revue de code. Tu résumes la contribution d'un étudiant "
               "à un projet de groupe, uniquement à partir des commits fournis. "
               "Tu n'inventes rien : chaque affirmation doit être vérifiable dans les commits cités.")
    utilisateur = f"""Contributeur : {auteur}
Voici ses commits (message, puis lignes ajoutées « + » et supprimées « - » par fichier) :

{lot}

Écris entre 6 et 12 affirmations courtes, en {langue}, sur sa contribution.
{GRILLE}
{FORMAT}"""
    return [{"role": "system", "content": systeme}, {"role": "user", "content": utilisateur}]


def analyste_synthese(auteur, affirmations_partielles, langue):
    systeme = ("Tu es un expert en revue de code. Tu fusionnes des résumés partiels de la contribution "
               "d'un étudiant en un résumé final, sans ajouter aucun fait nouveau.")
    liste = "\n".join(f"- [{a['dimension']}] {a['texte']} (commits : {', '.join(a['commits'])})"
                      for a in affirmations_partielles)
    utilisateur = f"""Contributeur : {auteur}
Affirmations issues de plusieurs parties de son historique :
{liste}

Fusionne-les en 8 à 12 affirmations, en {langue} : regroupe les doublons, garde les plus importantes,
conserve les identifiants de commits qui les prouvent.
{GRILLE}
{FORMAT}"""
    return [{"role": "system", "content": systeme}, {"role": "user", "content": utilisateur}]


def verificateur(affirmations, preuves, langue):
    systeme = ("Tu es un vérificateur strict. Pour chaque affirmation, tu dis si elle est confirmée "
               "par les commits fournis. En cas de doute, elle n'est pas confirmée.")
    liste = "\n".join(f"{a['id']}. {a['texte']} (commits cités : {', '.join(a['commits'])})" for a in affirmations)
    utilisateur = f"""Affirmations à vérifier :
{liste}

Commits cités (message, puis lignes ajoutées « + » et supprimées « - ») :
{preuves}

Réponds UNIQUEMENT avec un objet JSON de la forme :
{{"verdicts": [{{"id": 1, "confirmee": true, "raison": "courte justification en {langue}"}}]}}"""
    return [{"role": "system", "content": systeme}, {"role": "user", "content": utilisateur}]
