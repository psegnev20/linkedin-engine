"""
Extracción de texto plano a partir de formatos que no son texto (Bloque 1 de la
segunda tanda, 13 de septiembre de 2026).

La regla que este módulo sostiene: el origen de una fuente no cambia nada del
proceso. Un PDF, un DOCX o un artículo enlazado acaban siendo la misma columna
`fuente.contenido` que una nota pegada a mano. Aquí solo se convierte a texto;
el mínimo de 300 palabras se aplica después, en main.py, sobre el texto ya
limpio, nunca sobre el binario.

Librerías, elegidas el 13 de septiembre de 2026 (el porqué está en
docs/decisiones.md §5):
    - PDF   -> pypdf. Puro Python, extracción de texto corrido suficiente para
               prosa. pdfplumber se descartó: su ventaja son las tablas.
    - DOCX  -> python-docx. Párrafos y celdas de tabla, en orden de documento.
    - URL   -> trafilatura. Extractor de contenido principal con caída a
               readability y jusText si el resultado es corto.

Cada función devuelve texto plano ya normalizado (saltos de línea dobles entre
párrafos) o lanza ErrorExtraccion con un mensaje que se puede enseñar tal cual.
"""

import io
import re
from pathlib import Path
from urllib.parse import urlparse

EXTENSIONES_TEXTO = (".md", ".markdown", ".txt")
EXTENSIONES_BINARIAS = (".pdf", ".docx")
EXTENSIONES_ADMITIDAS = EXTENSIONES_TEXTO + EXTENSIONES_BINARIAS

MAX_BYTES_SUBIDA = 25 * 1024 * 1024
MAX_BYTES_URL = 10 * 1024 * 1024
TIMEOUT_URL_S = 20


class ErrorExtraccion(Exception):
    pass


# ---------------------------------------------------------------------------
# Limpieza común
# ---------------------------------------------------------------------------
def limpiar(texto: str) -> str:
    """
    Normaliza lo que los extractores devuelven con formato raro: guiones de
    corte de línea, espacios múltiples, saltos sueltos dentro de un párrafo.
    Se aplica ANTES de contar palabras, que es la razón de que exista.
    """
    if not texto:
        return ""
    t = texto.replace("\r\n", "\n").replace("\r", "\n")
    t = t.replace("­", "")  # guion suave
    t = re.sub(r"(\w)-\n(\w)", r"\1\2", t)  # palabra cortada al final de línea
    t = re.sub(r"[ \t\f\v]+", " ", t)
    t = re.sub(r" *\n *", "\n", t)
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()


# ---------------------------------------------------------------------------
# PDF
# ---------------------------------------------------------------------------
def extraer_pdf(datos: bytes) -> str:
    try:
        from pypdf import PdfReader
    except ImportError:
        raise ErrorExtraccion("Falta pypdf. Instala requirements.txt.")

    try:
        lector = PdfReader(io.BytesIO(datos))
        if lector.is_encrypted:
            try:
                lector.decrypt("")
            except Exception:
                raise ErrorExtraccion("El PDF está cifrado con contraseña.")
        paginas = [p.extract_text() or "" for p in lector.pages]
    except ErrorExtraccion:
        raise
    except Exception as e:
        raise ErrorExtraccion(f"No se pudo leer el PDF: {e}")

    texto = limpiar("\n\n".join(paginas))
    if not texto:
        raise ErrorExtraccion(
            "El PDF no contiene texto extraíble. Si es un escaneo, necesita OCR antes de subirlo."
        )
    return texto


# ---------------------------------------------------------------------------
# DOCX
# ---------------------------------------------------------------------------
def extraer_docx(datos: bytes) -> str:
    try:
        import docx
        from docx.table import Table
        from docx.text.paragraph import Paragraph
    except ImportError:
        raise ErrorExtraccion("Falta python-docx. Instala requirements.txt.")

    try:
        documento = docx.Document(io.BytesIO(datos))
    except Exception as e:
        raise ErrorExtraccion(f"No se pudo leer el DOCX: {e}")

    # Párrafos y tablas en el orden del documento, no párrafos primero y tablas
    # después: el orden importa cuando el texto se va a resumir.
    bloques = []
    for hijo in documento.element.body.iterchildren():
        etiqueta = hijo.tag.rsplit("}", 1)[-1]
        if etiqueta == "p":
            bloques.append(Paragraph(hijo, documento).text)
        elif etiqueta == "tbl":
            for fila in Table(hijo, documento).rows:
                celdas = [c.text.strip() for c in fila.cells]
                bloques.append(" | ".join(c for c in celdas if c))

    texto = limpiar("\n\n".join(b for b in bloques if b and b.strip()))
    if not texto:
        raise ErrorExtraccion("El DOCX no contiene texto.")
    return texto


