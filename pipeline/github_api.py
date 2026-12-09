"""Llamadas mínimas a la API de GitHub (REST y GraphQL)."""
import base64
import time

import requests

from .config import GITHUB_TOKEN

API = "https://api.github.com"


def _headers(accept="application/vnd.github+json"):
    h = {"Accept": accept, "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "gitenalza-bot"}
    if GITHUB_TOKEN:
        h["Authorization"] = f"Bearer {GITHUB_TOKEN}"
    return h


def get(path, params=None, accept="application/vnd.github+json"):
    for attempt in range(4):
        r = requests.get(f"{API}{path}", params=params, headers=_headers(accept), timeout=30)
        if r.status_code in (403, 429) and "rate limit" in r.text.lower():
            time.sleep(20 * (attempt + 1))
            continue
        r.raise_for_status()
        return r.json()
    r.raise_for_status()


def search_repos(query, pages):
    """Busca repos (máx. 1.000 resultados por consulta según GitHub)."""
    items = []
    for page in range(1, pages + 1):
        data = get("/search/repositories",
                   {"q": query, "sort": "stars", "order": "desc", "per_page": 100, "page": page})
        items.extend(data.get("items", []))
        if len(data.get("items", [])) < 100:
            break
        time.sleep(2.5)  # la búsqueda permite ~30 peticiones/minuto
    return items


def readme(full_name):
    """Devuelve el README en texto, o "" si no hay o no se puede leer."""
    try:
        data = get(f"/repos/{full_name}/readme")
        return base64.b64decode(data["content"]).decode("utf-8", errors="replace")
    except Exception:
        return ""


def stargazer_sample(full_name, n=100):
    """Últimas n cuentas que dieron estrella, vía GraphQL (una sola llamada).

    Devuelve lista de dicts {createdAt, followers, repos} o None si falla.
    """
    owner, name = full_name.split("/", 1)
    q = """query($o:String!,$n:String!,$k:Int!){repository(owner:$o,name:$n){
      stargazers(last:$k){nodes{createdAt followers{totalCount} repositories{totalCount}}}}}"""
    try:
        r = requests.post(f"{API}/graphql", json={"query": q, "variables": {"o": owner, "n": name, "k": n}},
                          headers=_headers(), timeout=30)
        r.raise_for_status()
        nodes = r.json()["data"]["repository"]["stargazers"]["nodes"]
        return [{"createdAt": x["createdAt"], "followers": x["followers"]["totalCount"],
                 "repos": x["repositories"]["totalCount"]} for x in nodes]
    except Exception:
        return None
