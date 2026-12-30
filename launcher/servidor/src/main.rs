//! Punto de entrada único de la aplicación.
//!
//! Sirve el launcher y los tres juegos como archivos estáticos y expone la API
//! que genera crucigramas con `ingrid_core`. Solo usa la biblioteca estándar.
//!
//! Uso: `cargo run --release -p servidor` (variable opcional: `PUERTO`).

mod crucigrama;

use std::fs;
use std::io::{Read, Write};
use std::net::{TcpListener, TcpStream};
use std::path::{Path, PathBuf};
use std::sync::Arc;
use std::thread;
use std::time::{SystemTime, UNIX_EPOCH};

const CARPETAS_PUBLICAS: [&str; 4] = ["launcher/web", "juegos", "idiomas", "datos"];
const PAGINA_INICIAL: &str = "/launcher/web/";

fn main() {
    let raiz = Arc::new(buscar_raiz());
    let puerto = std::env::var("PUERTO").unwrap_or_else(|_| "8080".to_string());
    let direccion = format!("127.0.0.1:{puerto}");
    let escucha = match TcpListener::bind(&direccion) {
        Ok(escucha) => escucha,
        Err(error) => {
            eprintln!("No se pudo abrir {direccion}: {error}");
            std::process::exit(1);
        }
    };
    println!("Juegos en español listos en http://{direccion}/");
    println!("Pulsa Ctrl+C para detener el servidor.");
    for conexion in escucha.incoming().flatten() {
        let raiz = Arc::clone(&raiz);
        thread::spawn(move || atender(conexion, &raiz));
    }
}

/// La raíz del monorepo: el directorio actual si lo contiene, o el del código fuente.
fn buscar_raiz() -> PathBuf {
    let actual = std::env::current_dir().unwrap_or_default();
    if actual.join("launcher/web").is_dir() {
        return actual;
    }
    Path::new(env!("CARGO_MANIFEST_DIR")).join("../..")
}

fn atender(mut conexion: TcpStream, raiz: &Path) {
    let mut buffer = [0u8; 4096];
    let leidos = match conexion.read(&mut buffer) {
        Ok(n) if n > 0 => n,
        _ => return,
    };
    let peticion = String::from_utf8_lossy(&buffer[..leidos]);
    let mut primera = peticion.lines().next().unwrap_or("").split_whitespace();
    let (metodo, objetivo) = (primera.next().unwrap_or(""), primera.next().unwrap_or("/"));
    let solo_cabecera = metodo == "HEAD";
    if metodo != "GET" && !solo_cabecera {
        responder(&mut conexion, "405 Method Not Allowed", "text/plain; charset=utf-8", b"Metodo no permitido", false, &[]);
        return;
    }

    let (ruta, consulta) = objetivo.split_once('?').unwrap_or((objetivo, ""));
    let ruta = decodificar(ruta);

    if ruta == "/" {
        responder(&mut conexion, "302 Found", "text/plain; charset=utf-8", b"", solo_cabecera, &[("Location", PAGINA_INICIAL)]);
    } else if ruta == "/api/plantillas" {
        responder_json(&mut conexion, crucigrama::plantillas_json(raiz), solo_cabecera);
    } else if ruta == "/api/crucigrama" {
        let semilla = SystemTime::now().duration_since(UNIX_EPOCH).map_or(1, |d| d.as_nanos() as u64);
        let resultado = elegir_plantilla(raiz, consulta).and_then(|i| crucigrama::generar(raiz, i, semilla));
        responder_json(&mut conexion, resultado, solo_cabecera);
    } else {
        servir_archivo(&mut conexion, raiz, &ruta, solo_cabecera);
    }
}

fn elegir_plantilla(raiz: &Path, consulta: &str) -> Result<usize, crucigrama::ErrorCrucigrama> {
    let pedida = consulta
        .split('&')
        .filter_map(|par| par.split_once('='))
        .find(|(clave, _)| *clave == "plantilla")
        .and_then(|(_, valor)| valor.parse::<usize>().ok());
    match pedida {
        Some(indice) => Ok(indice),
        None => {
            let total = crucigrama::leer_plantillas(raiz)?.len().max(1);
            let reloj = SystemTime::now().duration_since(UNIX_EPOCH).map_or(0, |d| d.subsec_nanos());
            Ok(reloj as usize % total)
        }
    }
}

