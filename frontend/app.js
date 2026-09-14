/* linkedin-engine — dashboard
   Sin framework y sin build. Un objeto `estado` en memoria, y funciones que
   redibujan el panel de trabajo cuando ese objeto cambia. */

const estado = {
  fuentes: [],
  ejeId: null,
  contextoIds: [],
  rutas: [],
  config: null,
  prompt: null,
  paso: 1,
};

const $ = (sel) => document.querySelector(sel);

async function api(ruta, opciones = {}) {
  const res = await fetch(ruta, opciones);
  if (!res.ok) {
    let detalle = res.statusText;
    try {
      detalle = (await res.json()).detail || detalle;
    } catch (e) {
      /* respuesta sin cuerpo JSON */
    }
    throw new Error(detalle);
  }
  return res.status === 204 ? null : res.json();
}

function escapar(texto) {
  const d = document.createElement("div");
  d.textContent = texto == null ? "" : String(texto);
  return d.innerHTML;
}

/* ---------------------------------------------------------------- estado */

async function cargarConfig() {
  estado.config = await api("/api/config");
  const c = estado.config;
  const motor = c.modo_demo
    ? '<span class="mal">demo</span>'
    : c.cli_disponible
    ? '<span class="bien">Claude Code</span>'
    : '<span class="mal">CLI no encontrado</span>';
  const vault = c.vault_configurado
    ? '<span class="bien">configurado</span>'
    : '<span class="mal">sin configurar</span>';
  $("#estado").innerHTML = `motor ${motor} &nbsp; vault ${vault} &nbsp; perfil ${escapar(
    c.post.voice_profile_version
  )}/${escapar(c.post.voice_config)} &nbsp; idioma ${escapar(c.post.idioma_por_defecto)}`;
}

async function cargarFuentes() {
  estado.fuentes = await api("/api/fuentes?estado=disponible");
  dibujarFuentes();
}

async function cargarRutas() {
  const datos = await api("/api/config/fuentes-accesibles");
  estado.rutas = datos.rutas;
  $("#rutas-texto").value = datos.rutas.join("\n");
  const faltan = (datos.detalle || []).filter((d) => !d.existe).map((d) => d.ruta);
  $("#rutas-aviso").textContent = faltan.length
    ? `No existen en el vault: ${faltan.join(", ")}`
    : "";
}

/* -------------------------------------------------------------- fuentes */

function dibujarFuentes() {
  const cont = $("#lista-fuentes");
  if (!estado.fuentes.length) {
    cont.innerHTML =
      '<div class="vacio">No hay fuentes disponibles. Añade una desde el bloque de abajo.</div>';
    return;
  }
  cont.innerHTML = estado.fuentes
    .map((f) => {
      const esEje = f.id === estado.ejeId;
      const esCtx = estado.contextoIds.includes(f.id);
      const clase = esEje ? "fuente eje" : esCtx ? "fuente contexto" : "fuente";
      const rol = esEje ? "eje del post" : esCtx ? "contexto" : "";
      return `<article class="${clase}" data-id="${f.id}">
        <div class="titulo">${escapar(f.titulo)}</div>
        <div class="meta">${escapar(f.categoria)} / ${escapar(f.idioma)} / ${f.palabras} palabras${
        rol ? ` / <span class="rol">${rol}</span>` : ""
      }</div>
        <div class="resumen">${escapar(f.resumen)}</div>
      </article>`;
    })
    .join("");

  cont.querySelectorAll(".fuente").forEach((el) => {
    el.addEventListener("click", () => alternarFuente(Number(el.dataset.id)));
  });
}

function alternarFuente(id) {
  if (estado.ejeId === id) {
    estado.ejeId = null;
  } else if (estado.contextoIds.includes(id)) {
    estado.contextoIds = estado.contextoIds.filter((x) => x !== id);
  } else if (estado.ejeId === null) {
    estado.ejeId = id;
  } else {
    estado.contextoIds.push(id);
  }
  estado.prompt = null;
  estado.paso = 1;
  dibujarFuentes();
  dibujarTrabajo();
}

