"""Ejecución diaria: foto -> crecimiento -> filtro -> Claude -> imágenes -> borradores.

Uso:
  python -m pipeline.daily               # ejecución normal (necesita ANTHROPIC_API_KEY)
  python -m pipeline.daily --sin-claude  # prueba sin gastar API (textos falsos)
  python -m pipeline.daily --sin-imagenes
"""
import argparse
import json
from datetime import date, timedelta

from . import detect, filters, github_api, render, write
from .config import CANDIDATES_TO_WRITE, DATA, DRAFTS, DRAFTS_PER_DAY


def load_published():
    p = DATA / "published.json"
    return set(json.loads(p.read_text())) if p.exists() else set()


def pick(written):
    """Elige los borradores del día: el que más crece y, si hay, al menos uno 'para todos'."""
    ok = [w for w in written if w["post"].get("apto")]
    chosen = ok[:DRAFTS_PER_DAY]
    todos = [w for w in ok if w["post"]["seccion"] == "todos"]
    if todos and not any(w["post"]["seccion"] == "todos" for w in chosen):
        chosen = chosen[:DRAFTS_PER_DAY - 1] + [todos[0]]
    return chosen


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sin-claude", action="store_true")
    ap.add_argument("--sin-imagenes", action="store_true")
    ap.add_argument("--fecha", help="AAAA-MM-DD (por defecto hoy)")
    args = ap.parse_args()

    today = date.fromisoformat(args.fecha) if args.fecha else date.today()
    snap = detect.take_snapshot(today)
    prev = [detect.load_snapshot(today - timedelta(days=i)) for i in range(1, 4)]
    repos = detect.with_growth(snap, prev)
    print(f"Foto de hoy: {len(repos)} repos. Fotos previas: {sum(1 for p in prev if p)}")

    kept, dropped = filters.apply(repos[:80], load_published())
    print(f"Pasan el filtro: {len(kept)}. Descartados: {len(dropped)}")

    client = None
    if not args.sin_claude:
        import anthropic
        client = anthropic.Anthropic()

    written = []
    for r in kept[:CANDIDATES_TO_WRITE]:
        readme_text = github_api.readme(r["full_name"])
        post = write.fake_post(r) if args.sin_claude else write.write_post(client, r, readme_text)
        written.append({"repo": r, "post": post})
        print(f"  {r['full_name']}: +{r['stars_24h']} ({r['growth_source']}) -> "
              f"{'apto, ' + post['seccion'] if post.get('apto') else 'no apto: ' + post.get('motivo_no_apto', '')}")

    day_dir = DRAFTS / today.isoformat()
    day_dir.mkdir(parents=True, exist_ok=True)
    index = []
    for n, w in enumerate(pick(written), start=1):
        slug = f"{n}-{w['repo']['full_name'].replace('/', '__')}"
        out = day_dir / slug
        out.mkdir(parents=True, exist_ok=True)
        images = [] if args.sin_imagenes else render.render_carousel(w["repo"], w["post"], out)
        (out / "post.json").write_text(json.dumps(w, ensure_ascii=False, indent=1))
        index.append({"n": n, "dir": slug, "full_name": w["repo"]["full_name"], "images": images})

    (day_dir / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1))
    (day_dir / "descartados.json").write_text(json.dumps(
        [{"repo": d["full_name"], "estrellas": d["stargazers_count"], "forks": d["forks_count"],
          "motivos": d["drop_reasons"]} for d in dropped], ensure_ascii=False, indent=1))
    (day_dir / "no_aptos.json").write_text(json.dumps(
        [{"repo": w["repo"]["full_name"], "motivo": w["post"].get("motivo_no_apto")}
         for w in written if not w["post"].get("apto")], ensure_ascii=False, indent=1))
    print(f"Borradores en {day_dir}: {[i['full_name'] for i in index]}")


if __name__ == "__main__":
    main()