fn responder_json(conexion: &mut TcpStream, resultado: Result<String, crucigrama::ErrorCrucigrama>, solo_cabecera: bool) {
    match resultado {
        Ok(json) => responder(conexion, "200 OK", "application/json; charset=utf-8", json.as_bytes(), solo_cabecera, &[]),
        Err(error) => {
            let json = crucigrama::json_error(&error);
            responder(conexion, "500 Internal Server Error", "application/json; charset=utf-8", json.as_bytes(), solo_cabecera, &[]);
        }
    }
}

fn servir_archivo(conexion: &mut TcpStream, raiz: &Path, ruta: &str, solo_cabecera: bool) {
    let relativa = ruta.trim_start_matches('/');
    let segmentos_validos = relativa
        .split('/')
        .all(|s| s != ".." && s != "." && !s.contains('\\') && !s.contains('\0'));
    let publica = CARPETAS_PUBLICAS
        .iter()
        .any(|carpeta| relativa == *carpeta || relativa.starts_with(&format!("{carpeta}/")));
    if !segmentos_validos || !publica {
        responder(conexion, "404 Not Found", "text/plain; charset=utf-8", b"No encontrado", solo_cabecera, &[]);
        return;
    }

    let mut archivo = raiz.join(relativa);
    if archivo.is_dir() {
        if !ruta.ends_with('/') {
            let destino = format!("{ruta}/");
            responder(conexion, "301 Moved Permanently", "text/plain; charset=utf-8", b"", solo_cabecera, &[("Location", &destino)]);
            return;
        }
        archivo.push("index.html");
    }
    match fs::read(&archivo) {
        Ok(contenido) => responder(conexion, "200 OK", tipo_contenido(&archivo), &contenido, solo_cabecera, &[]),
        Err(_) => responder(conexion, "404 Not Found", "text/plain; charset=utf-8", b"No encontrado", solo_cabecera, &[]),
    }
}

fn tipo_contenido(archivo: &Path) -> &'static str {
    match archivo.extension().and_then(|e| e.to_str()).unwrap_or("") {
        "html" => "text/html; charset=utf-8",
        "css" => "text/css; charset=utf-8",
        "js" | "mjs" => "text/javascript; charset=utf-8",
        "json" => "application/json; charset=utf-8",
        "txt" | "tsv" | "dict" | "md" => "text/plain; charset=utf-8",
        "svg" => "image/svg+xml",
        "png" => "image/png",
        "jpg" | "jpeg" => "image/jpeg",
        "ico" => "image/x-icon",
        _ => "application/octet-stream",
    }
}

fn responder(
    conexion: &mut TcpStream,
    estado: &str,
    tipo: &str,
    cuerpo: &[u8],
    solo_cabecera: bool,
    extra: &[(&str, &str)],
) {
    let mut cabecera = format!(
        "HTTP/1.1 {estado}\r\nContent-Type: {tipo}\r\nContent-Length: {}\r\nCache-Control: no-cache\r\nConnection: close\r\n",
        cuerpo.len()
    );
    for (nombre, valor) in extra {
        cabecera.push_str(&format!("{nombre}: {valor}\r\n"));
    }
    cabecera.push_str("\r\n");
    let _ = conexion.write_all(cabecera.as_bytes());
    if !solo_cabecera {
        let _ = conexion.write_all(cuerpo);
    }
}

/// Decodifica `%XX` (UTF-8) en una ruta.
fn decodificar(texto: &str) -> String {
    let bytes = texto.as_bytes();
    let mut salida = Vec::with_capacity(bytes.len());
    let mut i = 0;
    while i < bytes.len() {
        if bytes[i] == b'%' && i + 2 < bytes.len() {
            let valor = std::str::from_utf8(&bytes[i + 1..i + 3])
                .ok()
                .and_then(|hex| u8::from_str_radix(hex, 16).ok());
            if let Some(valor) = valor {
                salida.push(valor);
                i += 3;
                continue;
            }
        }
        salida.push(bytes[i]);
        i += 1;
    }
    String::from_utf8_lossy(&salida).into_owned()
}
