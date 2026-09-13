"""
Crea la base de datos SQLite aplicando db/schema.sql.

Uso:
    python db/init_db.py                      -> crea db/linkedin_engine.db vacía
    python db/init_db.py --seed               -> añade filas de ejemplo (Bloque 1)
    python db/init_db.py --ruta db/demo.db --seed --demo
                                              -> base de datos de demo pública

--demo usa el dataset ficticio de demo/datos_demo.py. Nunca contiene una línea
real del vault: es lo que se despliega en Render (Bloque 8).
"""

import argparse
import sqlite3
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SCHEMA = RAIZ / "db" / "schema.sql"
DB_POR_DEFECTO = RAIZ / "db" / "linkedin_engine.db"


def crear_db(ruta: Path) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(ruta) as con:
        con.executescript(SCHEMA.read_text(encoding="utf-8"))
    print(f"[ok] schema aplicado sobre {ruta}")


def poblar(ruta: Path, filas: list[dict], posts: list[dict] | None = None) -> None:
    ids: list[int] = []
    with sqlite3.connect(ruta) as con:
        con.execute("PRAGMA foreign_keys = ON")
        for f in filas:
            cur = con.execute(
                """INSERT INTO fuente
                   (categoria, titulo, contenido, idioma, origen_tipo, origen_ref, tags)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    f["categoria"],
                    f["titulo"],
                    f["contenido"],
                    f["idioma"],
                    f["origen_tipo"],
                    f.get("origen_ref"),
                    f.get("tags"),
                ),
            )
            ids.append(cur.lastrowid)
    print(f"[ok] {len(filas)} fuentes insertadas")

    if not posts:
        return

    # Los posts de demo existen para que la vista de Histórico no arranque vacía
    # en el despliegue público.
    with sqlite3.connect(ruta) as con:
        con.execute("PRAGMA foreign_keys = ON")
        for p in posts:
            cur = con.execute(
                """INSERT INTO post (idioma, prompt_usado, texto_borrador, voice_profile_version)
                   VALUES (?, ?, ?, ?)""",
                (p["idioma"], p["prompt_usado"], p["texto_borrador"], p["voice_profile_version"]),
            )
            post_id = cur.lastrowid
            for pos, indice in enumerate(p.get("fuente_indices", [])):
                fuente_id = ids[indice]
                con.execute(
                    "INSERT INTO post_fuente (post_id, fuente_id, rol) VALUES (?, ?, ?)",
                    (post_id, fuente_id, "eje_central" if pos == 0 else "contexto_adicional"),
                )
                if pos == 0:
                    con.execute(
                        "UPDATE fuente SET estado = 'completada' WHERE id = ?", (fuente_id,)
                    )
    print(f"[ok] {len(posts)} posts insertados")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--ruta", type=Path, default=DB_POR_DEFECTO)
    p.add_argument("--seed", action="store_true", help="insertar filas de ejemplo")
    p.add_argument("--demo", action="store_true", help="usar el dataset ficticio de demo/")
    args = p.parse_args()

    crear_db(args.ruta)

    if args.seed:
        if args.demo:
            from demo.datos_demo import FUENTES_DEMO, POSTS_DEMO

            poblar(args.ruta, FUENTES_DEMO, POSTS_DEMO)
        else:
            from db.datos_ejemplo import FUENTES_EJEMPLO

            poblar(args.ruta, FUENTES_EJEMPLO)


if __name__ == "__main__":
    import sys

    sys.path.insert(0, str(RAIZ))
    main()
