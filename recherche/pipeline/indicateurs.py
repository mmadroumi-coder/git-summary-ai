"""Brique 3 : indicateurs chiffrés par contributeur (calculés par le code, sans LLM).

Sert aussi à la méthode classique (types de commits par règles, complexité lizard).
"""
import re
from collections import Counter, defaultdict

import pandas as pd

from .config import chemin

# Types de commit reconnus par des règles simples sur le message (ordre = priorité)
REGLES_TYPE = [
    ("correction", r"\b(fix\w*|bug|typo|spelling|error|issue|corrig\w*)\b"),
    ("test", r"\b(test\w*|coverage|pytest|unittest)\b"),
    ("documentation", r"\b(doc\w*|readme|install\.md|comment\w*|\.md)\b"),
    ("config / CI", r"\b(workflow|yml|yaml|ci|action\w*|setup|requirement\w*|lint\w*|gitignore|badge\w*|codecov)\b"),
    ("refactorisation", r"\b(refactor\w*|clean\w*|remov\w*|renam\w*|mov\w*|restructur\w*)\b"),
    ("fonctionnalité", r"\b(add\w*|implement\w*|creat\w*|new|feature\w*|support\w*|init\w*)\b"),
]


def type_commit(message):
    m = message.lower()
    for nom, motif in REGLES_TYPE:
        if re.search(motif, m):
            return nom
    return "autre"


def categorie_fichier(chemin_fichier):
    c = chemin_fichier.lower()
    if "test" in c:
        return "test"
    if c.endswith((".md", ".txt", ".rst", ".cff")) or c.startswith("docs/"):
        return "documentation"
    if c.startswith(".github/") or c.endswith((".yml", ".yaml", ".toml", ".cfg", ".ini")) \
            or c.split("/")[-1] in ("setup.py", "requirements.txt", "requirements-dev.txt", ".gitignore"):
        return "config / CI"
    return "code"


def calculer(commits, config):
    par_auteur = defaultdict(list)
    for c in commits:
        par_auteur[c["auteur"]].append(c)

    lignes = []
    for auteur, cs in sorted(par_auteur.items()):
        ajouts = sum(sum(1 for l in f["lignes_utiles"] if l.startswith("+")) for c in cs for f in c["fichiers"])
        suppr = sum(sum(1 for l in f["lignes_utiles"] if l.startswith("-")) for c in cs for f in c["fichiers"])
        types = Counter(type_commit(c["message"]) for c in cs)
        cats = Counter()
        for c in cs:
            for f in c["fichiers"]:
                cats[categorie_fichier(f["chemin"])] += len(f["lignes_utiles"])
        complexites = [f["complexite"] for c in cs for f in c["fichiers"]
                       if f["complexite"] is not None and f["chemin"].endswith(".py")]
        methodes = {m for c in cs for f in c["fichiers"] for m in f["methodes_modifiees"]}
        lignes.append({
            "contributeur": auteur,
            "commits": len(cs),
            "debut": min(c["date"] for c in cs)[:10],
            "fin": max(c["date"] for c in cs)[:10],
            "fichiers_distincts": len({f["chemin"] for c in cs for f in c["fichiers"]}),
            "lignes_ajoutees": ajouts,
            "lignes_supprimees": suppr,
            "methodes_modifiees": len(methodes),
            "complexite_moyenne_py": round(sum(complexites) / len(complexites), 1) if complexites else 0,
            **{f"type_{k}": v for k, v in types.items()},
            **{f"lignes_{k}": v for k, v in cats.items()},
        })
    df = pd.DataFrame(lignes).fillna(0)
    sortie = chemin("resultats", "indicateurs.csv")
    df.to_csv(sortie, index=False, encoding="utf-8-sig")
    print(f"Indicateurs -> {sortie}")
    return df
