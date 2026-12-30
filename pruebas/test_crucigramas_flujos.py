"""Crucigramas (App 1): teclado, borrado, errores del servidor y ayudas."""
import json

from test_crucigramas import URL, abrir_partida, celda


def enfocada(pagina):
    """Fila y columna de la casilla que tiene el foco (la seleccionada)."""
    return pagina.evaluate("[+document.activeElement.dataset.fila, +document.activeElement.dataset.columna]")


def pista(pagina):
    return pagina.locator("#pista-actual").inner_text()


def test_el_tiempo_avanza(pagina, base):
    abrir_partida(pagina, base)
    pagina.wait_for_function("document.getElementById('contador-tiempo').textContent !== '0:00'")


def test_las_pistas_se_pueden_pulsar(pagina, base):
    datos = abrir_partida(pagina, base)
    pagina.locator("#lista-horizontales button").nth(1).click()
    assert pista(pagina).startswith(f"{datos['horizontales'][1]['numero']} Horizontal")
    pagina.locator("#lista-verticales button").nth(0).click()
    assert pista(pagina).startswith(f"{datos['verticales'][0]['numero']} Vertical")
    assert pagina.locator("#lista-verticales button.activa").count() == 1


def test_flechas_se_mueven_saltando_bloques(pagina, base):
    abrir_partida(pagina, base)                        # «Letras especiales»: PINGÜINO arriba, CAÑA y CAFÉ abajo
    celda(pagina, 0, 0).click()
    pagina.keyboard.press("ArrowRight")
    assert enfocada(pagina) == [0, 1]
    pagina.keyboard.press("ArrowDown")                 # baja por la palabra vertical
    assert enfocada(pagina) == [1, 1]
    assert "Vertical" in pista(pagina)
    pagina.keyboard.press("ArrowDown")
    pagina.keyboard.press("ArrowDown")
    pagina.keyboard.press("ArrowDown")                 # en el borde no se mueve
    assert enfocada(pagina) == [3, 1]
    pagina.keyboard.press("ArrowLeft")
    assert enfocada(pagina) == [3, 0]
    assert "Horizontal" in pista(pagina)
    pagina.keyboard.press("ArrowUp")                   # salta los bloques hasta la casilla de arriba
    assert enfocada(pagina) == [0, 0]
    pagina.keyboard.press("ArrowLeft")                 # en el borde no se mueve
    assert enfocada(pagina) == [0, 0]
    celda(pagina, 3, 3).click()
    pagina.keyboard.press("ArrowRight")                # salta el bloque entre CAÑA y CAFÉ
    assert enfocada(pagina) == [3, 5]


def test_espacio_cambia_de_direccion_y_enter_de_pista(pagina, base):
    datos = abrir_partida(pagina, base)
    celda(pagina, 0, 1).click()                        # cruce de PINGÜINO con la vertical de la columna 1
    assert "Horizontal" in pista(pagina)
    pagina.keyboard.press(" ")
    assert "Vertical" in pista(pagina)
    pagina.keyboard.press(" ")
    assert "Horizontal" in pista(pagina)

    celda(pagina, 0, 0).click()
    assert pista(pagina).startswith("1 Horizontal")
    pagina.keyboard.press("Enter")                     # siguiente pista
    assert pista(pagina).startswith(f"{datos['horizontales'][1]['numero']} Horizontal")
    pagina.keyboard.press("Shift+Enter")               # anterior
    assert pista(pagina).startswith("1 Horizontal")
    pagina.keyboard.press("Shift+Enter")               # da la vuelta hasta la última pista
    assert "Vertical" in pista(pagina)
    pagina.keyboard.press("Enter")
    assert pista(pagina).startswith("1 Horizontal")


def test_retroceso_y_suprimir_borran(pagina, base):
    abrir_partida(pagina, base)
    celda(pagina, 0, 0).click()
    pagina.keyboard.type("pin")
    assert enfocada(pagina) == [0, 3]
    pagina.keyboard.press("Backspace")                 # casilla vacía: retrocede y borra la anterior
    assert enfocada(pagina) == [0, 2]
    assert celda(pagina, 0, 2).input_value() == ""
    pagina.keyboard.press("Delete")
    assert celda(pagina, 0, 1).input_value() == ""
    celda(pagina, 0, 0).click()
    pagina.keyboard.press("Backspace")                 # casilla con letra: se borra en su sitio
    assert celda(pagina, 0, 0).input_value() == ""
    assert enfocada(pagina) == [0, 0]
    assert pagina.locator("#contador-casillas").inner_text().startswith("0/")


