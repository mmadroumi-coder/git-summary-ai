"""Brique 4 : découpage adaptatif des commits d'un contributeur en « lots ».

Un lot est le texte envoyé au LLM en un seul appel ; il doit tenir dans le budget
(config « budget_tokens »). Trois cas (branches) :
  1. tout tient dans le budget          -> un seul appel ;
  2. sinon                              -> plusieurs lots, puis une synthèse ;
  3. si les résumés partiels dépassent  -> synthèse hiérarchique (voir analyse.py).
Les lots suivent l'ordre chronologique des commits.
"""
from collections import defaultdict


def estimer_tokens(texte):
    """Estimation simple : environ 3 caractères par token pour du code."""
    return len(texte) // 3 + 1


def court(h):
    return h[:7]


def texte_commit(c, max_lignes):
    """Texte d'un commit pour le LLM. Renvoie (texte, lignes envoyées, lignes utiles totales)."""
    morceaux = [f"[commit {court(c['hash'])} | {c['date'][:10]}] {c['message'].strip()}"]
    envoyees = totales = 0
    for f in c["fichiers"]:
        lignes = f["lignes_utiles"]
        totales += len(lignes)
        gardees = lignes[:max_lignes]
        envoyees += len(gardees)
        morceaux.append(f"Fichier : {f['chemin']} ({f['type']}, +{f['ajouts']} -{f['suppressions']})")
        morceaux.extend(gardees)
        if len(lignes) > max_lignes:
            morceaux.append(f"... ({len(lignes) - max_lignes} lignes non montrées)")
    return "\n".join(morceaux), envoyees, totales


def par_contributeur(commits):
    groupes = defaultdict(list)
    for c in sorted(commits, key=lambda c: c["date"]):
        groupes[c["auteur"]].append(c)
    return dict(groupes)


def decouper(commits_auteur, config):
    """Renvoie {"lots": [textes], "lignes_envoyees": n, "lignes_totales": n}."""
    budget = config["budget_tokens"]
    max_lignes = config["nettoyage"]["max_lignes_diff_par_fichier"]
    lots, courant, taille = [], [], 0
    envoyees = totales = 0
    for c in commits_auteur:
        texte, env, tot = texte_commit(c, max_lignes)
        # Un commit trop gros à lui seul : on réduit les lignes montrées par fichier
        limite = max_lignes
        while estimer_tokens(texte) > budget and limite > 5:
            limite //= 2
            texte, env, tot = texte_commit(c, limite)
        envoyees += env
        totales += tot
        t = estimer_tokens(texte)
        if courant and taille + t > budget:
            lots.append("\n\n".join(courant))
            courant, taille = [], 0
        courant.append(texte)
        taille += t
    if courant:
        lots.append("\n\n".join(courant))
    return {"lots": lots, "lignes_envoyees": envoyees, "lignes_totales": totales}
