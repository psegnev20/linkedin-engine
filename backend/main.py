"""
API del sistema. Bloques 2, 3, 4 y 6 del desglose de tareas.

Arranque:
    uvicorn backend.main:app --reload --port 8000
    -> http://127.0.0.1:8000

El frontend se sirve desde esta misma aplicación como estático. Así no hay dos
servidores ni configuración de CORS: el sistema es una sola cosa que se arranca
con un comando.
"""

import re
from pathlib import Path

import frontmatter
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend import (
    auditor,
    claude_runner,
    config,
    database,
    extractores,
    prompt_builder,
    vault_reader,
)
from backend.models import (
    FuenteDesdeUrl,
    FuenteEntrada,
    PeticionGenerar,
    PeticionPrompt,
    RutasAccesibles,
)

RAIZ = Path(__file__).resolve().parent.parent
FRONTEND = RAIZ / "frontend"

app = FastAPI(title="linkedin-engine", version="1.0")


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def contar_palabras(texto: str) -> int:
    return len(re.findall(r"[\wÁÉÍÓÚÜÑáéíóúüñ']+", texto or ""))


def validar_minimo(contenido: str) -> None:
    minimo = config.cargar()["ingesta"]["min_palabras"]
    n = contar_palabras(contenido)
    if n < minimo:
        raise HTTPException(
            status_code=422,
            detail=(
                f"La fuente tiene {n} palabras y el mínimo de ingesta son {minimo}. "
                f"Faltan {minimo - n}. Amplía el documento antes de subirlo."
            ),
        )


def obtener_fuente(fuente_id: int) -> dict:
    f = database.fila("SELECT * FROM fuente WHERE id = ?", (fuente_id,))
    if not f:
        raise HTTPException(404, f"No existe la fuente {fuente_id}.")
    return f


def resumen(contenido: str, n: int = 220) -> str:
    limpio = " ".join(contenido.split())
    return limpio if len(limpio) <= n else limpio[:n].rsplit(" ", 1)[0] + "..."


# ---------------------------------------------------------------------------
# Configuración
# ---------------------------------------------------------------------------
@app.get("/api/config")
def leer_config():
    cfg = config.cargar()
    return {
        "modo_demo": cfg["modo_demo"],
        "cli_disponible": claude_runner.cli_disponible(),
        "vault_configurado": bool(cfg["vault_root"]),
        "post": cfg["post"],
        "ingesta": cfg["ingesta"],
        "limites_lectura": cfg["limites_lectura"],
        "rutas_accesibles": cfg["rutas_accesibles"],
    }


@app.get("/api/config/fuentes-accesibles")
def leer_rutas():
    """Lista de rutas del vault autorizadas, más lo que hay detrás de cada una."""
    cfg = config.cargar()
    rutas = cfg["rutas_accesibles"]
    detalle = []
    raiz = Path(cfg["vault_root"]).expanduser() if cfg["vault_root"] else None
    for r in rutas:
        entrada = {"ruta": r, "existe": False, "tipo": None, "archivos": []}
        if raiz:
            destino = (raiz / r.lstrip("/")).expanduser()
            entrada["existe"] = destino.exists()
            if destino.is_dir():
                entrada["tipo"] = "directorio"
                entrada["archivos"] = sorted(p.name for p in destino.glob("*.md"))
            elif destino.is_file():
                entrada["tipo"] = "archivo"
        detalle.append(entrada)
    return {"rutas": rutas, "detalle": detalle, "vault_configurado": bool(cfg["vault_root"])}


@app.post("/api/config/fuentes-accesibles")
def guardar_rutas(datos: RutasAccesibles):
    limpias = [r.strip() for r in datos.rutas if r.strip()]
    config.guardar_rutas_accesibles(limpias)
    return {"rutas": limpias}


# ---------------------------------------------------------------------------
# Bloque 2 — CRUD de fuente
# ---------------------------------------------------------------------------
@app.get("/api/fuentes")
def listar_fuentes(estado: str = "disponible"):
    if estado == "todas":
        filas = database.filas("SELECT * FROM fuente ORDER BY creado_en DESC")
    else:
        filas = database.filas(
            "SELECT * FROM fuente WHERE estado = ? ORDER BY creado_en DESC", (estado,)
        )
    for f in filas:
        f["resumen"] = resumen(f["contenido"])
        f["palabras"] = contar_palabras(f["contenido"])
    return filas


@app.get("/api/fuentes/{fuente_id}")
def leer_fuente(fuente_id: int):
    f = obtener_fuente(fuente_id)
    f["palabras"] = contar_palabras(f["contenido"])
    return f


