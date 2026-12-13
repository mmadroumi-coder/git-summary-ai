"""Connexion à la base SQLite (un simple fichier : application/donnees/git_summary.db)."""
from sqlmodel import Session, SQLModel, create_engine

from .config import CHEMIN_BASE

CHEMIN_BASE.parent.mkdir(parents=True, exist_ok=True)
# check_same_thread=False : l'analyse tourne dans un autre fil d'exécution que les pages
moteur = create_engine(f"sqlite:///{CHEMIN_BASE}", connect_args={"check_same_thread": False})


def creer_tables():
    from . import models  # noqa: F401  (enregistre les tables)
    SQLModel.metadata.create_all(moteur)


def session():
    """Fournit une session de base de données à chaque requête (dépendance FastAPI)."""
    with Session(moteur) as s:
        yield s
