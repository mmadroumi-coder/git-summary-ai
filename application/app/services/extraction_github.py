"""Extraction des commits par l'API GitHub, sans cloner le dépôt.

Produit exactement le même format que recherche/pipeline/extraction.py, pour que le reste du
pipeline (nettoyage, découpage, analyse, confiance) soit partagé.
Limites : une requête par commit ; complexité lizard non calculée (il faudrait une requête
de plus par fichier) ; diffs des très gros fichiers parfois absents ; 5 000 requêtes par heure.
"""
import httpx

from .github import API, entetes, verifier

TYPES = {"added": "ADD", "modified": "MODIFY", "removed": "DELETE", "renamed": "RENAME",
         "copied": "ADD", "changed": "MODIFY"}


def extraire(depot, token, max_commits, rappel=None):
    with httpx.Client(headers=entetes(token), timeout=30) as client:
        shas, page = [], 1
        while len(shas) < max_commits:
            r = client.get(f"{API}/repos/{depot}/commits", params={"per_page": 100, "page": page})
            verifier(r)
            lot = r.json()
            if not lot:
                break
            shas += [c["sha"] for c in lot]
            page += 1
        shas = shas[:max_commits]

        commits = []
        for i, sha in enumerate(shas, 1):
            r = client.get(f"{API}/repos/{depot}/commits/{sha}")
            verifier(r)
            d = r.json()
            info = d["commit"]["author"]
            commits.append({
                "hash": sha,
                "auteur": info["name"],
                "email": info["email"],
                "login": (d.get("author") or {}).get("login"),   # compte GitHub, s'il est connu
                "date": info["date"],
                "message": d["commit"]["message"],
                "fusion": len(d.get("parents", [])) > 1,
                "fichiers": [{
                    "chemin": f["filename"],
                    "type": TYPES.get(f["status"], "MODIFY"),
                    "ajouts": f.get("additions", 0),
                    "suppressions": f.get("deletions", 0),
                    "diff": f.get("patch", ""),
                    "complexite": None,
                    "nloc": None,
                    "methodes_modifiees": [],
                } for f in d.get("files", [])],
            })
            if rappel:
                rappel(i, len(shas))
    return commits
