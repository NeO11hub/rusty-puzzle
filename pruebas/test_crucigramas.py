"""Crucigramas (App 1): pantalla de inicio, ayudas, partida completa y regreso al menú."""
URL = "/juegos/crucigramas/interfaz/"


def abrir_partida(pagina, base, nombre="Letras especiales"):
    """Abre el juego, elige una plantilla y devuelve el crucigrama generado por el servidor."""
    pagina.goto(base + URL)
    with pagina.expect_response(lambda r: "/api/crucigrama" in r.url) as r:
        pagina.get_by_role("button", name=nombre).click()
    datos = r.value.json()
    pagina.locator("#modal").wait_for(state="hidden")
    return datos


def celda(pagina, fila, columna):
    return pagina.locator(f'input[data-fila="{fila}"][data-columna="{columna}"]')


def seleccionar_palabra(pagina, entrada, direccion):
    """Selecciona la primera casilla de una palabra y deja activa la dirección pedida."""
    celda(pagina, entrada["fila"], entrada["columna"]).click()
    if direccion not in pagina.locator("#pista-actual").inner_text():
        pagina.keyboard.press(" ")
    assert direccion in pagina.locator("#pista-actual").inner_text()


def poner_respuesta(pagina, texto):
    pagina.fill("#entrada-respuesta", texto)
    pagina.get_by_role("button", name="Poner respuesta").click()


def test_pantalla_de_inicio(pagina, base):
    pagina.goto(base + URL)
    assert pagina.title() == "Crucigramas · Juegos en español"
    assert pagina.locator("#modal-titulo").inner_text() == "CRUCIGRAMAS"
    plantillas = pagina.locator("#modal [data-plantilla]")
    assert plantillas.count() == 6                       # «Al azar» + 5 plantillas
    assert "Letras especiales (ñ, tilde y ü)" in plantillas.all_inner_texts()
    assert pagina.get_by_role("group", name="Plantillas de crucigrama").count() == 1
    assert pagina.locator("#modal").get_by_role("link", name="Menú principal").count() == 1


def test_partida_muestra_pistas_y_casillas(pagina, base):
    datos = abrir_partida(pagina, base)
    assert pagina.get_by_role("grid", name="Rejilla del crucigrama").count() == 1
    assert pagina.locator("#lista-horizontales li").count() == len(datos["horizontales"])
    assert pagina.locator("#lista-verticales li").count() == len(datos["verticales"])
    assert pagina.locator("#contador-casillas").inner_text().startswith("0/")
    assert pagina.locator("#pista-actual").inner_text().startswith("1 Horizontal")   # la primera pista queda elegida
    assert "Fila 1, columna 1" in celda(pagina, 0, 0).get_attribute("aria-label")


def test_respuesta_de_longitud_incorrecta(pagina, base):
    datos = abrir_partida(pagina, base)
    seleccionar_palabra(pagina, datos["horizontales"][0], "Horizontal")
    poner_respuesta(pagina, "ab")
    assert pagina.locator("#aviso").inner_text().startswith("La respuesta debe tener")


def test_comprobar_y_revelar(pagina, base):
    datos = abrir_partida(pagina, base)
    pagina.get_by_role("button", name="Comprobar").click()
    assert pagina.locator("#aviso").inner_text() == "Todavía no hay letras para comprobar."

    primera = datos["horizontales"][0]
    celda(pagina, primera["fila"], primera["columna"]).click()
    pagina.keyboard.type("x" if primera["respuesta"][0] != "x" else "w")   # letra incorrecta
    pagina.get_by_role("button", name="Comprobar").click()
    assert "incorrecta" in pagina.locator("#aviso").inner_text()

    celda(pagina, primera["fila"], primera["columna"]).click()
    pagina.get_by_role("button", name="Revelar letra").click()
    assert pagina.locator("#aviso").inner_text() == "Letra revelada."
    assert celda(pagina, primera["fila"], primera["columna"]).input_value() == primera["respuesta"][0].upper()


def test_partida_completa_con_enie_tildes_y_dieresis(pagina, base):
    datos = abrir_partida(pagina, base, "Letras especiales")
    horizontales = [e["respuesta"] for e in datos["horizontales"]]
    assert {"pingüino", "caña", "café"} <= set(horizontales)
    por_palabra = {e["respuesta"]: e for e in datos["horizontales"]}

    # pingüino: se escribe SIN tilde ni diéresis con el teclado
    p = por_palabra["pingüino"]
    celda(pagina, p["fila"], p["columna"]).click()
    pagina.keyboard.type("pinguino")
    # caña: con ñ real con el teclado
    c = por_palabra["caña"]
    celda(pagina, c["fila"], c["columna"]).click()
    pagina.keyboard.type("caña")
    assert celda(pagina, c["fila"], c["columna"] + 2).input_value() == "Ñ"
    # café: con tilde, desde el cuadro de respuesta
    f = por_palabra["café"]
    seleccionar_palabra(pagina, f, "Horizontal")
    poner_respuesta(pagina, "café")
    assert celda(pagina, f["fila"], f["columna"] + 3).input_value() == "É"

    # las verticales completan el resto
    for e in datos["verticales"]:
        seleccionar_palabra(pagina, e, "Vertical")
        poner_respuesta(pagina, e["respuesta"])

    assert pagina.locator("#modal-titulo").inner_text() == "¡CRUCIGRAMA RESUELTO!"
    # al resolver se muestra la ortografía correcta
    texto_pingüino = "".join(celda(pagina, p["fila"], p["columna"] + i).input_value() for i in range(8))
    assert texto_pingüino == "PINGÜINO"
    assert "".join(celda(pagina, c["fila"], c["columna"] + i).input_value() for i in range(4)) == "CAÑA"
    assert "".join(celda(pagina, f["fila"], f["columna"] + i).input_value() for i in range(4)) == "CAFÉ"
    assert pagina.locator("#contador-casillas").inner_text().split("/")[0] == \
        pagina.locator("#contador-casillas").inner_text().split("/")[1]

    # regreso al menú
    pagina.locator("#modal").get_by_role("link", name="Volver al menú principal").click()
    pagina.wait_for_url(base + "/launcher/web/")
    assert pagina.locator("h1").inner_text() == "JUEGOS EN ESPAÑOL"


def test_jugar_otro_vuelve_a_la_pantalla_de_inicio(pagina, base):
    datos = abrir_partida(pagina, base)
    for e in datos["horizontales"] + datos["verticales"]:
        direccion = "Horizontal" if e in datos["horizontales"] else "Vertical"
        seleccionar_palabra(pagina, e, direccion)
        poner_respuesta(pagina, e["respuesta"])
    pagina.get_by_role("button", name="Jugar otro").click()
    assert pagina.locator("#modal-titulo").inner_text() == "CRUCIGRAMAS"
    assert pagina.locator("#modal [data-plantilla]").count() == 6