@app.post("/api/fuentes", status_code=201)
def crear_fuente(datos: FuenteEntrada):
    validar_minimo(datos.contenido)
    nuevo_id = database.ejecutar(
        """INSERT INTO fuente
           (categoria, titulo, contenido, idioma, origen_tipo, origen_ref, tags)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (
            datos.categoria,
            datos.titulo.strip(),
            datos.contenido,
            datos.idioma,
            datos.origen_tipo,
            datos.origen_ref,
            datos.tags,
        ),
    )
    return leer_fuente(nuevo_id)


@app.post("/api/fuentes/upload", status_code=201)
async def subir_fuente(
    archivo: UploadFile = File(...),
    categoria: str = Form(...),
    idioma: str = Form("es"),
    titulo: str = Form(""),
    tags: str = Form(""),
):
    """
    Sube el documento eje del Paso 1. Acepta .md, .markdown, .txt, .pdf y .docx.

    Nota deliberada: subir un archivo NO consulta el vault. La lectura del vault
    ocurre solo al generar el draft (§2.1, aclaración sobre el Paso 2). Da igual
    de dónde venga el documento: una nota del vault, un email, un informe, un
    artículo. Todo acaba en la misma columna `contenido`.
    """
    nombre = archivo.filename or ""
    ext = Path(nombre).suffix.lower()
    if ext not in extractores.EXTENSIONES_ADMITIDAS:
        raise HTTPException(
            415, "Formato no admitido. Vale " + ", ".join(extractores.EXTENSIONES_ADMITIDAS) + "."
        )

    try:
        crudo = extractores.extraer_archivo(nombre, await archivo.read())
    except extractores.ErrorExtraccion as e:
        raise HTTPException(422, str(e))

    meta: dict = {}
    if ext in extractores.EXTENSIONES_TEXTO:
        try:
            nota = frontmatter.loads(crudo)
            cuerpo, meta = nota.content.strip(), nota.metadata
        except Exception:
            cuerpo = crudo.strip()
    else:
        cuerpo = crudo.strip()

    if not titulo.strip():
        encabezado = re.search(r"^#\s+(.+)$", cuerpo, flags=re.MULTILINE)
        titulo = str(meta.get("titulo") or meta.get("title") or "") or (
            encabezado.group(1).strip() if encabezado else Path(nombre).stem
        )

    # El mínimo se mide sobre el texto ya extraído y limpio, nunca sobre el
    # binario: un PDF con mucho formato cuenta palabras raras antes de limpiar.
    validar_minimo(cuerpo)

    nuevo_id = database.ejecutar(
        """INSERT INTO fuente
           (categoria, titulo, contenido, idioma, origen_tipo, origen_ref, tags)
           VALUES (?, ?, ?, ?, 'upload', ?, ?)""",
        (categoria, titulo.strip(), cuerpo, idioma, nombre, tags or None),
    )
    return leer_fuente(nuevo_id)


@app.post("/api/fuentes/url", status_code=201)
def crear_fuente_desde_url(datos: FuenteDesdeUrl):
    """
    Ingesta por enlace: descarga la página, extrae el contenido principal con
    trafilatura y lo guarda como fuente con origen_tipo 'url'. Mismo mínimo de
    300 palabras y mismo flujo que cualquier otra fuente. No toca el vault.
    """
    try:
        url = extractores.validar_url(datos.url)
        articulo = extractores.extraer_url(url)
    except extractores.ErrorExtraccion as e:
        raise HTTPException(422, str(e))

    validar_minimo(articulo["texto"])

    titulo = datos.titulo.strip() or articulo["titulo"] or url
    nuevo_id = database.ejecutar(
        """INSERT INTO fuente
           (categoria, titulo, contenido, idioma, origen_tipo, origen_ref, tags)
           VALUES (?, ?, ?, ?, 'url', ?, ?)""",
        (datos.categoria, titulo, articulo["texto"], datos.idioma, url, datos.tags or None),
    )
    fuente = leer_fuente(nuevo_id)
    fuente["extraccion"] = {"autor": articulo["autor"], "fecha": articulo["fecha"]}
    return fuente


# ---------------------------------------------------------------------------
# Bloque 4 — prompt y generación
# ---------------------------------------------------------------------------
def _preparar(peticion) -> tuple[dict, list[dict], dict]:
    eje = obtener_fuente(peticion.fuente_eje_id)
    contexto = [obtener_fuente(i) for i in peticion.fuentes_contexto_ids]
    rutas = getattr(peticion, "rutas_vault", []) or []
    try:
        lectura = vault_reader.leer_fuentes_vault(rutas)
    except vault_reader.ErrorVault as e:
        # Sin vault configurado el sistema sigue funcionando con la fuente eje.
        # Lo declara en el informe en vez de fallar: es la misma regla
        # anti-alucinación que aplica al contenido del post.
        lectura = {
            "archivos": [],
            "omitidos": [{"ruta": r, "motivo": str(e)} for r in rutas] or [{"ruta": "-", "motivo": str(e)}],
            "chars_totales": 0,
            "truncado": False,
        }
    return eje, contexto, lectura


@app.post("/api/posts/preview-prompt")
def preview_prompt(peticion: PeticionPrompt):
    """Devuelve el prompt para mostrarlo editable. No ejecuta nada."""
    eje, contexto, lectura = _preparar(peticion)
    prompt = prompt_builder.construir_prompt(
        eje, contexto, lectura, peticion.idioma, peticion.instruccion_extra
    )
    return {
        "prompt": prompt,
        "caracteres": len(prompt),
        "contexto_vault": {
            "archivos_leidos": [a["ruta"] for a in lectura["archivos"]],
            "omitidos": lectura["omitidos"],
            "chars": lectura["chars_totales"],
            "truncado": lectura["truncado"],
        },
    }


@app.post("/api/posts/generar", status_code=201)
def generar_post(peticion: PeticionGenerar):
    """
    Ejecuta el prompt que llega, tal cual, incluidas las ediciones manuales.

    Acción terminal del sistema: al completarse, las fuentes usadas pasan a
    `completada` y salen del dashboard. El sistema no vuelve a saber nada del
    post: la edición y la publicación ocurren fuera.
    """
    eje = obtener_fuente(peticion.fuente_eje_id)
    contexto = [obtener_fuente(i) for i in peticion.fuentes_contexto_ids]
    cfg = config.cargar()
    idioma = peticion.idioma or cfg["post"]["idioma_por_defecto"]

    try:
        resultado = claude_runner.generar(peticion.prompt)
    except claude_runner.ErrorClaude as e:
        raise HTTPException(502, str(e))

    post_id = database.ejecutar(
        """INSERT INTO post (idioma, prompt_usado, texto_borrador, voice_profile_version)
           VALUES (?, ?, ?, ?)""",
        (idioma, peticion.prompt, resultado["texto"], cfg["post"]["voice_profile_version"]),
    )

    with database.conexion() as con:
        con.execute(
            "INSERT INTO post_fuente (post_id, fuente_id, rol) VALUES (?, ?, 'eje_central')",
            (post_id, eje["id"]),
        )
        for c in contexto:
            con.execute(
                "INSERT OR IGNORE INTO post_fuente (post_id, fuente_id, rol) "
                "VALUES (?, ?, 'contexto_adicional')",
                (post_id, c["id"]),
            )
        # Solo el eje se marca completada. Una fuente de contexto sigue
        # disponible: puede ser el eje de otro post más adelante.
        con.execute("UPDATE fuente SET estado = 'completada' WHERE id = ?", (eje["id"],))

    return {
        "id": post_id,
        "texto_borrador": resultado["texto"],
        "modo": resultado["modo"],
        "meta": resultado["meta"],
        "auditoria": auditor.auditar(resultado["texto"], idioma),
    }


@app.post("/api/posts/{post_id}/auditar")
def auditar_post(post_id: int):
    p = database.fila("SELECT * FROM post WHERE id = ?", (post_id,))
    if not p:
        raise HTTPException(404, f"No existe el post {post_id}.")
    return auditor.auditar(p["texto_borrador"], p["idioma"])


# ---------------------------------------------------------------------------
# Bloque 6 — histórico
# ---------------------------------------------------------------------------
@app.get("/api/posts")
def listar_posts():
    posts = database.filas("SELECT * FROM post ORDER BY creado_en DESC, id DESC")
    if not posts:
        return []
    vinculos = database.filas(
        """SELECT pf.post_id, pf.rol, f.id, f.titulo, f.categoria, f.origen_tipo
           FROM post_fuente pf JOIN fuente f ON f.id = pf.fuente_id"""
    )
    por_post: dict[int, list[dict]] = {}
    for v in vinculos:
        por_post.setdefault(v["post_id"], []).append(v)
    for p in posts:
        p["fuentes"] = por_post.get(p["id"], [])
    return posts


# ---------------------------------------------------------------------------
# Frontend estático
# ---------------------------------------------------------------------------
@app.get("/")
def inicio():
    return FileResponse(FRONTEND / "index.html")


app.mount("/", StaticFiles(directory=FRONTEND, html=True), name="frontend")
