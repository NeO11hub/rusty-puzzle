"""Diferencias (App 2): flujos completos del juego (pausa, ayudas, teclado, derrota, victorias, mapa...)."""
from test_diferencias import URL, abrir_nivel

JUEGO = "window.__twinScenes"


def esperar(pagina, pantalla):
    pagina.wait_for_function(f"{JUEGO}.screen === '{pantalla}'")


def ganar(pagina):
    """Encuentra todas las diferencias y espera a la pantalla de resultado."""
    pagina.evaluate(f"{JUEGO}.run.differences.forEach(d => {JUEGO}.pick(0, d.x, d.y))")
    esperar(pagina, "result")


def fallar(pagina, veces):
    for _ in range(veces):
        pagina.evaluate(f"{JUEGO}.pick(0, 1, 1)")


def fotograma(pagina):
    pagina.evaluate("new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")


def aviso(pagina):
    return pagina.locator("#toast").inner_text()


def test_los_120_niveles_se_generan_y_se_dibujan(pagina, base):
    abrir_nivel(pagina, base)
    niveles = pagina.evaluate(f"""async () => {{
        const salida = [];
        for (let i = 0; i < 120; i++) {{
          const run = {JUEGO}.startLevel(i);
          await new Promise(r => requestAnimationFrame(r));
          salida.push([run.info.number, run.differences.length]);
        }}
        return salida;
    }}""")
    assert [n for n, _ in niveles] == list(range(1, 121))
    assert {d for _, d in niveles} == set(range(5, 13))        # de 5 a 12 diferencias por nivel
    assert niveles[0][1] == 5 and niveles[19][1] == 12 and niveles[20][1] == 5


def test_teclado_en_la_pantalla_de_titulo(pagina, base):
    pagina.goto(base + URL)
    pagina.click("#title-map")
    esperar(pagina, "map")
    pagina.click("#map-close")                         # vuelve al título
    esperar(pagina, "title")
    pagina.keyboard.press("Enter")                     # Enter empieza el nivel
    esperar(pagina, "playing")


def test_pausa_continuar_reiniciar_y_mapa(pagina, base):
    abrir_nivel(pagina, base)
    pagina.click("#btn-pause")
    esperar(pagina, "paused")
    assert pagina.locator(".screen-title").inner_text() == "⏸ PAUSA"
    pagina.dispatch_event("#btn-pause", "click")       # el mismo botón reanuda (el overlay tapa el botón)
    esperar(pagina, "playing")

    pagina.keyboard.press("p")
    esperar(pagina, "paused")
    pagina.evaluate("document.activeElement.blur()")   # con el foco en un botón, Enter también lo pulsaría
    pagina.keyboard.press("Enter")                     # Enter continúa
    esperar(pagina, "playing")

    pagina.keyboard.press("Escape")
    esperar(pagina, "paused")
    pagina.keyboard.press("Escape")
    esperar(pagina, "playing")

    fallar(pagina, 1)
    pagina.keyboard.press("P")
    pagina.click("#pause-restart")                     # reiniciar descarta el fallo
    esperar(pagina, "playing")
    assert pagina.evaluate(f"{JUEGO}.run.misses") == 0

    pagina.keyboard.press("P")
    pagina.click("#pause-map")
    esperar(pagina, "map")
    pagina.click("#map-close")                         # cerrar el mapa vuelve a la pausa
    esperar(pagina, "paused")
    pagina.click("#pause-resume")
    esperar(pagina, "playing")


def test_botones_de_la_barra_y_mapa_en_juego(pagina, base):
    abrir_nivel(pagina, base)
    fallar(pagina, 1)
    pagina.click("#btn-restart")
    assert pagina.evaluate(f"{JUEGO}.run.misses") == 0

    pagina.click("#btn-map")
    esperar(pagina, "map")
    pagina.dispatch_event("#btn-map", "click")         # con el mapa abierto no hace nada
    assert pagina.evaluate(f"{JUEGO}.screen") == "map"
    assert pagina.locator(".map-cell:not(.locked)").count() == 1      # solo el nivel 1 está desbloqueado
    assert pagina.locator(".map-cell.locked").first.get_attribute("aria-label") == "Nivel 2, bloqueado"
    pagina.click("#map-close")                         # cerrar el mapa durante la partida sigue jugando
    esperar(pagina, "playing")

    pagina.click("#btn-map")
    pagina.locator('.map-cell[data-level="0"]').click()
    esperar(pagina, "playing")
    assert pagina.locator("#level-name").inner_text() == "Nivel 1 · Habitación acogedora"


