# Decisiones de diseño

> Documento de trazabilidad. Registra qué se implementó tal cual estaba en
> `Input_Sistema_LinkedIn_SegundoCerebro.md`, qué se interpretó, y qué se añadió.
> Sirve de base para la entrada de `decision_log_note` del Bloque 9.

---

## 1. Implementado tal cual está especificado

| Decisión del input | Dónde vive |
|---|---|
| Tres tablas: `fuente`, `post`, `post_fuente` con los campos exactos de §3.1 | `db/schema.sql` |
| Mínimo de 300 palabras como umbral de ingesta, validado en servidor | `backend/main.py`, `validar_minimo` |
| `estado = completada` como filtro visual, nunca `DELETE` | `schema.sql` y `main.py`, `generar_post` |
| El vault solo se lee al generar el draft, nunca al ingerir | `main.py`, `_preparar`, invocado solo desde los endpoints de post |
| Prohibido escanear el vault completo | `backend/vault_reader.py`, sin `os.walk` |
| Prompt editable, y se ejecuta el que quede en el cuadro | `POST /api/posts/preview-prompt` y `POST /api/posts/generar` |
| Claude Code por subproceso, sin API key | `backend/claude_runner.py` |
| Sin acción de "marcar como publicado": generar el draft es terminal | `generar_post` |
| Histórico de solo lectura | `frontend/historico.html` |
| Demo pública con datos ficticios y sin llamadas en vivo | `demo/`, `render.yaml` |
| Sin control de duplicados ni de repetición de tema | no implementado, por decisión de §2.4 |

---

## 2. Interpretaciones

Cada una resuelve una ambigüedad del input. Todas son reversibles y están marcadas
en el código con el motivo.

**2.1. Tres esqueletos de post, no uno.**
`Voice_Profile_v3 §7.3` define un único esqueleto, pensado para un post sobre un repo:
*qué construí, por qué existe, método con su número, qué no cubre, cierre*. Ese esqueleto
no encaja en una tesis de mercado, donde lo que importa es el catalizador y la invalidación.
`backend/prompt_builder.py` define tres variantes, una por categoría, y las tres conservan
los dos rasgos que sí son doctrina en la Config E: la sección de qué no cubre y el cierre
marcado. Revertir es borrar el diccionario `ESQUELETOS` y dejar una sola entrada.

**2.2. Longitud del post fijada en 1.200 a 1.800 caracteres.**
§2.3 dice "acotado a lo que premia el algoritmo", sin número. Un prompt necesita un número.
1.200 a 1.800 es una franja que cabe con holgura bajo el límite de 3.000 caracteres de
LinkedIn y deja margen para el cierre y las fuentes. **No tengo dato verificado sobre qué
longitud premia hoy el algoritmo**, así que el valor vive en `config.json`, no en el código,
y se cambia sin tocar nada más.

**2.3. La pregunta de engagement es la única interrogación permitida.**
§2.3 exige pregunta final. La Config E permite un máximo de una interrogación por texto.
Las dos reglas encajan si son la misma pregunta. El prompt lo dice explícitamente y el
auditor comprueba que haya exactamente una.

**2.4. Solo la fuente eje pasa a `completada`.**
El input dice que las fuentes usadas se marcan completadas. Una fuente de contexto no se ha
consumido: puede ser el eje de otro post más adelante. Marcar solo el eje conserva esa
posibilidad sin romper `post_fuente`.

**2.5. Criterios 2 y 2.1 de la rúbrica, reconciliados.**
El criterio 2 de `Voice_Profile_v3 §10` exige al menos una frase de 35 palabras o más. El
objetivo numérico de §7.2 limita esas frases al 5 por ciento. En un post de 15 frases, el 5
por ciento son 0,75 frases: los dos criterios no pueden cumplirse a la vez. El auditor
permite siempre una frase larga. **Es una interpretación mía, no está en el documento.**

**2.6. "Fuentes accesibles" se guarda en `config.json`, no en la base de datos.**
§3.1 no incluye esa lista en el schema. Es configuración del sistema, no dato de negocio.

**2.7. Sin vault configurado, el sistema degrada en vez de fallar.**
Si `vault_root` no existe, el prompt se construye igual con la fuente eje y el informe
declara que no se leyó nada. Es la misma regla anti-alucinación de §7 aplicada al propio
sistema: declarar la ausencia, no ocultarla.

