"""Brique 6 : appel aux LLM avec la bibliothèque openai (Groq et OpenRouter ont le même format).

Seuls l'adresse du service, la clé et le nom du modèle changent (config.yaml).
En cas de limite de débit (erreur 429), on attend puis on réessaie.
Chaque appel est noté dans resultats/journal_appels.jsonl (tokens, durée) pour mesurer le coût.
"""
import json
import os
import re
import time

from openai import APIConnectionError, APIStatusError, OpenAI, RateLimitError

from .config import chemin

_clients = {}


class RequeteTropGrosse(Exception):
    """Erreur 413 : la demande dépasse ce que le modèle accepte en une minute (texte + réponse réservée)."""
_satures = set()   # modèles déclarés saturés pendant cette exécution


def _client(config, service):
    if service not in _clients:
        s = config["services"][service]
        _clients[service] = OpenAI(base_url=s["url"], api_key=os.getenv(s["cle"]),
                                   max_retries=0, timeout=180)
    return _clients[service]


def extraire_json(texte):
    """Récupère l'objet JSON d'une réponse, même entouré de texte ou de balises <think>."""
    texte = re.sub(r"<think>.*?</think>", "", texte or "", flags=re.S)
    debut, fin = texte.find("{"), texte.rfind("}")
    if debut == -1 or fin == -1:
        raise ValueError("pas de JSON dans la réponse")
    return json.loads(texte[debut:fin + 1])


def _journal(entree):
    with open(chemin("resultats", "journal_appels.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(entree, ensure_ascii=False) + "\n")


def _candidats(role_cfg):
    """Liste ordonnée des (service, modèle) à essayer : le principal, puis les secours.

    Un secours s'écrit soit comme un simple nom de modèle (même service que le principal),
    soit comme {service: ..., modele: ...} pour un modèle d'un autre service.
    """
    liste = [(role_cfg["service"], role_cfg["modele"])]
    for s in role_cfg.get("secours", []):
        if isinstance(s, dict):
            liste.append((s["service"], s["modele"]))
        else:
            liste.append((role_cfg["service"], s))
    return liste


def appeler(config, role, messages, max_tokens=3000):
    """Appelle le modèle du rôle donné et renvoie la réponse JSON (dictionnaire).

    Passage au modèle de secours suivant (config.yaml) quand le modèle refuse 3 fois de suite
    pour cause de limite (erreur 429), ou tout de suite quand il demande d'attendre plus d'une
    minute (limite journalière). Un modèle déclaré saturé est évité jusqu'à la fin de l'exécution.
    """
    candidats = _candidats(config["roles"][role])
    derniere_erreur = None
    for n, (service, modele) in enumerate(candidats):
        dernier = n == len(candidats) - 1
        if modele in _satures and not dernier:
            continue
        client = _client(config, service)
        # Sur OpenRouter, pas de limite de tokens par minute : on laisse de la place aux modèles
        # qui « réfléchissent » avant de répondre
        reserve = max(max_tokens, 16000) if service == "openrouter" else max_tokens
        # OpenRouter : la réflexion est plafonnée, pour qu'il reste toujours de la place pour la réponse
        extra = {"reasoning": {"max_tokens": 6000}} if service == "openrouter" else None
        refus = 0
        for essai in range(8):
            t0 = time.time()
            try:
                rep = client.chat.completions.create(model=modele, messages=messages,
                                                     temperature=0.2, max_tokens=reserve, extra_body=extra)
                choix = rep.choices[0]
                texte = choix.message.content or ""
                if "{" not in texte:   # modèles qui « réfléchissent » : la réponse peut être ailleurs
                    texte += getattr(choix.message, "reasoning", None) or ""
                if "{" not in texte:
                    chemin("resultats", "derniere_reponse_invalide.txt").write_text(
                        f"modèle : {modele}\nfin : {choix.finish_reason}\n\n{texte}", encoding="utf-8")
                u = rep.usage
                _journal({"role": role, "service": service, "modele": modele,
                          "duree_s": round(time.time() - t0, 1),
                          "tokens_entree": getattr(u, "prompt_tokens", None),
                          "tokens_sortie": getattr(u, "completion_tokens", None)})
                return extraire_json(texte)
            except RateLimitError as e:
                refus += 1
                derniere_erreur = e
                attente = _attente(e, essai)
                if not dernier and (refus >= 3 or attente > 60):
                    print(f"    {modele} saturé ({_detail(e)}) : passage au modèle de secours")
                    _satures.add(modele)
                    break
                print(f"    limite de débit atteinte ({_detail(e)}), nouvel essai dans {attente} s")
                time.sleep(attente)
            except (APIConnectionError, ValueError, json.JSONDecodeError) as e:
                print(f"    réponse inutilisable ({type(e).__name__}), nouvel essai")
                time.sleep(5)
                derniere_erreur = e
            except APIStatusError as e:
                if e.status_code == 413:
                    raise RequeteTropGrosse(_detail(e)) from e
                if e.status_code >= 500:
                    print(f"    service indisponible ({e.status_code}), nouvel essai dans 15 s")
                    time.sleep(15)
                    derniere_erreur = e
                else:
                    raise
    raise RuntimeError(f"Échec de l'appel ({role}) après plusieurs essais : {derniere_erreur}")


def _detail(erreur):
    """Courte explication renvoyée par le service (par exemple « rate-limited upstream »)."""
    try:
        corps = erreur.response.json()
        e = corps.get("error", {})
        brut = (e.get("metadata") or {}).get("raw") or e.get("message") or ""
        return str(brut)[:90]
    except Exception:
        return "sans détail"


def _attente(erreur, essai):
    try:
        return int(float(erreur.response.headers.get("retry-after"))) + 2
    except Exception:
        return 20 * (essai + 1)
