// screens.js — overlay screens: title, level map, pause, result, time-up.
// Each builder fills the overlay card and wires its buttons to callbacks
// supplied by main.js.

import { THEMES } from "./themes.js";
import { LEVELS_PER_WORLD, TOTAL_LEVELS, totalDifferences } from "./scene.js";
import { totalStars } from "./state.js";
import { TYPE_LABELS, DIFFERENCE_TYPES } from "./differences.js";

const t = (clave, valores) => Idioma.texto("diferencias", clave, valores);
const num = (valor) => valor.toLocaleString("es");

const overlay = () => document.getElementById("overlay");
const card = () => document.getElementById("overlay-card");

export function showOverlay(html) {
  card().innerHTML = html;
  overlay().classList.remove("hidden");
}

export function hideOverlay() {
  overlay().classList.add("hidden");
  card().innerHTML = "";
}

export function isOverlayOpen() {
  return !overlay().classList.contains("hidden");
}

function starRow(count) {
  return "★".repeat(count) + "☆".repeat(3 - count);
}

export function showTitle(progress, callbacks) {
  const stars = totalStars(progress);
  const typeCards = DIFFERENCE_TYPES.map(
    (type) => `<div class="howto-card"><b>${TYPE_LABELS[type]}</b>${t(`desc_${type}`)}</div>`
  ).join("");
  showOverlay(`
    <div class="screen-title">${t("titulo")}</div>
    <div class="screen-sub">${t("subtitulo_titulo", { n: num(totalDifferences()) })}</div>
    <div>
      <button class="big-btn" id="title-play">${t("jugar_nivel", { n: Math.min(progress.unlocked, TOTAL_LEVELS) })}</button>
      <button class="ghost-btn" id="title-map">${t("mapa")}</button>
      <a class="ghost-btn" href="../../../launcher/web/" aria-label="${t("btn_menu_etiqueta")}">🏠 ${t("btn_menu")}</a>
    </div>
    <div class="screen-sub" style="margin-top:12px">${t("resumen_estrellas", { estrellas: stars, total: TOTAL_LEVELS * 3, puntos: num(progress.totalScore) })}</div>
    <div class="howto-grid">
      ${[1, 2, 3, 4].map((n) => `<div class="howto-card"><b>${t(`ayuda_${n}_t`)}</b>${t(`ayuda_${n}`)}</div>`).join("")}
    </div>
    <div class="screen-sub" style="margin-bottom:4px">${t("siete_tipos")}</div>
    <div class="howto-grid">${typeCards}</div>
  `);
  document.getElementById("title-play").addEventListener("click", callbacks.onPlay);
  document.getElementById("title-map").addEventListener("click", callbacks.onMap);
}

export function showMap(progress, currentLevel, callbacks) {
  const worlds = THEMES.map((theme, worldIndex) => {
    const cells = [];
    for (let pos = 0; pos < LEVELS_PER_WORLD; pos++) {
      const level = worldIndex * LEVELS_PER_WORLD + pos;
      const locked = level + 1 > progress.unlocked;
      const stars = progress.stars[level] || 0;
      const classes = ["map-cell", locked ? "locked" : "", level === currentLevel ? "current" : ""].join(" ");
      const label = locked ? "🔒" : String(level + 1);
      const starText = locked ? "" : starRow(stars);
      cells.push(
        `<button class="${classes}" data-level="${level}" ${locked ? "disabled" : ""} style="background:${theme.accent}" title="${t("mapa_nivel_etiqueta", { n: level + 1, mundo: theme.name })}" aria-label="${locked ? t("mapa_nivel_bloqueado", { n: level + 1 }) : t("mapa_nivel_etiqueta", { n: level + 1, mundo: theme.name })}">${label}<span class="cell-stars">${starText}</span></button>`
      );
    }
    return `
      <div class="map-world">
        <div class="map-world-name" style="color:${theme.accent}">${t("mapa_mundo", { n: worldIndex + 1, nombre: theme.name })} <span style="color:#93a5dd;font-size:15px">${t("mapa_niveles", { desde: worldIndex * LEVELS_PER_WORLD + 1, hasta: (worldIndex + 1) * LEVELS_PER_WORLD })}</span></div>
        <div class="map-grid">${cells.join("")}</div>
      </div>`;
  }).join("");

  showOverlay(`
    <div class="screen-title" style="font-size:38px">${t("mapa_titulo")}</div>
    <div class="screen-sub">${t("mapa_sub", { estrellas: totalStars(progress), total: TOTAL_LEVELS * 3 })}</div>
    ${worlds}
    <button class="ghost-btn" id="map-close">${t("cerrar")}</button>
  `);
  card().querySelectorAll(".map-cell:not(.locked)").forEach((btn) => {
    btn.addEventListener("click", () => callbacks.onPick(Number(btn.dataset.level)));
  });
  document.getElementById("map-close").addEventListener("click", callbacks.onClose);
}

