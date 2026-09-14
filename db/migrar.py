"""
Migración de una base de datos creada con el schema v1 al v1.1.

El único cambio es el CHECK de `fuente.origen_tipo`, que ahora admite 'url'.
SQLite no permite modificar un CHECK con ALTER TABLE: hay que recrear la tabla.
Se hace en una transacción con las claves foráneas desactivadas, copiando las
filas tal cual y conservando los ids, para que `post_fuente` siga apuntando a
lo mismo.

Uso:
    python db/migrar.py                 -> migra db/linkedin_engine.db
    python db/migrar.py --ruta db/x.db  -> migra otra base

Es idempotente: si la base ya admite 'url', no hace nada.
"""

import argparse
import sqlite3
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DB_POR_DEFECTO = RAIZ / "db" / "linkedin_engine.db"

FUENTE_V1_1 = """
CREATE TABLE fuente_nueva (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    categoria   TEXT    NOT NULL
                CHECK (categoria IN ('deliverable', 'tesis_noticia', 'idea', 'general')),
    titulo      TEXT    NOT NULL,
    contenido   TEXT    NOT NULL,
    idioma      TEXT    NOT NULL CHECK (idioma IN ('es', 'en')),
    origen_tipo TEXT    NOT NULL
                CHECK (origen_tipo IN ('vault_file', 'upload', 'llm_summary', 'manual', 'url')),
    origen_ref  TEXT,
    tags        TEXT,
    estado      TEXT    NOT NULL DEFAULT 'disponible'
                CHECK (estado IN ('disponible', 'completada')),
    creado_en   DATETIME NOT NULL DEFAULT (datetime('now'))
);
"""

COLUMNAS = "id, categoria, titulo, contenido, idioma, origen_tipo, origen_ref, tags, estado, creado_en"


def necesita_migracion(con: sqlite3.Connection) -> bool:
    fila = con.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='fuente'").fetchone()
    if not fila:
        return False
    return "'url'" not in fila[0]


def migrar(ruta: Path) -> bool:
    con = sqlite3.connect(ruta)
    try:
        if not necesita_migracion(con):
            print(f"[ok] {ruta} ya admite origen_tipo 'url'. Nada que hacer.")
            return False
        # Procedimiento de los doce pasos de la documentación de SQLite para
        # cambiar un CHECK: tabla nueva, copiar, borrar la vieja, renombrar.
        # NO se renombra la tabla vieja primero: desde SQLite 3.26, ALTER TABLE
        # RENAME reescribe las claves foráneas que apuntan a ella, y post_fuente
        # acabaría apuntando a una tabla que luego se borra.
        con.isolation_level = None  # control manual de la transacción
        con.execute("PRAGMA foreign_keys = OFF")
        con.execute("BEGIN")
        con.execute(FUENTE_V1_1)
        con.execute(f"INSERT INTO fuente_nueva ({COLUMNAS}) SELECT {COLUMNAS} FROM fuente")
        con.execute("DROP TABLE fuente")
        con.execute("ALTER TABLE fuente_nueva RENAME TO fuente")
        con.execute("CREATE INDEX IF NOT EXISTS idx_fuente_estado ON fuente (estado)")
        problemas = con.execute("PRAGMA foreign_key_check").fetchall()
        if problemas:
            raise RuntimeError(f"foreign_key_check devolvió {problemas}")
        sql_pf = con.execute(
            "SELECT sql FROM sqlite_master WHERE name='post_fuente'"
        ).fetchone()
        if sql_pf and "REFERENCES fuente (" not in sql_pf[0]:
            raise RuntimeError("post_fuente dejó de apuntar a fuente; se deshace la migración.")
        con.execute("COMMIT")
        con.execute("PRAGMA foreign_keys = ON")
        n = con.execute("SELECT count(*) FROM fuente").fetchone()[0]
        print(f"[ok] {ruta} migrada a v1.1. {n} fuentes conservadas.")
        return True
    except Exception:
        if con.in_transaction:
            con.execute("ROLLBACK")
        raise
    finally:
        con.close()


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--ruta", type=Path, default=DB_POR_DEFECTO)
    args = p.parse_args()
    if not args.ruta.exists():
        raise SystemExit(f"No existe {args.ruta}")
    migrar(args.ruta)


if __name__ == "__main__":
    main()
