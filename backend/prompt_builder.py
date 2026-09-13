"""
Construcción del prompt (Bloque 4).

Ensambla cinco piezas en este orden:
    1. Bloque inyectable del voice profile (voice/voice_profile_v3.txt, §9).
    2. Instrucción de config, idioma y longitud.
    3. Esqueleto del post según la categoría de la fuente eje.
    4. Fuente eje + contexto adicional (otras fuentes + archivos del vault).
    5. Reglas de cierre: pregunta de engagement, fuentes, anti-alucinación.

Se inyecta el perfil, nunca el corpus completo (§2.3.1 Fase 3). El resultado es
texto plano: esta función no ejecuta nada.

Decisión que va más allá de la letra del input, marcada aquí para que se pueda
revertir: §7.3 del Voice Profile especifica un solo esqueleto, pensado para un
post sobre un repo. Ese esqueleto no encaja en una tesis de mercado. Aquí hay
tres variantes, una por categoría, y las tres conservan los dos rasgos que sí
son doctrina en E: la sección de "qué no cubre" y el cierre marcado.
"""

from pathlib import Path

from backend import config

RAIZ = Path(__file__).resolve().parent.parent
RUTA_VOICE = RAIZ / "voice" / "voice_profile_v3.txt"

ESQUELETOS = {
    "deliverable": (
        "qué entregué, frase corta con un dato concreto -> por qué existe -> "
        "qué método usé, con el número que lo prueba -> QUÉ NO CUBRE -> cierre marcado"
    ),
    "tesis_noticia": (
        "qué afirmo, tesis en una frase con activo y horizonte -> qué dato la sostiene -> "
        "el mecanismo causal, no la correlación -> QUÉ LA INVALIDA Y QUÉ NO CUBRE -> cierre marcado"
    ),
    "idea": (
        "la observación concreta que la originó -> por qué contradice lo que se asume -> "
        "qué la sostiene, con un dato o una fecha -> QUÉ NO RESUELVE -> cierre marcado"
    ),
    "general": (
        "afirmación de apertura con un dato concreto -> por qué importa -> "
        "el razonamiento, con su número -> QUÉ NO CUBRE -> cierre marcado"
    ),
}

IDIOMA_NOMBRE = {"en": "inglés", "es": "español"}


def bloque_voice() -> str:
    if not RUTA_VOICE.exists():
        raise FileNotFoundError(
            f"Falta {RUTA_VOICE}. Es el bloque inyectable de Voice_Profile_v3 §9."
        )
    return RUTA_VOICE.read_text(encoding="utf-8").strip()


def _seccion_fuente(f: dict, rol: str) -> str:
    etiqueta = "FUENTE EJE" if rol == "eje_central" else "CONTEXTO ADICIONAL"
    cabecera = f"### {etiqueta}: {f['titulo']}"
    meta = f"categoria={f['categoria']} · idioma={f['idioma']} · origen={f['origen_tipo']}"
    if f.get("origen_ref"):
        meta += f" · ref={f['origen_ref']}"
    return f"{cabecera}\n{meta}\n\n{f['contenido'].strip()}"


def _seccion_vault(lectura: dict) -> str:
    if not lectura["archivos"]:
        return (
            "### CONTEXTO DEL VAULT\n"
            "Ninguno. No se seleccionó ninguna ruta, o las seleccionadas no devolvieron texto."
        )
    partes = ["### CONTEXTO DEL VAULT"]
    for a in lectura["archivos"]:
        partes.append(f"--- {a['ruta']} · {a['titulo']}\n{a['texto']}")
    if lectura["truncado"]:
        partes.append(
            "[Aviso: parte del contexto se truncó por los límites de lectura. "
            "No asumas que falta información relevante por ausencia: dilo si la necesitas.]"
        )
    return "\n\n".join(partes)


def construir_prompt(
    fuente_eje: dict,
    fuentes_contexto: list[dict],
    lectura_vault: dict,
    idioma: str | None = None,
    instruccion_extra: str | None = None,
) -> str:
    cfg = config.cargar()
    p = cfg["post"]
    idioma = idioma or p["idioma_por_defecto"]
    esqueleto = ESQUELETOS.get(fuente_eje["categoria"], ESQUELETOS["general"])

    cabecera = f"""Escribe un borrador de post de LinkedIn.

CONFIG ACTIVA: E (público conversacional). No promedies con ninguna otra.
IDIOMA DE SALIDA: {IDIOMA_NOMBRE.get(idioma, idioma)}. El material de entrada puede estar en otro idioma; el post no.
LONGITUD: entre {p['longitud_min_caracteres']} y {p['longitud_max_caracteres']} caracteres, contando espacios.

ESTRUCTURA OBLIGATORIA:
{esqueleto}

OBJETIVOS NUMÉRICOS DE E, medidos sobre el texto que devuelvas:
- Longitud media de frase 16-18 palabras. Mediana 15-16.
- Como máximo el 5 por ciento de frases de 35 palabras o más.
- Entre el 10 y el 15 por ciento de frases de 6 palabras o menos.
- Párrafos de 35 a 50 palabras.
- Primera persona entre 30 y 45 apariciones por cada mil palabras.
- Cero paréntesis. Cero guiones largos. Cero emoji. Cero punto y coma o casi.
- Una sola interrogación en todo el texto: la pregunta de cierre.

REGLAS DE CIERRE:
- Termina el cuerpo con un marcador de cierre explícito, no con la última idea sin más.
- Después del marcador, una única pregunta directa al lector para abrir conversación.
- Debajo, las fuentes: una línea por fuente, con su título. Sin paréntesis y sin URL inventada.

ANTI-ALUCINACIÓN:
- Ninguna cifra, fecha ni nombre que no esté en el material de abajo. Si falta un dato que la
  estructura pide, escribe una línea al final que empiece por FALTA y di qué falta. No lo rellenes.
- Ningún dato biográfico que no aparezca en el material.

PROHIBIDO:
- Frases de plantilla de LinkedIn. Nada de ganchos tipo "most people get this wrong",
  listas de tres puntos con la misma longitud, ni moraleja final genérica.
- Elevar el registro por encima del material. Una frase simple donde cabría una compleja es
  rasgo del autor, no un defecto que haya que corregir.
"""

    cuerpo = [
        cabecera.strip(),
        "=" * 70,
        bloque_voice(),
        "=" * 70,
        _seccion_fuente(fuente_eje, "eje_central"),
    ]

    for f in fuentes_contexto:
        cuerpo.append(_seccion_fuente(f, "contexto_adicional"))

    cuerpo.append(_seccion_vault(lectura_vault))

    if instruccion_extra:
        cuerpo.append(f"### INSTRUCCIÓN ADICIONAL\n{instruccion_extra.strip()}")

    cuerpo.append(
        "Devuelve únicamente el texto del post. Sin preámbulo, sin comillas envolventes, "
        "sin explicar lo que has hecho."
    )

    return "\n\n".join(cuerpo)
