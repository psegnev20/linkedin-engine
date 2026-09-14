"""
Prueba de humo del flujo completo, en modo demo y contra una base de datos
temporal. No toca el vault ni invoca Claude Code.

    python tests/test_flujo.py
"""

import json
import os
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))


def preparar_entorno() -> Path:
    tmp = Path(tempfile.mkdtemp())
    db = tmp / "test.db"

    # Vault falso con dos notas, para probar la lectura acotada.
    vault = tmp / "vault"
    (vault / "200_CALENDAR" / "cycles").mkdir(parents=True)
    (vault / "200_CALENDAR" / "cycles" / "ciclo.md").write_text(
        "---\ntitulo: Ciclo de prueba\n---\n\nChecklist de W3\n- [x] Modelo DCF cerrado\n",
        encoding="utf-8",
    )
    (vault / "nota_suelta.md").write_text("# Nota suelta\n\nTexto de contexto.\n", encoding="utf-8")

    cfg = json.loads((RAIZ / "config.example.json").read_text(encoding="utf-8"))
    cfg["vault_root"] = str(vault)
    cfg["rutas_accesibles"] = ["200_CALENDAR/cycles", "nota_suelta.md"]
    cfg["db_path"] = str(db)
    cfg["modo_demo"] = True

    # config.json real se respeta: se hace copia de seguridad y se restaura.
    destino = RAIZ / "config.json"
    if destino.exists():
        os.rename(destino, RAIZ / "config.json.bak")
    destino.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")
    return db


PARRAFO = (
    "The deliverable for week three was a discounted cash flow model on three companies "
    "of the S&P 500, compared against the market price of 21 August 2026. The point was not "
    "to hit the price but to see where the model breaks depending on the business. "
)


def texto_largo(n_parrafos: int = 8) -> str:
    """Texto de prueba por encima de las 300 palabras, sin nada del vault."""
    return "\n\n".join(f"Paragraph {i + 1}. {PARRAFO}" for i in range(n_parrafos))


def pdf_de_prueba(texto: str) -> bytes:
    """
    PDF mínimo escrito a mano, una línea de texto por operador Tj. No hace falta
    ninguna librería de escritura: pypdf solo tiene que poder leerlo.
    """
    lineas = []
    for parrafo in texto.split("\n\n"):
        palabras = parrafo.split()
        for i in range(0, len(palabras), 12):
            lineas.append(" ".join(palabras[i : i + 12]))
        lineas.append("")
    contenido = ["BT", "/F1 10 Tf", "40 800 Td", "12 TL"]
    for linea in lineas:
        escapada = linea.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        contenido.append(f"({escapada}) Tj T*")
    contenido.append("ET")
    flujo = "\n".join(contenido).encode("latin-1")

    objetos = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(flujo)).encode() + b" >>\nstream\n" + flujo + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    salida = bytearray(b"%PDF-1.4\n")
    posiciones = []
    for i, obj in enumerate(objetos, start=1):
        posiciones.append(len(salida))
        salida += f"{i} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref = len(salida)
    salida += f"xref\n0 {len(objetos) + 1}\n0000000000 65535 f \n".encode()
    for p in posiciones:
        salida += f"{p:010d} 00000 n \n".encode()
    salida += f"trailer\n<< /Size {len(objetos) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return bytes(salida)


def docx_de_prueba(texto: str) -> bytes:
    import io

    import docx

    documento = docx.Document()
    documento.add_heading("Informe de prueba DOCX", level=1)
    for parrafo in texto.split("\n\n"):
        documento.add_paragraph(parrafo)
    tabla = documento.add_table(rows=1, cols=2)
    tabla.rows[0].cells[0].text = "celda uno"
    tabla.rows[0].cells[1].text = "celda dos"
    buffer = io.BytesIO()
    documento.save(buffer)
    return buffer.getvalue()


