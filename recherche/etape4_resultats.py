"""Étape 4 (sans LLM) : tableau des notes moyennes, graphique, Wilcoxon, lien confiance / examinateur.

    python recherche\\etape4_resultats.py
"""
import json

import pandas as pd

from evaluation import statistiques
from pipeline.config import chemin

notes = json.loads(chemin("resultats", "notes_examinateur.json").read_text(encoding="utf-8"))
df = statistiques.tableau(notes)
df.to_csv(chemin("resultats", "notes_examinateur.csv"), index=False, encoding="utf-8-sig")

m = statistiques.moyennes(df)
m.to_csv(chemin("resultats", "comparaison_methodes.csv"), encoding="utf-8-sig")
statistiques.graphique(m, chemin("resultats", "comparaison_methodes.png"))
print("Notes moyennes de l'examinateur (1 à 5) :\n", m.to_string(), "\n")

for autre in ("baseline", "classique"):
    print(f"Wilcoxon LLM contre {autre} :", statistiques.wilcoxon_llm_contre(df, autre))

# Score de confiance contre exactitude de l'examinateur (hypothèse H5), 5 points seulement
llm = json.loads(chemin("resultats", "resumes_llm.json").read_text(encoding="utf-8"))
ex = df[df.methode == "llm"].set_index("contributeur")["exactitude"]
lien = pd.DataFrame({"score_confiance": {a: r["score_confiance"] for a, r in llm.items()},
                     "exactitude_examinateur": ex})
lien.to_csv(chemin("resultats", "confiance_contre_examinateur.csv"), encoding="utf-8-sig")
print("\nScore de confiance contre exactitude :\n", lien.to_string())
if len(lien.dropna()) >= 3:
    print("Corrélation de Spearman :", round(lien.corr(method="spearman").iloc[0, 1], 2))

# Coût : appels et tokens
journal = chemin("resultats", "journal_appels.jsonl")
if journal.exists():
    j = pd.read_json(journal, lines=True)
    cout = j.groupby(["role", "modele"]).agg(appels=("role", "size"), tokens_entree=("tokens_entree", "sum"),
                                             tokens_sortie=("tokens_sortie", "sum"), duree_s=("duree_s", "sum"))
    cout.to_csv(chemin("resultats", "cout_appels.csv"), encoding="utf-8-sig")
    print("\nCoût des appels :\n", cout.to_string())
