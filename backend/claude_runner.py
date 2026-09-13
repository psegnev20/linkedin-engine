"""
Invocación de Claude Code como subproceso (§2.6.1).

    subprocess.run(["claude", "-p", prompt, "--output-format", "json"])

No hay API key en ninguna parte: se usa la sesión de Claude Code ya autenticada
en la máquina. Consecuencia asumida en el input: el motor real solo corre en esa
máquina. La demo pública de Render arranca con modo_demo activado y nunca llama
al CLI.

El prompt se pasa por stdin en lugar de como argumento. La razón es práctica: un
prompt con varias notas del vault dentro supera con facilidad el límite de
longitud de argumentos de un proceso en algunos sistemas. El comportamiento del
CLI es el mismo.
"""

import json
import shutil
import subprocess

from backend import config

RESPUESTA_DEMO = """I spent the last three weeks building the thing you are reading about.

[Borrador de ejemplo. Este despliegue corre en modo demo y no invoca Claude Code.
El motor real solo funciona en la máquina donde la sesión del CLI está autenticada.]

So, that is the trade-off I accepted.

What would you have cut instead?

Fuentes:
- Fuente de ejemplo del dataset de demo
"""


class ErrorClaude(Exception):
    pass


def cli_disponible() -> bool:
    return shutil.which(config.cargar()["claude_cli"]) is not None


def generar(prompt: str) -> dict:
    """
    Devuelve {"texto": str, "modo": "demo"|"cli", "meta": dict}.
    Lanza ErrorClaude con un mensaje accionable si el CLI falla.
    """
    cfg = config.cargar()

    if cfg["modo_demo"]:
        return {"texto": RESPUESTA_DEMO.strip(), "modo": "demo", "meta": {}}

    binario = cfg["claude_cli"]
    if shutil.which(binario) is None:
        raise ErrorClaude(
            f"No se encuentra el ejecutable '{binario}' en el PATH. "
            "Comprueba que Claude Code está instalado y que `claude -p \"di hola\"` responde."
        )

    try:
        proc = subprocess.run(
            [binario, "-p", "--output-format", "json"],
            input=prompt,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=cfg["claude_timeout_s"],
        )
    except subprocess.TimeoutExpired:
        raise ErrorClaude(
            f"Claude Code no respondió en {cfg['claude_timeout_s']} segundos. "
            "Prompt demasiado largo, o sesión caída."
        )

    if proc.returncode != 0:
        raise ErrorClaude(
            f"Claude Code devolvió código {proc.returncode}. stderr: {proc.stderr.strip()[:500]}"
        )

    salida = proc.stdout.strip()
    if not salida:
        raise ErrorClaude("Claude Code devolvió una salida vacía.")

    # --output-format json envuelve el texto en un objeto con metadatos de sesión.
    # Si el formato cambiara en una versión futura del CLI, se cae aquí al texto
    # plano en vez de romper.
    try:
        datos = json.loads(salida)
    except json.JSONDecodeError:
        return {"texto": salida, "modo": "cli", "meta": {"formato": "texto_plano"}}

    texto = datos.get("result") or datos.get("text") or ""
    if not texto:
        raise ErrorClaude(f"La respuesta JSON no traía texto. Claves recibidas: {list(datos)}")

    meta = {
        k: datos[k]
        for k in ("session_id", "duration_ms", "total_cost_usd", "num_turns", "is_error")
        if k in datos
    }
    return {"texto": texto.strip(), "modo": "cli", "meta": meta}
