"""
Nettoyage des commits extraits et regroupement par contributeur.

Ce module lit le fichier produit par extraction.py (donnees/extraits/<depot>.jsonl),
ne garde que le vrai travail de chaque personne, puis regroupe les commits par
contributeur. Le résultat est écrit dans donnees/extraits/<depot>_nettoye.json.

Étapes, dans l'ordre :
  1. retirer les fusions ;
  2. retirer les robots ;
  3. ignorer les fichiers générés (fichiers de verrou, dossiers de build, binaires) ;
  4. ignorer les lignes vides et les fichiers dont le changement ne porte que sur des espaces ;
  5. retirer les commits devenus vides ;
  6. unifier les identités : regroupement automatique, puis corrections du fichier
     configurations/identites_<depot>.yaml (facultatif) ;
  7. regrouper les commits par contributeur ;
  8. garder une trace de tout ce qui a été retiré, avec la raison.

Version minimale (squelette fonctionnel).

Utilisation dans cmd, depuis le dossier Recherche :
    python -m pipeline.nettoyage donnees\\extraits\\colorama.jsonl
"""

import argparse
import json
import re
from collections import Counter
from pathlib import Path

import yaml

from pipeline.extraction import DOSSIER_EXTRAITS, DOSSIER_RECHERCHE

DOSSIER_CONFIGURATIONS = DOSSIER_RECHERCHE / "configurations"

# --- Règles du nettoyage -----------------------------------------------------

# Étape 2 : morceaux de texte qui signalent un robot dans le nom ou l'e-mail.
# Liste de robots connus plutôt que le simple mot « bot », qui toucherait aussi
# de vraies personnes (Talbot, Abbott...).
MOTIFS_ROBOTS = [
    "[bot]", "dependabot", "renovate", "imgbot", "pre-commit-ci",
    "github-actions", "greenkeeper", "snyk-bot", "allcontributors",
]

# Étape 3 : fichiers générés automatiquement par un outil.
FICHIERS_GENERES = {
    "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock",
    "Pipfile.lock", "uv.lock", "pdm.lock", "Cargo.lock", "composer.lock",
    "Gemfile.lock", "go.sum",
}
DOSSIERS_GENERES = {
    "node_modules", "dist", "build", "vendor", "__pycache__", ".venv", "venv",
}
EXTENSIONS_IGNOREES = {
    # images et documents
    ".png", ".jpg", ".jpeg", ".gif", ".ico", ".bmp", ".webp", ".pdf",
    # archives, exécutables, fichiers compilés
    ".zip", ".gz", ".tar", ".jar", ".exe", ".dll", ".so", ".pyc", ".whl",
    # polices
    ".woff", ".woff2", ".ttf", ".eot",
    # code minifié et cartes de code source
    ".min.js", ".min.css", ".map",
}

# Étape 6 : adresse e-mail anonyme de GitHub, qui contient l'identifiant du compte.
# Exemples : hugovk@users.noreply.github.com
#            1324225+hugovk@users.noreply.github.com
MOTIF_NOREPLY = re.compile(r"^(?:\d+\+)?([^@]+)@users\.noreply\.github\.com$")


# --- Lecture des fichiers ----------------------------------------------------

def lire_extraits(chemin):
    """Lit un fichier JSON Lines : renvoie la liste des commits (un dictionnaire par ligne)."""
    with open(chemin, encoding="utf-8") as f:
        return [json.loads(ligne) for ligne in f if ligne.strip()]


def charger_corrections(chemin):
    """
    Lit le fichier YAML des corrections d'identités.
    S'il n'existe pas, renvoie des corrections vides : le regroupement sera
    seulement automatique.
    """
    vide = {"fusionner": [], "separer": [], "noms": {}, "robots": []}
    if chemin is None or not Path(chemin).exists():
        print(f"Pas de fichier de corrections ({chemin}) : regroupement automatique seul.")
        return vide
    with open(chemin, encoding="utf-8") as f:
        contenu = yaml.safe_load(f) or {}
    # Une rubrique vide dans le YAML donne None : on la remplace par une liste ou un dictionnaire vide
    for cle, valeur_vide in vide.items():
        if contenu.get(cle) is None:
            contenu[cle] = valeur_vide
    return contenu


# --- Étapes 2 à 4 : robots, fichiers, lignes ---------------------------------

def est_robot(nom, email, robots_supplementaires):
    """Vrai si le nom ou l'e-mail correspond à un robot connu ou déclaré dans le YAML."""
    texte = f"{nom} {email}".lower()
    if any(motif in texte for motif in MOTIFS_ROBOTS):
        return True
    return email.lower() in robots_supplementaires or nom.lower() in robots_supplementaires