def test_boton_de_sonido_guarda_el_silencio(pagina, base):
    abrir_nivel(pagina, base)
    assert pagina.locator("#btn-sound").inner_text() == "🔊 Sonido"
    pagina.click("#btn-sound")
    assert pagina.locator("#btn-sound").inner_text() == "🔇 Silencio"
    assert pagina.evaluate("JSON.parse(localStorage.getItem('twin-scenes-save-v1')).muted") is True
    assert pagina.evaluate(
        "import('/juegos/diferencias/juego/src/audio.js').then(m => m.isMuted())") is True
    pagina.click("#btn-sound")
    assert pagina.locator("#btn-sound").inner_text() == "🔊 Sonido"
    pagina.reload()
    assert pagina.locator("#btn-sound").inner_text() == "🔊 Sonido"


def test_ayudas_con_teclado_hasta_agotarlas(pagina, base):
    abrir_nivel(pagina, base)
    pagina.keyboard.press("h")
    assert aviso(pagina) == "💡 Ayuda: ¡busca el círculo que parpadea! (quedan 2)"
    assert pagina.locator("#hint-count").inner_text() == "(2)"
    fotograma(pagina)                                  # se dibuja el círculo que parpadea
    pagina.keyboard.press("A")
    pagina.keyboard.press("H")
    assert pagina.locator("#hint-count").inner_text() == "(0)"
    assert pagina.locator("#btn-hint").is_disabled()
    pagina.evaluate(f"{JUEGO}.useHint()")
    assert aviso(pagina) == "No te quedan ayudas en este nivel."
    pagina.evaluate(f"{JUEGO}.run.hintUntil = performance.now() - 1")
    pagina.wait_for_function(f"{JUEGO}.run.hintTarget === null")      # el círculo desaparece solo


def test_mira_con_el_teclado(pagina, base):
    abrir_nivel(pagina, base)
    pagina.keyboard.press(" ")                         # sin mira visible no pasa nada
    assert pagina.evaluate(f"{JUEGO}.run.misses") == 0

    pagina.keyboard.press("Tab")                       # cambia de panel y muestra la mira
    mira = pagina.evaluate(f"{JUEGO}.run.crosshair")
    assert mira["visible"] and mira["panel"] == 0
    pagina.keyboard.press("ArrowRight")
    pagina.keyboard.press("Shift+ArrowLeft")
    pagina.keyboard.press("ArrowDown")
    pagina.keyboard.press("ArrowUp")
    assert pagina.evaluate(f"{JUEGO}.run.crosshair.x") == 300 + 26 - 8
    for _ in range(30):                                # la mira no sale del panel
        pagina.keyboard.press("ArrowLeft")
        pagina.keyboard.press("ArrowUp")
    assert pagina.evaluate(f"{JUEGO}.run.crosshair.x") == 15
    assert pagina.evaluate(f"{JUEGO}.run.crosshair.y") == 15
    for _ in range(30):
        pagina.keyboard.press("ArrowRight")
        pagina.keyboard.press("ArrowDown")
    assert pagina.evaluate(f"{JUEGO}.run.crosshair.x") == 585
    assert pagina.evaluate(f"{JUEGO}.run.crosshair.y") == 455
    fotograma(pagina)                                  # se dibuja la mira

    pagina.keyboard.press(" ")                         # elegir en una esquina es un fallo
    assert pagina.evaluate(f"{JUEGO}.run.misses") == 1
    assert aviso(pagina) == "✘ ¡No es una diferencia! Menos 5 segundos."

    pagina.evaluate(f"""(() => {{
        const run = {JUEGO}.run, d = run.differences[0];
        run.crosshair.panel = 0; run.crosshair.x = d.x; run.crosshair.y = d.y;
    }})()""")
    pagina.keyboard.press(" ")
    assert pagina.evaluate(f"{JUEGO}.run.found") == 1
    pagina.keyboard.press("Tab")                       # vuelve al otro panel
    assert pagina.evaluate(f"{JUEGO}.run.crosshair.panel") == 1


