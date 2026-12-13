"""Page d'accueil et F2 : liste des dépôts de l'utilisateur, ou URL d'un dépôt public."""
from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from sqlmodel import Session, select

from ..db import session
from ..models import Analyse
from ..services import github
from ..web import page, utilisateur_connecte

router = APIRouter(tags=["Dépôts (F2)"])


@router.get("/", summary="Accueil", include_in_schema=False)
def accueil(request: Request, s: Session = Depends(session)):
    if utilisateur_connecte(request, s):
        return RedirectResponse("/depots", status_code=303)
    return page(request, "connexion.html", s)


@router.get("/depots", summary="Dépôts de l'utilisateur connecté")
def depots(request: Request, s: Session = Depends(session)):
    u = utilisateur_connecte(request, s)
    if not u:
        return RedirectResponse("/", status_code=303)
    erreur, liste = "", []
    try:
        liste = github.depots(u.token)
    except Exception as e:
        erreur = f"Impossible de lire vos dépôts : {e}"
    analyses = s.exec(select(Analyse).where(Analyse.utilisateur_id == u.id)
                      .order_by(Analyse.debut.desc()).limit(10)).all()
    return page(request, "depots.html", s, depots=liste, erreur=erreur, analyses=analyses)
