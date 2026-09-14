"""
Contratos de entrada y salida de la API. Pydantic valida la forma; las reglas de
negocio (mínimo de 300 palabras, existencia de la fuente) se validan en main.py
para poder devolver un mensaje que explique qué falló y cuánto falta.
"""

from typing import Literal

from pydantic import BaseModel, Field

Categoria = Literal["deliverable", "tesis_noticia", "idea", "general"]
Idioma = Literal["es", "en"]
OrigenTipo = Literal["vault_file", "upload", "llm_summary", "manual", "url"]
Rol = Literal["eje_central", "contexto_adicional"]


class FuenteEntrada(BaseModel):
    categoria: Categoria
    titulo: str = Field(min_length=1)
    contenido: str
    idioma: Idioma = "es"
    origen_tipo: OrigenTipo = "manual"
    origen_ref: str | None = None
    tags: str | None = None


class PeticionPrompt(BaseModel):
    """Construye el prompt sin ejecutarlo. El eje central es obligatorio."""

    fuente_eje_id: int
    fuentes_contexto_ids: list[int] = []
    rutas_vault: list[str] = []
    idioma: Idioma | None = None
    instruccion_extra: str | None = None


class PeticionGenerar(BaseModel):
    """El prompt que llega aquí es el que realmente se ejecuta, editado o no."""

    prompt: str = Field(min_length=1)
    fuente_eje_id: int
    fuentes_contexto_ids: list[int] = []
    idioma: Idioma | None = None


class FuenteDesdeUrl(BaseModel):
    """Ingesta por enlace. El backend descarga y extrae el artículo; el vault no interviene."""

    url: str = Field(min_length=8)
    categoria: Categoria
    idioma: Idioma = "es"
    titulo: str = ""
    tags: str | None = None


class RutasAccesibles(BaseModel):
    rutas: list[str]
