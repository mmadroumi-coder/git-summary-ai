"""Brique 7 : l'analyste (LLM) écrit le résumé d'un contributeur, en affirmations liées aux commits."""
from .decoupage import estimer_tokens
from . import llm, prompts


def _nettoyer(affirmations):
    propres = []
    for a in affirmations or []:
        if isinstance(a, dict) and a.get("texte"):
            propres.append({"dimension": str(a.get("dimension", "nature")).lower().replace("é", "e"),
                            "texte": a["texte"].strip(),
                            "commits": [str(h)[:7] for h in a.get("commits", [])]})
    return propres


def resumer(auteur, decoupe, config):
    langue = config["langue"]
    lots = decoupe["lots"]
    if len(lots) == 1:
        branche = "appel unique"
        rep = llm.appeler(config, "analyste", prompts.analyste_lot(auteur, lots[0], langue))
        return _nettoyer(rep.get("affirmations")), branche, 1

    branche = "lots puis synthèse"
    partielles, appels = [], 0
    for i, lot in enumerate(lots, 1):
        print(f"    lot {i}/{len(lots)}")
        rep = llm.appeler(config, "analyste", prompts.analyste_lot(auteur, lot, langue))
        partielles.extend(_nettoyer(rep.get("affirmations")))
        appels += 1

    # Synthèse hiérarchique si la liste des affirmations partielles dépasse le budget
    budget = config["budget_tokens"]
    while estimer_tokens(str(partielles)) > budget:
        branche = "synthèse hiérarchique"
        groupes, courant = [], []
        for a in partielles:
            if courant and estimer_tokens(str(courant + [a])) > budget:
                groupes.append(courant)
                courant = []
            courant.append(a)
        groupes.append(courant)
        nouvelles = []
        for g in groupes:
            rep = llm.appeler(config, "analyste", prompts.analyste_synthese(auteur, g, langue))
            nouvelles.extend(_nettoyer(rep.get("affirmations")))
            appels += 1
        if len(nouvelles) >= len(partielles):   # sécurité : éviter une boucle sans fin
            partielles = nouvelles
            break
        partielles = nouvelles

    print("    synthèse")
    rep = llm.appeler(config, "analyste", prompts.analyste_synthese(auteur, partielles, langue))
    return _nettoyer(rep.get("affirmations")), branche, appels + 1
