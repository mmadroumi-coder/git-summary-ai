"""Vérification manuelle d'un échantillon d'affirmations du LLM (4e précaution de l'évaluation).

1. Préparer le tableau (ne l'écrase jamais s'il existe déjà) :
       python recherche\\verification_manuelle.py
   -> recherche/resultats/verification_manuelle.csv, à ouvrir dans Excel.
   Pour chaque ligne : ouvrir le ou les liens des commits, lire le diff, puis écrire dans la colonne
   « votre_verdict » : vrai, faux ou partiel. Le verdict du vérificateur n'est PAS montré,
   pour que le jugement humain soit indépendant.
2. Comparer avec le vérificateur :
       python recherche\\verification_manuelle.py --bilan
   -> recherche/resultats/verification_manuelle_bilan.txt
"""
import csv
import json
import random
import sys

from pipeline.config import charger_config, chemin

TAILLE = 10
config = charger_config()
url_depot = config["depot"]["url"].rstrip("/")
resumes = json.loads(chemin("resultats", "resumes_llm.json").read_text(encoding="utf-8"))
tableau = chemin("resultats", "verification_manuelle.csv")
COLONNES = ["n", "contributeur", "dimension", "affirmation", "commits", "votre_verdict", "commentaire"]


def preparer():
    if tableau.exists():
        print(f"Le tableau existe déjà, il n'est pas écrasé : {tableau}")
        return
    hasard = random.Random(7)
    toutes = [(a, x) for a, r in resumes.items() for x in r["affirmations"]]
    # Toutes les affirmations rejetées par le vérificateur (4 au plus), complétées au hasard
    # par des affirmations confirmées, en répartissant entre les contributeurs
    rejetees = [t for t in toutes if not t[1]["confirmee"]]
    hasard.shuffle(rejetees)
    choix = rejetees[:4]
    confirmees = [t for t in toutes if t[1]["confirmee"]]
    hasard.shuffle(confirmees)
    for auteur in resumes:   # au moins une affirmation par contributeur
        if not any(a == auteur for a, _ in choix):
            choix += [t for t in confirmees if t[0] == auteur][:1]
    reste = [t for t in confirmees if t not in choix]
    choix += reste[:max(0, TAILLE - len(choix))]
    hasard.shuffle(choix)
    with open(tableau, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(COLONNES)
        for n, (auteur, x) in enumerate(choix, 1):
            liens = " ".join(f"{url_depot}/commit/{h}" for h in x["commits"])
            w.writerow([n, auteur, x["dimension"], x["texte"], liens, "", ""])
    print(f"{len(choix)} affirmations à vérifier -> {tableau}")


def bilan():
    with open(tableau, encoding="utf-8-sig") as f:
        lignes = list(csv.DictReader(f, delimiter=";"))
    verdict_llm = {(a, x["texte"]): x["confirmee"] for a, r in resumes.items() for x in r["affirmations"]}
    sortie, accords, remplies = [], 0, 0
    compte = {"vrai": 0, "partiel": 0, "faux": 0}
    for l in lignes:
        humain = l["votre_verdict"].strip().lower()
        if humain not in compte:
            continue
        remplies += 1
        compte[humain] += 1
        llm = verdict_llm.get((l["contributeur"], l["affirmation"]))
        accord = (humain == "vrai") == bool(llm)
        accords += accord
        sortie.append(f"{l['n']:>2}. {l['contributeur']} : humain {humain}, vérificateur "
                      f"{'confirmée' if llm else 'non confirmée'} -> {'accord' if accord else 'DÉSACCORD'}")
    if not remplies:
        print("Aucun verdict rempli dans le tableau (colonne « votre_verdict » : vrai, faux ou partiel).")
        return
    texte = "\n".join(sortie + [
        "",
        f"Affirmations jugées : {remplies}",
        f"Jugées vraies : {compte['vrai']}, partiellement vraies : {compte['partiel']}, fausses : {compte['faux']}",
        f"Exactitude selon l'humain : {compte['vrai'] / remplies:.0%} (vraies seulement)",
        f"Accord humain / vérificateur : {accords}/{remplies} ({accords / remplies:.0%}) "
        "(« partiel » compte comme non confirmé)",
    ])
    chemin("resultats", "verification_manuelle_bilan.txt").write_text(texte, encoding="utf-8")
    print(texte)


bilan() if "--bilan" in sys.argv else preparer()