**2.8. El prompt va por stdin, no como argumento.**
§2.6.1 especifica `subprocess.run(["claude", "-p", prompt, ...])`. Un prompt con varias
notas del vault dentro supera el límite de longitud de argumentos de un proceso en algunos
sistemas. Se pasa por `stdin`. El comportamiento del CLI es el mismo.

---

## 3. Añadido, no pedido

**3.1. Auditor de rúbrica (`backend/auditor.py`).**
`Voice_Profile_v3 §10` define ocho criterios y dice que cuatro son "medibles con contar".
Contarlos a mano en cada borrador es trabajo mecánico. El auditor mide seis y marca los dos
restantes como revisión manual. **No sustituye la lectura completa** que §7 del input exige
mientras la Config E no esté validada: reduce el trabajo, no lo elimina. Si estorba, se borra
el archivo y la llamada en `main.py`. Nada más depende de él.

**3.2. Prueba de humo (`tests/test_flujo.py`).**
Recorre el flujo entero sin vault y sin modelo. Sirve para dos cosas: comprobar que un
cambio no rompe el flujo, y demostrar en el repo que el proyecto se prueba.

---

## 4. Huecos que siguen abiertos

- **Config E sin validar.** Bloque 7 del input. El auditor mide conformidad numérica, que no
  es lo mismo que sonar a Pablo. Eso solo lo decide el test ciego de la Fase 5.
- **Longitud objetivo sin fundamentar** (ver 2.2).
- **Sin métrica de éxito del propio sistema.** El input lo deja abierto en §9 de la Parte 1 y
  aquí sigue abierto. Sin ella no hay forma de saber si el sistema merece el mantenimiento.
- **Relación con `Market Personal Newsletter.md`** sin resolver. Si este sistema cubre esa
  necesidad, esa entrada de `304_IDEAS4PROJECTS` debería cerrarse en vez de duplicarse.
- **Idioma del README.** Está en inglés por ser la cara del repo ante un reclutador
  estadounidense. El documento de decisiones está en español. Si la decisión es otra, es un
  cambio de un archivo.

---

## 5. Segunda tanda, 13 de septiembre de 2026

> Sesión con Claude Code sobre Fable 5.1, trabajando directo sobre el repo. Límite acordado
> para toda la sesión: `modo_demo: true`, sin generar ningún borrador real y sin leer el vault
> real. Todo lo que sigue se probó con `tests/test_flujo.py` y con datos de prueba.
>
> Nota sobre el punto de partida: el plan de esta tanda daba por existentes una sección §5 con
> investigación del algoritmo de LinkedIn, un auditor de doce criterios, una lista
> `APERTURAS_PROHIBIDAS`, una página `test_ciego.html` y un endpoint `/api/muestras`. Ninguno
> de ellos está en el repo (commit `4d92ed5`), y el zip de la carpeta de usuario es anterior al
> commit. Se ha trabajado sobre lo que hay, y donde el plan decía "ampliar", aquí se ha creado.

### 5.1. Fuentes de cualquier origen: PDF, DOCX y URL (Bloque 1)

**Punto de partida verificado.** `POST /api/fuentes` y `POST /api/fuentes/upload` ya eran
independientes del vault antes de esta tanda: el vault solo entra como contexto opcional al
construir el prompt. Lo que faltaba era ampliar formatos y decirlo en la interfaz.

