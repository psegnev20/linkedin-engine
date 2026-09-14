-- linkedin-engine — schema v1.1 (v1 + origen_tipo 'url')
-- Especificación: Input_Sistema_LinkedIn_SegundoCerebro.md §3.1
--
-- Decisión de diseño: una sola tabla de contenido (`fuente`) en lugar de tres
-- tablas paralelas (deliverable / tesis_noticia / idea). La variedad de formatos
-- la absorbe la columna `origen_tipo`, no el schema. Así un cambio de frontmatter
-- en el vault no obliga a migrar la base de datos.

PRAGMA foreign_keys = ON;

-- ---------------------------------------------------------------------------
-- fuente — unidad de contenido ingerible. Sustituye a Deliverable/Tesis/Idea.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS fuente (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,

    -- Elegida por el usuario al ingerir. NO se deriva del frontmatter del vault.
    categoria   TEXT    NOT NULL
                CHECK (categoria IN ('deliverable', 'tesis_noticia', 'idea', 'general')),

    titulo      TEXT    NOT NULL,

    -- Texto completo o resumen. Mínimo de 300 palabras validado en el backend
    -- (§2.2): es umbral de ingesta, no de categoría.
    contenido   TEXT    NOT NULL,

    idioma      TEXT    NOT NULL CHECK (idioma IN ('es', 'en')),

    -- Columna que absorbe la variedad de formatos de entrada. 'url' se añadió
    -- el 13 de septiembre de 2026 (ingesta por enlace, docs/decisiones.md §5).
    -- Una base ya creada con el CHECK anterior se migra con db/migrar.py.
    origen_tipo TEXT    NOT NULL
                CHECK (origen_tipo IN ('vault_file', 'upload', 'llm_summary', 'manual', 'url')),

    -- Trazabilidad opcional. Nunca una dependencia estructural.
    origen_ref  TEXT,

    -- Lista separada por comas. Sin tabla de tags: volumen de 2 posts/semana
    -- no justifica normalizar.
    tags        TEXT,

    -- Filtro visual del dashboard, nunca un DELETE. La fila permanece para que
    -- post_fuente conserve integridad referencial.
    estado      TEXT    NOT NULL DEFAULT 'disponible'
                CHECK (estado IN ('disponible', 'completada')),

    creado_en   DATETIME NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_fuente_estado ON fuente (estado);

-- ---------------------------------------------------------------------------
-- post — registro de lo generado. No modela el ciclo de vida de publicación:
-- el sistema nunca llega a saber si el post se publicó (§3.1, simplificación).
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS post (
    id                    INTEGER PRIMARY KEY AUTOINCREMENT,
    idioma                TEXT     NOT NULL CHECK (idioma IN ('es', 'en')),

    -- El prompt realmente ejecutado, incluidas las ediciones manuales de Pablo.
    -- Se guarda entero: sin él, un draft no es reproducible ni auditable.
    prompt_usado          TEXT     NOT NULL,

    texto_borrador        TEXT     NOT NULL,

    -- Trazabilidad de qué versión del voice profile generó cada pieza (§2.3.1).
    voice_profile_version TEXT,

    creado_en             DATETIME NOT NULL DEFAULT (datetime('now'))
);

-- ---------------------------------------------------------------------------
-- post_fuente — unión N:N. Es lo que habilita sintetizar varios documentos
-- en un solo post y reutilizar una fuente en varios ángulos.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS post_fuente (
    post_id   INTEGER NOT NULL REFERENCES post (id)   ON DELETE CASCADE,
    fuente_id INTEGER NOT NULL REFERENCES fuente (id) ON DELETE RESTRICT,

    -- Distingue el documento eje (Paso 1 del flujo) de las fuentes de contexto
    -- acotadas (Paso 2).
    rol       TEXT CHECK (rol IN ('eje_central', 'contexto_adicional')),

    PRIMARY KEY (post_id, fuente_id)
);

CREATE INDEX IF NOT EXISTS idx_post_fuente_fuente ON post_fuente (fuente_id);
