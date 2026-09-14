"""
Auditoría automática del borrador contra la rúbrica de Voice_Profile_v3 §10,
más dos bloques añadidos el 13 de septiembre de 2026 (docs/decisiones.md §5.2):
señales de "esto suena a IA" y criterios de formato para el algoritmo de
LinkedIn.

Añadido que no está pedido literalmente en el input. Se incluye porque §7 de la
Parte 1 obliga a leer entero cualquier post generado con la Config E hasta que
pase el test ciego, y porque cuatro de los ocho criterios de la rúbrica son
"medibles con contar". Contarlos a mano en cada borrador es trabajo que la
máquina hace mejor.

Lo que esto NO es: una validación de que el texto suena a Pablo. Los criterios
5 y 8 de la rúbrica (ancla concreta, fuga de corpus) no son automatizables y se
devuelven marcados como revisión manual. El auditor reduce el trabajo de lectura,
no lo sustituye.

Tres bloques de criterios, y el veredicto solo depende del primero:
    voz        -> rúbrica del voice profile. Dos fallos o más: regenerar.
    ia         -> marcadores de texto generado. Se informan aparte.
    algoritmo  -> formato que LinkedIn premia o penaliza. Se informan aparte.

Si el módulo estorba, se borra este archivo y la llamada en main.py. Nada más
depende de él.
"""

import re
import statistics

# Objetivos de la Configuración E, voice_profile_v4 (calibrados el 13 de
# septiembre de 2026 con dos posts reales; docs/decisiones.md §5.3). Muestra
# pequeña: son una primera corrección de v3, no un techo.
OBJETIVO_FRASE = (15, 18)
TOLERANCIA_FRASE = 3
OBJETIVO_PRIMERA_PERSONA = (0, 15)      # v3 decía 30-45; los posts reales dan 3 y 8
OBJETIVO_SEGUNDA_PERSONA = (3, 20)      # nuevo: el lector con cartera es el motor
MAX_PCT_FRASES_LARGAS = 15.0            # v3 decía 5; los posts reales dan 4 y 15
RANGO_PCT_FRASES_CORTAS = (3.0, 20.0)   # v3 decía 10-15; los posts reales dan 17 y 4
RANGO_INTERROGACIONES = (2, 4)          # v3 decía 1; los posts reales dan 4 y 3
MAX_GLOSAS_PARENTESIS = 3               # v3 decía 0; los posts reales dan 2 y 3

# Burstiness: desviación típica mínima de la longitud de frase, en palabras.
# Los dos posts reales dan 9,0 y 11,0. El umbral se deja en 8 para no penalizar
# un post algo más regular que esos dos.
MIN_DESVIACION_FRASE = 8.0

PRIMERA_PERSONA = {
    "en": r"\b(i|i'm|i've|i'd|i'll|me|my|mine|myself)\b",
    "es": r"\b(yo|me|mi|mis|mí|conmigo|nuestro|nuestra)\b",
}
SEGUNDA_PERSONA = {
    "en": r"\b(you|you're|you've|you'd|you'll|your|yours|yourself)\b",
    "es": r"\b(tú|te|ti|tu|tus|contigo|usted|vosotros|os)\b",
}

MARCADORES_CIERRE = [
    "above all", "finally", "in the end", "so, that", "that is the", "the point is",
    "what i take", "bottom line", "in conclusion",
    "en conclusión", "en definitiva", "por tanto", "al final", "la conclusión",
]

# Criterio 7: contaminación cruzada. Rasgos que pertenecen a otra config.
# La glosa entre paréntesis salió de aquí en v4: los posts reales la usan.
CONTAMINANTES = {
    "léxico elevado de A": r"\b(yacer|piedra angular|engranaje|epicentro)\b",
    "registro B": r"(jajaja|\bpero bueno\b)",
    "guion largo": r"—",
    "emoji": r"[\U0001F300-\U0001FAFF☀-➿]",
    "punto y coma": r";",
    "muletillas prohibidas": (
        r"\b(unlock|journey|game-changer|deep dive|growth mindset|"
        r"utilize|leverage|delve|moreover)\b"
    ),
}

# ---------------------------------------------------------------------------
# Marcadores de texto generado. Fuentes y nivel de confianza en
# docs/decisiones.md §5.2. Ninguna lista es de LinkedIn: son consenso de
# terceros y un estudio con corpus (Reinhart et al. 2024, arXiv 2410.16107).
# ---------------------------------------------------------------------------

