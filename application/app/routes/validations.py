"""F8 et F9 : validation humaine des résumés et registre d'erreurs (avec export CSV)."""
import csv
import io

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse, StreamingResponse
from sqlmodel import Session, select

from ..db import session
from ..models import Affirmation, Analyse, Correction, Resume
from ..web import page
from .analyses import texte_resume

router = APIRouter(tags=["Validation et registre (F8, F9)"])

TYPES_ERREUR = ["aucune", "affirmation inventée (hallucination)", "contribution oubliée",
                "mauvaise attribution", "qualité mal évaluée", "complexité mal évaluée", "autre"]
DECISIONS = {"valider": "validé", "corriger": "corrigé", "rejeter": "rejeté"}


@router.post("/resumes/{resume_id}/validation", summary="Valider, corriger ou rejeter un résumé")
def valider(resume_id: int, decision: str = Form(...), type_erreur: str = Form("aucune"),
            resume_corrige: str = Form(""), commentaire: str = Form(""), s: Session = Depends(session)):
    r = s.get(Resume, resume_id)
    if not r or decision not in DECISIONS:
        raise HTTPException(400, "Demande invalide")
    a = s.get(Analyse, r.analyse_id)
    affs = s.exec(select(Affirmation).where(Affirmation.resume_id == r.id)).all()
    r.statut_validation = DECISIONS[decision]
    s.add(r)
    s.add(Correction(
        resume_id=r.id, analyse_id=a.id, depot=a.depot, contributeur=r.contributeur,
        decision=DECISIONS[decision], type_erreur=type_erreur if decision != "valider" else "aucune",
        resume_origine=texte_resume(affs), resume_corrige=resume_corrige if decision == "corriger" else "",
        commentaire=commentaire, score_confiance=r.score_confiance, configuration=a.configuration))
    s.commit()
    return RedirectResponse(f"/analyses/{a.id}#resume-{r.id}", status_code=303)


@router.get("/registre", summary="Registre d'erreurs (page)")
def registre(request: Request, s: Session = Depends(session)):
    lignes = s.exec(select(Correction).order_by(Correction.date.desc())).all()
    existantes = set(s.exec(select(Analyse.id)).all())
    return page(request, "registre.html", s, lignes=lignes, existantes=existantes)


@router.get("/registre.csv", summary="Registre d'erreurs (export CSV)")
def registre_csv(s: Session = Depends(session)):
    lignes = s.exec(select(Correction).order_by(Correction.date)).all()
    tampon = io.StringIO()
    tampon.write("﻿")   # pour qu'Excel lise bien les accents
    w = csv.writer(tampon, delimiter=";")
    colonnes = ["date", "depot", "contributeur", "decision", "type_erreur", "score_confiance",
                "commentaire", "resume_origine", "resume_corrige", "configuration"]
    w.writerow(colonnes)
    for c in lignes:
        w.writerow([c.date.strftime("%Y-%m-%d %H:%M") if k == "date" else getattr(c, k) for k in colonnes])
    tampon.seek(0)
    return StreamingResponse(iter([tampon.getvalue()]), media_type="text/csv; charset=utf-8",
                             headers={"Content-Disposition": "attachment; filename=registre_erreurs.csv"})
