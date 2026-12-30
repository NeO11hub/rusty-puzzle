#!/bin/sh
# Levanta todo el proyecto con un solo comando: compila el servidor, lo arranca,
# espera a que responda y abre el menú principal en el navegador.
#
# Uso:                       ./iniciar.sh
# Otro puerto:               PUERTO=9000 ./iniciar.sh
# Sin abrir el navegador:    SIN_NAVEGADOR=1 ./iniciar.sh
# Para detenerlo:            Ctrl+C
set -eu
cd "$(dirname "$0")"
[ -f "$HOME/.cargo/env" ] && . "$HOME/.cargo/env"

if ! command -v cargo >/dev/null 2>&1; then
  echo "No se encontró Rust (cargo). Instala todo primero con:  ./instalar.sh" >&2
  exit 1
fi

PUERTO="${PUERTO:-8080}"
case "$PUERTO" in
  ''|*[!0-9]*) echo "PUERTO debe ser un número, por ejemplo: PUERTO=9000 ./iniciar.sh" >&2; exit 1 ;;
esac
export PUERTO
URL="http://127.0.0.1:$PUERTO/"

echo "Compilando el servidor (la primera vez tarda unos minutos)..."
cargo build --release -p servidor

./target/release/servidor &
SERVIDOR=$!
trap 'kill "$SERVIDOR" 2>/dev/null || true' INT TERM EXIT

# Espera a que el servidor responda; si se cae antes (por ejemplo, puerto ocupado), avisa y sale.
intentos=0
while :; do
  sleep 0.3
  if ! kill -0 "$SERVIDOR" 2>/dev/null; then
    echo "El servidor no pudo arrancar. ¿Está ocupado el puerto $PUERTO? Prueba con: PUERTO=9000 ./iniciar.sh" >&2
    exit 1
  fi
  if curl -s -o /dev/null "$URL"; then break; fi
  intentos=$((intentos + 1))
  if [ "$intentos" -ge 50 ]; then
    echo "El servidor no respondió en 15 segundos." >&2
    exit 1
  fi
done

echo "Todo listo: $URL"
if [ -z "${SIN_NAVEGADOR:-}" ]; then
  open "$URL" 2>/dev/null || xdg-open "$URL" 2>/dev/null || echo "Abre esa dirección en tu navegador."
fi
echo "Pulsa Ctrl+C para detenerlo."

wait "$SERVIDOR" || true