# Léxico que los modelos usan a tasas muy por encima de un autor humano.
# Se excluyen a propósito palabras que Pablo usa con sentido literal en finanzas
# ("landscape" fuera; "robust" solo como adjetivo suelto; "navigate" como verbo).
LEXICO_IA_EN = (
    r"\b(landscape|foster(s|ed|ing)?|tapestry|realm|harness(es|ed|ing)?|"
    r"seamless(ly)?|multifaceted|pivotal|crucial|testament|elevate(s|d)?|"
    r"cutting-edge|comprehensive|myriad|plethora|empower(s|ed|ing)?|"
    r"unleash(es|ed)?|paradigm|synergy|transformative|revolutioni[sz]e|"
    r"groundbreaking|navigate|intricate|ever-evolving|underscore(s|d)?|"
    r"furthermore|additionally|robust|beacon|embark(ed|ing)?)\b"
)
LEXICO_IA_ES = (
    r"\b(panorama|fomentar|tapiz|ámbito|aprovechar al máximo|sin fisuras|"
    r"multifacético|crucial|fundamental|testimonio de|elevar|vanguardia|"
    r"integral|miríada|sinfín|empoderar|desatar|paradigma|sinergia|"
    r"transformador|revolucionar|innovador|navegar por|intrincado|"
    r"en constante evolución|subrayar|además de esto|asimismo|robusto|faro)\b"
)

# Aperturas de relleno y ganchos de plantilla. Se comprueban al inicio de
# cualquier línea, no solo del post: un modelo las mete al abrir cada párrafo.
APERTURAS_PROHIBIDAS_EN = [
    "it's worth noting", "it is worth noting", "it's important to note",
    "it is important to note", "in today's", "in the ever-evolving",
    "in a world where", "let's dive in", "let's dive into", "picture this",
    "imagine this", "imagine a world", "ever wondered", "have you ever",
    "here's the thing", "here's the kicker", "here's the truth", "here's the deal",
    "most people get this wrong", "hot take", "unpopular opinion",
    "i'm excited to", "i'm thrilled to", "thrilled to announce", "excited to share",
    "furthermore", "moreover", "additionally", "ultimately",
    "as we navigate", "at the end of the day", "the truth is", "spoiler",
    "let that sink in", "read that again", "agree?",
]
APERTURAS_PROHIBIDAS_ES = [
    "cabe destacar", "es importante señalar", "es importante destacar",
    "en el mundo actual", "en la era digital", "en un mundo donde", "imagina",
    "imagínate", "alguna vez te has preguntado", "seamos honestos", "spoiler",
    "la mayoría de la gente", "opinión impopular", "en conclusión", "en definitiva,",
    "además,", "asimismo", "por otro lado,", "estoy emocionado", "me emociona",
    "orgulloso de anunciar", "la verdad es que", "al final del día",
    "lee eso otra vez", "¿estás de acuerdo?",
]

# Patrones estructurales que delatan plantilla, independientes del léxico.
PATRONES_IA = {
    "contraste 'no es X, es Y'": (
        r"\b(it's|it is|this is|that's|that is|no es|esto no es|no se trata de)\s+"
        r"(not\s+)?(about\s+)?[^.\n]{2,60}[,.;]\s*(it's|it is|es|se trata de)\b"
    ),
    "tríada 'No X. No Y. Just Z.'": r"\bNo [^.\n]{1,30}\. No [^.\n]{1,30}\. (Just|Only|Solo|Sólo) ",
    "líneas de una palabra apiladas": r"(?:^\S{1,14}\.\s*$\n){3,}",
    "gancho de cebo": (
        r"\b(agree\?|thoughts\?|like if|comment below|comment .{0,20} below|share this|"
        r"share if|tag someone|follow me for|follow for more|repost if|"
        r"¿estás de acuerdo\?|comenta abajo|dale like|comparte si|sígueme para|etiqueta a)\b"
    ),
}

# Criterios de algoritmo (docs/decisiones.md §5.2). LinkedIn corta la vista
# previa del post en torno a los 200 caracteres en escritorio, menos en móvil:
# la primera línea trabaja sola. La cifra es de terceros, no oficial.
MAX_PALABRAS_PRIMERA_LINEA = 15
MAX_HASHTAGS = 3


def _frases(texto: str) -> list[str]:
    cuerpo = re.sub(r"^Fuentes?:.*$", "", texto, flags=re.MULTILINE | re.IGNORECASE | re.DOTALL)
    partes = re.split(r"(?<=[.!?])\s+|\n{2,}", cuerpo)
    return [p.strip() for p in partes if len(p.strip().split()) >= 2]


