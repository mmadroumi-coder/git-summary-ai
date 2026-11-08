"""
Extraction de l'historique d'un dépôt Git avec PyDriller.

Ce module lit tous les commits d'un dépôt déjà cloné (dans donnees/depots/)
et enregistre, pour chaque commit, ses informations et ses fichiers modifiés
dans un fichier JSON Lines (donnees/extraits/<nom_du_depot>.jsonl) :
une ligne de texte = un commit.

Version minimale (squelette fonctionnel) : rien n'est encore filtré ici.
Les fusions, les robots et les fichiers générés sont gardés ; c'est
nettoyage.py qui les retirera.

Utilisation dans cmd, depuis le dossier Recherche :
    python -m pipeline.extraction donnees\\depots\\colorama
"""

import argparse
import json
from pathlib import Path

from pydriller import Repository

# Dossier Recherche/ : deux niveaux au-dessus de ce fichier
# (Recherche/pipeline/extraction.py). Les chemins par défaut en dépendent,
# ce qui permet de lancer le script depuis n'importe quel dossier.
DOSSIER_RECHERCHE = Path(__file__).resolve().parents[1]
DOSSIER_EXTRAITS = DOSSIER_RECHERCHE / "donnees" / "extraits"


def decrire_fichier(fichier):
    """Transforme un fichier modifié (objet PyDriller) en dictionnaire simple."""
    return {
        # new_path est vide quand le fichier a été supprimé : on prend alors l'ancien chemin
        "chemin": fichier.new_path or fichier.old_path,
        "ancien_chemin": fichier.old_path,
        # ADD (ajout), MODIFY (modification), DELETE (suppression), RENAME (renommage)...
        "type_changement": fichier.change_type.name,
        "lignes_ajoutees": fichier.added_lines,
        "lignes_supprimees": fichier.deleted_lines,
        # Le diff : lignes commençant par "+" (ajoutées) ou "-" (supprimées).
        # Vide pour un fichier binaire (image, etc.).
        "diff": fichier.diff,
    }


def decrire_commit(commit):
    """Transforme un (objet PyDriller) en dictionnaire simple."""
    nb_parents = len(commit.parents)
    return {
        "hash": commit.hash,
        "auteur_nom": commit.author.name,
        "auteur_email": commit.author.email,
        # Date au format texte ISO 8601, avec le fuseau horaire de l'auteur
        "date": commit.author_date.isoformat(),
        "message": commit.msg,
        "nb_parents": nb_parents,
        # Un commit de fusion a au moins deux parents
        "est_fusion": nb_parents > 1,
        "fichiers": [decrire_fichier(f) for f in commit.modified_files],
    }


def extraire_depot(chemin_depot, chemin_sortie=None):
    """
    Lit tous les commits du dépôt et les écrit dans un fichier JSON Lines.

    chemin_depot  : dossier du dépôt cloné (il doit contenir un dossier .git)
    chemin_sortie : fichier .jsonl à créer ; par défaut
                    donnees/extraits/<nom_du_depot>.jsonl

    Renvoie le chemin du fichier créé.
    """
    chemin_depot = Path(chemin_depot).resolve()
    if not (chemin_depot / ".git").exists():
        raise FileNotFoundError(
            f"{chemin_depot} n'est pas un dépôt Git cloné (pas de dossier .git)."
        )

    if chemin_sortie is None:
        chemin_sortie = DOSSIER_EXTRAITS / f"{chemin_depot.name}.jsonl"
    chemin_sortie = Path(chemin_sortie)
    # Crée donnees/extraits/ s'il n'existe pas encore
    chemin_sortie.parent.mkdir(parents=True, exist_ok=True)

    print(f"Extraction de {chemin_depot.name} vers {chemin_sortie}")
    nb_commits = 0

    # encoding="utf-8" : indispensable sous Windows, sinon les accents et
    # caractères spéciaux des messages et des diffs provoquent des erreurs.
    with open(chemin_sortie, "w", encoding="utf-8") as sortie:
        # Repository parcourt les commits du plus ancien au plus récent
        for commit in Repository(str(chemin_depot)).traverse_commits():
            ligne = json.dumps(decrire_commit(commit), ensure_ascii=False)
            sortie.write(ligne + "\n")
            nb_commits += 1
            if nb_commits % 50 == 0:
                print(f"  {nb_commits} commits extraits...")

    print(f"Terminé : {nb_commits} commits enregistrés.")
    return chemin_sortie


def main():
    analyseur = argparse.ArgumentParser(
        description="Extrait l'historique d'un dépôt Git en JSON Lines."
    )
    analyseur.add_argument("depot", help="chemin du dépôt cloné, ex. donnees\\depots\\colorama")
    analyseur.add_argument("--sortie", help="fichier .jsonl de sortie (facultatif)")
    arguments = analyseur.parse_args()
    extraire_depot(arguments.depot, arguments.sortie)


# Ce bloc ne s'exécute que si le fichier est lancé directement,
# pas quand il est importé (par exemple depuis un notebook).
if __name__ == "__main__":
    main()