def test_el_combo_sube_se_enfria_y_los_avisos_flotantes_caducan(pagina, base):
    abrir_nivel(pagina, base)
    pagina.evaluate(f"{JUEGO}.run.differences.slice(0, 2).forEach(d => {JUEGO}.pick(0, d.x, d.y))")
    assert pagina.locator("#combo-count").inner_text() == "×2"      # dos aciertos seguidos
    fotograma(pagina)                                  # se dibujan los avisos «+100» y «+200»
    pagina.wait_for_timeout(1100)
    fotograma(pagina)                                  # y caducan
    pagina.evaluate(f"{JUEGO}.run.lastFoundAt = {JUEGO}.run.elapsed - 10")
    pagina.wait_for_function("document.getElementById('combo-count').textContent === '×1'")


def test_tiempo_agotado_reintentar_mapa_y_enter(pagina, base):
    abrir_nivel(pagina, base)
    pagina.evaluate(f"{JUEGO}.run.timeLeft = 0.01")
    esperar(pagina, "lost")
    assert pagina.locator(".screen-title").inner_text() == "⏰ ¡SE ACABÓ EL TIEMPO!"
    assert "encontraste 0 de 5 diferencias" in pagina.locator(".screen-sub").inner_text()
    pagina.click("#lose-retry")
    esperar(pagina, "playing")

    pagina.evaluate(f"{JUEGO}.run.timeLeft = 0.01")
    esperar(pagina, "lost")
    pagina.click("#lose-map")
    esperar(pagina, "map")
    pagina.click("#map-close")                         # cerrar el mapa vuelve a la derrota
    esperar(pagina, "lost")
    pagina.keyboard.press("Enter")                     # Enter reintenta
    esperar(pagina, "playing")


def test_un_fallo_con_poco_tiempo_pierde_la_partida(pagina, base):
    abrir_nivel(pagina, base)
    pagina.evaluate(f"{JUEGO}.run.timeLeft = 3")
    pagina.evaluate(f"{JUEGO}.pick(0, 1, 1)")
    esperar(pagina, "lost")


def test_victorias_estrellas_siguiente_repetir_y_mapa(pagina, base):
    abrir_nivel(pagina, base)
    ganar(pagina)                                      # sin fallos: 3 estrellas
    assert pagina.locator(".result-stars .earned").count() == 3
    pagina.keyboard.press("Enter")                     # Enter pasa al nivel siguiente
    esperar(pagina, "playing")
    assert pagina.locator("#level-name").inner_text().startswith("Nivel 2")

    fallar(pagina, 1)
    ganar(pagina)                                      # un fallo: 2 estrellas
    assert pagina.locator(".result-stars .earned").count() == 2
    pagina.click("#result-replay")
    esperar(pagina, "playing")
    assert pagina.locator("#level-name").inner_text().startswith("Nivel 2")

    fallar(pagina, 3)
    ganar(pagina)                                      # tres fallos: 1 estrella
    assert pagina.locator(".result-stars .earned").count() == 1
    pagina.click("#result-map")
    esperar(pagina, "map")
    pagina.click("#map-close")                         # cerrar el mapa vuelve al resultado
    esperar(pagina, "result")
    pagina.click("#result-next")
    esperar(pagina, "playing")
    assert pagina.locator("#level-name").inner_text().startswith("Nivel 3")

    progreso = pagina.evaluate(f"{JUEGO}.progress")
    assert progreso["unlocked"] == 3 and progreso["stars"]["0"] == 3 and progreso["stars"]["1"] == 2


def test_ultimo_nivel_no_tiene_siguiente(pagina, base):
    abrir_nivel(pagina, base)
    pagina.evaluate(f"{JUEGO}.startLevel(119)")
    assert pagina.locator("#level-name").inner_text().startswith("Nivel 120")
    ganar(pagina)
    assert pagina.locator("#result-next").count() == 0
    pagina.keyboard.press("Enter")                     # no hay nivel 121: se queda en el resultado
    assert pagina.evaluate(f"{JUEGO}.screen") == "result"