def _palabras(texto: str) -> list[str]:
    return re.findall(r"[\wÁÉÍÓÚÜÑáéíóúüñ']+", texto)


def _sin_fuentes(texto: str) -> str:
    return re.sub(r"^Fuentes?:.*$", "", texto, flags=re.MULTILINE | re.IGNORECASE | re.DOTALL)


def _aperturas_detectadas(texto: str, idioma: str) -> list[str]:
    lista = APERTURAS_PROHIBIDAS_ES if idioma == "es" else APERTURAS_PROHIBIDAS_EN
    encontradas = []
    for linea in _sin_fuentes(texto).splitlines():
        inicio = linea.strip().lower().lstrip("¿¡\"'“‘(")
        if not inicio:
            continue
        for a in lista:
            if inicio.startswith(a):
                encontradas.append(a)
                break
    return encontradas


def _lexico_ia(texto: str, idioma: str) -> dict[str, int]:
    patron = LEXICO_IA_ES if idioma == "es" else LEXICO_IA_EN
    conteo: dict[str, int] = {}
    for m in re.finditer(patron, _sin_fuentes(texto), flags=re.IGNORECASE):
        clave = m.group(0).lower()
        conteo[clave] = conteo.get(clave, 0) + 1
    return conteo


def _primera_frase(texto: str) -> str:
    """Primera frase del primer párrafo con texto: es lo que la vista previa enseña."""
    for linea in texto.splitlines():
        if linea.strip():
            partes = re.split(r"(?<=[.!?])\s+", linea.strip(), maxsplit=1)
            return partes[0].strip()
    return ""