def raison_fichier_genere(chemin):
    """Renvoie la raison pour laquelle le fichier est ignoré, ou None s'il est gardé."""
    morceaux = chemin.replace("\\", "/").split("/")
    nom = morceaux[-1]
    if nom in FICHIERS_GENERES:
        return "fichier de verrou"
    if any(dossier in DOSSIERS_GENERES for dossier in morceaux[:-1]):
        return "dossier généré"
    if any(nom.lower().endswith(ext) for ext in EXTENSIONS_IGNOREES):
        return "fichier binaire ou minifié"
    return None


def lire_diff(diff):
    """
    Lit un diff et renvoie quatre listes de lignes (sans le premier caractère) :
      - ajoutees  : lignes commençant par "+" ;
      - supprimees: lignes commençant par "-" ;
      - avant     : le passage tel qu'il était (contexte + lignes supprimées, dans l'ordre) ;
      - apres     : le passage tel qu'il est devenu (contexte + lignes ajoutées, dans l'ordre).
    Les lignes "@@ ... @@" (position du changement) et "\\ No newline at end of file"
    ne sont pas du contenu : elles sont sautées.
    """
    ajoutees, supprimees, avant, apres = [], [], [], []
    for ligne in diff.splitlines():
        if ligne.startswith("@@") or ligne.startswith("\\"):
            continue
        if ligne.startswith("+"):
            ajoutees.append(ligne[1:])
            apres.append(ligne[1:])
        elif ligne.startswith("-"):
            supprimees.append(ligne[1:])
            avant.append(ligne[1:])
        else:
            # Ligne de contexte (commence par un espace) : identique avant et après
            avant.append(ligne[1:])
            apres.append(ligne[1:])
    return ajoutees, supprimees, avant, apres


def sans_espaces(lignes):
    """Colle les lignes en un seul texte et retire tous les espaces, tabulations et retours à la ligne."""
    return "".join("".join(lignes).split())


def nettoyer_fichier(fichier):
    """
    Renvoie (fichier_nettoye, None) si le fichier est gardé,
    ou (None, raison) s'il est ignoré.
    """
    raison = raison_fichier_genere(fichier["chemin"])
    if raison:
        return None, raison
    if not fichier["diff"]:
        return None, "diff vide (renommage sans changement, permissions ou binaire)"

    ajoutees, supprimees, avant, apres = lire_diff(fichier["diff"])
    # Étape 4a : une ligne utile contient autre chose que des espaces
    utiles_ajoutees = [l for l in ajoutees if l.strip()]
    utiles_supprimees = [l for l in supprimees if l.strip()]
    if not utiles_ajoutees and not utiles_supprimees:
        return None, "seulement des lignes vides"

    # Étape 4b : si le passage « avant » et le passage « après » sont identiques une
    # fois les espaces retirés, le changement ne porte que sur des espaces.
    # La comparaison garde l'ordre des lignes : une ligne déplacée compte comme un vrai changement.
    if sans_espaces(avant) == sans_espaces(apres):
        return None, "seulement des changements d'espaces"

    return {
        "chemin": fichier["chemin"],
        "type_changement": fichier["type_changement"],
        "lignes_utiles_ajoutees": len(utiles_ajoutees),
        "lignes_utiles_supprimees": len(utiles_supprimees),
        "diff": fichier["diff"],
    }, None


# --- Étape 6 : unification des identités -------------------------------------

def cles_identite(nom, email, separer):
    """
    Renvoie les « clés » d'une identité : deux identités qui partagent une clé
    appartiennent à la même personne.
    """
    email = email.lower().strip()
    cles = [("email", email)]
    if email in separer:
        # Identité déclarée à part dans le YAML : seul son e-mail compte
        return cles
    nom_normalise = " ".join(nom.lower().split())
    if nom_normalise:
        cles.append(("nom", nom_normalise))
    trouve = MOTIF_NOREPLY.match(email)
    if trouve:
        cles.append(("compte_github", trouve.group(1)))
    return cles


