"""Paso 1 y 2: foto diaria de estrellas y cálculo de crecimiento en 24 h."""
import json
from datetime import date, datetime, timedelta, timezone

from . import github_api
from .config import MAX_AGE_DAYS, MAX_STARS, MIN_STARS, SEARCH_PAGES, SNAPSHOTS

FIELDS = ["full_name", "html_url", "description", "stargazers_count", "forks_count", "created_at",
          "pushed_at", "language", "topics", "homepage", "license", "open_issues_count", "owner"]


def _slim(repo):
    d = {k: repo.get(k) for k in FIELDS}
    d["license"] = (repo.get("license") or {}).get("spdx_id")
    d["owner"] = {"login": repo["owner"]["login"], "type": repo["owner"]["type"]}
    return d


def take_snapshot(today: date):
    since = (today - timedelta(days=MAX_AGE_DAYS)).isoformat()
    q = f"created:>{since} stars:{MIN_STARS}..{MAX_STARS} archived:false"
    repos = [_slim(r) for r in github_api.search_repos(q, SEARCH_PAGES)]
    snap = {"date": today.isoformat(), "taken_at": datetime.now(timezone.utc).isoformat(), "repos": repos}
    SNAPSHOTS.mkdir(parents=True, exist_ok=True)
    (SNAPSHOTS / f"{today.isoformat()}.json").write_text(json.dumps(snap, ensure_ascii=False, indent=1))
    return snap


def load_snapshot(day: date):
    p = SNAPSHOTS / f"{day.isoformat()}.json"
    return json.loads(p.read_text()) if p.exists() else None


def with_growth(today_snap, prev_snaps):
    """Añade a cada repo: stars_24h, growth_source y aceleración.

    prev_snaps: lista de fotos de días anteriores, la más reciente primero.
    Si un repo no salía ayer (nuevo o por debajo del mínimo), se estima con
    estrellas/edad y se marca growth_source="estimado".
    """
    prev_maps = [{r["full_name"]: r["stargazers_count"] for r in s["repos"]} for s in prev_snaps if s]
    now = datetime.fromisoformat(today_snap["taken_at"])
    out = []
    for r in today_snap["repos"]:
        stars = r["stargazers_count"]
        age_days = max((now - datetime.fromisoformat(r["created_at"].replace("Z", "+00:00"))).total_seconds() / 86400, 0.25)
        r = dict(r, age_days=round(age_days, 1), stars_per_day=round(stars / age_days))
        if prev_maps and r["full_name"] in prev_maps[0]:
            r["stars_24h"] = stars - prev_maps[0][r["full_name"]]
            r["growth_source"] = "medido"
            # aceleración: hoy contra la media de los días anteriores que tengamos
            hist = [m.get(r["full_name"]) for m in prev_maps]
            diffs = [a - b for a, b in zip(hist, hist[1:]) if a is not None and b is not None]
            r["acceleration"] = round(r["stars_24h"] / (sum(diffs) / len(diffs)), 2) if diffs and sum(diffs) > 0 else None
        else:
            r["stars_24h"] = stars if age_days <= 1 else r["stars_per_day"]
            r["growth_source"] = "estimado"
            r["acceleration"] = None
        out.append(r)
    out.sort(key=lambda x: x["stars_24h"], reverse=True)
    return out