# ---------------------------------------------------------------------------
# Archivo subido: despacho por extensión
# ---------------------------------------------------------------------------
def extraer_archivo(nombre: str, datos: bytes) -> str:
    ext = Path(nombre or "").suffix.lower()
    if ext not in EXTENSIONES_ADMITIDAS:
        raise ErrorExtraccion(
            "Formato no admitido. Vale " + ", ".join(EXTENSIONES_ADMITIDAS) + "."
        )
    if len(datos) > MAX_BYTES_SUBIDA:
        raise ErrorExtraccion(f"Archivo de más de {MAX_BYTES_SUBIDA // (1024 * 1024)} MB.")
    if ext == ".pdf":
        return extraer_pdf(datos)
    if ext == ".docx":
        return extraer_docx(datos)
    return datos.decode("utf-8", errors="replace")


# ---------------------------------------------------------------------------
# URL
# ---------------------------------------------------------------------------
def validar_url(url: str) -> str:
    url = (url or "").strip()
    partes = urlparse(url)
    if partes.scheme not in ("http", "https") or not partes.netloc:
        raise ErrorExtraccion("La URL tiene que empezar por http:// o https://.")
    return url


def descargar(url: str) -> str:
    """Descarga el HTML. Separada de la extracción para poder probarla sin red."""
    import httpx

    try:
        with httpx.Client(follow_redirects=True, timeout=TIMEOUT_URL_S) as cliente:
            respuesta = cliente.get(
                url,
                headers={
                    "User-Agent": "Mozilla/5.0 (compatible; linkedin-engine/1.1; lector local)",
                    "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
                },
            )
    except httpx.HTTPError as e:
        raise ErrorExtraccion(f"No se pudo descargar la URL: {e}")

    if respuesta.status_code >= 400:
        raise ErrorExtraccion(f"La URL devolvió HTTP {respuesta.status_code}.")
    if len(respuesta.content) > MAX_BYTES_URL:
        raise ErrorExtraccion("La página pesa más de 10 MB. No parece un artículo.")
    tipo = respuesta.headers.get("content-type", "")
    if "pdf" in tipo:
        raise ErrorExtraccion("La URL apunta a un PDF. Descárgalo y súbelo como archivo.")
    return respuesta.text


def extraer_html(html: str, url: str | None = None) -> dict:
    """
    Devuelve {"texto", "titulo", "autor", "fecha"} a partir de HTML ya descargado.
    trafilatura extrae el contenido principal y descarta navegación, comentarios
    y pies. Si la página no tiene artículo reconocible, lo dice.
    """
    try:
        import trafilatura
    except ImportError:
        raise ErrorExtraccion("Falta trafilatura. Instala requirements.txt.")

    texto = trafilatura.extract(
        html,
        url=url,
        output_format="txt",
        include_comments=False,
        include_tables=True,
        favor_recall=True,
    )
    try:
        meta = trafilatura.extract_metadata(html, default_url=url)
    except Exception:
        meta = None

    texto = limpiar(texto or "")
    if not texto:
        raise ErrorExtraccion(
            "No se encontró contenido de artículo en esa página. "
            "Si es una newsletter con muro de acceso, copia el texto y pégalo directamente."
        )
    return {
        "texto": texto,
        "titulo": (getattr(meta, "title", None) or "").strip() or None,
        "autor": (getattr(meta, "author", None) or "").strip() or None,
        "fecha": (getattr(meta, "date", None) or "").strip() or None,
    }


def extraer_url(url: str) -> dict:
    url = validar_url(url)
    return extraer_html(descargar(url), url)