/* ------------------------------------------------------ panel de trabajo */

function barraPasos(actual) {
  const pasos = ["1 elegir fuentes", "2 revisar prompt", "3 borrador"];
  return `<div class="pasos">${pasos
    .map((p, i) => {
      const n = i + 1;
      const clase = n === actual ? "actual" : n < actual ? "hecho" : "";
      return `<span class="${clase}">${p}</span>`;
    })
    .join("")}</div>`;
}

function dibujarTrabajo() {
  const t = $("#trabajo");
  if (!estado.ejeId) {
    t.innerHTML =
      barraPasos(1) +
      '<div class="vacio">Elige una fuente de la izquierda para empezar. La primera que marques es el eje del post. Las siguientes entran como contexto.</div>';
    return;
  }
  const eje = estado.fuentes.find((f) => f.id === estado.ejeId);
  const ctx = estado.contextoIds
    .map((id) => estado.fuentes.find((f) => f.id === id))
    .filter(Boolean);

  t.innerHTML =
    barraPasos(1) +
    `<h3>${escapar(eje.titulo)}</h3>
     <p class="nota">Eje del post. Categoría ${escapar(eje.categoria)}, ${eje.palabras} palabras.
     ${ctx.length ? `Contexto añadido: ${ctx.map((c) => escapar(c.titulo)).join(", ")}.` : "Sin contexto adicional."}</p>

     <label for="idioma-post">Idioma del post</label>
     <select id="idioma-post">
       <option value="en">en</option>
       <option value="es">es</option>
     </select>

     <label for="instruccion">Instrucción adicional para este post</label>
     <input type="text" id="instruccion" placeholder="Opcional. Por ejemplo: enfoca el ángulo en el riesgo, no en el retorno">

     <label for="rutas-post">Rutas del vault a leer para este post</label>
     <textarea id="rutas-post" rows="3">${escapar(estado.rutas.join("\n"))}</textarea>
     <p class="nota">Se leen solo al pulsar el botón. Una ruta por línea.</p>

     <div class="acciones">
       <button id="btn-prompt">Construir prompt</button>
       <span id="aviso-prompt" class="nota"></span>
     </div>`;

  $("#idioma-post").value = estado.config?.post?.idioma_por_defecto || "en";
  $("#btn-prompt").addEventListener("click", construirPrompt);
}

async function construirPrompt() {
  const boton = $("#btn-prompt");
  boton.disabled = true;
  $("#aviso-prompt").textContent = "leyendo vault y montando prompt";

  const cuerpo = {
    fuente_eje_id: estado.ejeId,
    fuentes_contexto_ids: estado.contextoIds,
    rutas_vault: $("#rutas-post")
      .value.split("\n")
      .map((r) => r.trim())
      .filter(Boolean),
    idioma: $("#idioma-post").value,
    instruccion_extra: $("#instruccion").value.trim() || null,
  };

  try {
    const datos = await api("/api/posts/preview-prompt", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(cuerpo),
    });
    estado.prompt = datos;
    estado.idioma = cuerpo.idioma;
    estado.paso = 2;
    dibujarPrompt(datos);
  } catch (e) {
    $("#aviso-prompt").textContent = e.message;
    boton.disabled = false;
  }
}