| Decisión | Alternativa descartada | Motivo |
|---|---|---|
| **PDF con `pypdf` 6.18.1** | `pdfplumber` 0.11.10 | pypdf publica versiones cada pocas semanas (6.18.1 es del 11 de septiembre de 2026), es puro Python y extrae prosa corrida sin problema. La ventaja de pdfplumber son las tablas y el posicionamiento por carácter, que aquí no hacen falta, y arrastra `pdfminer.six`. Si algún día entra un informe con tablas densas, se cambia una función en `backend/extractores.py`. |
| **DOCX con `python-docx` 1.2.0** | los forks `python-docx-oss` y `python-docx-ng` | La 1.2.0 es de junio de 2025 y no ha habido versión posterior, pero sigue marcada como estable, sin aviso de abandono, y hace lo único que se le pide. Los forks existen por si en el futuro deja de instalar en una versión nueva de Python; hoy no aportan nada. Se recorren párrafos y tablas en orden de documento, no párrafos primero y tablas después. |
| **URL con `trafilatura` 2.2.0** | `readability-lxml` 0.9 | Sí compensa construirlo: son unas treinta líneas y evita copiar a mano cada newsletter. trafilatura 2.2.0 es de julio de 2026, y en su propio benchmark y en la evaluación de Sandia de 2024 obtiene F1 de 0,958 frente a 0,922 de readability-lxml, con caída automática a readability y jusText cuando su extractor devuelve poco. Coste: instala `lxml`, `courlan`, `htmldate` y `justext`. La descarga va con `httpx`, que ya hacía falta para el cliente de pruebas de FastAPI. |
| **Mínimo de 300 palabras después de extraer y limpiar** | contar antes | Un PDF cuenta palabras raras antes de quitar guiones de corte de línea y espacios múltiples. `extractores.limpiar` pasa antes de `validar_minimo`. |
| **`origen_tipo` admite `url`** | reutilizar `upload` | El origen se guarda como trazabilidad, y un enlace no es un archivo. Como SQLite no permite cambiar un CHECK con `ALTER TABLE`, se añadió `db/migrar.py`, idempotente, con el procedimiento de doce pasos de la documentación de SQLite. Un primer intento que renombraba la tabla vieja antes de crear la nueva rompía la clave foránea de `post_fuente` (SQLite reescribe las referencias al renombrar desde 3.26); se detectó en la base real, se restauró de la copia de seguridad y se corrigió. |
| **Copy en el bloque "Añadir fuente"** | nada | Una frase dice que el texto puede venir de cualquier sitio y que el origen no cambia el proceso. Es lo que ya hacía la lógica; ahora lo dice la pantalla. |

Sin construir, a propósito: OCR de PDF escaneado (el sistema avisa de que no hay texto
extraíble), y descarga de URL que apunte a un PDF (se pide subirlo como archivo). Las dos son
ampliaciones de una función, no cambios de diseño.

Cobertura en `tests/test_flujo.py`: subida de PDF y DOCX, PDF corto rechazado por el mínimo,
formato no admitido, ingesta por URL con la descarga sustituida por HTML local, URL sin
`http` rechazada, y flujo completo hasta `/api/posts/generar` en modo demo a partir del PDF.

### 5.2. Algoritmo de LinkedIn y señales de texto generado (Bloque 2)

> Historial: esta es la primera investigación del algoritmo que queda registrada en el repo.
> No había una tabla anterior que profundizar. Todo lo de abajo lleva su fuente y su nivel de
> confianza. Regla epistémica que gobierna la sección: **oficial** es solo lo que publica
> LinkedIn (blog de ingeniería, blog de producto, papers propios). Lo demás es consenso de
> terceros en una zona muy contaminada por SEO, y se trata como tal.

**Lo que LinkedIn dice de forma oficial, verificado el 13 de septiembre de 2026**

| Fuente | Fecha | Qué dice | Qué NO dice |
|---|---|---|---|
| Blog de ingeniería, *Understanding dwell time to improve LinkedIn feed ranking* (Dangi, Jia, Somaiya, Xuan) | 12 de mayo de 2020 | El feed usa el tiempo de permanencia en dos formas: "en el feed" (cuando al menos la mitad del post es visible) y "tras el clic". Modelan P(skip) con un umbral único que sirve igual para texto, imagen y vídeo. | Ninguna cifra de longitud, formato ni hora. |
| arXiv 2501.16450, *360Brew: A Decoder-only Foundation Model for Personalized Ranking and Recommendation* (Firooz et al., LinkedIn) | enero de 2025, retirado después por un problema de licencia | Un solo modelo de 150 mil millones de parámetros con interfaz textual sustituye a los rankers fragmentados. El texto del post entra en el prompt del ranker. | Nada sobre penalizaciones concretas. |
| Blog de ingeniería, *Engineering the next generation of LinkedIn's Feed* (Hristo Danchev) | 12 de marzo de 2026 | El historial de interacción del miembro se trata como secuencia, no como impresiones independientes. Las acciones que captura: "long dwells, likes, comments, shares". Objetivo: relevancia para el crecimiento profesional del miembro, por encima de la red de contactos. | **Nada** sobre longitud, hashtags, enlaces ni contenido generado por IA. Cualquier cifra que se le atribuya es de terceros. |
| Artículo de Laura Lorenzetti (VP de Editorial global), *Keeping conversations real*, recogido por Social Media Today, TechRadar, Engadget y Fast Company | 20 de mayo de 2026 | Limita la distribución más allá de la red propia de los posts "que parecen generados por IA y no aportan una perspectiva clara", detecta y reduce comentarios automatizados, y añade un botón "seems like AI slop". Cita textual: *"It's ok to use AI to help you write, but your posts and comments need to represent your voice and your perspectives."* | No publica metodología de detección. La cifra de "94 por ciento de precisión" que circula no tiene fuente oficial localizable, y no hay dato de falsos positivos. |

