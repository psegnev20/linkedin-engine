"""
Construcción del prompt (Bloque 4).

Ensambla cinco piezas en este orden:
    1. Bloque inyectable del voice profile (voice/voice_profile_<version>.txt, §9;
       la versión sale de config.json, post.voice_profile_version).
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
RUTA_VOICE = RAIZ / "voice" / "voice_profile_v3.txt"  # se recalcula en ruta_voice()


def ruta_voice() -> Path:
    """Archivo del voice profile que dicta config.json. v4 desde el 13 de septiembre de 2026."""
    version = config.cargar()["post"].get("voice_profile_version", "v4")
    return RAIZ / "voice" / f"voice_profile_{version}.txt"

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

# ---------------------------------------------------------------------------
# Sección de algoritmo, añadida el 13 de septiembre de 2026. Qué se sabe, con
# qué confianza y de qué fuente está en docs/decisiones.md §5.2. Regla de esa
# sección que gobierna esto: LinkedIn no penaliza "sonar a IA" como estilo;
# desde el 20 de mayo de 2026 limita la distribución de lo que "parece generado
# por IA y no aporta perspectiva propia", y desde siempre premia el dwell time.
# Lo que sigue optimiza para eso, no para engañar a un detector.
# ---------------------------------------------------------------------------
ALGORITMO_COMUN = """FORMATO PARA EL ALGORITMO DE LINKEDIN (2026):
- La primera línea trabaja sola: la vista previa corta en torno a los 200 caracteres. Máximo 15
  palabras, con el dato o la afirmación concreta ya dentro. Nada de "hot take", "unpopular
  opinion", "most people get this wrong", "here's the thing", "imagine", "I'm excited to".
- El post se rankea por tiempo de lectura, comentarios y compartidos, en ese orden de valor,
  no por likes. Escribe para que alguien lea hasta el final: un párrafo por idea, de 35 a 50
  palabras, con una línea en blanco entre párrafos. Sin listas de viñetas.
- Cero enlaces en el cuerpo. Las fuentes van por título, debajo. Cero hashtags, o como mucho
  tres de tema al final.
- Cero cebo de interacción: ni "agree?", ni "comment below", ni "share if", ni "follow me".
  La única llamada es la pregunta de cierre, y tiene que ser una pregunta que tú mismo no
  sepas responder.
- La perspectiva propia es lo que distingue el post de contenido genérico: cada afirmación
  general va pegada a lo que tú hiciste, mediste o decidiste. Si un párrafo podría firmarlo
  cualquiera, sobra."""

# Ajustes por categoría. Evidencia de terceros y débil (docs/decisiones.md §5.2):
# se anota qué formato se comporta mejor en cada caso, no se promete nada.
ALGORITMO_POR_CATEGORIA = {
    "deliverable": (
        "Post de \"esto es lo que construí\": lo que más comentarios genera en este formato es el "
        "detalle de proceso que nadie cuenta, el número que salió mal y lo que no cubre. Abre con "
        "el resultado medido, no con el anuncio. Nada de \"thrilled to share\"."
    ),
    "tesis_noticia": (
        "Post de tesis: se comparte y se guarda más que se comenta. Abre con la tesis en una frase, "
        "con activo y horizonte. El dato que la sostiene va en el segundo párrafo, no en el "
        "primero. La invalidación explícita es lo que lo separa de una opinión genérica."
    ),
    "idea": (
        "Post contraintuitivo: es el formato que más discusión abre, y el que más rápido suena a "
        "plantilla si la contradicción no viene de una observación concreta. Abre con la "
        "observación, no con la moraleja. Prohibido el contraste 'no es X, es Y' como muleta."
    ),
    "general": (
        "Abre con el dato concreto que justifica el post. Si no hay dato, no hay post."
    ),
}

MARCADORES_IA = """PROHIBIDO PORQUE DELATA TEXTO GENERADO:
- Léxico: landscape, foster, tapestry, realm, harness, seamless, multifaceted, pivotal, crucial,
  testament, elevate, cutting-edge, comprehensive, myriad, plethora, empower, unleash, paradigm,
  synergy, transformative, revolutionize, groundbreaking, navigate, intricate, robust, beacon,
  underscore, furthermore, additionally. En español: panorama, fomentar, tapiz, crucial,
  fundamental, integral, empoderar, paradigma, sinergia, transformador, asimismo, además de esto.
