/* Aplica los textos en español de idiomas/es/*.js a las páginas.
   - [data-i18n="clave"]               -> textContent
   - [data-i18n-aria-label="clave"]    -> atributo aria-label (igual con title, placeholder, alt, content)
   - Idioma.texto(espacio, clave, {n}) -> texto con {n} sustituido */
(function () {
  "use strict";

  var ATRIBUTOS = ["aria-label", "title", "placeholder", "alt", "content"];

  function texto(espacio, clave, valores) {
    var tabla = (window.TEXTOS || {})[espacio] || {};
    var valor = tabla[clave];
    if (valor === undefined) return "[" + espacio + "." + clave + "]";
    return String(valor).replace(/\{(\w+)\}/g, function (coincidencia, nombre) {
      return valores && valores[nombre] !== undefined ? valores[nombre] : coincidencia;
    });
  }

  function aplicar(espacio) {
    document.documentElement.lang = "es";
    document.querySelectorAll("[data-i18n]").forEach(function (el) {
      el.textContent = texto(espacio, el.getAttribute("data-i18n"));
    });
    ATRIBUTOS.forEach(function (atributo) {
      var marca = "data-i18n-" + atributo;
      document.querySelectorAll("[" + marca + "]").forEach(function (el) {
        el.setAttribute(atributo, texto(espacio, el.getAttribute(marca)));
      });
    });
  }

  window.Idioma = { texto: texto, aplicar: aplicar };
})();