function dibujarPrompt(datos) {
  const v = datos.contexto_vault;
  const leidos = v.archivos_leidos.length
    ? `Leídos del vault: ${v.archivos_leidos.map(escapar).join(", ")}. ${v.chars} caracteres.`
    : "No se leyó ningún archivo del vault.";
  const omitidos = v.omitidos.length
    ? `<div class="aviso">Rutas omitidas: ${v.omitidos
        .map((o) => `${escapar(o.ruta)} (${escapar(o.motivo)})`)
        .join(", ")}</div>`
    : "";
  const truncado = v.truncado
    ? '<div class="aviso">Parte del contexto se truncó por los límites de lectura.</div>'
    : "";

  $("#trabajo").innerHTML =
    barraPasos(2) +
    `<h3>Prompt</h3>
     <p class="nota">${leidos} El prompt que se ejecuta es exactamente el que quede en este cuadro.</p>
     ${omitidos}${truncado}
     <textarea id="prompt-texto" rows="22">${escapar(datos.prompt)}</textarea>
     <p class="nota" id="contador">${datos.caracteres} caracteres</p>
     <div class="acciones">
       <button id="btn-generar">Generar borrador</button>
       <button id="btn-volver" class="secundario">Volver</button>
       <span id="aviso-generar" class="nota"></span>
     </div>`;

  $("#prompt-texto").addEventListener("input", (e) => {
    $("#contador").textContent = `${e.target.value.length} caracteres`;
  });
  $("#btn-generar").addEventListener("click", generar);
  $("#btn-volver").addEventListener("click", () => {
    estado.paso = 1;
    dibujarTrabajo();
  });
}

async function generar() {
  const boton = $("#btn-generar");
  boton.disabled = true;
  $("#aviso-generar").innerHTML =
    '<span class="cargando">generando, esto tarda entre veinte segundos y un par de minutos</span>';

  try {
    const datos = await api("/api/posts/generar", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        prompt: $("#prompt-texto").value,
        fuente_eje_id: estado.ejeId,
        fuentes_contexto_ids: estado.contextoIds,
        idioma: estado.idioma,
      }),
    });
    estado.paso = 3;
    dibujarBorrador(datos);
    estado.ejeId = null;
    estado.contextoIds = [];
    await cargarFuentes();
  } catch (e) {
    $("#aviso-generar").textContent = e.message;
    boton.disabled = false;
  }
}

function filaAuditoria(c) {
  const marca =
    c.pasa === true
      ? '<span class="pasa">cumple</span>'
      : c.pasa === false
      ? '<span class="falla">falla</span>'
      : '<span class="manual">manual</span>';
  return `<tr class="bloque-${escapar(c.bloque || "voz")}">
    <td class="num">${escapar(c.n)}</td>
    <td>${escapar(c.criterio)}${c.nota ? `<br><span class="nota">${escapar(c.nota)}</span>` : ""}</td>
    <td class="num">${escapar(c.valor)}</td>
    <td class="num">${escapar(c.umbral)}</td>
    <td>${marca}</td>
  </tr>`;
}

function dibujarBorrador(datos) {
  const a = datos.auditoria;
  const veredicto =
    a.fallos >= 2
      ? `<div class="aviso">${a.fallos} criterios medibles fallan. La rúbrica dice que con dos o más no es tu voz: regenera antes de publicar.</div>`
      : `<p class="nota">${a.fallos} criterios medibles fallan. Por debajo del umbral de regeneración, pero la Config E sigue sin validar: léelo entero antes de publicar.</p>`;

  const aviso_demo =
    datos.modo === "demo"
      ? '<div class="aviso">Modo demo. Este texto no viene de Claude Code.</div>'
      : "";

  $("#trabajo").innerHTML =
    barraPasos(3) +
    `<h3>Borrador</h3>
     ${aviso_demo}
     <div class="borrador" id="texto-borrador">${escapar(datos.texto_borrador)}</div>
     <div class="acciones">
       <button id="btn-copiar">Copiar al portapapeles</button>
       <a href="historico.html" class="nota">Ver en el histórico</a>
     </div>

     <h3>Auditoría contra la rúbrica del voice profile</h3>
     ${veredicto}
     <p class="nota">${a.caracteres} caracteres, ${a.palabras} palabras, ${a.frases} frases.
     Aparte de la voz: ${a.fallos_ia ?? 0} señales de texto generado (IA) y ${a.fallos_algoritmo ?? 0}
     fallos de formato para el algoritmo (A). No cuentan para el veredicto de regenerar, pero
     cualquiera de ellas se corrige antes de publicar.</p>
     <table>
       <thead><tr><th>#</th><th>Criterio</th><th>Medido</th><th>Umbral</th><th></th></tr></thead>
       <tbody>${a.criterios.map(filaAuditoria).join("")}</tbody>
     </table>

     <p class="nota">La fuente eje ya está marcada como completada y ha salido del dashboard.
     Lo que ocurra a partir de aquí, edición y publicación, pasa fuera del sistema.</p>`;

  $("#btn-copiar").addEventListener("click", async () => {
    await navigator.clipboard.writeText(datos.texto_borrador);
    $("#btn-copiar").textContent = "Copiado";
  });
}