- Aperturas de relleno en cualquier línea: "it's worth noting", "it's important to note",
  "in today's...", "let's dive in", "picture this", "ever wondered", "at the end of the day",
  "the truth is", "let that sink in". En español: "cabe destacar", "es importante señalar",
  "en el mundo actual", "seamos honestos", "la verdad es que".
- Estructuras: "it's not X, it's Y"; "No X. No Y. Just Z."; tres líneas de una palabra apiladas;
  tríadas de frases de la misma longitud; participios de presente encadenados ("leaning on...,
  dancing..."); sustantivos abstractos hechos de verbos donde cabe el verbo.
- Uniformidad: frases de longitud parecida una tras otra. Alterna de verdad: una de cinco
  palabras junto a una de veinticinco, sin patrón."""


def bloque_voice() -> str:
    ruta = ruta_voice()
    if not ruta.exists():
        raise FileNotFoundError(f"Falta {ruta}. Es el bloque inyectable del voice profile, §9.")
    return ruta.read_text(encoding="utf-8").strip()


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
    categoria = fuente_eje["categoria"]
    esqueleto = ESQUELETOS.get(categoria, ESQUELETOS["general"])
    algoritmo_categoria = ALGORITMO_POR_CATEGORIA.get(categoria, ALGORITMO_POR_CATEGORIA["general"])

    cabecera = f"""Escribe un borrador de post de LinkedIn.

CONFIG ACTIVA: E (público conversacional). No promedies con ninguna otra.
IDIOMA DE SALIDA: {IDIOMA_NOMBRE.get(idioma, idioma)}. El material de entrada puede estar en otro idioma; el post no.
LONGITUD: entre {p['longitud_min_caracteres']} y {p['longitud_max_caracteres']} caracteres, contando espacios.

ESTRUCTURA OBLIGATORIA:
{esqueleto}

OBJETIVOS NUMÉRICOS DE E, calibrados con dos posts reales, medidos sobre el texto que devuelvas:
- Longitud media de frase 15-18 palabras. Mediana 15. Desviación típica 9-11: alterna de verdad.
- Entre el 3 y el 20 por ciento de frases de 6 palabras o menos. Hasta el 15 por ciento de 35 o más.
- Párrafos con mediana de 18-23 palabras: líneas sueltas de pregunta puente o remate, y uno o dos
  bloques de 60-95 palabras con el razonamiento.
- Primera persona casi ausente: 3-8 apariciones por mil palabras, una sola marca explícita de
  opinión. Segunda persona 8-12 por mil: el lector es un inversor con cartera.
- Tres o cuatro interrogaciones: dos o tres autopreguntas puente entre secciones y la final.
- Hasta tres glosas breves entre paréntesis (cargo de una persona, aparte irónico). Cero guiones
  largos. Cero emoji. Cero hashtags. Punto y coma casi cero. Una palabra en mayúsculas como remate.

REGLAS DE CIERRE:
- Termina el cuerpo con un cierre reconocible: "In conclusion", "So, that is", o la línea de remate.
- Antes de la pregunta, una línea de remate de diez palabras o menos. La pregunta final pide una
  decisión al lector (trade or fade, qué evento viene), no una opinión genérica.
- Debajo, las fuentes: una línea por fuente, con su título. Sin paréntesis y sin URL inventada.

ANTI-ALUCINACIÓN:
- Ninguna cifra, fecha ni nombre que no esté en el material de abajo. Si falta un dato que la
  estructura pide, escribe una línea al final que empiece por FALTA y di qué falta. No lo rellenes.
- Ningún dato biográfico que no aparezca en el material.

{ALGORITMO_COMUN}
- Para esta categoría ({categoria}): {algoritmo_categoria}

{MARCADORES_IA}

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
