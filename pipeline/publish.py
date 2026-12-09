"""Publicación en Instagram (carrusel), Threads (carrusel) y, opcional, Telegram.

Uso:
  python -m pipeline.publish cola  2026-12-10 2   # programa el borrador 2 de ese día
  python -m pipeline.publish ya    2026-12-10 2   # lo publica ahora
  python -m pipeline.publish pendientes           # publica lo programado (lo lanza el cron de la tarde)

Variables de entorno (secretos del repo):
  IG_USER_ID, IG_ACCESS_TOKEN          Instagram API con inicio de sesión de Instagram
  THREADS_USER_ID, THREADS_ACCESS_TOKEN
  TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID (opcional)
"""
import json
import os
import sys
import time

import requests

from .config import DATA, DRAFTS, GITHUB_REPOSITORY

IG_API = os.environ.get("IG_API", "https://graph.instagram.com/v25.0")
THREADS_API = os.environ.get("THREADS_API", "https://graph.threads.net/v1.0")
FIXED_TAGS = ["opensource", "github", "programacion", "tecnologia", "ia"]


def raw_url(path):
    return f"https://raw.githubusercontent.com/{GITHUB_REPOSITORY}/main/{path}"


def _post(url, **params):
    r = requests.post(url, data=params, timeout=60)
    if r.status_code >= 400:
        raise RuntimeError(f"{url} -> {r.status_code}: {r.text[:400]}")
    return r.json()


def _wait_ready(api, container_id, token, field="status_code"):
    for _ in range(30):
        st = requests.get(f"{api}/{container_id}", params={"fields": field, "access_token": token}, timeout=30).json()
        if st.get(field) == "FINISHED":
            return
        if st.get(field) == "ERROR":
            raise RuntimeError(f"Contenedor {container_id} con error: {st}")
        time.sleep(5)
    raise RuntimeError(f"Contenedor {container_id} no terminó a tiempo")


def caption(w):
    p, r = w["post"], w["repo"]
    tags = " ".join("#" + t for t in FIXED_TAGS + p.get("hashtags", [])[:2])
    return f"{p['pie_instagram']}\n\nRepo: github.com/{r['full_name']} (enlace en la bio)\n\n{tags}"


def publish_instagram(urls, text):
    uid, tok = os.environ["IG_USER_ID"], os.environ["IG_ACCESS_TOKEN"]
    children = []
    for u in urls:
        c = _post(f"{IG_API}/{uid}/media", image_url=u, is_carousel_item="true", access_token=tok)["id"]
        _wait_ready(IG_API, c, tok)
        children.append(c)
    parent = _post(f"{IG_API}/{uid}/media", media_type="CAROUSEL", children=",".join(children),
                   caption=text, access_token=tok)["id"]
    _wait_ready(IG_API, parent, tok)
    return _post(f"{IG_API}/{uid}/media_publish", creation_id=parent, access_token=tok)["id"]


def publish_threads(urls, text):
    uid, tok = os.environ["THREADS_USER_ID"], os.environ["THREADS_ACCESS_TOKEN"]
    children = [_post(f"{THREADS_API}/{uid}/threads", media_type="IMAGE", image_url=u,
                      is_carousel_item="true", access_token=tok)["id"] for u in urls]
    time.sleep(30)  # Meta recomienda esperar ~30 s antes de publicar
    parent = _post(f"{THREADS_API}/{uid}/threads", media_type="CAROUSEL", children=",".join(children),
                   text=text, access_token=tok)["id"]
    time.sleep(30)
    return _post(f"{THREADS_API}/{uid}/threads_publish", creation_id=parent, access_token=tok)["id"]


def publish_telegram(urls, text):
    bot, chat = os.environ["TELEGRAM_BOT_TOKEN"], os.environ["TELEGRAM_CHAT_ID"]
    media = [{"type": "photo", "media": u} for u in urls]
    media[0]["caption"] = text[:1000]
    r = requests.post(f"https://api.telegram.org/bot{bot}/sendMediaGroup",
                      json={"chat_id": chat, "media": media}, timeout=60)
    r.raise_for_status()


def publish(day, n):
    index = json.loads((DRAFTS / day / "index.json").read_text())
    item = next(i for i in index if i["n"] == int(n))
    w = json.loads((DRAFTS / day / item["dir"] / "post.json").read_text())
    urls = [raw_url(f"drafts/{day}/{item['dir']}/{img}") for img in item["images"]]
    repo_link = f"github.com/{w['repo']['full_name']}"
    results = {}
    targets = [("instagram", "IG_ACCESS_TOKEN", lambda: publish_instagram(urls, caption(w))),
               ("threads", "THREADS_ACCESS_TOKEN", lambda: publish_threads(urls, f"{w['post']['texto_threads']}\n\n{repo_link}")),
               ("telegram", "TELEGRAM_BOT_TOKEN", lambda: publish_telegram(urls, f"{w['post']['gancho']}\n\n{w['post']['que_es']}\n\n{repo_link}"))]
    for name, env, fn in targets:
        if not os.environ.get(env):
            results[name] = "sin configurar"
            continue
        try:
            results[name] = f"publicado ({fn()})" if name != "telegram" else (fn() or "publicado")
        except Exception as e:  # un fallo en una red no impide publicar en las demás
            results[name] = f"error: {e}"
    pub_path = DATA / "published.json"
    published = json.loads(pub_path.read_text()) if pub_path.exists() else []
    published.append(w["repo"]["full_name"])
    pub_path.write_text(json.dumps(sorted(set(published)), indent=1))
    print(json.dumps({"repo": w["repo"]["full_name"], **results}, ensure_ascii=False))
    return results


def main():
    cmd = sys.argv[1]
    queue_path = DATA / "cola.json"
    queue = json.loads(queue_path.read_text()) if queue_path.exists() else []
    if cmd == "cola":
        queue.append({"day": sys.argv[2], "n": int(sys.argv[3])})
        queue_path.write_text(json.dumps(queue, indent=1))
    elif cmd == "ya":
        publish(sys.argv[2], sys.argv[3])
    elif cmd == "pendientes":
        for q in queue:
            publish(q["day"], q["n"])
        queue_path.write_text("[]")


if __name__ == "__main__":
    main()