**Consecuencia para el diseño.** La nota de cautela del plan sigue en pie, matizada: LinkedIn
no penaliza un estilo. Penaliza, y desde mayo de 2026 lo dice por escrito, el contenido
genérico sin perspectiva propia, y premia el tiempo de lectura. Por eso la sección nueva del
prompt no está escrita para burlar un detector: está escrita para que cada párrafo lleve algo
que solo Pablo pudo escribir. Los marcadores de IA se vigilan porque son el síntoma más
barato de medir de "genérico", no porque sean el objetivo.

**Terceros con corpus propio, no oficiales**

| Hallazgo | Fuente | Confianza | Uso |
|---|---|---|---|
| Un enlace externo en el cuerpo baja la mediana de alcance un 18,8 por ciento | Richard van der Blom, *Algorithm Insights 2026*, 1,3 millones de posts | media: muestra grande, metodología no pública, autor con producto que vender | criterio A3 del auditor, regla en el prompt |
| Los posts "likely AI" tienen de media un 45 por ciento menos de engagement, con dispersión enorme por sector (de +75 a -80 por ciento) | Originality.AI, 3.368 posts de 99 perfiles, enero a noviembre de 2025 | baja: la clasificación la hace el detector de la propia empresa con umbral 0,5, y el sesgo de selección de perfiles no está controlado | solo como contexto; no se usa ningún número suyo en el código |
| El 81,2 por ciento de 5.000 posts largos de julio de 2026 se clasifican como "likely AI" | Originality.AI, julio de 2026 | baja, mismo detector; no mide engagement | contexto: la línea base del feed ya es genérica, y eso es lo que hace distinguible un post con perspectiva |
| Los ganchos contraintuitivos y de curiosidad rinden 2,3 veces más que el resto; el relato personal genera más comentarios y mensajes; el documento y el carrusel más tiempo de lectura | guías de terceros de 2026 (connectsafely, postiv, dataslayer) sobre muestras de mil posts | baja: sin metodología, y con incentivo de venta | solo como orientación en `ALGORITMO_POR_CATEGORIA`, redactada como observación, no como promesa |
| La vista previa corta el post en torno a los 200 caracteres en escritorio, menos en móvil | consenso de terceros repetido desde 2023 | media: observable a mano, sin cifra oficial | criterio A1: primera frase de 15 palabras como máximo |
| LinkedIn no amplifica el engagement bait ("agree?", "comment below") | comunicado de producto de 2022, reiterado el 20 de mayo de 2026 | alta | criterio A2 |

**Diferenciación por categoría.** No hay evidencia oficial de que un post de "esto es lo que
construí" se rankee con reglas distintas a una tesis o a una idea contraintuitiva; el ranker
es el mismo. Lo que hay es evidencia débil de terceros de que cada formato produce un tipo de
señal distinto (comentarios, guardados, tiempo de lectura). Se ha añadido
`ALGORITMO_POR_CATEGORIA` en `prompt_builder.py` con una frase por categoría, redactada como
orientación de apertura y de dónde poner el dato, sin prometer rendimiento. Se revierte
borrando el diccionario.

**Señales de texto generado, con su fuente**

