# 🍳 Juegos en español — la receta completa

Un solo programa, tres juegos y un menú principal. Todo lo que se ve en pantalla está en español.

Piensa en este archivo como una receta de cocina: primero los **ingredientes** (lo que necesitas tener), después la **preparación** (los comandos, uno por uno, en orden), luego cómo **probar que quedó bien**, qué hacer **si se quema algo** y, al final, un recorrido por la **despensa** (las carpetas).

## Qué vas a servir

Al abrir el programa aparece un menú con tres botones. Cada botón abre un juego, y cada juego tiene un botón para volver al menú.

| Botón del menú | Juego | Qué haces | Carpeta |
|---|---|---|---|
| **Abrir App 1** | Crucigramas | Rellenas una cuadrícula con las pistas. Cada partida es un crucigrama nuevo que genera el motor `ingrid_core` (Rust). | `juegos/crucigramas/` |
| **Abrir App 2** | Escenas gemelas | Comparas dos escenas y haces clic en las diferencias antes de que se acabe el tiempo. | `juegos/diferencias/` |
| **Abrir App 3** | Sopa de letras | Arrastras el ratón (o el dedo) sobre las letras, en línea recta, para marcar las palabras de la lista. | `juegos/sopa-de-letras/` |

## Ingredientes

Antes de empezar necesitas tener esto en la computadora:

| Ingrediente | Para qué sirve | ¿Hay que instalarlo a mano? |
|---|---|---|
| **Terminal** con `bash`/`sh` y `curl` | Ejecutar los scripts y comprobar que el servidor responde | `curl` viene en macOS y en casi todo Linux |
| **Rust** (`cargo`) | Compilar el servidor y el motor de crucigramas | No: `instalar.sh` lo instala si falta |
| **Python 3.9 o más nuevo** | Solo para las pruebas automáticas | Sí, si no lo tienes (`python3 --version` te lo dice) |
| **Google Chrome** (o Chromium) | Abrir los juegos y ejecutar las pruebas | Chrome sí; si no hay, `instalar.sh` baja un Chromium para las pruebas |
| Conexión a internet | Solo durante la instalación (descarga Rust y paquetes) | — |

**Dónde se ha probado:** macOS (Apple Silicon), incluida una instalación desde cero en una carpeta limpia y con un `HOME` vacío. Linux debería funcionar igual, pero **no se ha probado**. En Windows usa WSL; tampoco se ha probado.

> Si solo quieres **jugar** y no correr las pruebas, no necesitas Python: usa `./instalar.sh --solo-juegos`.

## Preparación

Todos los comandos se escriben en la terminal, dentro de la carpeta del proyecto (la que contiene este `README.md`).

### Paso 1 — Conseguir los ingredientes: `./instalar.sh`

```sh
./instalar.sh
```

Este script parte de cero y hace, en orden:

1. **Revisa lo básico:** que existan `curl` y Python 3.9 o más nuevo.
2. **Rust:** si no tienes `cargo`, lo instala con `rustup` (perfil mínimo, sin preguntar). Si ya lo tienes, lo deja como está.
3. **Entorno de Python:** crea la carpeta `.venv/` e instala ahí `pytest` y `playwright` (lo que dice `pruebas/requirements.txt`). No toca el Python del sistema.
4. **Navegador para las pruebas:** si encuentra Google Chrome, no descarga nada. Si no, ejecuta `playwright install chromium`.
5. **Compila el servidor** en modo `release`. **Aquí se tarda más** (entre uno y tres minutos la primera vez, según la máquina); las siguientes veces es casi instantáneo.

Al terminar escribe «¡Todo instalado!» y te recuerda los comandos para jugar y probar. Puedes ejecutarlo todas las veces que quieras: lo que ya está hecho se salta.

Variante rápida, solo para jugar (sin Python ni pruebas):

```sh
./instalar.sh --solo-juegos
```

> Si Rust acaba de instalarse y tu terminal dice «cargo: command not found», abre una terminal nueva o ejecuta `. "$HOME/.cargo/env"`.

### Paso 2 — Servir los platos: `./iniciar.sh`

```sh
./iniciar.sh
```