HTML_DE_PRUEBA = f"""<!doctype html><html><head><title>Artículo de prueba</title>
<meta name="author" content="Autora de prueba"></head><body>
<nav><a href="/">Inicio</a> <a href="/about">Sobre</a></nav>
<article><h1>Artículo de prueba</h1>
{"".join(f"<p>{p}</p>" for p in texto_largo(8).split(chr(10) * 2))}
</article>
<footer>Pie de página con enlaces que no interesan.</footer></body></html>"""


def restaurar() -> None:
    destino = RAIZ / "config.json"
    respaldo = RAIZ / "config.json.bak"
    if respaldo.exists():
        destino.unlink(missing_ok=True)
        os.rename(respaldo, destino)


def main() -> None:
    db = preparar_entorno()
    try:
        import sqlite3

        con = sqlite3.connect(db)
        con.executescript((RAIZ / "db" / "schema.sql").read_text(encoding="utf-8"))
        con.close()

        from fastapi.testclient import TestClient

        from backend.main import app
        from db.datos_ejemplo import FUENTES_EJEMPLO

        cli = TestClient(app)

        # 1. Configuración legible
        cfg = cli.get("/api/config").json()
        assert cfg["modo_demo"] is True, cfg
        print("[ok] /api/config")

        # 2. Rechazo por debajo del mínimo de 300 palabras
        corto = {
            "categoria": "idea",
            "titulo": "Demasiado corta",
            "contenido": "palabra " * 50,
            "idioma": "es",
        }
        r = cli.post("/api/fuentes", json=corto)
        assert r.status_code == 422, r.status_code
        assert "300" in r.json()["detail"]
        print("[ok] validación de 300 palabras rechaza lo corto")

        # 3. Alta de las tres fuentes de ejemplo
        ids = []
        for f in FUENTES_EJEMPLO:
            r = cli.post("/api/fuentes", json=f)
            assert r.status_code == 201, r.text
            ids.append(r.json()["id"])
        print(f"[ok] {len(ids)} fuentes creadas")

        disponibles = cli.get("/api/fuentes").json()
        assert len(disponibles) == 3

        # 3.1 Subida de formatos que no son texto: PDF y DOCX. Ninguno tiene que
        #     ver con el vault. El mínimo de 300 palabras se mide tras extraer.
        r = cli.post(
            "/api/fuentes/upload",
            files={"archivo": ("informe.pdf", pdf_de_prueba(texto_largo()), "application/pdf")},
            data={"categoria": "general", "idioma": "en"},
        )
        assert r.status_code == 201, r.text
        pdf_id = r.json()["id"]
        assert r.json()["origen_tipo"] == "upload"
        assert r.json()["palabras"] >= 300, r.json()["palabras"]
        assert "week three" in r.json()["contenido"]
        print(f"[ok] PDF subido y extraído, {r.json()['palabras']} palabras")

        r = cli.post(
            "/api/fuentes/upload",
            files={"archivo": ("informe.docx", docx_de_prueba(texto_largo()), "application/octet-stream")},
            data={"categoria": "deliverable", "idioma": "en", "titulo": "Informe DOCX"},
        )
        assert r.status_code == 201, r.text
        docx_id = r.json()["id"]
        assert "celda uno | celda dos" in r.json()["contenido"], "las tablas del DOCX deben entrar"
        print(f"[ok] DOCX subido y extraído, {r.json()['palabras']} palabras")

        # 3.2 Un PDF corto se rechaza por el mínimo, medido sobre el texto extraído
        r = cli.post(
            "/api/fuentes/upload",
            files={"archivo": ("corto.pdf", pdf_de_prueba(texto_largo(1)), "application/pdf")},
            data={"categoria": "general", "idioma": "en"},
        )
        assert r.status_code == 422, r.text
        assert "300" in r.json()["detail"]
        print("[ok] PDF corto rechazado por el mínimo de palabras")

        # 3.3 Formato no admitido
        r = cli.post(
            "/api/fuentes/upload",
            files={"archivo": ("hoja.xlsx", b"nada", "application/octet-stream")},
            data={"categoria": "general"},
        )
        assert r.status_code == 415, r.text
        print("[ok] formato no admitido rechazado con 415")

        # 3.4 Ingesta por URL, sin red: se sustituye la descarga por HTML local
        from backend import extractores

        descargar_original = extractores.descargar
        extractores.descargar = lambda url: HTML_DE_PRUEBA
        try:
            r = cli.post(
                "/api/fuentes/url",
                json={"url": "https://ejemplo.test/articulo", "categoria": "tesis_noticia", "idioma": "en"},
            )
        finally:
            extractores.descargar = descargar_original
        assert r.status_code == 201, r.text
        url_id = r.json()["id"]
        assert r.json()["origen_tipo"] == "url"
        assert r.json()["origen_ref"] == "https://ejemplo.test/articulo"
        assert r.json()["titulo"] == "Artículo de prueba", r.json()["titulo"]
        assert "Pie de página" not in r.json()["contenido"], "el pie no es contenido principal"
        print(f"[ok] URL ingerida vía trafilatura, {r.json()['palabras']} palabras")

        r = cli.post("/api/fuentes/url", json={"url": "ftp://nada", "categoria": "idea"})
        assert r.status_code == 422, r.text
        print("[ok] URL sin http rechazada")

        # 3.5 Flujo completo hasta generar a partir del PDF, sin vault
        r = cli.post("/api/posts/preview-prompt", json={"fuente_eje_id": pdf_id, "idioma": "en"})
        assert r.status_code == 200, r.text
        assert "origen=upload" in r.json()["prompt"]
        r = cli.post(
            "/api/posts/generar",
            json={"prompt": r.json()["prompt"], "fuente_eje_id": pdf_id, "idioma": "en"},
        )
        assert r.status_code == 201, r.text
        assert r.json()["modo"] == "demo"
        print("[ok] borrador demo generado a partir del PDF, sin tocar el vault")

        # Las fuentes de formatos nuevos no interfieren con el resto de la prueba.
        disponibles = cli.get("/api/fuentes").json()
        assert pdf_id not in [f["id"] for f in disponibles]
        assert {docx_id, url_id} <= {f["id"] for f in disponibles}

        # 4. Lectura acotada del vault + prompt
        r = cli.post(
            "/api/posts/preview-prompt",
            json={
                "fuente_eje_id": ids[0],
                "fuentes_contexto_ids": [ids[1]],
                "rutas_vault": ["200_CALENDAR/cycles", "nota_suelta.md", "ruta/que/no/existe.md"],
                "idioma": "en",
            },
        )
        assert r.status_code == 200, r.text
        datos = r.json()
        assert "VOICE PROFILE" in datos["prompt"]
        assert "Config E" in datos["prompt"] or "CONFIG ACTIVA: E" in datos["prompt"]
        assert len(datos["contexto_vault"]["archivos_leidos"]) == 2, datos["contexto_vault"]
        assert datos["contexto_vault"]["omitidos"], "la ruta inexistente debería reportarse"
        print(f"[ok] prompt construido, {datos['caracteres']} caracteres, 2 archivos del vault")

        # 5. Escape del vault rechazado
        r = cli.post(
            "/api/posts/preview-prompt",
            json={"fuente_eje_id": ids[0], "rutas_vault": ["../../etc/passwd"]},
        )
        assert r.status_code == 200
        assert r.json()["contexto_vault"]["omitidos"], "la ruta fuera del vault debe omitirse"
        assert not r.json()["contexto_vault"]["archivos_leidos"]
        print("[ok] ruta fuera del vault rechazada")

        # 6. Generación en modo demo
        r = cli.post(
            "/api/posts/generar",
            json={
                "prompt": datos["prompt"],
                "fuente_eje_id": ids[0],
                "fuentes_contexto_ids": [ids[1]],
                "idioma": "en",
            },
        )
        assert r.status_code == 201, r.text
        post = r.json()
        assert post["modo"] == "demo"
        assert post["auditoria"]["criterios"]
        print(f"[ok] post {post['id']} generado, auditoría con {post['auditoria']['fallos']} fallos")

        # 7. La fuente eje sale del dashboard, la de contexto sigue
        disponibles = [f["id"] for f in cli.get("/api/fuentes").json()]
        assert ids[0] not in disponibles
        assert ids[1] in disponibles
        print("[ok] eje marcado como completada, contexto sigue disponible")

        # 8. Histórico con la unión N:N (el más reciente es el del paso 6)
        posts = cli.get("/api/posts").json()
        assert len(posts) == 2, len(posts)
        assert posts[0]["id"] == post["id"], "el más reciente va primero"
        roles = sorted(f["rol"] for f in posts[0]["fuentes"])
        assert roles == ["contexto_adicional", "eje_central"], roles
        print("[ok] histórico devuelve las fuentes con su rol")

        # 8.1 Auditor: señales de IA y de algoritmo se detectan y no alteran el
        #     veredicto de voz, que sigue dependiendo solo de la rúbrica.
        from backend import auditor

        sospechoso = (
            "Unpopular opinion: most people get this wrong.\n\n"
            "In today's fast-paced landscape, a robust model is a testament to discipline. "
            "It's not about the number, it's about the journey. Furthermore, this fosters clarity.\n\n"
            "No shortcuts. No excuses. Just results.\n\n"
            "Agree? Comment below and follow me for more. #a #b #c #d https://example.com"
        )
        a = auditor.auditar(sospechoso, "en")
        por_n = {str(c["n"]): c for c in a["criterios"]}
        assert por_n["IA1"]["pasa"] is False and "tapestry" not in por_n["IA1"]["valor"]
        assert "landscape" in por_n["IA1"]["valor"] and "foster" in por_n["IA1"]["valor"]
        assert por_n["IA2"]["pasa"] is False and "unpopular opinion" in por_n["IA2"]["valor"]
        assert por_n["IA3"]["pasa"] is False, por_n["IA3"]
        assert por_n["A1"]["pasa"] is False and por_n["A2"]["pasa"] is False
        assert por_n["A3"]["pasa"] is False and por_n["A4"]["pasa"] is False
        assert a["fallos_ia"] == 3 and a["fallos_algoritmo"] == 4
        assert por_n["2.3"]["criterio"].startswith("Variación")
        limpio = auditor.auditar(
            "I closed the model on 21 August 2026. Three companies. The terminal value moved 29 "
            "percent in the software case and 11 in the industrial one, which tells me the model "
            "prices my assumption about year eleven, not the business.\n\n"
            "So, that is the trade-off. What would you have cut?\n\nFuentes:\n- Nota W3",
            "en",
        )
        assert limpio["fallos_ia"] == 0 and limpio["fallos_algoritmo"] == 0, limpio
        print("[ok] auditor: señales de IA y de algoritmo detectadas, texto limpio sin falsos positivos")

        # 8.2 El prompt incluye la sección de algoritmo y varía por categoría
        r = cli.post("/api/posts/preview-prompt", json={"fuente_eje_id": ids[2], "idioma": "en"})
        assert r.status_code == 200, r.text
        assert "FORMATO PARA EL ALGORITMO DE LINKEDIN" in r.json()["prompt"]
        assert "PROHIBIDO PORQUE DELATA TEXTO GENERADO" in r.json()["prompt"]
        assert "Para esta categoría (idea)" in r.json()["prompt"]
        assert "VOICE PROFILE — Pablo Segovia Nevado · v4" in r.json()["prompt"], "config apunta a v4"
        assert "calibrados con dos posts reales" in r.json()["prompt"]
        print("[ok] prompt lleva sección de algoritmo, marcadores de IA y ajuste por categoría")

        # 9. Frontend servido
        assert cli.get("/").status_code == 200
        assert cli.get("/app.js").status_code == 200
        print("[ok] frontend servido")

        print("\nTODAS LAS COMPROBACIONES PASAN")
    finally:
        restaurar()


if __name__ == "__main__":
    main()
