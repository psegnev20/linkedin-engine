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

        # 8. Histórico con la unión N:N
        posts = cli.get("/api/posts").json()
        assert len(posts) == 1
        roles = sorted(f["rol"] for f in posts[0]["fuentes"])
        assert roles == ["contexto_adicional", "eje_central"], roles
        print("[ok] histórico devuelve las fuentes con su rol")

        # 9. Frontend servido
        assert cli.get("/").status_code == 200
        assert cli.get("/app.js").status_code == 200
        print("[ok] frontend servido")

        print("\nTODAS LAS COMPROBACIONES PASAN")
    finally:
        restaurar()


if __name__ == "__main__":
    main()