def auditar(texto: str, idioma: str = "en") -> dict:
    frases = _frases(texto)
    palabras = _palabras(texto)
    n_frases = max(len(frases), 1)
    n_palabras = max(len(palabras), 1)

    longitudes = [len(_palabras(f)) for f in frases]
    media = sum(longitudes) / n_frases
    desviacion = statistics.pstdev(longitudes) if len(longitudes) > 1 else 0.0
    largas = [x for x in longitudes if x >= 35]
    cortas = [x for x in longitudes if x <= 6]

    patron = PRIMERA_PERSONA.get(idioma, PRIMERA_PERSONA["en"])
    densidad_1p = len(re.findall(patron, texto, flags=re.IGNORECASE)) * 1000 / n_palabras
    patron_2p = SEGUNDA_PERSONA.get(idioma, SEGUNDA_PERSONA["en"])
    densidad_2p = len(re.findall(patron_2p, texto, flags=re.IGNORECASE)) * 1000 / n_palabras
    glosas = len(re.findall(r"\([^)]{3,}\)", texto))

    bajo = OBJETIVO_FRASE[0] - TOLERANCIA_FRASE
    alto = OBJETIVO_FRASE[1] + TOLERANCIA_FRASE

    texto_bajo = texto.lower()
    cierre = any(m in texto_bajo for m in MARCADORES_CIERRE)
    interrogaciones = texto.count("?") + texto.count("¿")

    contaminacion = {
        nombre: len(re.findall(p, texto, flags=re.IGNORECASE))
        for nombre, p in CONTAMINANTES.items()
    }
    total_contaminacion = sum(contaminacion.values())

    # --- Señales de IA ---------------------------------------------------
    lexico = _lexico_ia(texto, idioma)
    aperturas = _aperturas_detectadas(texto, idioma)
    patrones = {
        nombre: len(re.findall(p, _sin_fuentes(texto), flags=re.IGNORECASE | re.MULTILINE))
        for nombre, p in PATRONES_IA.items()
        if nombre != "gancho de cebo"
    }

    # --- Algoritmo ---------------------------------------------------------
    primera = _primera_frase(texto)
    palabras_primera = len(_palabras(primera))
    apertura_generica = bool(_aperturas_detectadas(primera, idioma))
    cebo = len(re.findall(PATRONES_IA["gancho de cebo"], texto, flags=re.IGNORECASE))
    urls = len(re.findall(r"https?://|www\.", texto, flags=re.IGNORECASE))
    hashtags = len(re.findall(r"(?<!\w)#\w+", texto))

    criterios = [
        {
            "n": 1,
            "bloque": "voz",
            "criterio": "Longitud media de frase",
            "valor": f"{media:.1f} palabras",
            "umbral": f"{bajo}-{alto}",
            "pasa": bajo <= media <= alto,
        },
        {
            "n": 2,
            "bloque": "voz",
            "criterio": "Dispersión: una frase corta y una larga",
            "valor": f"{len(cortas)} de ≤6 palabras, {len(largas)} de ≥35",
            "umbral": "≥1 de cada",
            "pasa": bool(cortas) and bool(largas),
        },
        {
            # Los criterios 2 y 2.1 del voice profile chocan en textos cortos: el 2
            # exige al menos una frase de 35 palabras, y el 2.1 la limita al 5 por
            # ciento, que en un post de 15 frases da 0,75. Se resuelve permitiendo
            # siempre una frase larga. Es una interpretación, no está en §10.
            "n": 2.1,
            "bloque": "voz",
            "criterio": "Proporción de frases largas",
            "valor": f"{len(largas) * 100 / n_frases:.1f}%",
            "umbral": f"≤{MAX_PCT_FRASES_LARGAS}%, con una frase larga siempre permitida",
            "pasa": len(largas) <= max(1, n_frases * MAX_PCT_FRASES_LARGAS / 100),
        },
        {
            "n": 2.2,
            "bloque": "voz",
            "criterio": "Proporción de frases cortas",
            "valor": f"{len(cortas) * 100 / n_frases:.1f}%",
            "umbral": f"{RANGO_PCT_FRASES_CORTAS[0]}-{RANGO_PCT_FRASES_CORTAS[1]}%",
            "pasa": RANGO_PCT_FRASES_CORTAS[0]
            <= len(cortas) * 100 / n_frases
            <= RANGO_PCT_FRASES_CORTAS[1],
        },
        {
            # Burstiness de verdad: los criterios 2, 2.1 y 2.2 miran los extremos
            # y sus proporciones, no cuánto varía la longitud frase a frase. Un
            # texto puede tener una frase de 5 y otra de 35 y ser uniforme en el
            # resto. La desviación típica sí mide eso.
            "n": 2.3,
            "bloque": "voz",
            "criterio": "Variación de longitud de frase (burstiness)",
            "valor": f"desviación típica {desviacion:.1f} palabras",
            "umbral": f"≥{MIN_DESVIACION_FRASE:.0f}",
            "pasa": desviacion >= MIN_DESVIACION_FRASE,
            "nota": "Umbral orientativo de la literatura de detección, pendiente de "
            "recalibrar con posts reales de Pablo.",
        },
        {
            "n": 3,
            "bloque": "voz",
            "criterio": "Densidad de primera persona",
            "valor": f"{densidad_1p:.0f} por mil palabras",
            "umbral": f"{OBJETIVO_PRIMERA_PERSONA[0]}-{OBJETIVO_PRIMERA_PERSONA[1]}",
            "pasa": OBJETIVO_PRIMERA_PERSONA[0] <= densidad_1p <= OBJETIVO_PRIMERA_PERSONA[1],
            "nota": "En español la medida infraestima: la morfología verbal ya marca persona."
            if idioma == "es"
            else None,
        },
        {
            "n": 3.1,
            "bloque": "voz",
            "criterio": "Densidad de segunda persona",
            "valor": f"{densidad_2p:.0f} por mil palabras",
            "umbral": f"{OBJETIVO_SEGUNDA_PERSONA[0]}-{OBJETIVO_SEGUNDA_PERSONA[1]}",
            "pasa": OBJETIVO_SEGUNDA_PERSONA[0] <= densidad_2p <= OBJETIVO_SEGUNDA_PERSONA[1],
            "nota": "Nuevo en v4: el lector con cartera es el motor de E, no el yo.",
        },
        {
            "n": 6,
            "bloque": "voz",
            "criterio": "Cierre marcado",
            "valor": "marcador detectado" if cierre else "sin marcador reconocido",
            "umbral": "≥1",
            "pasa": cierre,
            "nota": "Lista heurística. En v4 también vale cerrar con una línea de remate "
            "de diez palabras y la pregunta; eso no se detecta aquí.",
        },
        {
            "n": 6.1,
            "bloque": "voz",
            "criterio": "Interrogaciones",
            "valor": str(interrogaciones),
            "umbral": f"{RANGO_INTERROGACIONES[0]}-{RANGO_INTERROGACIONES[1]}: preguntas puente más la final",
            "pasa": RANGO_INTERROGACIONES[0] <= interrogaciones <= RANGO_INTERROGACIONES[1],
        },
        {
            "n": 6.2,
            "bloque": "voz",
            "criterio": "Glosas entre paréntesis",
            "valor": str(glosas),
            "umbral": f"≤{MAX_GLOSAS_PARENTESIS}, breves",
            "pasa": glosas <= MAX_GLOSAS_PARENTESIS,
            "nota": "v3 las prohibía como rasgo de A. Los posts reales las usan para el cargo "
            "de una persona o un aparte.",
        },
        {
            "n": 7,
            "bloque": "voz",
            "criterio": "Contaminación cruzada",
            "valor": ", ".join(f"{k}: {v}" for k, v in contaminacion.items() if v) or "ninguna",
            "umbral": "0",
            "pasa": total_contaminacion == 0,
        },
        {
            "n": 5,
            "bloque": "voz",
            "criterio": "Ancla concreta en cada afirmación",
            "valor": "no automatizable",
            "umbral": "sin excepciones",
            "pasa": None,
        },
        {
            "n": 8,
            "bloque": "voz",
            "criterio": "Fuga de corpus: dato biográfico ausente de me.md",
            "valor": "no automatizable",
            "umbral": "cero",
            "pasa": None,
        },
        # ----------------------------------------------------------- IA
        {
            "n": "IA1",
            "bloque": "ia",
            "criterio": "Léxico sobreusado por modelos",
            "valor": ", ".join(f"{k}: {v}" for k, v in sorted(lexico.items())) or "ninguno",
            "umbral": "0",
            "pasa": not lexico,
        },
        {
            "n": "IA2",
            "bloque": "ia",
            "criterio": "Aperturas de relleno o de plantilla al inicio de línea",
            "valor": ", ".join(sorted(set(aperturas))) or "ninguna",
            "umbral": "0",
            "pasa": not aperturas,
        },
        {
            "n": "IA3",
            "bloque": "ia",
            "criterio": "Patrones estructurales de plantilla",
            "valor": ", ".join(f"{k}: {v}" for k, v in patrones.items() if v) or "ninguno",
            "umbral": "0",
            "pasa": not any(patrones.values()),
            "nota": "Heurístico. Un contraste 'no es X, es Y' aislado puede ser legítimo; "
            "tres seguidos no.",
        },
        # ---------------------------------------------------- algoritmo
        {
            "n": "A1",
            "bloque": "algoritmo",
            "criterio": "Primera frase corta y con contenido propio",
            "valor": f"{palabras_primera} palabras",
            "umbral": f"≤{MAX_PALABRAS_PRIMERA_LINEA}, sin apertura genérica",
            "pasa": 0 < palabras_primera <= MAX_PALABRAS_PRIMERA_LINEA and not apertura_generica,
            "nota": "La vista previa corta el post en torno a los 200 caracteres. Cifra de "
            "terceros, no de LinkedIn.",
        },
        {
            "n": "A2",
            "bloque": "algoritmo",
            "criterio": "Cebo de interacción",
            "valor": str(cebo),
            "umbral": "0",
            "pasa": cebo == 0,
            "nota": "LinkedIn declara desde 2022 que no amplifica el engagement bait; lo "
            "reiteró el 20 de mayo de 2026.",
        },
        {
            "n": "A3",
            "bloque": "algoritmo",
            "criterio": "Enlaces en el cuerpo",
            "valor": str(urls),
            "umbral": "0, las fuentes van por título",
            "pasa": urls == 0,
            "nota": "Un enlace externo en el cuerpo baja la mediana de alcance un 18,8 por "
            "ciento según van der Blom 2026 (1,3 millones de posts, no oficial).",
        },
        {
            "n": "A4",
            "bloque": "algoritmo",
            "criterio": "Hashtags",
            "valor": str(hashtags),
            "umbral": f"≤{MAX_HASHTAGS}",
            "pasa": hashtags <= MAX_HASHTAGS,
            "nota": "Ningún dato de que ayuden en 2026. Se toleran hasta tres por si son "
            "de tema, no de relleno.",
        },
    ]

    fallos = sum(1 for c in criterios if c["bloque"] == "voz" and c["pasa"] is False)
    fallos_ia = sum(1 for c in criterios if c["bloque"] == "ia" and c["pasa"] is False)
    fallos_algoritmo = sum(
        1 for c in criterios if c["bloque"] == "algoritmo" and c["pasa"] is False
    )

    return {
        "criterios": criterios,
        "fallos": fallos,
        "fallos_ia": fallos_ia,
        "fallos_algoritmo": fallos_algoritmo,
        "veredicto": "regenerar" if fallos >= 2 else "revisión manual",
        "caracteres": len(texto),
        "palabras": n_palabras,
        "frases": n_frases,
        "desviacion_frase": round(desviacion, 1),
    }
