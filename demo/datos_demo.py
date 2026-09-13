"""
Dataset ficticio para la demo pública (Bloque 8).

Ninguna línea de este archivo procede del vault real. Los nombres, cifras y
fechas están inventados. Es lo único que se despliega en Render.
"""

FUENTES_DEMO = [
    {
        "categoria": "deliverable",
        "titulo": "Demo: comparativa de dos métodos de valoración sobre una cartera ficticia",
        "idioma": "es",
        "origen_tipo": "vault_file",
        "origen_ref": "demo/notas/entregable_semana_ficticia.md",
        "tags": "demo,valoracion",
        "contenido": (
            "Contenido ficticio de demostración. El entregable consistía en aplicar dos métodos de "
            "valoración distintos sobre la misma cartera inventada de cinco compañías y comparar "
            "cuál de los dos produce estimaciones más estables cuando se mueven los supuestos.\n\n"
            "El primer método fue un descuento de flujos de caja libres a diez años con valor "
            "terminal por crecimiento perpetuo. El segundo fue un modelo de exceso de retorno sobre "
            "el valor contable, que traslada el peso del cálculo desde la proyección de flujos "
            "hacia la rentabilidad sobre fondos propios. La cartera ficticia mezclaba tres "
            "compañías de crecimiento bajo y dos de crecimiento alto, para que el contraste entre "
            "métodos se viera con claridad.\n\n"
            "El procedimiento fue idéntico en los dos casos. Fijé un coste de capital del ocho por "
            "ciento para todas las compañías, proyecté diez ejercicios, y después repetí el "
            "cálculo moviendo un solo supuesto cada vez. El objetivo no era obtener un precio "
            "objetivo, sino medir cuánto se mueve el resultado por cada punto de cambio en el "
            "supuesto de entrada.\n\n"
            "El resultado inventado para esta demo es el siguiente. En las compañías de "
            "crecimiento bajo los dos métodos convergen dentro de un margen del seis por ciento. "
            "En las de crecimiento alto se separan hasta un treinta y cuatro por ciento, porque el "
            "descuento de flujos concentra el valor en el periodo terminal mientras el modelo de "
            "exceso de retorno lo distribuye a lo largo de la proyección.\n\n"
            "Lo que este entregable no cubre. No incluye compañías con fondos propios negativos, "
            "donde el segundo método directamente no aplica. Tampoco contrasta los resultados con "
            "precios reales de mercado, porque la cartera no existe. Queda pendiente repetir el "
            "ejercicio con datos históricos verificables."
        ),
    },
    {
        "categoria": "tesis_noticia",
        "titulo": "Demo: tesis inventada sobre el ciclo de inventarios de un sector ficticio",
        "idioma": "es",
        "origen_tipo": "llm_summary",
        "origen_ref": None,
        "tags": "demo,macro",
        "contenido": (
            "Contenido ficticio de demostración. La tesis inventada sostiene que el ciclo de "
            "inventarios de un sector manufacturero imaginario adelanta entre dos y tres trimestres "
            "los cambios de dirección en sus márgenes operativos, y que el mercado trata ese dato "
            "como ruido cuando en realidad es señal.\n\n"
            "El activo de la tesis es un índice sectorial inventado. El catalizador son las "
            "publicaciones trimestrales de inventarios. La invalidación sería dos trimestres "
            "consecutivos en los que el inventario suba y el margen suba con él.\n\n"
            "El mecanismo propuesto es el siguiente. Cuando la demanda se enfría, las compañías "
            "tardan en ajustar la producción porque los contratos de suministro ya están firmados. "
            "El inventario se acumula primero y el descuento en precio llega después, con el "
            "retraso que imponen los ciclos de facturación. El margen recoge ese descuento un par "
            "de trimestres más tarde. No es una correlación encontrada por casualidad, es una "
            "consecuencia del orden temporal de las decisiones dentro de la empresa.\n\n"
            "Los datos inventados para esta demo apuntan a que el inventario del sector lleva tres "
            "trimestres subiendo mientras el margen sigue plano, y que las estimaciones de consenso "
            "todavía no recogen esa divergencia.\n\n"
            "El riesgo asimétrico está en la composición del inventario. Si el aumento se "
            "concentra en materia prima y no en producto terminado, el mecanismo descrito no aplica "
            "y la señal es falsa.\n\n"
            "Lo que la tesis no cubre. No incorpora el efecto de los tipos de cambio sobre el coste "
            "de aprovisionamiento, ni los cambios de mezcla de producto dentro de cada compañía."
        ),
    },
]

POSTS_DEMO = [
    {
        "idioma": "en",
        "voice_profile_version": "v3",
        "prompt_usado": (
            "[Prompt de demostración. En el sistema real este campo guarda el prompt completo "
            "realmente ejecutado, con el bloque del voice profile y las fuentes incrustadas.]"
        ),
        "texto_borrador": (
            "I ran the same portfolio through two valuation methods last week, and the gap between them was much bigger than I expected.\n\n"
            "The first was a discounted cash flow model. The second was a residual income model, which moves the weight of the calculation away from my cash flow projection and onto return on equity. Same companies, same cost of capital, same ten year horizon.\n\n"
            "On the low growth names my two outputs land within six percent of each other. On the high growth names they diverge by thirty four percent. That gap is not a rounding problem, because the discounted cash flow model parks most of the value in the terminal period, which means the output I get is mostly a statement about year eleven onward.\n\n"
            "So the method is not neutral. It carries an assumption about where value sits, and that assumption does more work than the inputs I spent the whole week refining.\n\n"
            "What this does not cover. I left out companies with negative book equity, where the residual income model simply does not apply. I also never checked either output against a real market price, because the portfolio was built for the test.\n\n"
            "Above all, the useful result was not a number. It was learning which method breaks first, and on what kind of business.\n\n"
            "Which of the two would you trust on a high growth name?\n\n"
            "Fuentes:\n- Demo: comparativa de dos metodos de valoracion sobre una cartera ficticia"
        ),
        "fuente_indices": [0],
    }
]