Este es el único comando que necesitas para levantar **todo**. Hace esto:

1. Comprueba que `cargo` exista y que el puerto sea un número.
2. Compila el servidor si hace falta (si ya está compilado, no tarda).
3. Arranca el servidor en segundo plano.
4. **Espera a que responda de verdad** y solo entonces abre el navegador en `http://127.0.0.1:8080/`.
5. Se queda ejecutándose. Para apagar todo, pulsa **Ctrl+C**: el servidor se detiene solo, sin dejar procesos sueltos.

Opciones (variables de entorno que se ponen antes del comando):

| Quieres… | Escribe |
|---|---|
| Usar otro puerto | `PUERTO=9000 ./iniciar.sh` |
| Que **no** se abra el navegador | `SIN_NAVEGADOR=1 ./iniciar.sh` |
| Las dos cosas | `PUERTO=9000 SIN_NAVEGADOR=1 ./iniciar.sh` |

Si el puerto ya está ocupado, el script lo avisa y se detiene sin abrir nada.

### Paso 3 — Comer: jugar

Con el servidor en marcha, entra a `http://127.0.0.1:8080/` (o al puerto que hayas elegido). Verás el menú principal.

**App 1 — Crucigramas**
1. Pulsa **Abrir App 1**.
2. Elige una plantilla o «🎲 Al azar» y espera a que se genere la cuadrícula.
3. Haz clic en una casilla y escribe. Las flechas te mueven; la barra espaciadora cambia entre horizontal y vertical. También puedes pulsar una pista de la lista para ir a su primera casilla.
4. Para responder una palabra entera, escríbela en el cuadro de respuesta y pulsa «Poner respuesta».
5. Con «✔ Comprobar» se marcan las letras incorrectas; con «💡 Revelar letra» recibes ayuda; «↻ Borrar todo» reinicia y «🎲 Nuevo crucigrama» genera otro.
6. Vuelve con **🏠 Menú principal**.

**App 2 — Escenas gemelas**
1. Pulsa **Abrir App 2**.
2. La escena de la izquierda es la original y la de la derecha está modificada. Haz clic en cada diferencia, en cualquiera de los dos paneles.
3. Un clic equivocado resta 5 segundos y reinicia el combo. Tienes 3 ayudas por nivel (tecla `A` o `H`). `P` pausa. `Tab` cambia de panel y con las flechas y la barra espaciadora puedes apuntar y elegir sin ratón.
4. Si encuentras diferencias con menos de 6 segundos entre una y otra, el combo sube hasta ×8. Termina rápido, sin fallos y sin ayudas para ganar las 3 estrellas.
5. Vuelve con el botón «Menú principal» (en la pausa y en la pantalla de resultado).

**App 3 — Sopa de letras**
1. Pulsa **Abrir App 3**.
2. Arrastra el ratón o el dedo sobre las letras, en línea recta y en cualquier dirección, para marcar una palabra de la lista.
3. Cuando encuentras todas, aparece «¡SOPA RESUELTA!».
4. Vuelve con «🏠 Volver al menú principal» o con el botón «🏠 Menú principal».

## Probar que la receta salió bien

Las pruebas abren Chrome de verdad, arrancan su propio servidor en un puerto libre y juegan: recorren el menú, una partida completa de cada juego y el regreso al menú, y comprueban `ñ`, tildes y `ü` con **caña, café y pingüino**. Además, cada prueba falla si aparece un error en la consola del navegador.

```sh
.venv/bin/python -m pytest pruebas -v
```

Resultado esperado: **64 pruebas pasan** (unos 35 segundos).

### Cuánto del código se ejercita: `--cobertura`

```sh
.venv/bin/python -m pytest pruebas --cobertura
```

Imprime una tabla por archivo, con la columna «Sin cubrir», y escribe un informe HTML en `pruebas/cobertura/index.html` (las líneas que no se ejecutaron salen en rojo).

Detalles para no llevarse sorpresas:

