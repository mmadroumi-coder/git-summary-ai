"""Étape 1 (sans LLM) : extraction, nettoyage, indicateurs.

Lancer depuis la racine du projet, venv activé :
    python recherche\\etape1_preparation.py
"""
from pipeline import extraction, indicateurs, nettoyage
from pipeline.config import charger_config

config = charger_config()
extraction.extraire(config)
commits = nettoyage.nettoyer(config)
df = indicateurs.calculer(commits, config)
print(df.to_string(index=False))
