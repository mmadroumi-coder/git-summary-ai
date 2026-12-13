"""Service GitHub : connexion OAuth (F1) et appels à l'API (F2)."""
import re
from urllib.parse import urlencode

import httpx

from .. import config

API = "https://api.github.com"


def url_autorisation(state):
    """Adresse de la page GitHub où l'utilisateur accepte de se connecter."""
    return "https://github.com/login/oauth/authorize?" + urlencode({
        "client_id": config.GITHUB_CLIENT_ID,
        "redirect_uri": config.URL_CALLBACK,
        "scope": "read:user repo",      # repo : pour lister et lire aussi les dépôts privés
        "state": state,                 # valeur aléatoire contre les fausses redirections
    })


def echanger_code(code):
    """Échange le code renvoyé par GitHub contre un jeton d'accès."""
    r = httpx.post("https://github.com/login/oauth/access_token", timeout=20,
                   headers={"Accept": "application/json"},
                   data={"client_id": config.GITHUB_CLIENT_ID, "client_secret": config.GITHUB_CLIENT_SECRET,
                         "code": code, "redirect_uri": config.URL_CALLBACK})
    r.raise_for_status()
    donnees = r.json()
    if "access_token" not in donnees:
        raise ValueError(donnees.get("error_description", "connexion refusée par GitHub"))
    return donnees["access_token"]


def entetes(token=None):
    h = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if token:
        h["Authorization"] = f"Bearer {token}"
    return h


def verifier(reponse):
    if reponse.status_code == 404:
        raise ValueError("Dépôt introuvable, ou privé : connectez-vous avec GitHub.")
    if reponse.status_code in (403, 429) and reponse.headers.get("x-ratelimit-remaining") == "0":
        raise ValueError("Limite de l'API GitHub atteinte (60 requêtes par heure sans connexion, "
                         "5 000 avec) : connectez-vous ou réessayez plus tard.")
    reponse.raise_for_status()


def utilisateur(token):
    r = httpx.get(f"{API}/user", headers=entetes(token), timeout=20)
    verifier(r)
    return r.json()


def depots(token):
    """Dépôts de l'utilisateur connecté, les plus récemment modifiés d'abord."""
    r = httpx.get(f"{API}/user/repos", headers=entetes(token), timeout=20,
                  params={"per_page": 100, "sort": "updated",
                          "affiliation": "owner,collaborator,organization_member"})
    verifier(r)
    return r.json()


def nom_depuis_url(texte):
    """« https://github.com/proprietaire/nom(.git) » ou « proprietaire/nom » -> « proprietaire/nom »."""
    texte = (texte or "").strip()
    m = re.search(r"github\.com[/:]([\w.-]+)/([\w.-]+?)(?:\.git)?/?$", texte) \
        or re.fullmatch(r"([\w.-]+)/([\w.-]+)", texte)
    return f"{m.group(1)}/{m.group(2)}" if m else None
