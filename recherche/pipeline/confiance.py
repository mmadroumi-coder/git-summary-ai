"""Brique 8 : vérificateur (LLM) et score de confiance.

score de confiance = 0,6 x taux de vérification + 0,4 x taux de lecture
- taux de vérification : part des affirmations confirmées par le vérificateur ;
- taux de lecture : lignes utiles envoyées à l'analyste / lignes utiles totales (calcul sans LLM).
Une affirmation qui cite un commit inexistant pour ce contributeur est non confirmée d'office.
"""
from .decoupage import court, estimer_tokens, texte_commit
from . import llm, prompts

POIDS_VERIFICATION, POIDS_LECTURE = 0.6, 0.4


def verifier(affirmations, commits_auteur, config):
    budget = config["budget_tokens"]
    par_hash = {court(c["hash"]): c for c in commits_auteur}
    for i, a in enumerate(affirmations, 1):
        a["id"] = i
        a["confirmee"], a["raison"] = False, ""

    a_verifier = []
    for a in affirmations:
        valides = [h for h in a["commits"] if h in par_hash]
        if not valides:
            a["raison"] = "aucun commit cité n'existe pour ce contributeur"
        else:
            a["commits"] = valides
            a_verifier.append(a)

    # Groupes d'affirmations dont les commits cités tiennent dans le budget
    groupes, courant, hashs = [], [], set()
    for a in a_verifier:
        nouveaux = hashs | set(a["commits"])
        taille = sum(estimer_tokens(texte_commit(par_hash[h], 40)[0]) for h in nouveaux)
        if courant and taille > budget:
            groupes.append((courant, hashs))
            courant, nouveaux = [], set(a["commits"])
        courant.append(a)
        hashs = nouveaux
    if courant:
        groupes.append((courant, hashs))

    appels = 0
    for groupe, hs in groupes:
        limite = 40
        preuves = "\n\n".join(texte_commit(par_hash[h], limite)[0] for h in sorted(hs))
        while estimer_tokens(preuves) > budget and limite > 5:
            limite //= 2
            preuves = "\n\n".join(texte_commit(par_hash[h], limite)[0] for h in sorted(hs))
        rep = llm.appeler(config, "verificateur", prompts.verificateur(groupe, preuves, config["langue"]),
                          max_tokens=2500)
        appels += 1
        verdicts = {int(v.get("id", -1)): v for v in rep.get("verdicts", []) if isinstance(v, dict)}
        for a in groupe:
            v = verdicts.get(a["id"])
            if v:
                a["confirmee"] = bool(v.get("confirmee"))
                a["raison"] = str(v.get("raison", ""))
            else:
                a["raison"] = "pas de verdict du vérificateur"
    return appels


def score(affirmations, decoupe):
    taux_verif = sum(a["confirmee"] for a in affirmations) / len(affirmations) if affirmations else 0.0
    taux_lecture = decoupe["lignes_envoyees"] / decoupe["lignes_totales"] if decoupe["lignes_totales"] else 1.0
    return {"taux_verification": round(taux_verif, 3), "taux_lecture": round(taux_lecture, 3),
            "score_confiance": round(POIDS_VERIFICATION * taux_verif + POIDS_LECTURE * taux_lecture, 3)}
