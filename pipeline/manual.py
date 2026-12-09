"""Modo manual (sin APIs de Meta ni de Claude): genera carruseles y pies a partir de textos ya escritos.

Uso:
  python -m pipeline.manual posts.json SALIDA [--fecha AAAA-MM-DD]

posts.json: lista de {"full_name": "owner/repo", "seccion": "todos"|"devs", "gancho", "que_es",
"usos": [3], "como_probarlo", "ojo", "pie", "tags": [2]}. Los datos de estrellas salen de la
foto del día en data/snapshots.
"""
import argparse
import json
from datetime import date, timedelta
from pathlib import Path

from . import detect, render

FIXED = "#opensource #github #programacion #tecnologia #ia"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("posts")
    ap.add_argument("salida")
    ap.add_argument("--fecha")
    a = ap.parse_args()
    day = date.fromisoformat(a.fecha) if a.fecha else date.today()
    snap = detect.load_snapshot(day)
    prev = [detect.load_snapshot(day - timedelta(days=i)) for i in range(1, 4)]
    repos = {r["full_name"]: r for r in detect.with_growth(snap, prev)}
    base = Path(a.salida)
    resumen = []
    for i, p in enumerate(json.loads(Path(a.posts).read_text()), 1):
        r = repos[p["full_name"]]
        out = base / f"{i}-{p['full_name'].split('/')[1]}"
        render.render_carousel(r, p, out)
        (out / "carrusel.html").unlink()
        cap = (f"{p['pie']}\n\n🔗 github.com/{p['full_name']} (enlace en la bio)\n\n{FIXED} "
               + " ".join("#" + t for t in p.get("tags", [])[:2]))
        (out / "pie.txt").write_text(cap)
        resumen.append(f"=== {i}. {p['full_name']} (+{r['stars_24h']} {r['growth_source']}) ===\n{cap}\n")
    (base / "pies.txt").write_text("\n".join(resumen))
    print(base)


if __name__ == "__main__":
    main()
