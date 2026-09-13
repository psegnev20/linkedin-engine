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
