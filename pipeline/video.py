"""Vídeo vertical (1080x1920) con voz en español y capturas reales del repo, sin música.

El HTML lo convierte en MP4 HyperFrames (Apache 2.0). Hace falta: npm ci, ffmpeg y Chrome.
"""
import html
import json
import os
import shutil
import subprocess
from pathlib import Path

from .config import CHANNEL_HANDLE, ROOT, SNAPSHOTS, TEMPLATES
from .render import ACCENT, LABEL
from .voz import Narrador

NPM = Path(os.environ.get("NPM_DIR", ROOT / "node_modules"))
AIRE = 0.25        # segundos entre escenas
MAX_PALABRAS = 7   # palabras por trozo de texto en pantalla
ENLACES = set("a al con de del e el en es la las lo los más ni o para por que se sin su sus tu tus un una y".split())
MAX_SEGUNDOS = 90  # límite de seguridad: un vídeo más largo suele ser un texto mal cortado


def guion(repo, post):
    """Escenas del vídeo: (id, lo que se dice, título, rótulo pequeño)."""
    usos = [u.rstrip(".") for u in post["usos"][:3]]
    punto = lambda t: t.rstrip() if t.rstrip()[-1:] in ".!?" else t.rstrip() + "."
    lista = [("gancho", punto(post["gancho"]), post["gancho"], repo["full_name"]),
             ("quees", punto(post["que_es"]), "", "Qué es")]
    for i, uso in enumerate(usos, 1):
        antes = "Te sirve para: " if i == 1 else "También para: " if i == 2 else "Y para: "
        lista.append((f"uso{i}", f"{antes}{uso[0].lower()}{uso[1:]}.", uso, f"Para qué te sirve · {i}"))
    lista += [("probar", punto(post["como_probarlo"]), "", "Cómo probarlo"),
              ("ojo", f"Ojo: {post['ojo'][0].lower()}{punto(post['ojo'])[1:]}", "", "Ojo"),
              ("cierre", "Guárdalo, y sígueme para ver el próximo.", "Guárdalo para luego", CHANNEL_HANDLE)]
    return lista


def trozos(frase):
    """Parte una frase en líneas cortas, mejor tras una coma y nunca detrás de un artículo o preposición."""
    salida, actual = [], []
    for palabra in frase.split():
        actual.append(palabra)
        if len(actual) >= MAX_PALABRAS or (palabra.endswith(",") and len(actual) >= 4):
            siguiente = []
            while len(actual) > 1 and actual[-1].lower() in ENLACES:
                siguiente.insert(0, actual.pop())
            salida.append(actual)
            actual = siguiente
    if len(actual) == 1 and salida and len(salida[-1]) > 2:  # nada de una palabra suelta al final
        actual.insert(0, salida[-1].pop())
    return [" ".join(t) for t in [*salida, actual] if t]


def subtitulos(tramos, desde, hasta):
    """[(texto, inicio, duración)]. Cada texto se queda hasta que entra el siguiente.

    Dentro de una frase, el tiempo se reparte por número de letras: es una aproximación.
    """
    entradas = []
    for frase, inicio, fin in tramos:
        partes = trozos(frase)
        total = sum(map(len, partes))
        t = desde + inicio
        for parte in partes:
            entradas.append((parte, t))
            t += (fin - inicio) * len(parte) / total
    finales = [t for _, t in entradas[1:]] + [hasta]
    return [(texto, t, fin - t) for (texto, t), fin in zip(entradas, finales)]


def historia(full_name, hasta):
    """Estrellas del repo en cada foto diaria: [(día, estrellas)]."""
    puntos = []
    for f in sorted(SNAPSHOTS.glob("*.json")):
        if f.stem <= str(hasta):
            for r in json.loads(f.read_text())["repos"]:
                if r["full_name"] == full_name:
                    puntos.append((f.stem, r["stargazers_count"]))
    return puntos


def curva(puntos, ancho=720, alto=170):
    if len(puntos) < 3:
        return ""
    valores = [v for _, v in puntos]
    base, rango = min(valores), max(max(valores) - min(valores), 1)
    xy = [(i * ancho / (len(valores) - 1), alto - 8 - (v - base) / rango * (alto - 16)) for i, v in enumerate(valores)]
    return "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in xy)


def miles(n):
    return f"{n:,}".replace(",", ".")


