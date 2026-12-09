"""Paso 6: genera las 5 imágenes del carrusel (1080x1350, JPEG) con Playwright."""
import html
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

from .config import CHANNEL_HANDLE, TEMPLATES

ACCENT = {"todos": "#3fb950", "devs": "#58a6ff"}
LABEL = {"todos": "PARA TODOS", "devs": "PARA DEVS"}


def _age(days):
    d = round(days)
    return "1 día" if d <= 1 else f"{d} días"


def _fill(repo, post):
    esc = lambda s: html.escape(str(s or ""))
    usos = "".join(f"<li>{esc(u)}</li>" for u in post["usos"][:3])
    values = {
        "accent": ACCENT[post["seccion"]], "seccion_label": LABEL[post["seccion"]],
        "full_name": esc(repo["full_name"]), "gancho": esc(post["gancho"]),
        "stars_24h": f'{repo["stars_24h"]:,}'.replace(",", "."),
        "growth_label": "en 24 horas" if repo["growth_source"] == "medido" else "al día de media",
        "stars": f'{repo["stargazers_count"]:,}'.replace(",", "."), "age": _age(repo["age_days"]),
        "license": esc(repo.get("license") or "?"), "que_es": esc(post["que_es"]), "usos_li": usos,
        "como_probarlo": esc(post["como_probarlo"]), "ojo": esc(post["ojo"]), "handle": esc(CHANNEL_HANDLE),
    }
    page = (TEMPLATES / "carrusel.html").read_text()
    for k, v in values.items():
        page = page.replace("{{" + k + "}}", v)
    return page


def render_carousel(repo, post, out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    html_path = out_dir / "carrusel.html"
    html_path.write_text(_fill(repo, post))
    files = []
    launch = {}
    if os.environ.get("CHROMIUM_PATH"):
        launch["executable_path"] = os.environ["CHROMIUM_PATH"]
    with sync_playwright() as p:
        browser = p.chromium.launch(**launch)
        page = browser.new_page(viewport={"width": 1080, "height": 1350}, device_scale_factor=1)
        page.goto(html_path.resolve().as_uri())
        for i in range(1, 6):
            f = out_dir / f"{i}.jpg"
            page.locator(f"#s{i}").screenshot(path=str(f), type="jpeg", quality=92)
            files.append(f.name)
        browser.close()
    return files
