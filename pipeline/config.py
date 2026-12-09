"""Ajustes del canal. Cambia aquí umbrales, nombre y número de candidatos."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SNAPSHOTS = DATA / "snapshots"
DRAFTS = ROOT / "drafts"
TEMPLATES = ROOT / "templates"

CHANNEL_NAME = os.environ.get("CHANNEL_NAME", "GitEnAlza")
CHANNEL_HANDLE = os.environ.get("CHANNEL_HANDLE", "@gitenalza")

# Detección: repos jóvenes con tracción.
MAX_AGE_DAYS = 30          # solo repos creados en los últimos N días
MIN_STARS = 100            # mínimo de estrellas para entrar en la foto diaria
MAX_STARS = 7000           # por encima ya no es un "brote"
SEARCH_PAGES = 5           # 5 páginas x 100 = hasta 500 repos por día

# Selección diaria.
CANDIDATES_TO_WRITE = 8    # cuántos repos pasan a Claude cada día
DRAFTS_PER_DAY = 3         # cuántos borradores te llegan para elegir

# Filtro anti estrellas falsas.
MAX_FORK_RATIO = 0.35      # forks/estrellas por encima de esto = sospechoso
MIN_FORKS_PER_1000 = 8     # menos de 8 forks por cada 1.000 estrellas = sospechoso
SUSPICIOUS_STARGAZER_SHARE = 0.30  # >30% de cuentas nuevas y vacías = descartar

# Temas que no publicamos (se comparan con nombre, descripción y topics).
BLOCKED_KEYWORDS = [
    # Lista corta y concreta: los casos dudosos los decide Claude en el paso de redacción.
    "crack", "keygen", "jailbreak", "aimbot", "nsfw", "18+", "uncensored", "stealer",
    "token grabber", "botnet", "carding", "不限速", "破解", "compatibility layer", "ps5",
    "switch 2", "memecoin", "crypto airdrop", "unofficial api",
]

# Claude
CLAUDE_MODEL = os.environ.get("CLAUDE_MODEL", "claude-opus-5-5")
CLAUDE_EFFORT = os.environ.get("CLAUDE_EFFORT", "medium")

# GitHub
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")
GITHUB_REPOSITORY = os.environ.get("GITHUB_REPOSITORY", "")  # owner/repo del canal
