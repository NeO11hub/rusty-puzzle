"""Sopa de letras (App 3): partida completa con ñ, tildes y ü, y regreso al menú."""
import unicodedata

URL = "/juegos/sopa-de-letras/"
DIRECCIONES = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1)]


def nfc(s):
    return unicodedata.normalize("NFC", s)


def casillas(pagina):
    datos = pagina.evaluate(
        "[...document.querySelectorAll('.puzzleSquare')].map(b => ({x: +b.getAttribute('x'), y: +b.getAttribute('y'), t: b.textContent}))")
    return {(c["x"], c["y"]): c["t"] for c in datos}


def posicion(letras, palabra):
    """Busca la palabra en la rejilla (en las 8 direcciones) y devuelve su inicio y su fin."""
    p = nfc(palabra)
    for (x, y) in letras:
        for dx, dy in DIRECCIONES:
            if all(letras.get((x + dx * i, y + dy * i)) == p[i] for i in range(len(p))):
                return (x, y), (x + dx * (len(p) - 1), y + dy * (len(p) - 1))
    raise AssertionError(f"«{palabra}» no está en la rejilla")


def centro(pagina, x, y):
    caja = pagina.locator(f'.puzzleSquare[x="{x}"][y="{y}"]').bounding_box()
    return caja["x"] + caja["width"] / 2, caja["y"] + caja["height"] / 2


def arrastrar(pagina, inicio, fin):
    pagina.mouse.move(*centro(pagina, *inicio))
    pagina.mouse.down()
    pasos = max(abs(fin[0] - inicio[0]), abs(fin[1] - inicio[1]))
    dx = (fin[0] - inicio[0]) // pasos if pasos else 0
    dy = (fin[1] - inicio[1]) // pasos if pasos else 0
    for i in range(1, pasos + 1):
        pagina.mouse.move(*centro(pagina, inicio[0] + dx * i, inicio[1] + dy * i))
    pagina.mouse.up()


def test_pantalla_en_espanol_y_accesible(pagina, base):
    pagina.goto(base + URL)
    assert pagina.locator("html").get_attribute("lang") == "es"
    assert pagina.locator(".titulo-juego").inner_text() == "SOPA DE LETRAS"
    assert pagina.get_by_role("group", name="Rejilla", exact=False).count() == 1
    assert pagina.locator("#contador-palabras").inner_text() == "0/10"
    # cada casilla tiene una etiqueta para lectores de pantalla
    sin_etiqueta = pagina.evaluate("[...document.querySelectorAll('.puzzleSquare')].filter(b => !b.getAttribute('aria-label')).length")
    assert sin_etiqueta == 0


def test_tema_por_defecto_incluye_enie_tildes_y_dieresis(pagina, base):
    pagina.goto(base + URL)
    palabras = pagina.evaluate("[...document.querySelectorAll('input.word')].map(i => i.value)")
    assert {"caña", "café", "pingüino"} <= set(palabras)
    letras = casillas(pagina)
    for palabra in ("caña", "café", "pingüino"):
        posicion(letras, palabra)       # las tres están en la rejilla con su ortografía


def encontrar_palabras(pagina, avisos=()):
    """Arrastra el ratón sobre cada palabra de la lista. Comprueba el aviso de las palabras pedidas."""
    palabras = pagina.evaluate("[...document.querySelectorAll('input.word')].map(i => i.value)")
    letras = casillas(pagina)
    for palabra in palabras:
        arrastrar(pagina, *posicion(letras, palabra))
        if palabra in avisos:
            assert pagina.locator("#aviso").inner_text().startswith(f"¡Encontraste «{palabra}»!")
    return palabras


def test_partida_completa_y_regreso_al_menu(pagina, base):
    pagina.goto(base + URL)
    encontrar_palabras(pagina, avisos=("caña", "café", "pingüino"))
    assert pagina.locator("#contador-palabras").inner_text() == "10/10"
    assert pagina.locator("#modal-titulo").inner_text() == "¡SOPA RESUELTA!"

    pagina.locator("#modal").get_by_role("link", name="Volver al menú principal").click()
    pagina.wait_for_url(base + "/launcher/web/")
    assert pagina.locator("h1").inner_text() == "JUEGOS EN ESPAÑOL"


def test_arrastre_incorrecto_no_marca_palabra(pagina, base):
    pagina.goto(base + URL)
    arrastrar(pagina, (0, 0), (0, 0))
    assert pagina.locator("#contador-palabras").inner_text() == "0/10"
