//! Generación de crucigramas en español con el motor `ingrid_core`.
//!
//! Los datos viven en `datos/es/crucigramas/`:
//! * `pistas.tsv`: una palabra y su pista por línea, separadas por tabulador.
//! * `plantillas.txt`: rejillas. Cada una empieza con una línea `@ Nombre` y
//!   sigue con filas de `.` (casilla libre) y `#` (bloque).

use ingrid_core::backtracking_search::find_fill;
use ingrid_core::grid_config::{generate_grid_config_from_template_string, Direction};
use ingrid_core::word_list::{
    normalize_word, WordList, WordListSourceConfig, WordListSourceConfigProvider,
};
use std::collections::{BTreeSet, HashMap};
use std::fs;
use std::path::Path;
use std::time::Duration;

const PUNTAJE_MINIMO: u16 = 50;
const TIEMPO_MAXIMO: Duration = Duration::from_secs(6);

pub struct Plantilla {
    pub nombre: String,
    pub filas: String,
}

pub enum ErrorCrucigrama {
    /// No se pudieron leer los datos en español.
    Datos,
    /// La plantilla pedida no existe.
    PlantillaInexistente,
    /// El motor no encontró un llenado válido a tiempo.
    SinSolucion,
}

impl ErrorCrucigrama {
    pub fn codigo(&self) -> &'static str {
        match self {
            ErrorCrucigrama::Datos => "datos",
            ErrorCrucigrama::PlantillaInexistente => "plantilla",
            ErrorCrucigrama::SinSolucion => "sin-solucion",
        }
    }
}

pub fn leer_plantillas(raiz: &Path) -> Result<Vec<Plantilla>, ErrorCrucigrama> {
    let texto = fs::read_to_string(raiz.join("datos/es/crucigramas/plantillas.txt"))
        .map_err(|_| ErrorCrucigrama::Datos)?;
    let mut plantillas: Vec<Plantilla> = Vec::new();
    for linea in texto.lines() {
        let linea = linea.trim();
        if let Some(nombre) = linea.strip_prefix('@') {
            plantillas.push(Plantilla {
                nombre: nombre.trim().to_string(),
                filas: String::new(),
            });
        } else if !linea.is_empty() {
            if let Some(ultima) = plantillas.last_mut() {
                ultima.filas.push_str(linea);
                ultima.filas.push('\n');
            }
        }
    }
    Ok(plantillas)
}

fn leer_pistas(raiz: &Path) -> Result<Vec<(String, String)>, ErrorCrucigrama> {
    let texto = fs::read_to_string(raiz.join("datos/es/crucigramas/pistas.tsv"))
        .map_err(|_| ErrorCrucigrama::Datos)?;
    Ok(texto
        .lines()
        .filter_map(|linea| {
            let (palabra, pista) = linea.split_once('\t')?;
            Some((palabra.trim().to_string(), pista.trim().to_string()))
        })
        .collect())
}

fn json_texto(texto: &str) -> String {
    let mut salida = String::from("\"");
    for c in texto.chars() {
        match c {
            '"' => salida.push_str("\\\""),
            '\\' => salida.push_str("\\\\"),
            '\n' => salida.push_str("\\n"),
            c if (c as u32) < 0x20 => salida.push_str(&format!("\\u{:04x}", c as u32)),
            c => salida.push(c),
        }
    }
    salida.push('"');
    salida
}

struct Entrada {
    numero: usize,
    fila: usize,
    columna: usize,
    longitud: usize,
    respuesta: String,
    pista: String,
}

impl Entrada {
    fn json(&self) -> String {
        format!(
            "{{\"numero\":{},\"fila\":{},\"columna\":{},\"longitud\":{},\"pista\":{},\"respuesta\":{}}}",
            self.numero,
            self.fila,
            self.columna,
            self.longitud,
            json_texto(&self.pista),
            json_texto(&self.respuesta)
        )
    }
}

