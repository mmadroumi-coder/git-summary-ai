"""Vérifie que les clés du fichier .env fonctionnent et liste les modèles disponibles.

À lancer depuis la racine du projet, venv activé :
    python recherche\\test_cles.py
Les valeurs des clés ne sont jamais affichées.
"""
import os
from pathlib import Path

import httpx
from dotenv import load_dotenv

RACINE = Path(__file__).resolve().parent.parent
load_dotenv(RACINE / ".env")
SORTIE = RACINE / "recherche" / "resultats" / "modeles_disponibles.txt"

lignes = []


def note(texte):
    print(texte)
    lignes.append(texte)


# 1. Les 4 clés sont-elles présentes ?
for nom in ["GROQ_API_KEY", "OPENROUTER_API_KEY", "GITHUB_CLIENT_ID", "GITHUB_CLIENT_SECRET"]:
    valeur = os.getenv(nom, "").strip()
    note(f"{nom} : {'présente' if valeur else 'MANQUANTE'} ({len(valeur)} caractères)")

# 2. Groq : la clé est-elle acceptée ? quels modèles ?
try:
    r = httpx.get(
        "https://api.groq.com/openai/v1/models",
        headers={"Authorization": f"Bearer {os.getenv('GROQ_API_KEY', '')}"},
        timeout=20,
    )
    note(f"\nGroq : code {r.status_code} ({'clé valide' if r.status_code == 200 else 'problème'})")
    if r.status_code == 200:
        for m in sorted(r.json()["data"], key=lambda m: m["id"]):
            note(f"  {m['id']}  (contexte : {m.get('context_window', '?')} tokens)")
    else:
        note(r.text[:300])
except Exception as e:
    note(f"\nGroq : erreur de connexion : {e}")

# 3. OpenRouter : la clé est-elle acceptée ? quels modèles gratuits ?
try:
    entete = {"Authorization": f"Bearer {os.getenv('OPENROUTER_API_KEY', '')}"}
    r = httpx.get("https://openrouter.ai/api/v1/key", headers=entete, timeout=20)
    note(f"\nOpenRouter : code {r.status_code} ({'clé valide' if r.status_code == 200 else 'problème'})")
    if r.status_code == 200:
        info = r.json().get("data", {})
        note(f"  offre gratuite : {info.get('is_free_tier')}, limite : {info.get('limit')}")
        r = httpx.get("https://openrouter.ai/api/v1/models", timeout=20)
        gratuits = [m for m in r.json()["data"] if m["id"].endswith(":free")]
        for m in sorted(gratuits, key=lambda m: m["id"]):
            note(f"  {m['id']}  (contexte : {m.get('context_length', '?')} tokens)")
    else:
        note(r.text[:300])
except Exception as e:
    note(f"\nOpenRouter : erreur de connexion : {e}")

SORTIE.parent.mkdir(parents=True, exist_ok=True)
SORTIE.write_text("\n".join(lignes), encoding="utf-8")
print(f"\nRésultat enregistré dans {SORTIE}")