def unifier_identites(commits, corrections):
    """
    Regroupe les identités (nom, e-mail) qui appartiennent à la même personne.
    Renvoie un dictionnaire : identité -> nom affiché de la personne.

    Principe : deux identités sont reliées si elles partagent une clé (même e-mail,
    même nom ou même compte GitHub). Une personne est un groupe d'identités reliées
    de proche en proche : si A est relié à B et B à C, alors A, B et C sont la même
    personne, même si A et C n'ont rien en commun.
    """
    separer = {e.lower() for e in corrections["separer"]}
    nb_commits = Counter((c["auteur_nom"], c["auteur_email"]) for c in commits)
    identites = list(nb_commits)

    # Les clés de chaque identité
    cles_de = {identite: cles_identite(*identite, separer) for identite in identites}

    # Corrections manuelles « fusionner » : chaque liste d'e-mails forme une seule personne.
    # On donne à ces identités une clé commune inventée, ce qui les relie comme les autres clés.
    for numero, groupe in enumerate(corrections["fusionner"]):
        emails = {e.lower() for e in groupe}
        for identite in identites:
            if identite[1].lower() in emails:
                cles_de[identite].append(("fusion", numero))

    # Pour chaque clé, la liste des identités qui la possèdent
    identites_par_cle = {}
    for identite, cles in cles_de.items():
        for cle in cles:
            identites_par_cle.setdefault(cle, []).append(identite)

    # Recherche des groupes : on part d'une identité pas encore classée, puis on
    # suit ses clés vers les identités voisines, et les clés de celles-ci, etc.
    personne_de = {}  # identité -> numéro de son groupe
    groupes = []
    for depart in identites:
        if depart in personne_de:
            continue
        numero = len(groupes)
        groupe, a_visiter = [], [depart]
        personne_de[depart] = numero
        while a_visiter:
            identite = a_visiter.pop()
            groupe.append(identite)
            for cle in cles_de[identite]:
                for voisine in identites_par_cle[cle]:
                    if voisine not in personne_de:
                        personne_de[voisine] = numero
                        a_visiter.append(voisine)
        groupes.append(groupe)

    # Nom affiché de chaque groupe : celui du YAML s'il est donné, sinon le nom le plus utilisé
    noms_imposes = {e.lower(): n for e, n in corrections["noms"].items()}
    nom_de_groupe = []
    for groupe in groupes:
        nom = next((noms_imposes[i[1].lower()] for i in groupe if i[1].lower() in noms_imposes), None)
        if nom is None:
            commits_par_nom = Counter()
            for identite in groupe:
                commits_par_nom[identite[0]] += nb_commits[identite]
            # Le plus de commits ; à égalité, le nom le plus long (souvent le nom complet)
            nom = max(commits_par_nom, key=lambda n: (commits_par_nom[n], len(n)))
        nom_de_groupe.append(nom)

    # Deux groupes distincts peuvent porter le même nom (homonymes, ou identité
    # déclarée à part avec « separer ») : on ajoute alors l'e-mail principal du groupe
    # pour que l'étape 7 ne les refusionne pas. Le groupe le plus actif garde le nom seul.
    commits_du_groupe = [sum(nb_commits[i] for i in groupe) for groupe in groupes]
    deja_pris = set()
    for numero in sorted(range(len(groupes)), key=lambda n: commits_du_groupe[n], reverse=True):
        if nom_de_groupe[numero] in deja_pris:
            email_principal = max(groupes[numero], key=lambda i: nb_commits[i])[1]
            nom_de_groupe[numero] = f"{nom_de_groupe[numero]} <{email_principal}>"
        deja_pris.add(nom_de_groupe[numero])

    return {identite: nom_de_groupe[personne_de[identite]] for identite in identites}


# --- Programme principal -----------------------------------------------------

