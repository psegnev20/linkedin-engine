"""
Auditoría automática del borrador contra la rúbrica de Voice_Profile_v3 §10.

Añadido que no está pedido literalmente en el input. Se incluye porque §7 de la
Parte 1 obliga a leer entero cualquier post generado con la Config E hasta que
pase el test ciego, y porque cuatro de los ocho criterios de la rúbrica son
"medibles con contar". Contarlos a mano en cada borrador es trabajo que la
máquina hace mejor.

Lo que esto NO es: una validación de que el texto suena a Pablo. Los criterios
5 y 8 de la rúbrica (ancla concreta, fuga de corpus) no son automatizables y se
devuelven marcados como revisión manual. El auditor reduce el trabajo de lectura,
no lo sustituye.

Si el módulo estorba, se borra este archivo y la llamada en main.py. Nada más
depende de él.
"""

import re

# Objetivos de la Configuración E (Voice_Profile_v3 §7.2).
OBJETIVO_FRASE = (16, 18)
TOLERANCIA_FRASE = 3
OBJETIVO_PRIMERA_PERSONA = (30, 45)
MAX_PCT_FRASES_LARGAS = 5.0
RANGO_PCT_FRASES_CORTAS = (10.0, 15.0)

PRIMERA_PERSONA = {
    "en": r"\b(i|i'm|i've|i'd|i'll|me|my|mine|myself)\b",
    "es": r"\b(yo|me|mi|mis|mí|conmigo|nuestro|nuestra)\b",
}

MARCADORES_CIERRE = [
    "above all", "finally", "in the end", "so, that", "that is the", "the point is",
    "what i take", "bottom line",
    "en conclusión", "en definitiva", "por tanto", "al final", "la conclusión",
]

# Criterio 7: contaminación cruzada. Rasgos que pertenecen a otra config.
CONTAMINANTES = {
    "léxico elevado de A": r"\b(yacer|piedra angular|engranaje|epicentro)\b",
    "registro B": r"(jajaja|\bpero bueno\b)",
    "glosa entre paréntesis": r"\([^)]{3,}\)",
    "guion largo": r"—",
    "emoji": r"[\U0001F300-\U0001FAFF\u2600-\u27BF]",
    "punto y coma": r";",
    "muletillas prohibidas": (
        r"\b(unlock|journey|game-changer|deep dive|growth mindset|"
        r"utilize|leverage|delve|moreover)\b"
    ),
}


def _frases(texto: str) -> list[str]:
    cuerpo = re.sub(r"^Fuentes?:.*$", "", texto, flags=re.MULTILINE | re.IGNORECASE | re.DOTALL)
    partes = re.split(r"(?<=[.!?])\s+|\n{2,}", cuerpo)
    return [p.strip() for p in partes if len(p.strip().split()) >= 2]


def _palabras(texto: str) -> list[str]:
    return re.findall(r"[\wÁÉÍÓÚÜÑáéíóúüñ']+", texto)


def auditar(texto: str, idioma: str = "en") -> dict:
    frases = _frases(texto)
    palabras = _palabras(texto)
    n_frases = max(len(frases), 1)
    n_palabras = max(len(palabras), 1)

    longitudes = [len(_palabras(f)) for f in frases]
    media = sum(longitudes) / n_frases
    largas = [x for x in longitudes if x >= 35]
    cortas = [x for x in longitudes if x <= 6]

    patron = PRIMERA_PERSONA.get(idioma, PRIMERA_PERSONA["en"])
    densidad_1p = len(re.findall(patron, texto, flags=re.IGNORECASE)) * 1000 / n_palabras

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

    criterios = [
        {
            "n": 1,
            "criterio": "Longitud media de frase",
            "valor": f"{media:.1f} palabras",
            "umbral": f"{bajo}-{alto}",
            "pasa": bajo <= media <= alto,
        },
        {
            "n": 2,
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
            "criterio": "Proporción de frases largas",
            "valor": f"{len(largas) * 100 / n_frases:.1f}%",
            "umbral": f"≤{MAX_PCT_FRASES_LARGAS}%, con una frase larga siempre permitida",
            "pasa": len(largas) <= max(1, n_frases * MAX_PCT_FRASES_LARGAS / 100),
        },
        {
            "n": 2.2,
            "criterio": "Proporción de frases cortas",
            "valor": f"{len(cortas) * 100 / n_frases:.1f}%",
            "umbral": f"{RANGO_PCT_FRASES_CORTAS[0]}-{RANGO_PCT_FRASES_CORTAS[1]}%",
            "pasa": RANGO_PCT_FRASES_CORTAS[0]
            <= len(cortas) * 100 / n_frases
            <= RANGO_PCT_FRASES_CORTAS[1],
        },
        {
            "n": 3,
            "criterio": "Densidad de primera persona",
            "valor": f"{densidad_1p:.0f} por mil palabras",
            "umbral": f"{OBJETIVO_PRIMERA_PERSONA[0]}-{OBJETIVO_PRIMERA_PERSONA[1]}",
            "pasa": OBJETIVO_PRIMERA_PERSONA[0] <= densidad_1p <= OBJETIVO_PRIMERA_PERSONA[1],
            "nota": "En español la medida infraestima: la morfología verbal ya marca persona."
            if idioma == "es"
            else None,
        },
        {
            "n": 6,
            "criterio": "Cierre marcado",
            "valor": "marcador detectado" if cierre else "sin marcador reconocido",
            "umbral": "≥1",
            "pasa": cierre,
            "nota": "Lista de marcadores heurística. Un cierre marcado con otras palabras "
            "falla aquí sin ser un error.",
        },
        {
            "n": 6.1,
            "criterio": "Interrogaciones",
            "valor": str(interrogaciones),
            "umbral": "exactamente 1, la de engagement",
            "pasa": interrogaciones == 1,
        },
        {
            "n": 7,
            "criterio": "Contaminación cruzada",
            "valor": ", ".join(f"{k}: {v}" for k, v in contaminacion.items() if v) or "ninguna",
            "umbral": "0",
            "pasa": total_contaminacion == 0,
        },
        {
            "n": 5,
            "criterio": "Ancla concreta en cada afirmación",
            "valor": "no automatizable",
            "umbral": "sin excepciones",
            "pasa": None,
        },
        {
            "n": 8,
            "criterio": "Fuga de corpus: dato biográfico ausente de me.md",
            "valor": "no automatizable",
            "umbral": "cero",
            "pasa": None,
        },
    ]

    fallos = sum(1 for c in criterios if c["pasa"] is False)

    return {
        "criterios": criterios,
        "fallos": fallos,
        "veredicto": "regenerar" if fallos >= 2 else "revisión manual",
        "caracteres": len(texto),
        "palabras": n_palabras,
        "frases": n_frases,
    }
