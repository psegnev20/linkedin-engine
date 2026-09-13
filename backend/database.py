"""
Acceso a SQLite. Sin ORM a propósito: el schema es de tres tablas y el objetivo
declarado de portfolio es que se vea el SQL, no que lo esconda una capa.
"""

import sqlite3
from contextlib import contextmanager
from typing import Iterator

from backend import config


@contextmanager
def conexion() -> Iterator[sqlite3.Connection]:
    con = sqlite3.connect(config.ruta_db())
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def filas(sql: str, params: tuple = ()) -> list[dict]:
    with conexion() as con:
        return [dict(f) for f in con.execute(sql, params).fetchall()]


def fila(sql: str, params: tuple = ()) -> dict | None:
    r = filas(sql, params)
    return r[0] if r else None


def ejecutar(sql: str, params: tuple = ()) -> int:
    """Devuelve el id insertado (lastrowid)."""
    with conexion() as con:
        cur = con.execute(sql, params)
        return cur.lastrowid