export function showPause(callbacks) {
  showOverlay(`
    <div class="screen-title">${t("pausa_titulo")}</div>
    <div class="screen-sub">${t("pausa_sub")}</div>
    <div>
      <button class="big-btn" id="pause-resume">${t("continuar")}</button>
      <button class="ghost-btn" id="pause-restart">${t("reiniciar_nivel")}</button>
      <button class="ghost-btn" id="pause-map">${t("mapa")}</button>
    </div>
  `);
  document.getElementById("pause-resume").addEventListener("click", callbacks.onResume);
  document.getElementById("pause-restart").addEventListener("click", callbacks.onRestart);
  document.getElementById("pause-map").addEventListener("click", callbacks.onMap);
}

export function showResult(info, result, callbacks) {
  const starsHtml = [1, 2, 3]
    .map((i) => `<span class="${i <= result.stars ? "earned" : ""}">★</span>`)
    .join("");
  const isLast = info.index >= TOTAL_LEVELS - 1;
  showOverlay(`
    <div class="screen-title">${t("resultado_titulo", { n: info.number })}</div>
    <div class="screen-sub">${t("resultado_sub", { mundo: info.theme.name, diferencias: info.diffs })}</div>
    <div class="result-stars">${starsHtml}</div>
    <table class="score-table">
      <tr><td>${t("fila_aciertos", { combo: result.bestCombo })}</td><td>${num(result.findScore)}</td></tr>
      <tr><td>${t("fila_bono_tiempo")}</td><td>+${num(result.timeBonus)}</td></tr>
      <tr><td>${t("fila_bono_perfecto")}</td><td>+${num(result.flawlessBonus)}</td></tr>
      <tr><td>${t("fila_uso")}</td><td>${formatTime(result.timeUsed)} · ${result.misses} · ${result.hintsUsed}</td></tr>
      <tr class="total"><td>${t("fila_total")}</td><td>${num(result.total)}</td></tr>
    </table>
    <div>
      ${isLast ? "" : `<button class="big-btn" id="result-next">${t("siguiente")}</button>`}
      <button class="ghost-btn" id="result-replay">${t("repetir")}</button>
      <button class="ghost-btn" id="result-map">${t("mapa")}</button>
    </div>
  `);
  if (!isLast) document.getElementById("result-next").addEventListener("click", callbacks.onNext);
  document.getElementById("result-replay").addEventListener("click", callbacks.onReplay);
  document.getElementById("result-map").addEventListener("click", callbacks.onMap);
}

export function showTimeUp(info, found, callbacks) {
  showOverlay(`
    <div class="screen-title">${t("tiempo_titulo")}</div>
    <div class="screen-sub">${t("tiempo_sub", { n: info.number, mundo: info.theme.name, encontradas: found, diferencias: info.diffs })}</div>
    <div>
      <button class="big-btn" id="lose-retry">${t("reintentar")}</button>
      <button class="ghost-btn" id="lose-map">${t("mapa")}</button>
    </div>
  `);
  document.getElementById("lose-retry").addEventListener("click", callbacks.onRetry);
  document.getElementById("lose-map").addEventListener("click", callbacks.onMap);
}

export function formatTime(totalSeconds) {
  const s = Math.max(0, Math.ceil(totalSeconds));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}

let toastTimer = null;
export function showToast(text) {
  const toast = document.getElementById("toast");
  toast.textContent = text;
  toast.classList.remove("hidden");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.add("hidden"), 1600);
}