- La opción se llama `--cobertura` y **no** `--cov`: `--cov` pertenece a `pytest-cov`, que mide Python, y aquí lo que se mide es JavaScript. Se mide con el perfilador de Chrome.
- Estado actual: **100 % de las líneas de JavaScript** de los tres juegos y del menú (4049 de 4049).
- Es cobertura **por líneas**, no por ramas.
- El código **Rust no tiene pruebas** propias; solo se ejercita indirectamente, porque el servidor y el motor generan los crucigramas durante las pruebas de interfaz.

Si prefieres no usar `.venv`, funciona igual con tu Python (`python3 -m pip install -r pruebas/requirements.txt` y `python3 -m pytest pruebas`), pero `instalar.sh` ya deja todo listo en `.venv`.

## Si algo sale mal

| Síntoma | Qué hacer |
|---|---|
| `cargo: command not found` | Ejecuta `./instalar.sh`, o abre una terminal nueva, o `. "$HOME/.cargo/env"`. |
| «El servidor no pudo arrancar. ¿Está ocupado el puerto…?» | Otra cosa usa ese puerto. Elige otro: `PUERTO=9000 ./iniciar.sh`. |
| El navegador no se abrió solo | Abre a mano la dirección que imprime el script. Con `SIN_NAVEGADOR=1` nunca se abre. |
| `instalar.sh` dice que falta Python | Instala Python 3.9 o más nuevo, o usa `./instalar.sh --solo-juegos` si solo quieres jugar. |
| En Debian/Ubuntu falla la creación de `.venv` | Instala el paquete que falta: `sudo apt install python3-venv`. |
| Las pruebas no encuentran Chrome | Instala Google Chrome, o ejecuta `.venv/bin/python -m playwright install chromium`. |
| La primera compilación parece colgada | No lo está: compilar en `release` con optimización tarda un par de minutos la primera vez. |

## La despensa (estructura de carpetas)

```
iniciar.sh         Levanta todo y abre el navegador
instalar.sh        Instala todo desde cero
Cargo.toml         Espacio de trabajo de Rust (motor + servidor)
launcher/
  servidor/        Servidor Rust (solo biblioteca estándar): archivos estáticos y API de crucigramas
  web/             Menú principal y tema visual compartido (tomado de Escenas gemelas)
juegos/
  crucigramas/     motor/ (ingrid_core, Rust) e interfaz/ (HTML, CSS, JS)
  diferencias/     juego/ (JavaScript con canvas)
  sopa-de-letras/  wordfind + jQuery local
idiomas/
  aplicar.js       Carga de textos (atributos data-i18n)
  es/              Textos en español del menú y de cada juego
datos/es/          Palabras, pistas y plantillas en español
pruebas/           Pruebas de interfaz (Playwright + pytest) y medidor de cobertura
.venv/             Entorno de Python (lo crea instalar.sh; no se sube a git)
target/            Compilación de Rust (se genera sola; no se sube a git)
```

El servidor atiende `/` (redirige al menú), las carpetas `launcher/web`, `juegos`, `idiomas` y `datos`, y dos rutas de API: `/api/plantillas` y `/api/crucigrama?plantilla=N`.

## Notas finales

- Los textos del menú y de cada juego están en `idiomas/es/`; las palabras, pistas y plantillas, en `datos/es/`.
- Los juegos de palabras admiten `ñ`, tildes y `ü`. En los crucigramas se puede escribir sin tilde (`cafe` vale para `café`, `pinguino` para `pingüino`), pero la `ñ` sí cuenta: `caña` no es `cana`. Al resolver se muestra la ortografía correcta.
- La refactorización general de cada juego queda para otra etapa: solo se cambió lo necesario para la integración y el idioma.
- Se dejó el Rust (motor y servidor) como estaba.
- Cambios de lógica hechos durante las pruebas, además de la traducción:
  - En Escenas gemelas, abrir el mapa desde la pausa y cerrarlo dejaba al jugador atrapado; ahora vuelve a la pausa (una línea en `juegos/diferencias/juego/src/main.js`).
  - Se eliminó código inalcanzable: la función `feasibleType` perdió un parámetro sin uso en `differences.js` y se quitó una rama muerta de `pintar()` en `crucigrama.js`.
- El historial de git de los tres repositorios originales está respaldado fuera del proyecto.
