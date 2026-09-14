"""
Configuración del sistema.

Se lee de config.json en la raíz del repo. Si no existe, se crea a partir de
config.example.json la primera vez que arranca el backend. config.json está en
.gitignore: contiene la ruta local del vault y no debe subirse al repo público.

La lista `rutas_accesibles` NO vive en la base de datos a propósito: es
configuración del sistema, no dato de negocio (§3.1 no la incluye en el schema).
"""

import json
import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
RUTA_CONFIG = RAIZ / "config.json"
RUTA_EJEMPLO = RAIZ / "config.example.json"

POR_DEFECTO = {
    "vault_root": "",
    "rutas_accesibles": [],
    "db_path": "db/linkedin_engine.db",
    "modo_demo": False,
    "claude_cli": "claude",
    "claude_timeout_s": 600,
    "limites_lectura": {
        "max_archivos": 12,
        "max_chars_por_archivo": 8000,
        "max_chars_total": 60000,
    },
    "post": {
        "idioma_por_defecto": "en",
        "longitud_min_caracteres": 1200,
        "longitud_max_caracteres": 1800,
        "voice_profile_version": "v4",
        "voice_config": "E",
    },
    "ingesta": {"min_palabras": 300},
}


def _fusionar(base: dict, encima: dict) -> dict:
    """Fusión superficial por nivel: un config.json parcial sigue siendo válido."""
    salida = dict(base)
    for clave, valor in encima.items():
        if isinstance(valor, dict) and isinstance(salida.get(clave), dict):
            salida[clave] = _fusionar(salida[clave], valor)
        else:
            salida[clave] = valor
    return salida


def cargar() -> dict:
    if not RUTA_CONFIG.exists():
        base = json.loads(RUTA_EJEMPLO.read_text(encoding="utf-8")) if RUTA_EJEMPLO.exists() else {}
        RUTA_CONFIG.write_text(json.dumps(base, indent=2, ensure_ascii=False), encoding="utf-8")
    datos = json.loads(RUTA_CONFIG.read_text(encoding="utf-8"))
    cfg = _fusionar(POR_DEFECTO, datos)

    # La variable de entorno gana: es como se arranca la demo de Render sin
    # tocar el archivo de configuración.
    if os.environ.get("LE_MODO_DEMO") == "1":
        cfg["modo_demo"] = True
    if os.environ.get("LE_DB_PATH"):
        cfg["db_path"] = os.environ["LE_DB_PATH"]
    return cfg


def guardar_rutas_accesibles(rutas: list[str]) -> None:
    """Persiste la lista editada desde el botón 'Fuentes accesibles' del dashboard."""
    datos = json.loads(RUTA_CONFIG.read_text(encoding="utf-8")) if RUTA_CONFIG.exists() else {}
    datos["rutas_accesibles"] = rutas
    RUTA_CONFIG.write_text(json.dumps(datos, indent=2, ensure_ascii=False), encoding="utf-8")


def ruta_db() -> Path:
    p = Path(cargar()["db_path"])
    return p if p.is_absolute() else RAIZ / p
