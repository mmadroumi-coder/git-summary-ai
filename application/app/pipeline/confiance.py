"""Brique 8 : vérificateur (LLM) et score de confiance.

score de confiance = 0,6 x taux de vérification + 0,4 x taux de lecture
- taux de vérification : part des affirmations confirmées par le vérificateur ;
- taux de lecture : lignes utiles envoyées à l'analyste / lignes utiles totales (calcul sans LLM).
Une affirmation qui cite un commit inexistant pour ce contributeur est non confirmée d'office.
"""
from .decoupage import court, estimer_tokens, texte_commit
from . import llm, prompts

POIDS_VERIFICATION, POIDS_LECTURE = 0.6, 0.4
MARGE = 1.4   # majoration de l'estimation du nombre de tokens (voir verifier)


def verifier(affirmations, commits_auteur, config, rappel=None):
    """rappel (facultatif) : fonction appelée après chaque appel au vérificateur."""
    rappel = rappel or (lambda detail: None)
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

    # Groupes d'affirmations dont le prompt COMPLET (consigne + affirmations + commits cités)
    # tient dans le budget. Estimation majorée (MARGE) : pour du code, le modèle compte plus de
    # tokens que l'estimation « 3 caractères = 1 token ».
    langue = config["langue"]

    def preuves_de(groupe, limite):
        hs = sorted({h for a in groupe for h in a["commits"]})
        return "\n\n".join(texte_commit(par_hash[h], limite)[0] for h in hs)

    def taille(groupe, limite):
        messages = prompts.verificateur(groupe, preuves_de(groupe, limite), langue)
        return int(estimer_tokens("".join(m["content"] for m in messages)) * MARGE)

    groupes, courant = [], []
    for a in a_verifier:
        if courant and taille(courant + [a], 40) > budget:
            groupes.append(courant)
            courant = []
        courant.append(a)
    if courant:
        groupes.append(courant)

    appels = 0
    file = [(g, 40) for g in groupes]   # (groupe d'affirmations, lignes montrées par fichier au plus)
    while file:
        groupe, limite = file.pop(0)
        while taille(groupe, limite) > budget and limite > 5:
            limite //= 2          # moins de lignes montrées par fichier
        if taille(groupe, limite) > budget and len(groupe) > 1:
            moitie = len(groupe) // 2   # encore trop gros : on coupe le groupe en deux
            file[:0] = [(groupe[:moitie], limite), (groupe[moitie:], limite)]
            continue
        try:
            # Réponse réservée : 1 200 tokens (les verdicts en font 100 à 300) ; Groq compte
            # cette réserve dans la taille de la demande.
            rep = llm.appeler(config, "verificateur",
                              prompts.verificateur(groupe, preuves_de(groupe, limite), langue), max_tokens=1200)
        except llm.RequeteTropGrosse:
            # Le service refuse malgré l'estimation : on réduit encore, puis on réessaie
            if limite > 5:
                file.insert(0, (groupe, limite // 2))
            elif len(groupe) > 1:
                moitie = len(groupe) // 2
                file[:0] = [(groupe[:moitie], limite), (groupe[moitie:], limite)]
            else:
                groupe[0]["raison"] = "trop long à vérifier en un appel"
            continue
        appels += 1
        rappel("vérification")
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
