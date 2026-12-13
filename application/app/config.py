"""Réglages de l'application lus dans le fichier .env (à la racine de git-summary-ai)."""
import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

APP = Path(__file__).resolve().parent
RACINE = APP.parent.parent
load_dotenv(RACINE / ".env")

GITHUB_CLIENT_ID = os.getenv("GITHUB_CLIENT_ID", "")
GITHUB_CLIENT_SECRET = os.getenv("GITHUB_CLIENT_SECRET", "")
URL_CALLBACK = os.getenv("GITHUB_CALLBACK_URL", "http://localhost:8000/auth/callback")

# Clé qui signe le cookie de session ; tirée au hasard si absente (il faudra alors se reconnecter
# à chaque redémarrage de l'application)
SESSION_SECRET = os.getenv("SESSION_SECRET") or secrets.token_hex(32)

CHEMIN_BASE = APP.parent / "donnees" / "git_summary.db"   # base SQLite