/* ------------------------------------------------------------- alta y rutas */

async function guardarFuente() {
  const aviso = $("#alta-aviso");
  const archivo = $("#alta-archivo").files[0];
  const url = $("#alta-url").value.trim();
  const texto = $("#alta-texto").value.trim();
  aviso.textContent = "";

  if (!archivo && !url && !texto) {
    aviso.textContent = "Sube un archivo, pega un enlace o pega el texto.";
    return;
  }

  const boton = $("#btn-guardar-fuente");
  boton.disabled = true;

  try {
    if (archivo) {
      aviso.textContent = "extrayendo texto del archivo";
      const fd = new FormData();
      fd.append("archivo", archivo);
      fd.append("categoria", $("#alta-categoria").value);
      fd.append("idioma", $("#alta-idioma").value);
      fd.append("titulo", $("#alta-titulo").value);
      fd.append("tags", $("#alta-tags").value);
      await api("/api/fuentes/upload", { method: "POST", body: fd });
    } else if (url) {
      aviso.textContent = "descargando y extrayendo el artículo";
      await api("/api/fuentes/url", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          url,
          categoria: $("#alta-categoria").value,
          idioma: $("#alta-idioma").value,
          titulo: $("#alta-titulo").value,
          tags: $("#alta-tags").value || null,
        }),
      });
    } else {
      const titulo = $("#alta-titulo").value.trim();
      if (!titulo) {
        aviso.textContent = "El texto pegado necesita un título.";
        return;
      }
      await api("/api/fuentes", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          categoria: $("#alta-categoria").value,
          titulo,
          contenido: texto,
          idioma: $("#alta-idioma").value,
          origen_tipo: "manual",
          tags: $("#alta-tags").value || null,
        }),
      });
    }
    $("#alta-archivo").value = "";
    $("#alta-url").value = "";
    $("#alta-texto").value = "";
    $("#alta-titulo").value = "";
    $("#alta-tags").value = "";
    aviso.textContent = "Fuente guardada.";
    await cargarFuentes();
  } catch (e) {
    aviso.textContent = e.message;
  } finally {
    boton.disabled = false;
  }
}

async function guardarRutas() {
  const rutas = $("#rutas-texto")
    .value.split("\n")
    .map((r) => r.trim())
    .filter(Boolean);
  try {
    await api("/api/config/fuentes-accesibles", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ rutas }),
    });
    await cargarRutas();
    $("#rutas-aviso").textContent = "Rutas guardadas.";
  } catch (e) {
    $("#rutas-aviso").textContent = e.message;
  }
}

/* ------------------------------------------------------------------ arranque */

$("#btn-guardar-fuente").addEventListener("click", guardarFuente);
$("#btn-guardar-rutas").addEventListener("click", guardarRutas);

(async () => {
  try {
    await cargarConfig();
    await cargarRutas();
    await cargarFuentes();
    dibujarTrabajo();
  } catch (e) {
    $("#estado").innerHTML = `<span class="mal">error: ${escapar(e.message)}</span>`;
  }
})();
