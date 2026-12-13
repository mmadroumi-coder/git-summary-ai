"""Brique 1 : extraction de tous les commits d'un dépôt avec PyDriller.

Sortie : donnees/extraits/<nom>_brut.jsonl (un commit par ligne).
PyDriller calcule aussi, avec lizard, la complexité des fichiers de code.
"""
import os

from pydriller import Repository

from .config import chemin, ecrire_jsonl


def extraire(config):
    depot = config["depot"]
    # Dossier où le dépôt est cloné (modifiable par la variable GSA_DOSSIER_CLONE)
    dossier_clone = os.getenv("GSA_DOSSIER_CLONE") or str(chemin("donnees", "depots", "x").parent)
    os.makedirs(dossier_clone, exist_ok=True)

    commits = []
    for c in Repository(depot["url"], clone_repo_to=dossier_clone).traverse_commits():
        fichiers = []
        for m in c.modified_files:
            try:
                complexite, nloc = m.complexity, m.nloc
                methodes = [meth.name for meth in m.changed_methods]
            except Exception:          # fichier que lizard ne sait pas lire
                complexite, nloc, methodes = None, None, []
            fichiers.append({
                "chemin": m.new_path or m.old_path,
                "type": m.change_type.name,          # ADD, MODIFY, DELETE, RENAME
                "ajouts": m.added_lines,
                "suppressions": m.deleted_lines,
                "diff": m.diff,
                "complexite": complexite,            # complexité cyclomatique du fichier après le commit
                "nloc": nloc,                        # lignes de code sans commentaires
                "methodes_modifiees": methodes,
            })
        commits.append({
            "hash": c.hash,
            "auteur": c.author.name,
            "email": c.author.email,
            "date": c.author_date.isoformat(),
            "message": c.msg,
            "fusion": c.merge,
            "fichiers": fichiers,
        })
    sortie = chemin("donnees", "extraits", f"{depot['nom']}_brut.jsonl")
    ecrire_jsonl(sortie, commits)
    print(f"Extraction : {len(commits)} commits -> {sortie}")
    return commits
