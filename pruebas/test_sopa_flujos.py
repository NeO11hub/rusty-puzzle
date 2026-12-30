"""Sopa de letras (App 3): temas, opciones, errores, solución, gestos táctiles y motor wordfind."""
from test_sopa import URL, arrastrar, casillas, centro, encontrar_palabras, posicion

PALABRAS = "[...document.querySelectorAll('input.word')].map(i => i.value)"


def contador(pagina):
    return pagina.locator("#contador-palabras").inner_text()


def aviso(pagina):
    return pagina.locator("#aviso").inner_text()


def abrir_opciones(pagina):
    pagina.locator("details.opciones summary").click()


def poner_palabras(pagina, palabras):
    """Sustituye la lista de palabras por las dadas (añade casillas si hacen falta)."""
    pagina.evaluate("document.querySelectorAll('li:has(input.word)').forEach(li => li.remove())")
    for _ in palabras:
        pagina.click("#add-word")
    pagina.evaluate("""palabras => document.querySelectorAll('input.word').forEach((el, i) => {
        el.value = palabras[i]; el.setAttribute('value', palabras[i]);
    })""", palabras)


def test_cada_tema_carga_sus_palabras(pagina, base):
    pagina.goto(base + URL)
    temas = pagina.locator("#tema option").all_inner_texts()
    assert temas == ["Letras especiales (ñ, tildes y ü)", "Animales", "Comida", "Naturaleza"]
    anteriores = pagina.evaluate(PALABRAS)
    for i in (1, 2, 3):
        pagina.select_option("#tema", index=i)
        palabras = pagina.evaluate(PALABRAS)
        assert palabras and palabras != anteriores
        assert contador(pagina) == f"0/{len(palabras)}"
        anteriores = palabras


def test_nueva_sopa_y_etiquetas_de_las_palabras(pagina, base):
    pagina.goto(base + URL)
    assert pagina.locator("input.word").first.get_attribute("aria-label") == "Palabra 1"
    pagina.click("#nueva-sopa")
    assert aviso(pagina) == "Nueva sopa lista."
    assert contador(pagina) == "0/10"


def test_agregar_una_palabra_y_crear_la_sopa(pagina, base):
    pagina.goto(base + URL)
    pagina.click("#add-word")
    nueva = pagina.locator("input.word").last
    assert nueva.get_attribute("aria-label") == "Palabra 11"
    nueva.fill("ñandú")
    abrir_opciones(pagina)
    pagina.click("#create-grid")
    assert contador(pagina) == "0/11"
    letras = casillas(pagina)
    posicion(letras, "ñandú")                          # la ñ y las tildes están en la rejilla


def test_sin_palabras_no_se_crea_la_sopa(pagina, base):
    pagina.goto(base + URL)
    pagina.evaluate("document.querySelectorAll('input.word').forEach(el => el.value = '')")
    abrir_opciones(pagina)
    pagina.click("#create-grid")
    assert aviso(pagina) == "Escribe al menos una palabra para crear la sopa."


def test_relleno_sin_letras_deja_casillas_vacias(pagina, base):
    pagina.goto(base + URL)
    abrir_opciones(pagina)
    pagina.select_option("#extra-letters", "none")
    assert pagina.locator("#secret-word").is_disabled()
    pagina.click("#create-grid")
    assert aviso(pagina) == "La sopa se creó, pero hay casillas vacías."


def test_palabra_secreta_rellena_las_casillas(pagina, base):
    pagina.goto(base + URL)
    abrir_opciones(pagina)
    pagina.select_option("#extra-letters", "secret-word-plus-blanks")
    assert pagina.locator("#secret-word").is_enabled()
    pagina.fill("#secret-word", "sorpresa")
    pagina.click("#create-grid")
    assert aviso(pagina) == "La sopa se creó, pero hay casillas vacías."
    assert "".join(casillas(pagina).values()).count("s") >= 1


