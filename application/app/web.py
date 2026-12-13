"""Outils partagés par les pages : moteur de gabarits Jinja2 et utilisateur connecté."""
from fastapi import Request
from fastapi.templating import Jinja2Templates

from .config import APP
from .models import Utilisateur

gabarits = Jinja2Templates(directory=str(APP / "templates"))


def utilisateur_connecte(request: Request, session):
    uid = request.session.get("utilisateur_id")
    return session.get(Utilisateur, uid) if uid else None


def page(request: Request, nom, session, **contexte):
    return gabarits.TemplateResponse(request, nom, {"utilisateur": utilisateur_connecte(request, session), **contexte})
