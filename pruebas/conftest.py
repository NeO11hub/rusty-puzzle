"""Infraestructura común de las pruebas de interfaz.

- `base`: arranca el servidor Rust en un puerto libre y devuelve su URL.
- `pagina`: página de Chrome nueva; al terminar la prueba falla si hubo errores de consola.
"""
import os
import socket
import subprocess
import time
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

from cobertura import Cobertura

RAIZ = Path(__file__).resolve().parent.parent
COBERTURA = Cobertura()


def pytest_addoption(parser):
    parser.addoption("--cobertura", action="store_true",
                     help="Mide la cobertura del JavaScript de los juegos y escribe pruebas/cobertura/index.html")


def pytest_terminal_summary(terminalreporter, config):
    if config.getoption("--cobertura"):
        terminalreporter.write_sep("-", "Cobertura de JavaScript (por líneas)")
        terminalreporter.write_line(COBERTURA.tabla())
        COBERTURA.escribir_html(RAIZ / "pruebas" / "cobertura")
        terminalreporter.write_line("\nInforme HTML: pruebas/cobertura/index.html")


def _puerto_libre():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="session")
def base():
    binario = RAIZ / "target" / "release" / "servidor"
    if not binario.exists():
        cargo = Path.home() / ".cargo" / "bin" / "cargo"
        subprocess.run([str(cargo) if cargo.exists() else "cargo", "build", "--release", "-p", "servidor"],
                       cwd=RAIZ, check=True)
    puerto = _puerto_libre()
    proceso = subprocess.Popen([str(binario)], cwd=RAIZ, env={**os.environ, "PUERTO": str(puerto)},
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    limite = time.time() + 15
    while time.time() < limite:
        try:
            socket.create_connection(("127.0.0.1", puerto), timeout=0.5).close()
            break
        except OSError:
            time.sleep(0.2)
    else:
        proceso.kill()
        raise RuntimeError("El servidor no arrancó")
    yield f"http://127.0.0.1:{puerto}"
    proceso.terminate()
    proceso.wait(timeout=5)


@pytest.fixture(scope="session")
def navegador():
    with sync_playwright() as p:
        try:
            nav = p.chromium.launch(channel="chrome", headless=True)   # Chrome del sistema
        except Exception:
            nav = p.chromium.launch(headless=True)                     # Chromium de Playwright
        yield nav
        nav.close()


@pytest.fixture
def pagina(navegador, request):
    medir = request.config.getoption("--cobertura")
    ctx = navegador.new_context(viewport={"width": 1280, "height": 900}, locale="es-ES")
    pag = ctx.new_page()
    errores = []
    pag.on("pageerror", lambda e: errores.append(str(e)))
    pag.on("console", lambda m: m.type == "error" and errores.append(m.text))
    pag.errores = errores      # las pruebas que provocan un error esperado lo vacían con pag.errores.clear()
    if medir:   # cobertura de JavaScript con el protocolo de Chrome (Python no trae page.coverage)
        cdp = ctx.new_cdp_session(pag)
        cdp.send("Profiler.enable")
        cdp.send("Profiler.startPreciseCoverage", {"callCount": True, "detailed": True})

        def recoger(*_):
            COBERTURA.agregar(cdp.send("Profiler.takePreciseCoverage")["result"], RAIZ)

        # Chrome descarta los datos de la página que se cierra: se recogen justo antes de navegar.
        pag.on("request", lambda r: r.is_navigation_request() and recoger())
    yield pag
    if medir:
        recoger()
    ctx.close()
    assert errores == [], f"Errores de consola: {errores}"
