// Sopa de letras: pantalla de juego. El motor (wordfind.js, wordfindgame.js) solo cambió en lo mínimo (letras en español y avisos);
// aquí solo se conecta con la interfaz en español.
(function ($) {
  "use strict";

  var t = function (clave, valores) { return Idioma.texto("sopaDeLetras", clave, valores); };
  Idioma.aplicar("sopaDeLetras");

  var temas = window.DATOS.sopaDeLetras.temas;
  var juego = null;
  var total = 0;
  var encontradas = 0;
  var segundos = 0;
  var temporizador = null;
  var temporizadorAviso = null;

  function formatoTiempo(s) { return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0"); }

  function aviso(texto, esError) {
    $("#aviso").text(texto).toggleClass("error", Boolean(esError)).prop("hidden", false);
    clearTimeout(temporizadorAviso);
    temporizadorAviso = setTimeout(function () { $("#aviso").prop("hidden", true); }, 2600);
  }

  function cerrarModal() { $("#modal").prop("hidden", true); $("#modal-contenido").empty(); }

  function mostrarResultado() {
    $("#modal-contenido").html(
      '<h1 class="titulo-pantalla" id="modal-titulo">' + t("resultado_titulo") + "</h1>" +
      '<p class="subtitulo">' + t("resultado_sub", { n: total }) + "</p>" +
      '<table class="tabla-puntos">' +
        "<tr><td>" + t("fila_tiempo") + "</td><td>" + formatoTiempo(segundos) + "</td></tr>" +
        "<tr><td>" + t("fila_palabras") + "</td><td>" + total + "</td></tr>" +
      "</table>" +
      '<div><button class="btn-grande" type="button" id="jugar-otra">' + t("otra") + "</button>" +
      '<a class="btn-fantasma" href="../../launcher/web/">' + t("volver") + "</a></div>"
    );
    $("#modal").prop("hidden", false);
    $("#jugar-otra").on("click", function () { cerrarModal(); crear(); });
    $("#jugar-otra").trigger("focus");
  }

  function actualizarContador() { $("#contador-palabras").text(encontradas + "/" + total); }

  function cargarTema(id) {
    var tema = temas.filter(function (x) { return x.id === id; })[0];
    $("#words li:has(input.word)").remove();
    tema.palabras.forEach(function (palabra) { WordFindGame.insertWordBefore($("#add-word").parent(), palabra); });
    etiquetarPalabras();
  }

  function etiquetarPalabras() {
    $("input.word").each(function (i) { $(this).attr("aria-label", t("palabra_etiqueta", { n: i + 1 })); });
  }

  function crear() {
    var palabras = $("input.word").toArray().map(function (el) { return el.value.trim(); }).filter(Boolean);
    if (!palabras.length) { aviso(t("error_sin_palabras"), true); return; }

    var modo = $("#extra-letters").val();
    var relleno;
    if (modo === "none") relleno = false;
    else if (modo.indexOf("secret-word") === 0) relleno = $("#secret-word").val();

    var lado = Math.max(10, palabras.reduce(function (m, p) { return Math.max(m, p.length); }, 0));
    clearInterval(temporizador);
    encontradas = 0;
    total = palabras.length;
    segundos = 0;

    try {
      juego = new WordFindGame("#puzzle", {
        width: lado,
        height: lado,
        allowedMissingWords: +$("#allowed-missing-words").val(),
        maxGridGrowth: +$("#max-grid-growth").val(),
        fillBlanks: relleno,
        allowExtraBlanks: ["none", "secret-word-plus-blanks"].indexOf(modo) >= 0,
        maxAttempts: 100,
        onWordFound: function (palabra) {
          encontradas++;
          actualizarContador();
          var faltan = total - encontradas;
          aviso(faltan ? t("aviso_encontrada", { palabra: palabra, n: faltan }) : t("aviso_ultima", { palabra: palabra }));
        },
        onComplete: function () {
          clearInterval(temporizador);
          mostrarResultado();
        }
      });
    } catch (error) {
      console.error(error);
      aviso(t("error_crear"), true);
      return;
    }
    wordfind.print(juego);
    $("#puzzle").attr("aria-label", t("rejilla_etiqueta"));
    actualizarContador();
    $("#contador-tiempo").text(formatoTiempo(0));
    temporizador = setInterval(function () {
      segundos++;
      $("#contador-tiempo").text(formatoTiempo(segundos));
    }, 1000);
    if (WordFindGame.emptySquaresCount()) aviso(t("aviso_huecos"));
  }

  // Temas
  temas.forEach(function (tema) {
    $("#tema").append($("<option>").val(tema.id).text(t("tema_" + tema.id)));
  });
  $("#tema").on("change", function () { cargarTema(this.value); crear(); });
  $("#nueva-sopa").on("click", function () { crear(); aviso(t("aviso_nueva")); });
  $("#create-grid").on("click", crear);
  $("#solve").on("click", function () { if (juego) { juego.solve(); aviso(t("aviso_solucion")); } });
  $("#add-word").on("click", function () {
    WordFindGame.insertWordBefore($("#add-word").parent());
    etiquetarPalabras();
  });
  $("#extra-letters").on("change", function () {
    $("#secret-word").prop("disabled", this.value.indexOf("secret-word") !== 0);
  });

  cargarTema(temas[0].id);
  crear();
}(jQuery));