def componer(repo, post, capturas, carpeta: Path, narrador, dia):
    """Escribe el proyecto de HyperFrames en `carpeta` y devuelve su duración."""
    assets = carpeta / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    shutil.copy(NPM / "gsap/dist/gsap.min.js", assets)
    fotos = []
    for i, c in enumerate(capturas):
        destino = assets / f"captura{i}{Path(c).suffix}"
        shutil.copy(c, destino)
        fotos.append(f"assets/{destino.name}")

    esc = html.escape
    escenas, audios, subs, pasos, t = [], [], [], [], 0.0
    for n, (ident, voz, titulo, rotulo) in enumerate(guion(repo, post)):
        tramos, dura = narrador.narrar(voz, assets / f"{ident}.wav")
        d = round(dura + AIRE + (0.9 if ident == "cierre" else 0), 3)
        foto = fotos[n % len(fotos)] if fotos and ident not in {"gancho", "cierre"} else ""
        cuerpo = f'<div class="rotulo">{esc(rotulo)}</div>'
        if titulo:
            cuerpo += f'<h1 class="{"largo" if len(titulo) > 48 else ""}">{esc(titulo)}</h1>'
        if ident == "gancho":
            trazo = curva(historia(repo["full_name"], dia))
            medido = repo["growth_source"] == "medido"
            cuerpo += (f'<div class="metrica"><b>+{miles(repo["stars_24h"])}</b><span>estrellas<br>'
                       f'{"en 24 horas" if medido else "al día de media"}</span></div>')
            if trazo:
                cuerpo += (f'<svg class="curva" viewBox="-6 0 732 170"><path id="trazo" d="{trazo}" pathLength="100"/></svg>'
                           f'<div class="pie-curva">{miles(repo["stargazers_count"])} estrellas en total</div>')
        elif ident == "cierre":
            cuerpo += f'<div class="url">github.com/{esc(repo["full_name"])}</div>'
        ventana = ""
        if foto:
            ventana = f'<div class="ventana" id="v-{ident}"><img src="{foto}" id="i-{ident}" alt=""></div>'
            pasos.append(f'tl.fromTo("#v-{ident}",{{y:90,opacity:0}},{{y:0,opacity:1,duration:.45,ease:"power3.out"}},{t:.3f});')
            pasos.append(f'tl.fromTo("#i-{ident}",{{y:0,scale:1}},{{y:-60,scale:1.05,duration:{d:.3f},ease:"none"}},{t:.3f});')
        if n:  # la primera imagen es la miniatura: tiene que estar completa desde el fotograma 0
            pasos.append(f'tl.fromTo("#t-{ident}",{{y:40,opacity:0}},{{y:0,opacity:1,duration:.35,ease:"power3.out"}},{t:.3f});')
        escenas.append(f'<section id="{ident}" class="clip escena {ident}" data-start="{t:.3f}" '
                       f'data-duration="{d:.3f}" data-track-index="0"><div class="texto" id="t-{ident}">{cuerpo}</div>{ventana}</section>')
        audios.append(f'<audio id="a-{ident}" src="assets/{ident}.wav" data-start="{t:.3f}" data-duration="{dura:.3f}" data-track-index="2"></audio>')
        if not titulo:  # con título, lo que se dice ya se lee en pantalla
            if ident == "ojo":  # el rótulo ya dice "Ojo"
                tramos = [(f[0].upper() + f[1:], a, b) for f, a, b in tramos[1:]]
            subs += subtitulos(tramos, t, t + d)
        t = round(t + d, 3)

    textos = "".join(f'<div id="s{i}" class="clip sub" data-start="{a:.3f}" data-duration="{d:.3f}" data-track-index="1"><span>{esc(s)}</span></div>'
                     for i, (s, a, d) in enumerate(subs))
    if 'id="trazo"' in escenas[0]:
        pasos.append('tl.fromTo("#trazo",{strokeDashoffset:75},{strokeDashoffset:0,duration:1.6,ease:"power2.out"},0);')
    pasos.append(f'tl.fromTo("#barra",{{scaleX:0}},{{scaleX:1,duration:{t:.3f},ease:"none"}},0);')
    pagina = (TEMPLATES / "video.html").read_text()
    for k, v in {"accent": ACCENT[post["seccion"]], "seccion": LABEL[post["seccion"]], "total": f"{t:.3f}",
                 "escenas": "\n".join(escenas), "audios": "\n".join(audios), "subtitulos": textos,
                 "pasos": "\n".join(pasos)}.items():
        pagina = pagina.replace("{{" + k + "}}", v)
    (carpeta / "index.html").write_text(pagina)
    return t


def hacer_video(repo, post, capturas, salida: Path, dia, narrador=None, calidad="looks"):
    """`capturas`: rutas de imágenes, una por escena; si faltan, se repiten en orden."""
    carpeta = salida.with_suffix("")
    carpeta.mkdir(parents=True, exist_ok=True)
    try:
        dura = componer(repo, post, capturas, carpeta, narrador or Narrador(), dia)
        if dura > MAX_SEGUNDOS:
            raise ValueError(f"el vídeo duraría {dura:.0f} s; acorta los textos")
        # DO_NOT_TRACK: sin telemetría. shell=False: el nombre del repo no pasa por ninguna consola.
        subprocess.run([str(NPM / ".bin/hyperframes"), "render", str(carpeta), "-o", str(salida.resolve()), "-q", calidad],
                       check=True, timeout=900, env={**os.environ, "DO_NOT_TRACK": "1", "HYPERFRAMES_SKIP_SKILLS": "1"})
    finally:
        if not os.environ.get("GUARDAR_PROYECTO"):
            shutil.rmtree(carpeta, ignore_errors=True)
    return salida