| Señal | Fuente | Confianza | Dónde vive |
|---|---|---|---|
| Léxico sobreusado: *tapestry, intricate, camaraderie* a más de 100 veces la frecuencia humana; *delve, landscape, foster, realm, harness, pivotal, crucial, testament, robust, seamless, multifaceted, furthermore, additionally* como marcadores repetidos en todas las listas de 2026 | Reinhart et al. 2024, *Do LLMs write like humans?*, arXiv 2410.16107 (corpus paralelo, 66 rasgos de Biber, precisión 93-98 por ciento); listas de terceros de 2026 sin metodología (contentbeta, oliviacal, ruben.substack) | alta para el mecanismo, media para cada palabra concreta | `LEXICO_IA_EN/ES` en `auditor.py`, sección `MARCADORES_IA` del prompt |
| Rasgos gramaticales: cláusulas de participio de presente a 2-5 veces la tasa humana, nominalizaciones a 1,5-2 veces, cláusulas con *that* como sujeto a 2,6-3,3 veces | Reinhart et al. 2024 | alta | solo en el prompt; medirlos bien exige un parser, y no compensa |
| Aperturas de relleno: *it's worth noting, it's important to note, in today's..., let's dive in, picture this, ever wondered, here's the thing* | listas de terceros de 2026, coincidentes entre sí | media | `APERTURAS_PROHIBIDAS_EN/ES`: se comprueban al inicio de cada línea, no solo del post. *Furthermore* y *it's worth noting* encajan aquí, no merecen categoría propia: son transiciones de relleno, no ganchos |
| Estructuras: *it's not X, it's Y*; *No X. No Y. Just Z.*; líneas de una palabra apiladas; tríadas de la misma longitud | listas de terceros de 2026 | media | `PATRONES_IA` en el auditor (regex, heurístico) y prompt |
| Burstiness: los humanos muestran más varianza de longitud de frase; los modelos grandes convergen hacia la varianza humana, así que el rasgo pierde poder de detección con cada generación | arXiv 2310.05030 (Counter Turing Test), estudios estilométricos 2024-2025 | media para el mecanismo, **baja para cualquier umbral**: no existe uno universal; el "desviación típica mayor que 7 palabras" que circula sale de blogs de detección, no de un paper | criterio 2.3 nuevo con umbral 7, marcado como orientativo. Los criterios 2, 2.1 y 2.2 anteriores miden extremos y proporciones, no dispersión: no capturaban burstiness, solo su presencia en dos frases. El Bloque 3 debe recalibrar el umbral con posts reales de Pablo |
| Penalización de alcance medible para posts sobre-plantillados | buscado explícitamente | **no encontrado** con metodología que resista lectura crítica. Lo más cercano es el estudio de Originality.AI de 2025, cuya variable independiente es la salida de su propio detector, no la plantilla. No se registra como hallazgo | nada |

**Qué cambió en el código**

- `backend/auditor.py`: criterio 2.3 (desviación típica de longitud de frase), bloque IA (IA1 léxico,
  IA2 aperturas, IA3 estructuras), bloque algoritmo (A1 primera frase, A2 cebo, A3 enlaces, A4
  hashtags). Cada criterio lleva `bloque`. **El veredicto de regenerar sigue dependiendo solo de
  la rúbrica de voz**, como pide §10 del voice profile; los otros dos bloques se informan aparte
  con `fallos_ia` y `fallos_algoritmo`. Un borrador limpio de prueba da cero en los dos.
- `backend/prompt_builder.py`: `ALGORITMO_COMUN`, `ALGORITMO_POR_CATEGORIA` y `MARCADORES_IA`,
  insertados entre ANTI-ALUCINACIÓN y PROHIBIDO. El prompt de prueba pasa de 10.101 a 12.758
  caracteres.
- Exclusiones deliberadas de las listas: *landscape* se prohíbe pero *market* no; *robust* sí,
  *navigate* solo como verbo; en español no se prohíbe *además* suelto (Pablo lo usa), solo
  *además de esto* y *asimismo*. Si un post real de Pablo cae en alguna de estas listas, la
  lista está mal, no el post: se corrige la lista.

### 5.3. Voice profile v4, calibrado con dos posts reales (Bloque 3)

**Muestra.** Dos posts de LinkedIn de Pablo, en inglés, ambos de categoría tesis/idea (Fed y
comunicación; poder global y chips). No hay ningún post de `deliverable` en la muestra, así
que para esa categoría E sigue heredando las reglas de v3. Pablo no ha confirmado si se
escribieron sin ayuda de un modelo: **no se han registrado como `muestra_control`** (además,
el endpoint `/api/muestras` que el plan daba por hecho no existe en el repo). Dos posts son
una muestra pequeña. Todo lo de abajo es una primera corrección de v3, no un techo.

**Medido con `backend/auditor.py` contra los objetivos de v3**

