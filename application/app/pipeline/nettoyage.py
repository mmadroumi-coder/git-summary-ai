"""Brique 2 : nettoyage des commits extraits.

- retire les commits de fusion (merge), qui ne contiennent pas de travail propre ;
- fusionne les identités d'une même personne (config « identites ») ;
- retire les fichiers sans intérêt (config « nettoyage.exclus ») ;
- garde les lignes utiles du diff (lignes ajoutées « + » ou supprimées « - », non vides) ;
- garde les contributeurs ayant au moins « min_commits » commits.
"""
from collections import Counter
from fnmatch import fnmatch

from .config import chemin, ecrire_jsonl, lire_jsonl


def nom_canonique(auteur, email, identites):
    for nom, alias in identites.items():
        if auteur == nom or auteur in alias or email in alias:
            return nom
    return auteur


def est_exclu(chemin_fichier, motifs):
    nom = chemin_fichier.split("/")[-1]
    return any(fnmatch(chemin_fichier, m) or fnmatch(nom, m) for m in motifs)


def lignes_utiles(diff):
    """Lignes ajoutées ou supprimées, sans les en-têtes et sans les lignes vides."""
    utiles = []
    for ligne in (diff or "").splitlines():
        if ligne.startswith(("+++", "---")):
            continue
        if ligne[:1] in "+-" and ligne[1:].strip():
            utiles.append(ligne)
    return utiles


def fusion_par_email(brut):
    """Même adresse e-mail = même personne : on garde le nom le plus fréquent pour cette adresse."""
    noms = {}
    for c in brut:
        noms.setdefault(c["email"], Counter())[c["auteur"]] += 1
    return {email: compteur.most_common(1)[0][0] for email, compteur in noms.items()}


def nettoyer_commits(brut, config):
    """Nettoie une liste de commits extraits et renvoie (commits gardés, nombre de commits par contributeur)."""
    identites = config.get("identites") or {}
    motifs = config["nettoyage"]["exclus"]
    par_email = fusion_par_email(brut) if config.get("fusion_par_email") else {}

    propres = []
    for c in brut:
        if c["fusion"]:
            continue
        fichiers = []
        for f in c["fichiers"]:
            if est_exclu(f["chemin"], motifs):
                continue
            f = dict(f, lignes_utiles=lignes_utiles(f["diff"]))
            del f["diff"]
            if f["lignes_utiles"] or f["type"] in ("DELETE", "RENAME"):
                fichiers.append(f)
        if fichiers:
            auteur = par_email.get(c["email"], c["auteur"])
            propres.append(dict(c, auteur=nom_canonique(auteur, c["email"], identites), fichiers=fichiers))

    nb = Counter(c["auteur"] for c in propres)
    retenus = {a for a, n in nb.items() if n >= config["min_commits"]}
    return [c for c in propres if c["auteur"] in retenus], nb


def nettoyer(config):
    nom = config["depot"]["nom"]
    brut = lire_jsonl(chemin("donnees", "extraits", f"{nom}_brut.jsonl"))
    propres, nb = nettoyer_commits(brut, config)
    sortie = chemin("donnees", "extraits", f"{nom}_propre.jsonl")
    ecrire_jsonl(sortie, propres)
    retenus = {c["auteur"] for c in propres}
    print(f"Nettoyage : {len(brut)} commits bruts -> {len(propres)} commits gardés, "
          f"{len(retenus)} contributeurs : {dict(nb.most_common())}")
    return propres
