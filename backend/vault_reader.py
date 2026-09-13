"""
Lectura acotada del vault (Bloque 3).

Regla que este módulo hace cumplir por código, no por disciplina: prohibido
escanear el vault completo. No existe ningún `os.walk` sobre `vault_root`. Solo
se lee lo que aparece en la lista explícita de rutas que recibe la función.

Si una ruta de esa lista es un directorio, se listan sus `.md` de primer nivel y
nada más: el directorio ya fue autorizado a mano por Pablo, y el listado está
topado por `limites_lectura.max_archivos`. Recursión no hay.

Este módulo se invoca únicamente al construir un prompt (Bloque 4), nunca al
ingerir una fuente (Bloque 2). Hasta que se pulsa "Generar draft", el sistema no
toca el filesystem del vault.
"""

from pathlib import Path

import frontmatter

from backend import config


class ErrorVault(Exception):
    pass


def _raiz() -> Path:
    cfg = config.cargar()
    if not cfg.get("vault_root"):
        raise ErrorVault(
            "vault_root está vacío en config.json. Sin él no se puede leer contexto del vault."
        )
    raiz = Path(cfg["vault_root"]).expanduser().resolve()
    if not raiz.is_dir():
        raise ErrorVault(f"vault_root no existe o no es un directorio: {raiz}")
    return raiz


def _resolver(ruta_relativa: str, raiz: Path) -> Path:
    """Resuelve una ruta relativa al vault y rechaza cualquier escape del árbol."""
    destino = (raiz / ruta_relativa.strip().lstrip("/")).resolve()
    if raiz not in destino.parents and destino != raiz:
        raise ErrorVault(f"Ruta fuera del vault, rechazada: {ruta_relativa}")
    return destino


def _expandir(rutas: list[str], raiz: Path, max_archivos: int) -> list[Path]:
    archivos: list[Path] = []
    for r in rutas:
        try:
            destino = _resolver(r, raiz)
        except ErrorVault:
            # Ya está reportada en `omitidos`. Una ruta mala no puede tumbar la
            # lectura de las demás.
            continue
        if destino.is_file():
            archivos.append(destino)
        elif destino.is_dir():
            # Primer nivel, sin recursión, orden estable.
            archivos.extend(sorted(p for p in destino.glob("*.md") if p.is_file()))
        # Una ruta inexistente se ignora en silencio aquí y se reporta arriba.
        if len(archivos) >= max_archivos:
            break
    return archivos[:max_archivos]


def leer_fuentes_vault(rutas: list[str]) -> dict:
    """
    Devuelve el texto de los archivos indicados más un informe de lo que ocurrió.

    Salida:
        {
          "archivos": [{"ruta", "titulo", "texto", "chars"}],
          "omitidos": [{"ruta", "motivo"}],
          "chars_totales": int,
          "truncado": bool,
        }

    El informe importa tanto como el texto: el sistema tiene que poder declarar
    que no encontró contexto suficiente en vez de rellenar con genérico
    (regla anti-alucinación de me.md, recogida en §7 del input).
    """
    if not rutas:
        return {"archivos": [], "omitidos": [], "chars_totales": 0, "truncado": False}

    cfg = config.cargar()
    lim = cfg["limites_lectura"]
    raiz = _raiz()

    omitidos: list[dict] = []
    for r in rutas:
        try:
            if not _resolver(r, raiz).exists():
                omitidos.append({"ruta": r, "motivo": "no existe"})
        except ErrorVault as e:
            omitidos.append({"ruta": r, "motivo": str(e)})

    candidatos = _expandir(rutas, raiz, lim["max_archivos"])

    archivos: list[dict] = []
    total = 0
    truncado = False

    for ruta in candidatos:
        try:
            nota = frontmatter.load(ruta)
            texto = nota.content.strip()
            titulo = str(nota.metadata.get("titulo") or nota.metadata.get("title") or ruta.stem)
        except Exception as e:  # archivo ilegible o YAML roto: se reporta, no se rompe
            omitidos.append({"ruta": str(ruta.relative_to(raiz)), "motivo": f"ilegible ({e})"})
            continue

        if len(texto) > lim["max_chars_por_archivo"]:
            texto = texto[: lim["max_chars_por_archivo"]] + "\n\n[...truncado por límite de lectura]"
            truncado = True

        if total + len(texto) > lim["max_chars_total"]:
            omitidos.append(
                {"ruta": str(ruta.relative_to(raiz)), "motivo": "límite total de caracteres alcanzado"}
            )
            truncado = True
            break

        total += len(texto)
        archivos.append(
            {
                "ruta": str(ruta.relative_to(raiz)),
                "titulo": titulo,
                "texto": texto,
                "chars": len(texto),
            }
        )

    return {
        "archivos": archivos,
        "omitidos": omitidos,
        "chars_totales": total,
        "truncado": truncado,
    }
