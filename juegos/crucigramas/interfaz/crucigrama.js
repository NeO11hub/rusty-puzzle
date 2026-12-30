// Crucigramas: pantalla de juego (rejilla, pistas y entrada de respuestas).
// La rejilla la genera Ingrid Core en el servidor (/api/crucigrama); aquí solo se juega.
(function () {
  "use strict";

  var t = function (clave, valores) { return Idioma.texto("crucigramas", clave, valores); };
  var $ = function (id) { return document.getElementById(id); };
  Idioma.aplicar("crucigramas");

  // --- Letras: se ignoran las tildes y la diéresis (é = e, ü = u), pero la ñ cuenta como letra propia.
  var MARCA_ENIE = "\u0001";
  function plegar(letra) {
    return letra
      .toLowerCase()
      .replace(/ñ/g, MARCA_ENIE)
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .replace(new RegExp(MARCA_ENIE, "g"), "ñ");
  }
  function esLetra(caracter) { return /^\p{L}$/u.test(caracter); }

  // --- Estado
  var plantillas = [];
  var celdas = [];      // celdas[fila][columna]: objeto de casilla o null (bloque)
  var entradas = [];    // todas las pistas (horizontales y luego verticales)
  var datos = null;
  var sel = null;       // casilla seleccionada
  var direccion = "h";
  var temporizador = null;
  var segundos = 0;
  var reveladas = 0;
  var comprobaciones = 0;
  var terminado = false;
  var totalCasillas = 0;

  var rejilla = $("rejilla");

  // --- Ventana modal y avisos
  function abrirModal(html) {
    $("modal-contenido").innerHTML = html;
    $("modal").hidden = false;
    var primero = $("modal-contenido").querySelector("button, a");
    if (primero) primero.focus();
  }
  function cerrarModal() {
    $("modal").hidden = true;
    $("modal-contenido").innerHTML = "";
  }

  var temporizadorAviso = null;
  function aviso(texto, esError) {
    var caja = $("aviso");
    caja.textContent = texto;
    caja.classList.toggle("error", Boolean(esError));
    caja.hidden = false;
    clearTimeout(temporizadorAviso);
    temporizadorAviso = setTimeout(function () { caja.hidden = true; }, 2600);
  }

  function formatoTiempo(total) {
    return Math.floor(total / 60) + ":" + String(total % 60).padStart(2, "0");
  }

  // --- Inicio y carga
  function abrirInicio() {
    detenerTemporizador();
    var botones = plantillas.map(function (nombre, i) {
      return '<button class="btn-grande" type="button" data-plantilla="' + i + '">' + nombre + "</button>";
    }).join("");
    abrirModal(
      '<h1 class="titulo-pantalla" id="modal-titulo">' + t("inicio_titulo") + "</h1>" +
      '<p class="subtitulo">' + t("inicio_sub") + "</p>" +
      '<div class="cuadricula-info">' +
        [1, 2, 3, 4].map(function (n) {
          return '<div class="tarjeta-info"><b>' + t("ayuda_" + n + "_t") + "</b>" + t("ayuda_" + n) + "</div>";
        }).join("") +
      "</div>" +
      '<p class="subtitulo" style="margin-bottom:8px">' + t("elige_plantilla") + "</p>" +
      '<div class="plantillas" role="group" aria-label="' + t("plantillas_etiqueta") + '">' +
        '<button class="btn-grande" type="button" data-plantilla="azar">' + t("plantilla_azar") + "</button>" +
        botones +
      "</div>" +
      '<a class="btn-fantasma" href="../../../launcher/web/">' + t("menu_principal") + "</a>"
    );
    $("modal-contenido").querySelectorAll("[data-plantilla]").forEach(function (boton) {
      boton.addEventListener("click", function () {
        var valor = boton.getAttribute("data-plantilla");
        pedirCrucigrama(valor === "azar" ? null : Number(valor));
      });
    });
  }

  function mostrarError(clave, reintento) {
    detenerTemporizador();
    abrirModal(
      '<h1 class="titulo-pantalla" id="modal-titulo" style="font-size:32px">' + t("error_titulo") + "</h1>" +
      '<p class="subtitulo" role="alert">' + t(clave) + "</p>" +
      '<button class="btn-grande" type="button" id="reintentar">' + t("reintentar") + "</button>" +
      '<a class="btn-fantasma" href="../../../launcher/web/">' + t("menu_principal") + "</a>"
    );
    $("reintentar").addEventListener("click", reintento);
  }

  function claveDeError(codigo) {
    if (codigo === "sin-solucion") return "error_sin_solucion";
    if (codigo === "plantilla") return "error_plantilla";
    return "error_datos";
  }

  function cargarPlantillas() {
    return fetch("/api/plantillas")
      .then(function (respuesta) { return respuesta.json(); })
      .then(function (lista) {
        if (!Array.isArray(lista)) throw new Error("datos");
        plantillas = lista;
        abrirInicio();
      })
      .catch(function () { mostrarError("error_red", cargarPlantillas); });
  }

  function pedirCrucigrama(plantilla) {
    abrirModal('<p class="subtitulo" id="modal-titulo" role="status">' + t("cargando") + "</p>");
    var direccionApi = "/api/crucigrama" + (plantilla === null ? "" : "?plantilla=" + plantilla);
    fetch(direccionApi)
      .then(function (respuesta) { return respuesta.json(); })
      .then(function (json) {
        if (json.error) {
          mostrarError(claveDeError(json.error), function () { pedirCrucigrama(plantilla); });
          return;
        }
        cerrarModal();
        iniciar(json);
      })
      .catch(function () { mostrarError("error_red", function () { pedirCrucigrama(plantilla); }); });
  }

  // --- Construcción del tablero
  function iniciar(json) {
    datos = json;
    terminado = false;
    segundos = 0;
    reveladas = 0;
    comprobaciones = 0;
    sel = null;
    direccion = "h";
    entradas = [];

    celdas = [];
    for (var f = 0; f < datos.alto; f++) {
      var fila = [];
      for (var c = 0; c < datos.ancho; c++) {
        fila.push(datos.bloques[f][c] === "#" ? null : {
          fila: f, columna: c, sol: "", valor: "", numero: 0,
          revelada: false, incorrecta: false, h: null, v: null, el: null, input: null
        });
      }
      celdas.push(fila);
    }

    [["h", datos.horizontales], ["v", datos.verticales]].forEach(function (par) {
      par[1].forEach(function (e) {
        var letras = Array.from(e.respuesta);
        var entrada = {
          dir: par[0], numero: e.numero, longitud: e.longitud, pista: e.pista,
          celdas: [], boton: null
        };
        for (var i = 0; i < e.longitud; i++) {
          var cel = celdas[e.fila + (par[0] === "v" ? i : 0)][e.columna + (par[0] === "h" ? i : 0)];
          cel.sol = letras[i];
          cel[par[0]] = entrada;
          entrada.celdas.push(cel);
        }
        celdas[e.fila][e.columna].numero = e.numero;
        entradas.push(entrada);
      });
    });

    totalCasillas = 0;
    celdas.forEach(function (fila) { fila.forEach(function (cel) { if (cel) totalCasillas++; }); });

    construirRejilla();
    construirPistas();
    $("nombre-plantilla").textContent = datos.nombre;
    $("entrada-respuesta").value = "";
    actualizarProgreso();
    $("contador-tiempo").textContent = formatoTiempo(0);

    var primera = entradas[0].celdas[0];
    seleccionar(primera.fila, primera.columna, false);
    detenerTemporizador();
    temporizador = setInterval(function () {
      segundos++;
      $("contador-tiempo").textContent = formatoTiempo(segundos);
    }, 1000);
  }

  function construirRejilla() {
    rejilla.innerHTML = "";
    rejilla.style.setProperty("--columnas", datos.ancho);
    celdas.forEach(function (filaCeldas, f) {
      var filaEl = document.createElement("div");
      filaEl.className = "fila";
      filaEl.setAttribute("role", "row");
      filaCeldas.forEach(function (cel, c) {
        var el = document.createElement("div");
        if (!cel) {
          el.className = "celda bloque";
          el.setAttribute("role", "presentation");
        } else {
          el.className = "celda";
          el.setAttribute("role", "gridcell");
          if (cel.numero) {
            var numero = document.createElement("span");
            numero.className = "numero";
            numero.setAttribute("aria-hidden", "true");
            numero.textContent = cel.numero;
            el.appendChild(numero);
          }
          var input = document.createElement("input");
          input.type = "text";
          input.autocomplete = "off";
          input.spellcheck = false;
          input.setAttribute("autocapitalize", "off");
          input.tabIndex = -1;
          input.dataset.fila = f;
          input.dataset.columna = c;
          el.appendChild(input);
          cel.el = el;
          cel.input = input;
        }
        filaEl.appendChild(el);
      });
      rejilla.appendChild(filaEl);
    });
    celdas.forEach(function (fila) { fila.forEach(function (cel) { if (cel) refrescarCelda(cel); }); });
  }

  function nombreDireccion(dir) { return t(dir === "h" ? "horizontal" : "vertical"); }

  function construirPistas() {
    [["h", "lista-horizontales"], ["v", "lista-verticales"]].forEach(function (par) {
      var lista = $(par[1]);
      lista.innerHTML = "";
      entradas.filter(function (e) { return e.dir === par[0]; }).forEach(function (entrada) {
        var item = document.createElement("li");
        var boton = document.createElement("button");
        boton.type = "button";
        boton.textContent = t("pista_boton", { numero: entrada.numero, pista: entrada.pista, longitud: entrada.longitud });
        boton.setAttribute("aria-label", t("pista_boton_etiqueta", {
          numero: entrada.numero, direccion: nombreDireccion(entrada.dir).toLowerCase(),
          longitud: entrada.longitud, pista: entrada.pista
        }));
        boton.addEventListener("click", function () {
          direccion = entrada.dir;
          seleccionar(entrada.celdas[0].fila, entrada.celdas[0].columna, false);
        });
        entrada.boton = boton;
        item.appendChild(boton);
        lista.appendChild(item);
      });
    });
  }

  // --- Pintado
  function refrescarCelda(cel) {
    cel.input.value = cel.valor;
    cel.el.classList.toggle("incorrecta", cel.incorrecta);
    cel.el.classList.toggle("revelada", cel.revelada);
    var estado = !cel.valor ? t("estado_vacia")
      : cel.incorrecta ? t("estado_incorrecta", { letra: cel.valor })
      : t("estado_letra", { letra: cel.valor });
    var inicios = "";
    ["h", "v"].forEach(function (dir) {
      var entrada = cel[dir];
      if (entrada && entrada.celdas[0] === cel) {
        inicios += t("inicio_palabra", { direccion: nombreDireccion(dir).toLowerCase(), numero: entrada.numero });
      }
    });
    cel.input.setAttribute("aria-label", t("casilla_etiqueta", {
      fila: cel.fila + 1, columna: cel.columna + 1, estado: estado, inicios: inicios
    }));
  }

  function palabraActual() { return sel ? sel[direccion] : null; }

  function pintar() {
    celdas.forEach(function (fila) {
      fila.forEach(function (cel) {
        if (!cel) return;
        cel.el.classList.remove("palabra", "seleccionada");
        cel.input.tabIndex = -1;
      });
    });
    entradas.forEach(function (e) { e.boton.classList.remove("activa"); });

    // Siempre hay casilla seleccionada con una palabra en la dirección activa (ver seleccionar).
    var entrada = palabraActual();
    entrada.celdas.forEach(function (cel) { cel.el.classList.add("palabra"); });
    entrada.boton.classList.add("activa");
    $("pista-actual").textContent = t("pista_actual", {
      numero: entrada.numero, direccion: nombreDireccion(entrada.dir),
      longitud: entrada.longitud, pista: entrada.pista
    });
    sel.el.classList.add("seleccionada");
    sel.input.tabIndex = 0;
  }

  function actualizarProgreso() {
    var llenas = 0;
    celdas.forEach(function (fila) { fila.forEach(function (cel) { if (cel && cel.valor) llenas++; }); });
    $("contador-casillas").textContent = llenas + "/" + totalCasillas;
    entradas.forEach(function (e) {
      e.boton.classList.toggle("completa", e.celdas.every(function (cel) { return cel.valor; }));
    });
  }

  // --- Selección y movimiento
  function seleccionar(fila, columna, alternar) {
    var cel = celdas[fila] && celdas[fila][columna];
    if (!cel) return;
    if (alternar && sel === cel) {
      var otra = direccion === "h" ? "v" : "h";
      if (cel[otra]) direccion = otra;
    }
    sel = cel;
    if (!cel[direccion]) direccion = direccion === "h" ? "v" : "h";
    pintar();
    cel.input.focus();
  }

  function mover(df, dc) {
    if (!sel) return;
    var f = sel.fila + df;
    var c = sel.columna + dc;
    while (f >= 0 && f < datos.alto && c >= 0 && c < datos.ancho) {
      if (celdas[f][c]) {
        if (df !== 0 && celdas[f][c].v) direccion = "v";
        if (dc !== 0 && celdas[f][c].h) direccion = "h";
        seleccionar(f, c, false);
        return;
      }
      f += df;
      c += dc;
    }
  }

  function cambiarPalabra(delta) {
    var actual = palabraActual();
    var indice = entradas.indexOf(actual);
    var siguiente = entradas[(indice + delta + entradas.length) % entradas.length];
    direccion = siguiente.dir;
    seleccionar(siguiente.celdas[0].fila, siguiente.celdas[0].columna, false);
  }

  // --- Escritura
  function escribir(letra) {
    if (terminado || !sel) return;
    sel.valor = letra.toUpperCase();
    sel.incorrecta = false;
    refrescarCelda(sel);
    var entrada = palabraActual();
    var posicion = entrada.celdas.indexOf(sel);
    actualizarProgreso();
    if (!verificarVictoria() && posicion < entrada.celdas.length - 1) {
      var proxima = entrada.celdas[posicion + 1];
      seleccionar(proxima.fila, proxima.columna, false);
    }
  }

  function borrar() {
    if (terminado || !sel) return;
    var entrada = palabraActual();
    var posicion = entrada.celdas.indexOf(sel);
    if (!sel.valor && posicion > 0) {
      var anterior = entrada.celdas[posicion - 1];
      seleccionar(anterior.fila, anterior.columna, false);
    }
    sel.valor = "";
    sel.incorrecta = false;
    sel.revelada = false;
    refrescarCelda(sel);
    actualizarProgreso();
  }

  function coincide(cel) { return cel.valor && plegar(cel.valor) === plegar(cel.sol); }

  function verificarVictoria() {
    var completo = celdas.every(function (fila) { return fila.every(function (cel) { return !cel || coincide(cel); }); });
    if (!completo) return false;
    terminado = true;
    detenerTemporizador();
    celdas.forEach(function (fila) {
      fila.forEach(function (cel) {
        if (!cel) return;
        cel.valor = cel.sol.toUpperCase();   // muestra la ortografía correcta (ñ, tildes, ü)
        cel.incorrecta = false;
        refrescarCelda(cel);
      });
    });
    mostrarResultado();
    return true;
  }

  function mostrarResultado() {
    abrirModal(
      '<h1 class="titulo-pantalla" id="modal-titulo">' + t("resultado_titulo") + "</h1>" +
      '<p class="subtitulo">' + t("resultado_sub", { nombre: datos.nombre, palabras: entradas.length }) + "</p>" +
      '<table class="tabla-puntos">' +
        "<tr><td>" + t("fila_tiempo") + "</td><td>" + formatoTiempo(segundos) + "</td></tr>" +
        "<tr><td>" + t("fila_reveladas") + "</td><td>" + reveladas + "</td></tr>" +
        "<tr><td>" + t("fila_comprobaciones") + "</td><td>" + comprobaciones + "</td></tr>" +
      "</table>" +
      '<div><button class="btn-grande" type="button" id="jugar-otro">' + t("otro") + "</button>" +
      '<a class="btn-fantasma" href="../../../launcher/web/">' + t("volver") + "</a></div>"
    );
    $("jugar-otro").addEventListener("click", abrirInicio);
  }

  // --- Ayudas
  function comprobar() {
    if (terminado) return;
    comprobaciones++;
    var llenas = 0;
    var malas = 0;
    celdas.forEach(function (fila) {
      fila.forEach(function (cel) {
        if (!cel || !cel.valor) return;
        llenas++;
        cel.incorrecta = !coincide(cel);
        if (cel.incorrecta) malas++;
        refrescarCelda(cel);
      });
    });
    if (llenas === 0) aviso(t("comprobar_vacio"));
    else if (malas === 0) aviso(t("comprobar_ok"));
    else aviso(malas === 1 ? t("comprobar_uno") : t("comprobar_errores", { n: malas }), true);
  }

  function revelar() {
    if (terminado) return;
    if (!sel) { aviso(t("sin_seleccion"), true); return; }
    if (coincide(sel)) { aviso(t("ya_correcta")); return; }
    sel.valor = sel.sol.toUpperCase();
    sel.revelada = true;
    sel.incorrecta = false;
    reveladas++;
    refrescarCelda(sel);
    actualizarProgreso();
    verificarVictoria();
    aviso(t("letra_revelada"));
  }

  function reiniciar() {
    if (terminado) return;
    celdas.forEach(function (fila) {
      fila.forEach(function (cel) {
        if (!cel) return;
        cel.valor = "";
        cel.incorrecta = false;
        cel.revelada = false;
        refrescarCelda(cel);
      });
    });
    actualizarProgreso();
    aviso(t("reiniciado"));
  }

  function ponerRespuesta(texto) {
    if (terminado) return;
    var entrada = palabraActual();
    if (!entrada) { aviso(t("sin_seleccion"), true); return; }
    var letras = Array.from(texto).filter(esLetra);
    if (letras.length !== entrada.longitud) {
      aviso(t("longitud_incorrecta", { n: entrada.longitud }), true);
      return;
    }
    entrada.celdas.forEach(function (cel, i) {
      cel.valor = letras[i].toUpperCase();
      cel.incorrecta = false;
      cel.revelada = false;
      refrescarCelda(cel);
    });
    $("entrada-respuesta").value = "";
    actualizarProgreso();
    if (!verificarVictoria()) aviso(t("respuesta_puesta"));
  }

  function detenerTemporizador() {
    clearInterval(temporizador);
    temporizador = null;
  }

  // --- Eventos
  function celdaDeInput(input) { return celdas[Number(input.dataset.fila)][Number(input.dataset.columna)]; }

  rejilla.addEventListener("click", function (ev) {
    var input = ev.target.closest("input");
    if (!input) return;
    var cel = celdaDeInput(input);
    seleccionar(cel.fila, cel.columna, true);
  });

  rejilla.addEventListener("keydown", function (ev) {
    if (ev.ctrlKey || ev.metaKey || ev.altKey) return;
    switch (ev.key) {
      case "ArrowRight": ev.preventDefault(); mover(0, 1); break;
      case "ArrowLeft": ev.preventDefault(); mover(0, -1); break;
      case "ArrowDown": ev.preventDefault(); mover(1, 0); break;
      case "ArrowUp": ev.preventDefault(); mover(-1, 0); break;
      case "Backspace": case "Delete": ev.preventDefault(); borrar(); break;
      case " ": ev.preventDefault(); if (sel) seleccionar(sel.fila, sel.columna, true); break;
      case "Enter": ev.preventDefault(); cambiarPalabra(ev.shiftKey ? -1 : 1); break;
      default:
        if (ev.key.length >= 1 && Array.from(ev.key).length === 1 && esLetra(ev.key)) {
          ev.preventDefault();
          escribir(ev.key);
        }
    }
  });

  // Respaldo para teclados móviles y teclas muertas (´ + e = é), que no envían keydown útil.
  rejilla.addEventListener("input", function (ev) {
    var input = ev.target;
    if (input.tagName !== "INPUT") return;
    var cel = celdaDeInput(input);
    var letras = Array.from(ev.data || input.value || "").filter(esLetra);
    input.value = cel.valor;
    if (sel !== cel) seleccionar(cel.fila, cel.columna, false);
    if (letras.length) escribir(letras[letras.length - 1]);
  });

  $("formulario-respuesta").addEventListener("submit", function (ev) {
    ev.preventDefault();
    ponerRespuesta($("entrada-respuesta").value);
  });
  $("btn-comprobar").addEventListener("click", comprobar);
  $("btn-revelar").addEventListener("click", revelar);
  $("btn-reiniciar").addEventListener("click", reiniciar);
  $("btn-nuevo").addEventListener("click", abrirInicio);

  cargarPlantillas();
})();
