"""Cobertura de JavaScript medida con Chrome (Playwright), acumulada en toda la suite.

La unidad es la línea: una línea cuenta como cubierta si se ejecutó algún carácter suyo que no sea
espacio. Los comentarios dentro de funciones nunca llamadas cuentan como no cubiertos, así que el
porcentaje es una estimación útil para ver qué archivos o funciones nunca se tocan.
"""
import html
from pathlib import Path
from urllib.parse import urlparse

CARPETAS = ("/juegos/", "/launcher/", "/idiomas/", "/datos/")


def _es_nuestro(url):
    ruta = urlparse(url).path
    return ruta.endswith(".js") and ruta.startswith(CARPETAS) and "/vendor/" not in ruta


def _unidades(texto):
    """Ancho en unidades UTF-16 de cada carácter (Chrome mide los desplazamientos así)."""
    return [2 if ord(c) > 0xFFFF else 1 for c in texto]


class Cobertura:
    def __init__(self):
        self.archivos = {}   # ruta -> {"fuente": str, "cubierto": bytearray}

    def agregar(self, entradas, raiz):
        """`entradas`: resultado de Profiler.takePreciseCoverage; `raiz`: carpeta que sirve el servidor."""
        for e in entradas:
            if not _es_nuestro(e["url"]):
                continue
            ruta = urlparse(e["url"]).path
            fuente = (Path(raiz) / ruta.lstrip("/")).read_text(encoding="utf-8")
            total = sum(_unidades(fuente))
            marcas = bytearray(total)
            for funcion in e["functions"]:
                for r in funcion["ranges"]:      # de fuera hacia dentro: el rango interior manda
                    marcas[r["startOffset"]:r["endOffset"]] = bytes([1 if r["count"] > 0 else 0]) * (
                        min(r["endOffset"], total) - r["startOffset"])
            previo = self.archivos.setdefault(ruta, {"fuente": fuente, "cubierto": bytearray(total)})
            if len(previo["cubierto"]) == total:
                previo["cubierto"] = bytearray(a | b for a, b in zip(previo["cubierto"], marcas))

    def lineas(self, ruta):
        """Devuelve [(número, texto, estado)] con estado True, False o None (línea sin código)."""
        datos = self.archivos[ruta]
        resultado, posicion = [], 0
        for n, linea in enumerate(datos["fuente"].split("\n"), 1):
            estado = None
            for caracter, ancho in zip(linea, _unidades(linea)):
                if not caracter.isspace():
                    estado = bool(estado) or bool(datos["cubierto"][posicion])
                posicion += ancho
            posicion += 1                         # el salto de línea
            resultado.append((n, linea, estado))
        return resultado

    def resumen(self):
        filas = []
        for ruta in sorted(self.archivos):
            lineas = [estado for _, _, estado in self.lineas(ruta) if estado is not None]
            filas.append((ruta, sum(lineas), len(lineas)))
        return filas

    def sin_cubrir(self, ruta):
        """Líneas sin cubrir agrupadas en rangos, por ejemplo «10-14, 20»."""
        faltan = [n for n, _, estado in self.lineas(ruta) if estado is False]
        rangos, i = [], 0
        while i < len(faltan):
            j = i
            while j + 1 < len(faltan) and faltan[j + 1] == faltan[j] + 1:
                j += 1
            rangos.append(str(faltan[i]) if i == j else f"{faltan[i]}-{faltan[j]}")
            i = j + 1
        return ", ".join(rangos)

    def tabla(self):
        filas = self.resumen()
        ancho = max((len(r) for r, _, _ in filas), default=10)
        salida = [f"{'Archivo'.ljust(ancho)}  Líneas  Cubiertas  Cobertura  Sin cubrir"]
        for ruta, cubiertas, total in filas:
            salida.append(f"{ruta.ljust(ancho)}  {total:6d}  {cubiertas:9d}  {100 * cubiertas / max(total, 1):8.1f}%  "
                          f"{self.sin_cubrir(ruta)}")
        c, t = sum(f[1] for f in filas), sum(f[2] for f in filas)
        salida.append(f"{'TOTAL'.ljust(ancho)}  {t:6d}  {c:9d}  {100 * c / max(t, 1):8.1f}%")
        return "\n".join(salida)

    def escribir_html(self, carpeta):
        carpeta = Path(carpeta)
        carpeta.mkdir(parents=True, exist_ok=True)
        cuerpo = ["<h1>Cobertura de JavaScript</h1>", "<table><tr><th>Archivo</th><th>Cobertura</th></tr>"]
        detalles = []
        for ruta, cubiertas, total in self.resumen():
            pct = 100 * cubiertas / max(total, 1)
            ancla = html.escape(ruta)
            cuerpo.append(f'<tr><td><a href="#{ancla}">{ancla}</a></td><td>{pct:.1f}% ({cubiertas}/{total})</td></tr>')
            filas = []
            for n, texto, estado in self.lineas(ruta):
                clase = "" if estado is None else ("ok" if estado else "no")
                filas.append(f'<tr class="{clase}"><td>{n}</td><td><pre>{html.escape(texto)}</pre></td></tr>')
            detalles.append(f'<h2 id="{ancla}">{ancla} — {pct:.1f}%</h2><table class="src">{"".join(filas)}</table>')
        cuerpo.append("</table>")
        (carpeta / "index.html").write_text(
            '<!DOCTYPE html><html lang="es"><meta charset="utf-8"><title>Cobertura</title>'
            "<style>body{font:14px sans-serif;margin:20px}table{border-collapse:collapse}td,th{padding:2px 8px;text-align:left}"
            "pre{margin:0}.src td:first-child{color:#888;text-align:right}.ok{background:#e6f7e6}.no{background:#fde0e0}</style>"
            + "".join(cuerpo) + "".join(detalles), encoding="utf-8")