| Métrica | Objetivo v3 (E) | Post 1 | Post 2 | Decisión v4 |
|---|---|---|---|---|
| Longitud media de frase | 16-18 | 15,3 | 18,4 | 15-18, tolerancia ±3 |
| Mediana | 15-16 | 15 | 15 | 15 |
| Desviación típica (burstiness) | sin objetivo; §5.2 puso 7 orientativo | 9,0 | 11,0 | ≥8 |
| Frases de ≤6 palabras | 10-15 % | 17 % | 4 % | 3-20 % |
| Frases de ≥35 palabras | ≤5 % | 4 % | 15 % | ≤15 % |
| Párrafo | 35-50 palabras | media 33, mediana 18, máx. 95 | media 33, mediana 23, máx. 72 | mediana 18-23: líneas sueltas más uno o dos bloques de 60-95 |
| Primera persona | 30-45 /1k | 3 | 8 | 0-15, una marca explícita de opinión por post |
| Segunda persona | sin objetivo | 11 | 8 | 3-20, criterio 3.1 nuevo |
| Interrogaciones | exactamente 1 | 4 | 3 | 2-4: autopreguntas puente más la final |
| Glosas entre paréntesis | 0 (rasgo de A) | 2 | 3 | ≤3, sale de `CONTAMINANTES` y pasa a criterio 6.2 |
| Guion largo, punto y coma, emoji | 0 | 0, 0, 0 | 0, 1, 0 | sin cambio |
| Cierre marcado | obligatorio | ninguno (remate de una línea + pregunta) | "In conclusion" | "in conclusion" entra en `MARCADORES_CIERRE` y sale de las aperturas prohibidas; el remate de una línea también vale |
| Hashtags | no regulado | 0 | 6 inline como énfasis | 0 en E: es el único hábito real que §5.2 desaconseja |
| Mayúsculas como énfasis | prohibidas (rasgo de B) | COMMUNICATION | CHIPS | una palabra por post como remate |

La desviación más grande y consistente es la primera persona: v3 pedía 30-45 por mil y los
posts reales dan 3 y 8. La Config E de v3 se derivó de A y B sobre el papel; en público Pablo
escribe como analista que expone y se dirige al lector con cartera, no como narrador. Es el
cambio que más afecta al prompt.

**Lo que los números no capturan, y entra en v4 como texto**

- Apertura en dos frases con giro contraintuitivo: "X won't be A. It'll be B." Primera frase de
  15 y 12 palabras.
- Un marco de fuera de las finanzas para explicar el mecanismo, desarrollado en un párrafo:
  Maradona en 1986, la escalera mecánica, la escala en Alaska.
- Ancla en un evento de "last week / this week" con nombre y cargo, una o dos cifras, y una
  institución citada inline como fuente. Ningún enlace.
- Autopreguntas como bisagra entre secciones, no como recurso retórico suelto.
- Conectores adversativos como motor, igual que en D: However, Nevertheless, Otherwise, Hence.
- Remate de una línea de ≤10 palabras antes de la pregunta final, y la pregunta pide una
  decisión al lector, no una opinión.
- Cero anécdota personal, cero emoción declarada, cero autopromoción.
- Inglés no nativo con erratas: se corrige la errata mecánica, no la sintaxis.

**Tensión con §5.2, resuelta a favor del algoritmo.** El post 1 dice "navigate this chaotic
macro landscape" y el post 2 "a new paradigm": son tres de las palabras que más delatan texto
genérico según la literatura de 2026. Se mantienen prohibidas en v4 y en el auditor aunque
Pablo las haya usado. Es la única regla de E que corrige al autor en vez de imitarlo, y está
dicha así en el propio voice profile. La regla de §5.2 ("si un post real cae en la lista, la
lista está mal") se matiza: aplica al léxico de relleno, no a los tres marcadores fuertes.

**Cambios en código.** `voice/voice_profile_v4.txt` nuevo, v3 intacto. `config.json`,
`config.example.json` y `backend/config.py` apuntan a v4. `prompt_builder.ruta_voice()` lee
la versión de `config.json` en vez de tener el nombre de archivo fijo; los OBJETIVOS
NUMÉRICOS del prompt y las REGLAS DE CIERRE se reescribieron con los valores de la tabla.
`auditor.py`: umbrales nuevos, criterio 3.1 (segunda persona), 6.1 pasa a rango 2-4, 6.2
(glosas) nuevo. `demo/datos_demo.py` conserva "v3" en el post ficticio porque es un registro
histórico, no configuración.

**Pendiente, fuera de esta sesión.** Validar v4 con el test ciego exige generar borradores
reales, que el ALCANCE de esta sesión prohíbe. Cuando haya un tercer y cuarto post reales,
sobre todo uno de `deliverable`, repetir esta tabla y ajustar.