def test_palabra_secreta_demasiado_corta_o_larga_da_error(pagina, base):
    pagina.goto(base + URL)
    abrir_opciones(pagina)
    pagina.select_option("#extra-letters", "secret-word")
    for secreta in ("ab", "a" * 300):                  # faltan letras / sobran letras
        pagina.fill("#secret-word", secreta)
        pagina.click("#create-grid")
        assert aviso(pagina).startswith("No se pudo crear la sopa con esas palabras.")
        pagina.errores.clear()                         # el error se muestra en la consola a propósito


def test_demasiadas_palabras_no_caben_en_la_rejilla(pagina, base):
    pagina.goto(base + URL)
    poner_palabras(pagina, [letra * 10 for letra in "abcdefghijk"])   # 11 palabras de 10 letras iguales
    abrir_opciones(pagina)
    pagina.fill("#max-grid-growth", "0")
    pagina.click("#create-grid")
    assert aviso(pagina).startswith("No se pudo crear la sopa con esas palabras.")
    pagina.errores.clear()


def test_mostrar_solucion_respeta_las_palabras_encontradas(pagina, base):
    pagina.goto(base + URL)
    primera = pagina.evaluate(PALABRAS)[0]
    arrastrar(pagina, *posicion(casillas(pagina), primera))
    assert contador(pagina) == "1/10"
    pagina.click("#solve")
    assert aviso(pagina) == "Solución mostrada: las palabras en morado."
    assert pagina.locator(".puzzleSquare.solved").count() > 0
    assert pagina.locator("input.word.wordFound").count() == 10


def test_jugar_otra_cierra_el_resultado_y_crea_otra_sopa(pagina, base):
    pagina.goto(base + URL)
    encontrar_palabras(pagina)
    pagina.locator("#modal").get_by_role("button", name="Jugar otra").click()
    assert pagina.locator("#modal").is_hidden()
    assert contador(pagina) == "0/10"


def test_retroceder_y_reorientar_al_arrastrar(pagina, base):
    pagina.goto(base + URL)
    palabra = max(pagina.evaluate(PALABRAS), key=len)
    letras = casillas(pagina)
    (x0, y0), (x1, y1) = posicion(letras, palabra)
    largo = len(palabra)
    pasos = max(abs(x1 - x0), abs(y1 - y0))
    dx, dy = (x1 - x0) // pasos, (y1 - y0) // pasos
    en = lambda i: centro(pagina, x0 + dx * i, y0 + dy * i)

    pagina.mouse.move(*en(0))
    pagina.mouse.down()
    for i in range(1, 4):
        pagina.mouse.move(*en(i))
    pagina.mouse.move(*en(1))                          # retrocede
    pagina.mouse.move(*en(0))                          # vuelve a la casilla inicial
    pagina.mouse.move(*en(0))
    ancho, alto = max(x for x, _ in letras) + 1, max(y for _, y in letras) + 1
    lejos = next((x0 + a, y0 + b) for a, b in ((2, 1), (-2, 1), (2, -1), (-2, -1), (1, 2), (-1, 2))
                 if 0 <= x0 + a < ancho and 0 <= y0 + b < alto)
    pagina.mouse.move(*centro(pagina, *lejos))         # una casilla que no está en línea se ignora
    for i in range(1, largo):
        pagina.mouse.move(*en(i))
    pagina.mouse.up()
    assert contador(pagina) == "1/10"


