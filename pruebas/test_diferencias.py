"""Diferencias (App 2): pantalla de título, aciertos y fallos, resultado, mapa y regreso al menú."""
URL = "/juegos/diferencias/juego/"


def abrir_nivel(pagina, base):
    pagina.goto(base + URL)
    pagina.click("#title-play")
    pagina.wait_for_function("window.__twinScenes && window.__twinScenes.run")


def diferencias(pagina):
    return pagina.evaluate("window.__twinScenes.run.differences.map(d => [d.x, d.y])")


def test_pantalla_de_titulo_en_espanol(pagina, base):
    pagina.goto(base + URL)
    assert pagina.locator("html").get_attribute("lang") == "es"
    assert pagina.locator("#title-play").inner_text().strip() != ""
    assert pagina.get_by_role("link", name="menú principal", exact=False).count() >= 1


def test_nivel_muestra_marcadores_y_ayudas(pagina, base):
    abrir_nivel(pagina, base)
    assert pagina.locator("#level-name").inner_text() == "Nivel 1 · Habitación acogedora"
    assert pagina.locator("#btn-hint").inner_text() == "💡 Ayuda (3)"
    assert len(diferencias(pagina)) == 5


def test_acierto_y_fallo_con_clic_real(pagina, base):
    abrir_nivel(pagina, base)
    caja = pagina.locator("#panel-left").bounding_box()
    x, y = diferencias(pagina)[0]
    pagina.mouse.click(caja["x"] + x * caja["width"] / 600, caja["y"] + y * caja["height"] / 470)
    pagina.wait_for_timeout(200)
    assert "¡faltan 4!" in pagina.locator("#toast").inner_text()

    pagina.mouse.click(caja["x"] + 5, caja["y"] + 5)
    pagina.wait_for_timeout(200)
    assert pagina.locator("#toast").inner_text() == "✘ ¡No es una diferencia! Menos 5 segundos."


def test_nivel_completo_resultado_mapa_y_menu(pagina, base):
    abrir_nivel(pagina, base)
    pagina.evaluate("window.__twinScenes.run.differences.forEach(d => window.__twinScenes.pick(0, d.x, d.y))")
    pagina.locator(".screen-title").wait_for()
    assert pagina.locator(".screen-title").inner_text() == "¡NIVEL 1 SUPERADO!"
    assert "las 5 diferencias encontradas" in pagina.locator(".screen-sub").first.inner_text()
    for etiqueta in ("Aciertos", "Bono de tiempo", "Total"):
        assert etiqueta in pagina.locator("#overlay").inner_text()

    pagina.click("#result-map")
    assert pagina.locator(".screen-title").inner_text() == "MAPA DE NIVELES"
    pagina.click("#map-close")
    pagina.evaluate("document.getElementById('overlay').classList.add('hidden')")

    pagina.click("#btn-menu")
    pagina.wait_for_url(base + "/launcher/web/")
    assert pagina.locator("h1").inner_text() == "JUEGOS EN ESPAÑOL"
