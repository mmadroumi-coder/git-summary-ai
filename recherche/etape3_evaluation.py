"""Étape 3 : résumés des deux méthodes sans LLM, puis notes de l'examinateur (OpenRouter).

Lancer depuis la racine du projet, venv activé, APRÈS etape2_llm.py :
    python recherche\\etape3_evaluation.py
15 appels (5 contributeurs x 3 méthodes) ; l'offre gratuite d'OpenRouter en permet 50 par jour.
Si le script s'arrête, relancez-le : les notes déjà obtenues sont gardées.
"""
import json
import random

from evaluation import baseline, examinateur, methode_classique
from pipeline.config import charger_config, chemin, lire_jsonl
from pipeline.decoupage import par_contributeur

config = charger_config()
commits = lire_jsonl(chemin("donnees", "extraits", f"{config['depot']['nom']}_propre.jsonl"))
groupes = par_contributeur(commits)

# 1. Résumés des trois méthodes, mis sous forme de texte
llm = json.loads(chemin("resultats", "resumes_llm.json").read_text(encoding="utf-8"))
TITRES = {"nature": "Nature", "qualite": "Qualité", "complexite": "Complexité"}


def texte_llm(r):
    blocs = []
    for dim, titre in TITRES.items():
        lignes = [f"- {a['texte']} (commits {', '.join(a['commits'])})"
                  for a in r["affirmations"] if a["dimension"] == dim]
        blocs.append(f"{titre} :\n" + ("\n".join(lignes) if lignes else "non évaluée."))
    return "\n".join(blocs)


resumes = {"baseline": baseline.resumer(groupes),
           "classique": methode_classique.resumer(groupes),
           "llm": {a: texte_llm(r) for a, r in llm.items()}}
chemin("resultats", "resumes_trois_methodes.json").write_text(
    json.dumps(resumes, ensure_ascii=False, indent=2), encoding="utf-8")

# 2. Notes de l'examinateur, dans un ordre tiré au hasard (graine fixe pour pouvoir refaire)
sortie = chemin("resultats", "notes_examinateur.json")
notes = json.loads(sortie.read_text(encoding="utf-8")) if sortie.exists() else []
faits = {(n["contributeur"], n["methode"]) for n in notes}
taches = [(a, m) for m in resumes for a in groupes if a in resumes[m]]
random.Random(42).shuffle(taches)

for i, (auteur, methode) in enumerate(taches, 1):
    if (auteur, methode) in faits:
        continue
    print(f"[{i}/{len(taches)}] résumé de {auteur} (méthode cachée)")
    n = examinateur.noter(config, auteur, resumes[methode][auteur], groupes[auteur])
    notes.append({"contributeur": auteur, "methode": methode, **n})
    sortie.write_text(json.dumps(notes, ensure_ascii=False, indent=2), encoding="utf-8")

print(f"Terminé -> {sortie}")
