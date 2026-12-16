"""Point d'entrée de l'application Git-Summary AI (FastAPI).

Lancer depuis le dossier application/, venv activé :
    uvicorn app.main:app --reload
puis ouvrir http://localhost:8000 (documentation de l'API : http://localhost:8000/docs).
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from . import config
from .db import creer_tables
from .routes import analyses, auth, depots, validations
from .routes.analyses import LANGUES
from .routes.validations import TYPES_ERREUR
from .services.analyse import marquer_interrompues
from .web import gabarits


@asynccontextmanager
async def demarrage(app):
    creer_tables()
    marquer_interrompues()
    yield


app = FastAPI(title="Git-Summary AI",
              description="Résumé automatique de la contribution de chaque membre d'un dépôt GitHub, "
                          "avec score de confiance et validation humaine.",
              lifespan=demarrage)
app.add_middleware(SessionMiddleware, secret_key=config.SESSION_SECRET)
app.mount("/static", StaticFiles(directory=str(config.APP / "static")), name="static")
gabarits.env.globals.update(LANGUES=LANGUES, TYPES_ERREUR=TYPES_ERREUR)

for r in (auth.router, depots.router, analyses.router, validations.router):
    app.include_router(r)
