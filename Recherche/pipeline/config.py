"""Charge la configuration (config.yaml) et les clés secrètes (.env)."""
from pathlib import Path

import yaml
from dotenv import load_dotenv

RECHERCHE = Path(__file__).resolve().parent.parent   # dossier recherche/
RACINE = RECHERCHE.parent                             # dossier git-summary-ai/
load_dotenv(RACINE / ".env")


def charger_config(fichier=None):
    """Lit config.yaml et le renvoie sous forme de dictionnaire."""
    fichier = fichier or RECHERCHE / "config.yaml"
    with open(fichier, encoding="utf-8") as f:
        return yaml.safe_load(f)


def chemin(*parties):
    """Chemin à l'intérieur du dossier recherche/ (crée le dossier parent si besoin)."""
    p = RECHERCHE.joinpath(*parties)
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def lire_jsonl(fichier):
    import json
    with open(fichier, encoding="utf-8") as f:
        return [json.loads(ligne) for ligne in f if ligne.strip()]


def ecrire_jsonl(fichier, objets):
    import json
    with open(fichier, "w", encoding="utf-8") as f:
        for o in objets:
            f.write(json.dumps(o, ensure_ascii=False) + "\n")
