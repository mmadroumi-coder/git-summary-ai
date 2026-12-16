"""F3 à F7 : lancement de l'analyse, progression, rapport par contributeur, indicateurs, confiance."""
import json

from fastapi import APIRouter, BackgroundTasks, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlmodel import Session, select

from ..db import session
from ..models import Affirmation, Analyse, Resume
from ..pipeline.config import charger_config
from ..services import analyse as service_analyse
from ..services.analyse import EN_COURS
from ..services import github
from ..web import gabarits, page, utilisateur_connecte

router = APIRouter(tags=["Analyses (F3 à F7)"])

LANGUES = ["français", "anglais", "arabe", "espagnol"]
DIMENSIONS = [("nature", "Nature"), ("qualite", "Qualité"), ("complexite", "Complexité")]


@router.post("/analyses", summary="Lance l'analyse d'un dépôt (en arrière-plan)")
def lancer(request: Request, taches: BackgroundTasks, depot: str = Form(...),
           langue: str = Form("français"), s: Session = Depends(session)):
    nom = github.nom_depuis_url(depot)
    if not nom:
        raise HTTPException(400, "Adresse de dépôt non reconnue (ex. https://github.com/proprietaire/nom).")
    u = utilisateur_connecte(request, s)
    a = Analyse(depot=nom, langue=langue if langue in LANGUES else "français", utilisateur_id=u.id if u else None)
    s.add(a)
    s.commit()
    s.refresh(a)
    taches.add_task(service_analyse.lancer, a.id)
    return RedirectResponse(f"/analyses/{a.id}", status_code=303)


def _analyse(s, analyse_id):
    a = s.get(Analyse, analyse_id)
    if not a:
        raise HTTPException(404, "Analyse introuvable")
    return a


@router.get("/analyses/{analyse_id}", summary="Progression, puis rapport de l'analyse")
def voir(request: Request, analyse_id: int, s: Session = Depends(session)):
    a = _analyse(s, analyse_id)
    if a.statut != "terminée":
        return page(request, "analyse.html", s, a=a)
    return page(request, "rapport.html", s, a=a, **rapport(s, a))


@router.get("/analyses/{analyse_id}/progression", response_class=HTMLResponse,
            summary="Morceau de page redemandé toutes les 2 s par HTMX")
def progression(request: Request, analyse_id: int, s: Session = Depends(session)):
    a = _analyse(s, analyse_id)
    if a.statut == "terminée":
        return HTMLResponse("", headers={"HX-Redirect": f"/analyses/{a.id}"})
    return gabarits.TemplateResponse(request, "_progression.html", {"a": a})


def texte_resume(affirmations):
    """Résumé en texte simple (proposé dans le formulaire de correction, F8)."""
    blocs = []
    for cle, titre in DIMENSIONS:
        lignes = [f"- {x.texte}" for x in affirmations if x.dimension == cle]
        if lignes:
            blocs.append(f"{titre} :\n" + "\n".join(lignes))
    return "\n".join(blocs)


def rapport(s, a):
    seuil = charger_config()["seuil_a_verifier"]
    resumes = s.exec(select(Resume).where(Resume.analyse_id == a.id).order_by(Resume.contributeur)).all()
    cartes = []
    for r in resumes:
        affs = s.exec(select(Affirmation).where(Affirmation.resume_id == r.id)).all()
        cartes.append({
            "r": r,
            "ind": json.loads(r.indicateurs),
            "a_verifier": r.score_confiance < seuil,
            "dimensions": [(titre, [{"x": x, "commits": json.loads(x.commits)} for x in affs if x.dimension == cle])
                           for cle, titre in DIMENSIONS],
            "texte": texte_resume(affs),
            "non_confirmees": sum(1 for x in affs if not x.confirmee),
        })
    # Données des graphiques (F6), triées comme les cartes
    graphiques = {
        "noms": [c["r"].contributeur for c in cartes],
        "commits": [c["ind"]["commits"] for c in cartes],
        "ajouts": [c["ind"]["lignes_ajoutees"] for c in cartes],
        "suppressions": [c["ind"]["lignes_supprimees"] for c in cartes],
        "confiance": [c["r"].score_confiance for c in cartes],
    }
    return {"cartes": cartes, "graphiques": graphiques, "seuil": seuil}


@router.post("/analyses/{analyse_id}/supprimer",
             summary="Supprime une analyse, ses résumés et ses affirmations (le registre d'erreurs est conservé)")
def supprimer(request: Request, analyse_id: int, s: Session = Depends(session)):
    a = _analyse(s, analyse_id)
    u = utilisateur_connecte(request, s)
    if a.utilisateur_id and (not u or u.id != a.utilisateur_id):
        raise HTTPException(403, "Cette analyse appartient à un autre utilisateur.")
    if a.statut in EN_COURS:
        raise HTTPException(409, "Analyse en cours : attendez qu'elle se termine avant de la supprimer.")
    for r in s.exec(select(Resume).where(Resume.analyse_id == a.id)).all():
        for x in s.exec(select(Affirmation).where(Affirmation.resume_id == r.id)).all():
            s.delete(x)
        s.delete(r)
    s.delete(a)
    s.commit()
    return RedirectResponse("/depots" if u else "/", status_code=303)
