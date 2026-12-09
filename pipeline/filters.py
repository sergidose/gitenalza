"""Paso 3: filtro anti estrellas falsas y temas excluidos.

Cada regla devuelve un motivo en español si el repo se descarta. Los motivos
se guardan para que puedas revisar qué se ha quitado y por qué.
"""
import re
from datetime import datetime, timedelta, timezone

from . import github_api
from .config import (BLOCKED_KEYWORDS, MAX_FORK_RATIO, MIN_FORKS_PER_1000,
                     SUSPICIOUS_STARGAZER_SHARE)

SERIAL_ACCOUNT = re.compile(r"^[a-z]+(19[5-9]\d|20[0-2]\d)$")  # p. ej. peroroti1973


def cheap_reasons(r):
    """Reglas que no gastan llamadas a la API."""
    reasons = []
    stars, forks = r["stargazers_count"], r["forks_count"]
    desc = (r.get("description") or "").strip()
    text = " ".join([r["full_name"], desc, " ".join(r.get("topics") or [])]).lower()

    if not desc or desc.startswith("<"):
        reasons.append("sin descripción o descripción rota (plantilla clonada)")
    if forks > stars:
        reasons.append("más forks que estrellas (posible fork-farming o malware)")
    elif stars >= 300 and forks / stars > MAX_FORK_RATIO:
        reasons.append(f"ratio de forks anómalo ({forks}/{stars})")
    if stars >= 500 and forks < stars * MIN_FORKS_PER_1000 / 1000:
        reasons.append(f"muchas estrellas y casi ningún fork ({forks} forks)")
    if SERIAL_ACCOUNT.match(r["owner"]["login"].lower()):
        reasons.append("cuenta con patrón nombre+año (cuentas en serie)")
    hit = next((k for k in BLOCKED_KEYWORDS if k in text), None)
    if hit:
        reasons.append(f"tema excluido ({hit.strip()})")
    if not r.get("license") and stars < 1000:
        reasons.append("sin licencia clara")  # suave: se puede quitar si sobra
    return reasons


def stargazer_reason(r):
    """Mira las últimas 100 cuentas que dieron estrella. Una llamada GraphQL."""
    sample = github_api.stargazer_sample(r["full_name"])
    if not sample:
        return None  # sin datos: no se descarta por esto
    cutoff = datetime.now(timezone.utc) - timedelta(days=30)
    empty_new = [s for s in sample
                 if datetime.fromisoformat(s["createdAt"].replace("Z", "+00:00")) > cutoff
                 and s["followers"] == 0 and s["repos"] == 0]
    share = len(empty_new) / len(sample)
    r["fake_star_share"] = round(share, 2)
    if share > SUSPICIOUS_STARGAZER_SHARE:
        return f"{round(share * 100)}% de las últimas estrellas son de cuentas nuevas y vacías"
    return None


def apply(repos, already_published, deep_check_limit=20):
    kept, dropped = [], []
    for r in repos:
        if r["full_name"] in already_published:
            continue
        reasons = cheap_reasons(r)
        if not reasons and len(kept) < deep_check_limit:
            reason = stargazer_reason(r)
            if reason:
                reasons.append(reason)
        (dropped if reasons else kept).append(dict(r, drop_reasons=reasons))
    return kept, dropped
