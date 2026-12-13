"""Examinateur (LLM-juge, sur OpenRouter, autre famille que l'analyste).

Il note chaque résumé en le vérifiant dans les commits du contributeur, sans savoir quelle
méthode l'a produit (chaque résumé est noté seul, dans un ordre tiré au hasard).
Grille stricte, notes de 1 à 5 : exactitude, complétude, nature, qualité, complexité.
"""
from pipeline import llm
from pipeline.decoupage import texte_commit

CRITERES = ["exactitude", "completude", "nature", "qualite", "complexite"]

GRILLE = """Grille stricte (note entière de 1 à 5 pour chaque critère) :
- exactitude : les faits énoncés sont-ils vrais d'après les commits ? (1 = plusieurs faits faux ou invérifiables, 5 = tout est vérifié)
- completude : les contributions importantes sont-elles toutes mentionnées ? (1 = l'essentiel manque, 5 = rien d'important ne manque)
- nature : le type de travail et les parties du projet touchées sont-ils correctement décrits ?
- qualite : la qualité du travail (messages, tests, corrections, bonnes pratiques) est-elle jugée correctement ?
- complexite : la difficulté réelle des changements est-elle correctement évaluée ?
Une dimension absente ou marquée « non évaluée » reçoit 1."""


def preuves(commits_auteur):
    return "\n\n".join(texte_commit(c, 60)[0] for c in commits_auteur)


def noter(config, auteur, resume, commits_auteur):
    messages = [
        {"role": "system", "content": "Tu es un examinateur exigeant et impartial. Tu notes un résumé de la "
                                      "contribution d'un étudiant à un projet de groupe en le comparant aux commits réels."},
        {"role": "user", "content": f"""Contributeur : {auteur}

Commits réels du contributeur (message, puis lignes ajoutées « + » et supprimées « - ») :
{preuves(commits_auteur)}

Résumé à noter :
{resume}

{GRILLE}
Réponds UNIQUEMENT avec un objet JSON de la forme :
{{"exactitude": 1-5, "completude": 1-5, "nature": 1-5, "qualite": 1-5, "complexite": 1-5,
  "justification": "deux ou trois phrases en {config['langue']}"}}"""},
    ]
    rep = llm.appeler(config, "examinateur", messages, max_tokens=8000)
    return {k: int(rep[k]) for k in CRITERES} | {"justification": str(rep.get("justification", ""))}