/// Genera un crucigrama con la plantilla indicada y lo devuelve como JSON.
pub fn generar(raiz: &Path, indice: usize, semilla: u64) -> Result<String, ErrorCrucigrama> {
    let plantillas = leer_plantillas(raiz)?;
    let plantilla = plantillas
        .get(indice)
        .ok_or(ErrorCrucigrama::PlantillaInexistente)?;
    let pistas = leer_pistas(raiz)?;

    let pistas_por_palabra: HashMap<String, String> = pistas
        .iter()
        .map(|(palabra, pista)| (normalize_word(palabra, &None), pista.clone()))
        .collect();

    let filas: Vec<&str> = plantilla.filas.lines().collect();
    let alto = filas.len();
    let ancho = filas.first().map_or(0, |f| f.chars().count());
    if alto == 0 || ancho == 0 {
        return Err(ErrorCrucigrama::Datos);
    }

    // El motor es determinista: variamos los puntajes (todos >= mínimo) en cada petición
    // para que la misma plantilla produzca crucigramas distintos.
    let mut azar = semilla | 1;
    let mut siguiente = move || {
        azar ^= azar << 13;
        azar ^= azar >> 7;
        azar ^= azar << 17;
        azar
    };

    let lista = WordList::new(
        vec![WordListSourceConfig {
            id: "es".into(),
            enabled: true,
            provider: WordListSourceConfigProvider::Memory {
                words: pistas
                    .iter()
                    .map(|(palabra, _)| {
                        let puntaje = PUNTAJE_MINIMO + (siguiente() % 50) as u16;
                        (palabra.clone(), puntaje)
                    })
                    .collect(),
            },
            normalization: None,
        }],
        None,
        Some(ancho.max(alto)),
        None,
    );

    let configuracion =
        generate_grid_config_from_template_string(lista, &plantilla.filas, PUNTAJE_MINIMO);
    let referencia = configuracion.to_config_ref();
    let resultado = find_fill(&referencia, Some(TIEMPO_MAXIMO), None)
        .map_err(|_| ErrorCrucigrama::SinSolucion)?;

    // Numeración clásica: cada casilla donde empieza una palabra, en orden de lectura.
    let inicios: BTreeSet<(usize, usize)> = referencia
        .slot_configs
        .iter()
        .map(|slot| (slot.start_cell.1, slot.start_cell.0))
        .collect();
    let numeros: HashMap<(usize, usize), usize> = inicios
        .into_iter()
        .enumerate()
        .map(|(i, celda)| (celda, i + 1))
        .collect();

    let mut horizontales: Vec<Entrada> = Vec::new();
    let mut verticales: Vec<Entrada> = Vec::new();
    for eleccion in &resultado.choices {
        let slot = &referencia.slot_configs[eleccion.slot_id];
        let palabra = &referencia.word_list.words[slot.length][eleccion.word_id];
        let (columna, fila) = slot.start_cell;
        let entrada = Entrada {
            numero: numeros[&(fila, columna)],
            fila,
            columna,
            longitud: slot.length,
            respuesta: palabra.normalized_string.clone(),
            pista: pistas_por_palabra
                .get(&palabra.normalized_string)
                .cloned()
                .unwrap_or_default(),
        };
        match slot.direction {
            Direction::Across => horizontales.push(entrada),
            Direction::Down => verticales.push(entrada),
        }
    }
    horizontales.sort_by_key(|e| e.numero);
    verticales.sort_by_key(|e| e.numero);

    let lista_json = |entradas: &[Entrada]| {
        entradas
            .iter()
            .map(Entrada::json)
            .collect::<Vec<_>>()
            .join(",")
    };
    let bloques = filas
        .iter()
        .map(|fila| json_texto(&fila.replace(|c| c != '#', ".")))
        .collect::<Vec<_>>()
        .join(",");

    Ok(format!(
        "{{\"nombre\":{},\"ancho\":{},\"alto\":{},\"bloques\":[{}],\"horizontales\":[{}],\"verticales\":[{}]}}",
        json_texto(&plantilla.nombre),
        ancho,
        alto,
        bloques,
        lista_json(&horizontales),
        lista_json(&verticales)
    ))
}

/// Lista de plantillas disponibles como JSON.
pub fn plantillas_json(raiz: &Path) -> Result<String, ErrorCrucigrama> {
    let nombres = leer_plantillas(raiz)?
        .iter()
        .map(|p| json_texto(&p.nombre))
        .collect::<Vec<_>>()
        .join(",");
    Ok(format!("[{nombres}]"))
}

pub fn json_error(error: &ErrorCrucigrama) -> String {
    format!("{{\"error\":{}}}", json_texto(error.codigo()))
}
