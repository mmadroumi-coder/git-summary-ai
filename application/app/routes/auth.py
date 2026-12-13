"""F1 : connexion avec GitHub (OAuth)."""
import secrets

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlmodel import Session, select

from .. import config
from ..db import session
from ..models import Utilisateur
from ..services import github

router = APIRouter(prefix="/auth", tags=["Connexion (F1)"])


@router.get("/login", summary="Redirige vers la page de connexion de GitHub")
def login(request: Request):
    if not config.GITHUB_CLIENT_ID:
        raise HTTPException(500, "GITHUB_CLIENT_ID manquant dans le fichier .env")
    state = secrets.token_urlsafe(16)
    request.session["state"] = state
    return RedirectResponse(github.url_autorisation(state))


@router.get("/callback", summary="Retour de GitHub après la connexion")
def callback(request: Request, code: str = "", state: str = "", s: Session = Depends(session)):
    if not code or state != request.session.pop("state", None):
        raise HTTPException(400, "Connexion refusée ou expirée : recommencez.")
    token = github.echanger_code(code)
    infos = github.utilisateur(token)
    u = s.exec(select(Utilisateur).where(Utilisateur.login == infos["login"])).first() \
        or Utilisateur(login=infos["login"])
    u.nom, u.avatar, u.token = infos.get("name") or infos["login"], infos.get("avatar_url", ""), token
    s.add(u)
    s.commit()
    s.refresh(u)
    request.session["utilisateur_id"] = u.id
    return RedirectResponse("/depots", status_code=303)


@router.get("/logout", summary="Déconnexion")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/", status_code=303)