def test_borrar_todo(pagina, base):
    abrir_partida(pagina, base)
    celda(pagina, 0, 0).click()
    pagina.keyboard.type("pingu")
    assert pagina.locator("#contador-casillas").inner_text().startswith("5/")
    pagina.get_by_role("button", name="Borrar todo").click()
    assert pagina.locator("#aviso").inner_text() == "Casillas borradas."
    assert pagina.locator("#contador-casillas").inner_text().startswith("0/")
    assert celda(pagina, 0, 0).input_value() == ""


def test_teclas_muertas_y_entrada_de_texto(pagina, base):
    abrir_partida(pagina, base)
    celda(pagina, 3, 0).click()
    pagina.keyboard.insert_text("ñ")                   # como llega una ñ desde un teclado móvil
    assert celda(pagina, 3, 0).input_value() == "Ñ"
    assert enfocada(pagina) == [3, 1]
    celda(pagina, 3, 2).fill("é")                      # entrada directa en otra casilla
    assert celda(pagina, 3, 2).input_value() == "É"
    celda(pagina, 3, 3).fill("ab")                     # varias letras: cuenta la última
    assert celda(pagina, 3, 3).input_value() == "B"
    celda(pagina, 3, 3).fill("1")                      # lo que no es una letra se ignora
    assert celda(pagina, 3, 3).input_value() == "B"


def test_las_teclas_con_control_no_escriben(pagina, base):
    abrir_partida(pagina, base)
    celda(pagina, 0, 0).click()
    pagina.keyboard.press("Control+a")
    assert celda(pagina, 0, 0).input_value() == ""


def test_error_al_cargar_las_plantillas_y_reintentar(pagina, base):
    pagina.route("**/api/plantillas", lambda r: r.fulfill(status=200, body="no es json", content_type="text/plain"))
    pagina.goto(base + URL)
    assert pagina.locator("#modal-titulo").inner_text() == "NO SE PUDO GENERAR EL CRUCIGRAMA"
    assert "No hay conexión con el servidor" in pagina.locator("#modal [role=alert]").inner_text()
    pagina.get_by_role("button", name="Reintentar").click()      # sigue fallando
    assert pagina.locator("#modal [role=alert]").count() == 1

    pagina.route("**/api/plantillas", lambda r: r.fulfill(status=200, body="{}", content_type="application/json"))
    pagina.get_by_role("button", name="Reintentar").click()      # respuesta que no es una lista
    assert pagina.locator("#modal [role=alert]").count() == 1

    pagina.unroute("**/api/plantillas")
    pagina.get_by_role("button", name="Reintentar").click()
    pagina.wait_for_function("document.getElementById('modal-titulo').textContent === 'CRUCIGRAMAS'")


def test_errores_del_servidor_al_generar(pagina, base):
    respuestas = {"cuerpo": {"error": "sin-solucion"}}

    def responder(ruta):
        cuerpo = respuestas["cuerpo"]
        ruta.fulfill(status=200, body=cuerpo if isinstance(cuerpo, str) else json.dumps(cuerpo),
                     content_type="application/json")

    pagina.route("**/api/crucigrama*", responder)
    pagina.goto(base + URL)
    casos = [
        ({"error": "sin-solucion"}, "Ingrid Core no encontró una combinación"),
        ({"error": "plantilla"}, "La plantilla elegida no existe."),
        ({"error": "otro"}, "No se pudieron leer las palabras, pistas o plantillas en español."),
        ("esto no es json", "No hay conexión con el servidor"),
    ]
    pagina.locator("#modal [data-plantilla]").first.click()
    for i, (cuerpo, texto) in enumerate(casos):
        respuestas["cuerpo"] = cuerpo
        if i:
            pagina.get_by_role("button", name="Reintentar").click()   # vuelve a pedir y recibe el nuevo error
        pagina.locator("#modal [role=alert]").wait_for()
        assert texto in pagina.locator("#modal [role=alert]").inner_text()

    pagina.unroute("**/api/crucigrama*")
    pagina.get_by_role("button", name="Reintentar").click()       # ahora el servidor responde
    pagina.locator("#modal").wait_for(state="hidden")
    assert pagina.locator("#rejilla input").count() > 0


def test_nuevo_crucigrama_y_plantilla_al_azar(pagina, base):
    abrir_partida(pagina, base)
    pagina.get_by_role("button", name="Nuevo crucigrama").click()
    assert pagina.locator("#modal-titulo").inner_text() == "CRUCIGRAMAS"
    pagina.get_by_role("button", name="Al azar").click()
    pagina.locator("#modal").wait_for(state="hidden")
    assert pagina.locator("#nombre-plantilla").inner_text() != ""
    assert pagina.locator("#rejilla input").count() > 0
