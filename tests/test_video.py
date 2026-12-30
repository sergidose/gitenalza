import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline import video, voz

POST = {"seccion": "todos", "gancho": "Un <b>gancho</b>", "que_es": "Es una cosa. Sirve para otra", "usos": ["Uno", "Dos.", "Tres"],
        "como_probarlo": "Ábrelo en el navegador.", "ojo": "Es nuevo"}
REPO = {"full_name": "a/b", "stars_24h": 1234, "growth_source": "medido", "stargazers_count": 5000}


class Mudo:
    def narrar(self, texto, salida):
        salida.write_bytes(b"")
        tramos, t = [], 0.0
        for f in voz.frases(texto):
            tramos.append((f, t, t + 1.0))
            t += 1.28
        return tramos, t


def test_los_trozos_no_pierden_palabras_ni_acaban_en_preposicion():
    frase = "Darkline es un lector y editor de PDF de código abierto, para Mac, Windows, Linux y el navegador."
    partes = video.trozos(frase)
    assert " ".join(partes) == frase
    assert all(p.split()[-1].lower() not in video.ENLACES for p in partes)
    assert all(1 < len(p.split()) <= video.MAX_PALABRAS + 1 for p in partes)


@pytest.mark.parametrize("frase", ["Hola.", "de la que a el y o en", "uno dos tres cuatro cinco seis siete ocho"])
def test_frases_raras(frase):
    assert " ".join(video.trozos(frase)) == frase


def test_los_textos_cubren_toda_la_escena():
    subs = video.subtitulos([("Primera frase corta.", 0, 1), ("Segunda frase, bastante más larga que la otra.", 1.3, 4)], 10, 15)
    assert subs[0][1] == 10
    assert all(abs(a[1] + a[2] - b[1]) < 1e-9 for a, b in zip(subs, subs[1:]))
    assert subs[-1][1] + subs[-1][2] == 15


def test_el_guion_se_lee_bien():
    dicho = [e[1] for e in video.guion(REPO, POST)]
    assert dicho[2:5] == ["Te sirve para: uno.", "También para: dos.", "Y para: tres."]
    assert dicho[6] == "Ojo: es nuevo."


def test_la_pagina_escapa_los_textos_y_cuadra_los_tiempos(tmp_path, monkeypatch):
    (tmp_path / "npm/gsap/dist").mkdir(parents=True)
    (tmp_path / "npm/gsap/dist/gsap.min.js").write_text("")
    monkeypatch.setattr(video, "NPM", tmp_path / "npm")
    monkeypatch.setattr(video, "SNAPSHOTS", tmp_path)
    foto = tmp_path / "x.jpg"
    foto.write_bytes(b"")
    total = video.componer(REPO, POST, [foto], tmp_path / "v", Mudo(), "2026-12-30")
    pagina = (tmp_path / "v/index.html").read_text()
    assert "<b>gancho</b>" not in pagina and "&lt;b&gt;gancho" in pagina
    assert "+1.234" in pagina and "{{" not in pagina
    assert f'data-duration="{total:.3f}"' in pagina
    assert pagina.count('<audio id="a-') == 8
    assert "<span>Ojo:" not in pagina and "<span>Es nuevo." in pagina
    # Sin capturas también tiene que salir.
    assert video.componer(REPO, POST, [], tmp_path / "w", Mudo(), "2026-12-30") == total


def test_pronunciacion():
    assert voz.leer("Un PDF en GitHub, míralo en https://a.b/c") == "Un pe de efe en Guítjab, míralo en "
    assert voz.leer("mapa") == "mapa"  # "app" no se toca dentro de otra palabra