def test_arrastre_con_el_dedo(pagina, base):
    pagina.goto(base + URL)
    palabra = pagina.evaluate(PALABRAS)[0]
    (x0, y0), (x1, y1) = posicion(casillas(pagina), palabra)
    pasos = max(abs(x1 - x0), abs(y1 - y0))
    dx, dy = (x1 - x0) // pasos, (y1 - y0) // pasos
    puntos = [centro(pagina, x0 + dx * i, y0 + dy * i) for i in range(pasos + 1)]
    pagina.evaluate("""([x0, y0, puntos]) => {
        const inicio = document.querySelector(`.puzzleSquare[x="${x0}"][y="${y0}"]`);
        const toque = (tipo, x, y) => {
          const t = new Touch({ identifier: 1, target: inicio, clientX: x, clientY: y, pageX: x + scrollX, pageY: y + scrollY });
          inicio.dispatchEvent(new TouchEvent(tipo, {
            touches: tipo === 'touchend' ? [] : [t], changedTouches: [t], bubbles: true, cancelable: true }));
        };
        toque('touchstart', ...puntos[0]);
        toque('touchmove', ...puntos[0]);              // sigue en la misma casilla
        puntos.forEach(p => toque('touchmove', ...p));
        toque('touchmove', 2, 2);                      // fuera de la rejilla
        toque('touchend', ...puntos[puntos.length - 1]);
    }""", [x0, y0, puntos])
    assert contador(pagina) == "1/10"


def test_navegadores_antiguos_con_eventos_ms_pointer(pagina, base):
    pagina.add_init_script("Object.defineProperty(Navigator.prototype, 'msPointerEnabled', { get: () => true })")
    pagina.goto(base + URL)
    pagina.evaluate("""() => {
        const casillas = jQuery('.puzzleSquare');
        casillas.eq(0).trigger('MSPointerDown');
        casillas.eq(1).trigger('MSPointerOver');
        casillas.eq(1).trigger('MSPointerUp');
    }""")
    assert contador(pagina) == "0/10"


def test_motor_wordfind_casos_limite(pagina, base):
    pagina.goto(base + URL)
    resultado = pagina.evaluate("""() => {
        const salida = {};
        const intentar = (f) => { try { return f(); } catch (e) { return 'error: ' + e.message; } };
        salida.sinPalabras = intentar(() => wordfind.newPuzzle([]));
        // una palabra más larga que la rejilla obliga a crecer
        salida.crece = wordfind.newPuzzle(['abcd'], { width: 3, height: 3, fillBlanks: false }).length;
        // el relleno puede ser una función
        salida.funcion = wordfind.newPuzzle(['ab'], { width: 3, height: 3, fillBlanks: () => 'x' })
          .flat().filter(c => c === 'x').length;
        // palabras que no caben: sin permiso para crecer ni para omitir, es un error
        salida.noCabe = intentar(() => wordfind.newPuzzleLax(['abcdefghijkl'],
          { width: 5, height: 5, maxGridGrowth: 0, maxAttempts: 2, fillBlanks: false }));
        // con permiso para omitir una palabra, se construye sin la que no cabe
        salida.sinUna = wordfind.newPuzzleLax(['abcdefghijkl', 'xy'],
          { width: 5, height: 5, maxGridGrowth: 0, maxAttempts: 2, fillBlanks: false, allowedMissingWords: 1 }).length;
        // si no cabe ninguna, falla aunque se permita omitir una
        salida.ningunaCabe = intentar(() => wordfind.newPuzzleLax(['abcdefghijkl', 'mnopqrstuvwx'],
          { width: 5, height: 5, maxGridGrowth: 0, maxAttempts: 2, fillBlanks: false, allowedMissingWords: 1 }));
        // resolver una palabra que no está en la rejilla
        salida.resolver = wordfind.solve([['a', 'b'], ['c', 'd']], ['ab', 'zz']);
        salida.imprimir = wordfind.print([['a', ''], ['b', 'c']]);
        return salida;
    }""")
    assert resultado["sinPalabras"] == "error: Zero words provided"
    assert resultado["crece"] >= 4
    assert resultado["funcion"] > 0
    assert resultado["noCabe"].startswith("error: No valid")
    assert resultado["sinUna"] == 5
    assert resultado["ningunaCabe"].startswith("error: No valid")
    assert [p["word"] for p in resultado["resolver"]["found"]] == ["ab"]
    assert resultado["resolver"]["notFound"] == ["zz"]
    assert resultado["imprimir"] == "a   \nb c \n"