def test_pantallas_de_captura_con_parametro_shot(pagina, base):
    for shot, nivel in (("cover", "Nivel 29"), ("hard", "Nivel 119")):
        pagina.goto(f"{base}{URL}?shot={shot}")
        assert pagina.locator("#level-name").inner_text().startswith(nivel)
        assert pagina.evaluate(f"{JUEGO}.run.frozen") is True
        fotograma(pagina)

    pagina.goto(f"{base}{URL}?shot=result")
    assert pagina.locator(".screen-title").inner_text() == "¡NIVEL 29 SUPERADO!"

    pagina.goto(f"{base}{URL}?shot=map")
    assert pagina.locator(".map-cell:not(.locked)").count() == 53
    pagina.locator('.map-cell[data-level="10"]').click()   # elegir un nivel desbloqueado
    esperar(pagina, "playing")
    assert pagina.locator("#level-name").inner_text().startswith("Nivel 11")

    pagina.goto(f"{base}{URL}?shot=otra-cosa")             # un valor desconocido no hace nada
    assert pagina.evaluate(f"{JUEGO}.run") is None


def test_progreso_guardado_se_carga(pagina, base):
    pagina.add_init_script("""localStorage.setItem('twin-scenes-save-v1',
        JSON.stringify({stars: {0: 3, 1: 2}, unlocked: 5, muted: true, totalScore: 1200}))""")
    pagina.goto(base + URL)
    assert pagina.locator("#title-play").inner_text() == "▶ Jugar nivel 5"
    assert "5 / 360 estrellas" in pagina.locator(".screen-sub").nth(1).inner_text()
    assert pagina.locator("#btn-sound").inner_text() == "🔇 Silencio"


def test_progreso_corrupto_empieza_de_cero(pagina, base):
    pagina.add_init_script("localStorage.setItem('twin-scenes-save-v1', '{esto no es json')")
    pagina.goto(base + URL)
    assert pagina.locator("#title-play").inner_text() == "▶ Jugar nivel 1"


def test_sin_almacenamiento_el_juego_sigue_funcionando(pagina, base):
    pagina.add_init_script("Storage.prototype.setItem = () => { throw new Error('sin espacio'); }")
    abrir_nivel(pagina, base)
    ganar(pagina)                                      # guardar falla en silencio
    pagina.dispatch_event("#btn-sound", "click")
    assert pagina.locator("#btn-sound").inner_text() == "🔇 Silencio"


def test_modulos_de_apoyo(pagina, base):
    pagina.goto(base + URL)
    flotante = pagina.evaluate(
        "import('/juegos/diferencias/juego/src/rng.js').then(m => new m.Rng(7).float())")
    assert 0 <= flotante < 1


def test_pantalla_superpuesta_abierta(pagina, base):
    pagina.goto(base + URL)
    assert pagina.evaluate(
        "import('/juegos/diferencias/juego/src/screens.js').then(m => m.isOverlayOpen())") is True
    pagina.click("#title-play")
    assert pagina.evaluate(
        "import('/juegos/diferencias/juego/src/screens.js').then(m => m.isOverlayOpen())") is False


def test_diferencias_en_una_escena_apretada_usan_tipos_de_respaldo(pagina, base):
    """Doce lámparas juntas: no hay forma de repartirlas ni objetos con patrones o cantidades."""
    pagina.goto(base + URL)
    resultado = pagina.evaluate("""async () => {
        const { THEMES } = await import('/juegos/diferencias/juego/src/themes.js');
        const { buildDifferences, DIFFERENCE_TYPES } = await import('/juegos/diferencias/juego/src/differences.js');
        const objects = Array.from({ length: 12 }, (_, i) => ({
          id: i, kind: 'lamp', x: 100 + (i % 4) * 10, y: 100 + Math.floor(i / 4) * 10, s: 30,
          hue: 10, pattern: 0, n: 4, flip: false, z: i,
        }));
        const info = { diffs: 12, subtlety: 0.5, theme: THEMES[0] };
        const { differences } = buildDifferences(info, { objects, seed: 7 });
        return { total: differences.length, validos: differences.every(d => DIFFERENCE_TYPES.includes(d.type)) };
    }""")
    assert resultado == {"total": 12, "validos": True}
