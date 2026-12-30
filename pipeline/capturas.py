"""Capturas reales del proyecto: su página de GitHub, su README y su web."""
import os
from pathlib import Path
from urllib.parse import urlparse

ANCHO, ALTO = 800, 992


def _launch():
    ruta = os.environ.get("CHROMIUM_PATH")
    return {"executable_path": ruta} if ruta else {}


def capturar(repo, out: Path):
    """Devuelve las imágenes que se hayan podido hacer. Una web caída no estropea el vídeo."""
    from playwright.sync_api import Error, sync_playwright

    out.mkdir(parents=True, exist_ok=True)
    hechas = []
    github = f"https://github.com/{repo['full_name']}"
    web = repo.get("homepage") or ""
    with sync_playwright() as p:
        browser = p.chromium.launch(**_launch())
        page = browser.new_page(viewport={"width": ANCHO, "height": ALTO}, device_scale_factor=2,
                                locale="es-ES")
        page.set_default_timeout(20000)

        def foto(nombre):
            f = out / f"{nombre}.jpg"
            page.screenshot(path=str(f), type="jpeg", quality=88)
            hechas.append(f)

        try:
            if page.goto(github).ok:
                foto("github")
                readme = page.locator("article.markdown-body").first
                if readme.count():
                    readme.evaluate("e => e.scrollIntoView({block: 'start'})")
                    page.wait_for_timeout(1500)
                    foto("readme")
        except Error as e:
            print(f"  sin captura de GitHub: {str(e).splitlines()[0]}")
        # Si la web del proyecto es otra página de GitHub, no aporta nada nuevo.
        if urlparse(web).scheme == "https" and urlparse(web).hostname != "github.com":
            try:
                if page.goto(web).ok:
                    page.wait_for_timeout(2500)
                    foto("web")
            except Error as e:
                print(f"  sin captura de la web: {str(e).splitlines()[0]}")
        browser.close()
    return hechas
