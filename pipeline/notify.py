"""Abre una issue en el repo del canal con los borradores del día para que elijas."""
import json
import sys
from datetime import date

import requests

from .config import CHANNEL_NAME, DRAFTS, GITHUB_REPOSITORY, GITHUB_TOKEN


def raw_url(path):
    return f"https://raw.githubusercontent.com/{GITHUB_REPOSITORY}/main/{path}"


def build_body(day):
    day_dir = DRAFTS / day
    index = json.loads((day_dir / "index.json").read_text())
    lines = [f"Borradores de {CHANNEL_NAME} para el {day}. Elige uno comentando:",
             "", "- `/publicar 1` lo deja programado para la hora de publicación de hoy",
             "- `/publicar 1 ya` lo publica ahora mismo", "- `/descartar` si hoy no te convence ninguno", ""]
    for item in index:
        w = json.loads((day_dir / item["dir"] / "post.json").read_text())
        r, p = w["repo"], w["post"]
        seccion = "Para todos" if p["seccion"] == "todos" else "Para devs"
        lines += [f"## {item['n']}. {r['full_name']} · {seccion}",
                  f"+{r['stars_24h']} estrellas ({r['growth_source']}) · {r['stargazers_count']} en total · "
                  f"{r['age_days']} días · [ver repo]({r['html_url']})", ""]
        if item["images"]:
            lines.append(" ".join(f'<img src="{raw_url(f"drafts/{day}/{item["dir"]}/{img}")}" width="160">'
                                  for img in item["images"]))
        lines += ["", f"**{p['gancho']}**", "", p["que_es"], "",
                  *[f"{i}. {u}" for i, u in enumerate(p["usos"], 1)], "",
                  f"**Cómo probarlo:** {p['como_probarlo']}", f"**Ojo:** {p['ojo']}", "",
                  "<details><summary>Pie de Instagram y texto de Threads</summary>", "",
                  p["pie_instagram"], "", "---", "", p["texto_threads"], "", "</details>", ""]
    descartados = json.loads((day_dir / "descartados.json").read_text())
    if descartados:
        lines += ["<details><summary>Descartados por el filtro hoy</summary>", ""]
        lines += [f"- {d['repo']} ({d['estrellas']}⭐, {d['forks']} forks): {'; '.join(d['motivos'])}"
                  for d in descartados[:25]]
        lines += ["", "</details>"]
    return "\n".join(lines)


def main():
    day = sys.argv[1] if len(sys.argv) > 1 else date.today().isoformat()
    body = build_body(day)
    r = requests.post(f"https://api.github.com/repos/{GITHUB_REPOSITORY}/issues",
                      headers={"Authorization": f"Bearer {GITHUB_TOKEN}", "Accept": "application/vnd.github+json"},
                      json={"title": f"Borradores {day}", "body": body, "labels": ["borradores"]}, timeout=30)
    r.raise_for_status()
    print(r.json()["html_url"])


if __name__ == "__main__":
    main()
