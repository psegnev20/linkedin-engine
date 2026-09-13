"""
Filas de ejemplo para probar el sistema sin tocar el vault real (Bloque 1).

Una fuente por categoría. Todas superan el mínimo de 300 palabras de §2.2, así
que sirven también para comprobar que el validador deja pasar lo que debe.
"""

FUENTES_EJEMPLO = [
    {
        "categoria": "deliverable",
        "titulo": "Cierre de W3: modelo de descuento de flujos sobre tres compañías del S&P 500",
        "idioma": "es",
        "origen_tipo": "vault_file",
        "origen_ref": "200_CALENDAR/cycles/cycle_note_quant_finance_1.md",
        "tags": "valoracion,dcf,w3",
        "contenido": (
            "El entregable de la semana 3 era construir un modelo de descuento de flujos de caja "
            "libres sobre tres compañías del S&P 500 y contrastar el valor obtenido con el precio "
            "de mercado del 21 de agosto de 2026. Elegí tres perfiles deliberadamente distintos: "
            "una industrial madura con crecimiento de un dígito bajo, una compañía de software con "
            "márgenes altos y reinversión agresiva, y una utility regulada. La intención no era "
            "acertar el precio, sino ver dónde se rompe el modelo según el tipo de negocio.\n\n"
            "El proceso fue el mismo en los tres casos. Normalicé el flujo de caja libre de los "
            "últimos cinco ejercicios, separé el capex de mantenimiento del capex de crecimiento "
            "leyendo las notas del 10-K, proyecté diez años y cerré con un valor terminal por "
            "crecimiento perpetuo. El coste de capital lo calculé con un tipo libre de riesgo del "
            "4,2 por ciento sobre el bono a diez años, una prima de mercado del 5 por ciento y "
            "betas a cinco años frente al índice.\n\n"
            "El resultado relevante no es la cifra de valor intrínseco. Es la sensibilidad. En la "
            "industrial, mover el crecimiento perpetuo del 2,0 al 2,5 por ciento cambia el valor "
            "por acción un 11 por ciento. En la compañía de software, el mismo movimiento lo cambia "
            "un 29 por ciento, porque una fracción mucho mayor del valor vive en el valor terminal. "
            "Eso significa que en negocios de crecimiento alto el modelo no está valorando el "
            "negocio: está valorando mi supuesto sobre el año once en adelante.\n\n"
            "Lo que el entregable no cubre. No modelé escenarios de recesión ni cambios de "
            "estructura de capital, y el capex de mantenimiento es una estimación mía a partir de "
            "la amortización, no un dato reportado. Tampoco contrasté los resultados con consenso "
            "de analistas, a propósito, para no anclarme antes de terminar. Queda pendiente repetir "
            "el ejercicio con un modelo de exceso de retorno y comparar cuál de los dos es más "
            "estable ante los mismos cambios de supuestos."
        ),
    },
    {
        "categoria": "tesis_noticia",
        "titulo": "Tesis: el diferencial de tipos reales EEUU-Eurozona y el suelo del EURUSD",
        "idioma": "es",
        "origen_tipo": "llm_summary",
        "origen_ref": None,
        "tags": "macro,fx,tipos-reales",
        "contenido": (
            "La tesis es que el diferencial de tipos reales a dos años entre Estados Unidos y la "
            "Eurozona explica la mayor parte del movimiento del EURUSD en el horizonte de tres a "
            "seis meses, y que el nivel actual de ese diferencial no justifica el precio al que "
            "cotiza el par. El activo es el EURUSD. El catalizador es la secuencia de reuniones de "
            "la Fed y del BCE del último trimestre de 2026. La invalidación es un dato de inflación "
            "subyacente en la Eurozona que rompa la trayectoria descendente dos meses seguidos.\n\n"
            "El mecanismo es directo. El tipo real es el tipo nominal menos la inflación esperada. "
            "Cuando el tipo real estadounidense sube frente al europeo, el capital se mueve hacia "
            "el activo que paga más en términos reales, y esa demanda de dólares presiona al euro "
            "a la baja. Es el mecanismo de transmisión monetaria aplicado al tipo de cambio, no una "
            "correlación estadística encontrada por casualidad.\n\n"
            "Lo que dicen los datos. El diferencial de tipos reales a dos años se ha estrechado "
            "unos 60 puntos básicos desde junio, mientras el par se ha movido menos de lo que ese "
            "estrechamiento implicaría históricamente. La lectura es que el mercado sigue "
            "descontando un ciclo de recortes europeo más agresivo del que los datos de actividad "
            "respaldan. El PMI compuesto de la Eurozona lleva tres lecturas por encima de 50.\n\n"
            "Riesgos asimétricos. El riesgo de la tesis no es que el diferencial se mueva en "
            "contra, es que deje de explicar el par. Eso ocurre cuando entra un factor de refugio: "
            "un episodio de estrés en crédito o un evento geopolítico hacen que el dólar se aprecie "
            "por demanda de liquidez, no por tipos. En ese escenario el diferencial puede moverse a "
            "favor del euro y el par caer igualmente.\n\n"
            "Lo que la tesis no cubre. No incorpora flujos de cobertura de carteras institucionales "
            "ni el posicionamiento especulativo del informe COT, que son precisamente las dos "
            "variables que más pesan cuando el movimiento se acelera."
        ),
    },
    {
        "categoria": "idea",
        "titulo": "Idea: por qué los checklists de mi ciclo funcionan mejor que mis objetivos anuales",
        "idioma": "es",
        "origen_tipo": "manual",
        "origen_ref": "300_EFFORTS/302_LINKEDIN_CONTENT/ideas4posts/",
        "tags": "sistemas,productividad,ciclos",
        "contenido": (
            "La idea de partida es que llevo dos años fijando objetivos a doce meses y cumpliendo "
            "una fracción pequeña de ellos, y que desde que trabajo en ciclos cerrados de doce "
            "semanas con checklist semanal la tasa de cierre ha cambiado lo bastante como para que "
            "merezca la pena explicar por qué.\n\n"
            "El problema del objetivo anual no es la ambición, es la ausencia de fricción. Un "
            "objetivo a doce meses no falla nunca en el momento presente. Siempre queda tiempo, así "
            "que ningún día concreto es el día en que se incumple. Un checklist semanal invierte "
            "esa lógica: el domingo el ítem está marcado o no está marcado, y no hay una tercera "
            "opción. La información llega en siete días en vez de en trescientos sesenta y cinco.\n\n"
            "El segundo efecto es sobre el diseño del propio objetivo. Cuando tienes que escribir "
            "el entregable de la semana, no puedes escribir aprender valoración de empresas. Tienes "
            "que escribir modelo de descuento de flujos sobre tres compañías, con supuestos "
            "documentados. La granularidad semanal fuerza a convertir la intención en un artefacto "
            "verificable, y esa conversión es donde se cae la mitad de los objetivos que parecían "
            "razonables en enero.\n\n"
            "El tercer efecto es el que no esperaba. Al tener el registro semanal, los errores "
            "dejaron de ser identidad y pasaron a ser datos. Una semana con tres de seis ítems "
            "cerrados no es una semana mala, es una semana con información sobre mi estimación de "
            "tiempo. La sobreestimación temporal aparece por escrito y deja de ser una sensación.\n\n"
            "Lo que esto no resuelve. El ciclo de doce semanas no ayuda con decisiones que "
            "requieren horizontes largos, como en qué especializarse profesionalmente. Ahí el "
            "checklist no sirve: no hay entregable semanal que resuelva una pregunta de dos años. "
            "Sigo sin tener un método para ese tipo de decisión y no voy a fingir que el sistema "
            "lo cubre."
        ),
    },
]