def nettoyer_depot(chemin_extrait, chemin_identites=None, chemin_sortie=None):
    """
    Nettoie les commits d'un fichier .jsonl et les regroupe par contributeur.

    chemin_extrait   : fichier produit par extraction.py
    chemin_identites : fichier YAML des corrections d'identités ; par défaut
                       configurations/identites_<depot>.yaml
    chemin_sortie    : fichier JSON à créer ; par défaut
                       donnees/extraits/<depot>_nettoye.json

    Renvoie le chemin du fichier créé.
    """
    chemin_extrait = Path(chemin_extrait).resolve()
    depot = chemin_extrait.stem  # nom du fichier sans extension : "colorama"
    if chemin_identites is None:
        chemin_identites = DOSSIER_CONFIGURATIONS / f"identites_{depot}.yaml"
    if chemin_sortie is None:
        chemin_sortie = DOSSIER_EXTRAITS / f"{depot}_nettoye.json"

    commits = lire_extraits(chemin_extrait)
    corrections = charger_corrections(chemin_identites)
    robots_supplementaires = {r.lower() for r in corrections["robots"]}
    commits_retires, fichiers_ignores = [], []

    def retirer(commit, raison):
        commits_retires.append({
            "hash": commit["hash"],
            "auteur": f"{commit['auteur_nom']} <{commit['auteur_email']}>",
            "message": commit["message"].splitlines()[0] if commit["message"] else "",
            "raison": raison,
        })

    # Étapes 1 à 5 : on parcourt les commits et on ne garde que le travail utile
    gardes = []
    for commit in commits:
        if commit["est_fusion"]:
            retirer(commit, "fusion")
            continue
        if est_robot(commit["auteur_nom"], commit["auteur_email"], robots_supplementaires):
            retirer(commit, "robot")
            continue

        fichiers_utiles = []
        for fichier in commit["fichiers"]:
            fichier_nettoye, raison = nettoyer_fichier(fichier)
            if fichier_nettoye:
                fichiers_utiles.append(fichier_nettoye)
            else:
                fichiers_ignores.append({"hash": commit["hash"], "chemin": fichier["chemin"], "raison": raison})

        if not fichiers_utiles:
            retirer(commit, "aucun fichier utile après nettoyage")
            continue
        gardes.append({**commit, "fichiers": fichiers_utiles})

    # Étape 6 : une seule personne pour plusieurs identités
    personne_de = unifier_identites(gardes, corrections)

    # Étape 7 : regroupement par contributeur
    contributeurs = {}
    for commit in gardes:
        identite = (commit["auteur_nom"], commit["auteur_email"])
        nom = personne_de[identite]
        if nom not in contributeurs:
            contributeurs[nom] = {
                "nom": nom, "identites": Counter(), "nb_commits": 0,
                "lignes_utiles_ajoutees": 0, "lignes_utiles_supprimees": 0, "commits": [],
            }
        personne = contributeurs[nom]
        personne["identites"][identite] += 1
        personne["nb_commits"] += 1
        personne["lignes_utiles_ajoutees"] += sum(f["lignes_utiles_ajoutees"] for f in commit["fichiers"])
        personne["lignes_utiles_supprimees"] += sum(f["lignes_utiles_supprimees"] for f in commit["fichiers"])
        personne["commits"].append({
            "hash": commit["hash"],
            "date": commit["date"],
            "message": commit["message"],
            "fichiers": commit["fichiers"],
        })

    # Mise en forme : identités en liste lisible, contributeurs du plus actif au moins actif
    liste_contributeurs = []
    for personne in sorted(contributeurs.values(), key=lambda p: p["nb_commits"], reverse=True):
        personne["identites"] = [
            {"nom": n, "email": e, "nb_commits": nb}
            for (n, e), nb in personne["identites"].most_common()
        ]
        liste_contributeurs.append(personne)

    # Étape 8 : statistiques et trace des retraits
    resultat = {
        "depot": depot,
        "source": chemin_extrait.name,
        "statistiques": {
            "commits_extraits": len(commits),
            "commits_gardes": len(gardes),
            "commits_retires": dict(Counter(r["raison"] for r in commits_retires)),
            "fichiers_ignores": dict(Counter(f["raison"] for f in fichiers_ignores)),
            "identites": len(personne_de),
            "contributeurs": len(liste_contributeurs),
        },
        "contributeurs": liste_contributeurs,
        "retraits": {"commits": commits_retires, "fichiers": fichiers_ignores},
    }

    chemin_sortie = Path(chemin_sortie)
    chemin_sortie.parent.mkdir(parents=True, exist_ok=True)
    with open(chemin_sortie, "w", encoding="utf-8") as sortie:
        json.dump(resultat, sortie, ensure_ascii=False, indent=2)

    afficher_bilan(resultat, chemin_sortie)
    return chemin_sortie


def afficher_bilan(resultat, chemin_sortie):
    """Affiche dans cmd un résumé du nettoyage."""
    stats = resultat["statistiques"]
    print(f"\nNettoyage de {resultat['depot']} -> {chemin_sortie}")
    print(f"  Commits extraits : {stats['commits_extraits']}")
    for raison, nb in stats["commits_retires"].items():
        print(f"    retirés ({raison}) : {nb}")
    print(f"  Commits gardés   : {stats['commits_gardes']}")
    for raison, nb in stats["fichiers_ignores"].items():
        print(f"  Fichiers ignorés ({raison}) : {nb}")
    print(f"  {stats['identites']} identités -> {stats['contributeurs']} contributeurs")
    print("\n  Principaux contributeurs :")
    for personne in resultat["contributeurs"][:8]:
        nb_identites = len(personne["identites"])
        mention = f"  ({nb_identites} identités)" if nb_identites > 1 else ""
        print(f"    {personne['nb_commits']:4d} commits  {personne['nom']}{mention}")


def main():
    analyseur = argparse.ArgumentParser(
        description="Nettoie les commits extraits et les regroupe par contributeur."
    )
    analyseur.add_argument("extrait", help="fichier .jsonl produit par extraction.py")
    analyseur.add_argument("--identites", help="fichier YAML des corrections d'identités (facultatif)")
    analyseur.add_argument("--sortie", help="fichier JSON de sortie (facultatif)")
    arguments = analyseur.parse_args()
    nettoyer_depot(arguments.extrait, arguments.identites, arguments.sortie)


if __name__ == "__main__":
    main()