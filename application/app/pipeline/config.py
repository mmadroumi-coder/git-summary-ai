"""Configuration du pipeline, version application.

Mêmes fonctions que recherche/pipeline/config.py, mais :
- la configuration vient de app/config.yaml ;
- les fichiers de travail (journal des appels) vont dans application/donnees/.
"""
import json
from pathlib import Path

import yaml
from dotenv import load_dotenv

APP = Path(__file__).resolve().parent.parent      # application/app/
APPLICATION = APP.parent                          # application/
RACINE = APPLICATION.parent                       # git-summary-ai/
load_dotenv(RACINE / ".env")


def charger_config(fichier=None):
    with open(fichier or APP / "config.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def chemin(*parties):
    p = APPLICATION.joinpath("donnees", *parties)
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def lire_jsonl(fichier):
    with open(fichier, encoding="utf-8") as f:
        return [json.loads(ligne) for ligne in f if ligne.strip()]


def ecrire_jsonl(fichier, objets):
    with open(fichier, "w", encoding="utf-8") as f:
        for o in objets:
            f.write(json.dumps(o, ensure_ascii=False) + "\n")
