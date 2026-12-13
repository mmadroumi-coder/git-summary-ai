"""Méthode 2, classique (sans LLM) : règles sur les messages (type de commit) + mesures du code (lizard).

Elle couvre les trois dimensions, mais seulement avec des chiffres et des règles fixes.
"""
import re
from collections import Counter

from pipeline.indicateurs import categorie_fichier, type_commit

MESSAGES_VAGUES = r"^(update|fix|changes?|wip|minor|test|edit|modif\w*)\b"


def resumer(groupes):
    resumes = {}
    for a, cs in groupes.items():
        types = Counter(type_commit(c["message"]) for c in cs)
        lignes_cat = Counter()
        lignes_fichier = Counter()
        for c in cs:
            for f in c["fichiers"]:
                lignes_cat[categorie_fichier(f["chemin"])] += len(f["lignes_utiles"])
                lignes_fichier[f["chemin"]] += len(f["lignes_utiles"])
        total = sum(lignes_cat.values()) or 1
        repartition = ", ".join(f"{k} {round(100 * v / total)} %" for k, v in lignes_cat.most_common())
        principaux = ", ".join(f for f, _ in lignes_fichier.most_common(3))

        longueurs = [len(c["message"].split()) for c in cs]
        vagues = sum(1 for c in cs if len(c["message"].split()) <= 2 or re.match(MESSAGES_VAGUES, c["message"].lower()))
        complexites = [f["complexite"] for c in cs for f in c["fichiers"]
                       if f["complexite"] is not None and f["chemin"].endswith(".py")]
        methodes = {m for c in cs for f in c["fichiers"] for m in f["methodes_modifiees"]}
        taille_moyenne = round(total / len(cs))

        resumes[a] = (
            f"Nature : types de commits (règles) : "
            f"{', '.join(f'{n} {k}' for k, n in types.most_common())}. "
            f"Répartition des lignes modifiées : {repartition}. Fichiers principaux : {principaux}.\n"
            f"Qualité : messages de {round(sum(longueurs) / len(longueurs), 1)} mots en moyenne, "
            f"{vagues} sur {len(cs)} jugés vagues ou très courts ; {types.get('test', 0)} commit(s) de tests "
            f"et {types.get('correction', 0)} commit(s) de correction ; "
            f"{round(100 * lignes_cat.get('test', 0) / total)} % des lignes dans des fichiers de tests.\n"
            f"Complexité : complexité cyclomatique moyenne des fichiers Python modifiés : "
            f"{round(sum(complexites) / len(complexites), 1) if complexites else 'non mesurable'} ; "
            f"{len(methodes)} fonctions ou méthodes modifiées ; {taille_moyenne} lignes modifiées par commit en moyenne."
        )
    return resumes
