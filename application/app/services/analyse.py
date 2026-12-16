"""Analyse d'un dépôt, exécutée en arrière-plan (F4) : extraction, nettoyage, LLM, vérification.

La progression est enregistrée en base ; la page de progression la redemande toutes les 2 s.
"""
import json
import time
from collections import Counter

from sqlmodel import Session, select

from ..db import moteur
from ..models import Affirmation, Analyse, Resume, Utilisateur, maintenant
from ..pipeline import analyse as analyste
from ..pipeline import confiance, decoupage, nettoyage
from ..pipeline.config import charger_config
from ..pipeline.indicateurs import categorie_fichier, type_commit
from . import extraction_github

PART_EXTRACTION = 30   # l'extraction représente 30 % de la barre de progression


def _maj(analyse_id, **champs):
    with Session(moteur) as s:
        a = s.get(Analyse, analyse_id)
        for k, v in champs.items():
            setattr(a, k, v)
        s.add(a)
        s.commit()


def indicateurs(commits_auteur):
    """Indicateurs chiffrés d'un contributeur (F6), calculés par le code, sans LLM."""
    ajouts = sum(sum(1 for l in f["lignes_utiles"] if l.startswith("+")) for c in commits_auteur for f in c["fichiers"])
    suppr = sum(sum(1 for l in f["lignes_utiles"] if l.startswith("-")) for c in commits_auteur for f in c["fichiers"])
    categories = Counter()
    for c in commits_auteur:
        for f in c["fichiers"]:
            categories[categorie_fichier(f["chemin"])] += len(f["lignes_utiles"])
    return {
        "commits": len(commits_auteur),
        "lignes_ajoutees": ajouts,
        "lignes_supprimees": suppr,
        "fichiers": len({f["chemin"] for c in commits_auteur for f in c["fichiers"]}),
        "debut": min(c["date"] for c in commits_auteur)[:10],
        "fin": max(c["date"] for c in commits_auteur)[:10],
        "types_commits": dict(Counter(type_commit(c["message"]) for c in commits_auteur).most_common()),
        "lignes_par_categorie": dict(categories.most_common()),
    }


EN_COURS = ("en attente", "extraction", "analyse")


def marquer_interrompues():
    """Au démarrage : une analyse restée « en cours » a été coupée par l'arrêt de l'application.

    Elle tournait dans le programme uvicorn, qui s'est arrêté avec elle ; sans ce marquage,
    sa page attendrait indéfiniment.
    """
    with Session(moteur) as s:
        for a in s.exec(select(Analyse).where(Analyse.statut.in_(EN_COURS))).all():
            a.statut, a.etape = "erreur", "Interrompue"
            a.erreur = ("Analyse interrompue : l'application a été arrêtée pendant l'analyse. "
                        "Relancez-la depuis « Mes dépôts ».")
            s.add(a)
        s.commit()


def lancer(analyse_id):
    config = charger_config()
    with Session(moteur) as s:
        a = s.get(Analyse, analyse_id)
        depot, langue = a.depot, a.langue
        u = s.get(Utilisateur, a.utilisateur_id) if a.utilisateur_id else None
        token = u.token if u else None
    config["langue"] = langue
    r = config["roles"]
    _maj(analyse_id, configuration=f"analyste {r['analyste']['modele']}, vérificateur "
                                   f"{r['verificateur']['modele']}, budget {config['budget_tokens']} tokens")
    try:
        # 1. Extraction par l'API GitHub
        _maj(analyse_id, statut="extraction", etape="Lecture des commits sur GitHub", progression=1)

        def rappel(i, n):
            if i % 5 == 0 or i == n:
                _maj(analyse_id, progression=max(1, PART_EXTRACTION * i // n),
                     etape=f"Lecture des commits sur GitHub ({i}/{n})")

        brut = extraction_github.extraire(depot, token, config["max_commits"], rappel)
        for c in brut:   # même compte GitHub = même personne, même si le nom change
            c["email"] = c.get("login") or c["email"]

        # 2. Nettoyage et découpage (pipeline partagé avec la recherche)
        propres, _ = nettoyage.nettoyer_commits(brut, config)
        if not propres:
            raise ValueError(f"Aucun contributeur n'a au moins {config['min_commits']} commits utiles.")
        groupes = decoupage.par_contributeur(propres)
        decoupes = {auteur: decoupage.decouper(cs, config) for auteur, cs in groupes.items()}
        # Unités de travail : un appel par lot, plus la synthèse et la vérification
        unites = {auteur: len(d["lots"]) + (1 if len(d["lots"]) > 1 else 0) + 1 for auteur, d in decoupes.items()}
        total = sum(unites.values())
        _maj(analyse_id, statut="analyse", nb_commits=len(propres), progression=PART_EXTRACTION,
             duree_estimee_s=total * 25, etape=f"{len(groupes)} contributeurs à analyser")

        # 3. Analyse de chaque contributeur par le LLM, vérification, score de confiance.
        # La barre avance après CHAQUE appel au LLM (pas seulement après chaque contributeur).
        suivi = {"fait": 0, "t0": time.time(), "titre": ""}

        def avance(detail):
            suivi["fait"] += 1
            fait = suivi["fait"]
            ecoule = time.time() - suivi["t0"]
            _maj(analyse_id,
                 progression=PART_EXTRACTION + (100 - PART_EXTRACTION) * min(fait, total - 1) // total,
                 duree_estimee_s=int(ecoule / fait * max(total - fait, 1)),
                 etape=f"{suivi['titre']} : {detail} fait")

        cumul = 0
        for n, (auteur, cs) in enumerate(groupes.items(), 1):
            suivi["titre"] = f"Analyse de {auteur} ({n}/{len(groupes)})"
            _maj(analyse_id, etape=suivi["titre"])
            d = decoupes[auteur]
            affirmations, branche, _ = analyste.resumer(auteur, d, config, rappel=avance)
            confiance.verifier(affirmations, cs, config, rappel=avance)
            sc = confiance.score(affirmations, d)
            with Session(moteur) as s:
                res = Resume(analyse_id=analyse_id, contributeur=auteur, branche=branche,
                             indicateurs=json.dumps(indicateurs(cs), ensure_ascii=False), **sc)
                s.add(res)
                s.commit()
                s.refresh(res)
                for aff in affirmations:
                    s.add(Affirmation(resume_id=res.id, dimension=aff["dimension"], texte=aff["texte"],
                                      commits=json.dumps(aff["commits"]), confirmee=aff["confirmee"],
                                      raison=aff["raison"]))
                s.commit()
            # L'estimation du nombre d'appels peut être fausse : on se recale après chaque contributeur
            cumul += unites[auteur]
            suivi["fait"] = max(suivi["fait"], cumul)

        _maj(analyse_id, statut="terminée", progression=100, duree_estimee_s=0, etape="Terminé",
             fin=maintenant())
    except Exception as e:
        _maj(analyse_id, statut="erreur", etape="Erreur", erreur=str(e)[:500])
