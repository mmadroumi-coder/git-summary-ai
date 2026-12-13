"""Étape 2 (LLM) : résumé de chaque contributeur par l'analyste, vérification, score de confiance.

Lancer depuis la racine du projet, venv activé :
    python recherche\\etape2_llm.py
Si le script s'arrête (coupure, limite), relancez-le : les contributeurs déjà traités sont gardés.
Sortie : recherche/resultats/resumes_llm.json
"""
import json
import time

from pipeline import analyse, confiance, decoupage
from pipeline.config import charger_config, chemin, lire_jsonl

config = charger_config()
commits = lire_jsonl(chemin("donnees", "extraits", f"{config['depot']['nom']}_propre.jsonl"))
groupes = decoupage.par_contributeur(commits)
sortie = chemin("resultats", "resumes_llm.json")
resultats = json.loads(sortie.read_text(encoding="utf-8")) if sortie.exists() else {}

decoupes = {a: decoupage.decouper(cs, config) for a, cs in groupes.items()}
total_lots = sum(len(d["lots"]) for a, d in decoupes.items() if a not in resultats)
print(f"{len(groupes)} contributeurs, {total_lots} lots à analyser.")
print(f"Durée estimée : environ {round(total_lots * 2.2)} minutes (limite de l'offre gratuite de Groq).\n")

for n, (auteur, cs) in enumerate(groupes.items(), 1):
    if auteur in resultats:
        print(f"[{n}/{len(groupes)}] {auteur} : déjà traité")
        continue
    t0 = time.time()
    d = decoupes[auteur]
    print(f"[{n}/{len(groupes)}] {auteur} : {len(cs)} commits, {len(d['lots'])} lot(s)")
    affirmations, branche, appels_a = analyse.resumer(auteur, d, config)
    print(f"    {len(affirmations)} affirmations ; vérification...")
    appels_v = confiance.verifier(affirmations, cs, config)
    resultats[auteur] = {"branche": branche, "appels_analyste": appels_a, "appels_verificateur": appels_v,
                         "lignes_envoyees": d["lignes_envoyees"], "lignes_totales": d["lignes_totales"],
                         **confiance.score(affirmations, d), "affirmations": affirmations,
                         "duree_s": round(time.time() - t0)}
    sortie.write_text(json.dumps(resultats, ensure_ascii=False, indent=2), encoding="utf-8")
    r = resultats[auteur]
    print(f"    score de confiance {r['score_confiance']} (vérification {r['taux_verification']}, "
          f"lecture {r['taux_lecture']}) en {r['duree_s']} s\n")

print(f"Terminé -> {sortie}")
