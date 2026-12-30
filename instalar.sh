#!/bin/sh
# Instala desde cero todo lo que necesita el proyecto y deja el servidor compilado.
#
# Uso:                           ./instalar.sh
# Solo para jugar (sin pruebas): ./instalar.sh --solo-juegos
#
# Qué hace, en orden:
#   1. Comprueba las herramientas básicas (curl y Python 3.9 o superior).
#   2. Instala Rust con rustup si no lo tienes.
#   3. Crea el entorno de Python en .venv/ e instala las dependencias de pruebas.
#   4. Descarga un Chromium para las pruebas si no tienes Google Chrome.
#   5. Compila el servidor (incluye el motor de crucigramas ingrid_core).
# Se puede ejecutar varias veces: lo que ya está instalado se reutiliza.
set -eu
cd "$(dirname "$0")"

SOLO_JUEGOS=0
for argumento in "$@"; do
  case "$argumento" in
    --solo-juegos) SOLO_JUEGOS=1 ;;
    -h|--help) sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "Opción desconocida: $argumento (usa --help)" >&2; exit 1 ;;
  esac
done

paso() { printf '\n==> %s\n' "$1"; }
fallo() { printf 'ERROR: %s\n' "$1" >&2; exit 1; }

paso "1/5 Comprobando herramientas básicas"
command -v curl >/dev/null 2>&1 || fallo "Falta curl. Instálalo con el gestor de paquetes de tu sistema (por ejemplo: sudo apt install curl)."
if [ "$SOLO_JUEGOS" -eq 0 ]; then
  command -v python3 >/dev/null 2>&1 || fallo "Falta Python 3. En macOS: xcode-select --install. En Debian/Ubuntu: sudo apt install python3 python3-venv."
  python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' \
    || fallo "Se necesita Python 3.9 o superior (tienes $(python3 --version 2>&1))."
fi
echo "Listo."

paso "2/5 Rust"
[ -f "$HOME/.cargo/env" ] && . "$HOME/.cargo/env"
if command -v cargo >/dev/null 2>&1; then
  echo "Ya está instalado: $(cargo --version)"
else
  echo "Instalando Rust con rustup (perfil mínimo)..."
  curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --profile minimal
  . "$HOME/.cargo/env"
  echo "Instalado: $(cargo --version)"
fi

if [ "$SOLO_JUEGOS" -eq 0 ]; then
  paso "3/5 Entorno de Python (.venv) y dependencias de pruebas"
  python3 -m venv .venv || fallo "No se pudo crear el entorno. En Debian/Ubuntu instala: sudo apt install python3-venv."
  .venv/bin/python -m pip install --quiet --upgrade pip
  .venv/bin/python -m pip install --quiet -r pruebas/requirements.txt
  echo "Instalado: $(.venv/bin/python -m pytest --version 2>&1 | head -n 1)"

  paso "4/5 Navegador para las pruebas"
  if [ -d "/Applications/Google Chrome.app" ] || command -v google-chrome >/dev/null 2>&1 || command -v google-chrome-stable >/dev/null 2>&1; then
    echo "Google Chrome ya está instalado: las pruebas lo usarán."
  else
    echo "No se encontró Google Chrome. Descargando Chromium para las pruebas..."
    .venv/bin/python -m playwright install chromium
  fi
else
  paso "3/5 y 4/5 Pruebas omitidas (--solo-juegos)"
fi

paso "5/5 Compilando el servidor (la primera vez tarda unos minutos)"
cargo build --release -p servidor

printf '\n¡Todo instalado!\n'
printf '  Jugar:    ./iniciar.sh\n'
[ "$SOLO_JUEGOS" -eq 0 ] && printf '  Probar:   .venv/bin/python -m pytest pruebas\n'
exit 0
