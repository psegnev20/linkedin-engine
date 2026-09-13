/* Histórico. Solo lectura: muestra cada borrador generado y de qué fuentes se
   nutrió. Sin acciones, tal como está especificado en §3.2. */

function escapar(texto) {
  const d = document.createElement("div");
  d.textContent = texto == null ? "" : String(texto);
  return d.innerHTML;
}

function fecha(iso) {
  return (iso || "").replace("T", " ").slice(0, 16);
}

function tarjeta(p) {
  const fuentes = p.fuentes
    .map(
      (f) =>
        `<li>${escapar(f.titulo)} <span class="rol">${escapar(f.rol || "sin rol")}</span>
         <span class="nota">${escapar(f.categoria)} / ${escapar(f.origen_tipo)}</span></li>`
    )
    .join("");

  return `<article>
    <h3>Borrador ${p.id}</h3>
    <p class="nota">${fecha(p.creado_en)} · idioma ${escapar(p.idioma)} · voice profile
      ${escapar(p.voice_profile_version || "sin registrar")} · ${p.texto_borrador.length} caracteres</p>
    <div class="borrador">${escapar(p.texto_borrador)}</div>
    <h3>Se nutrió de</h3>
    <ul>${fuentes || "<li class='nota'>sin fuentes registradas</li>"}</ul>
    <details>
      <summary>Prompt ejecutado</summary>
      <textarea rows="14" readonly>${escapar(p.prompt_usado)}</textarea>
    </details>
    <hr style="border:0;border-top:1px solid var(--linea);margin:28px 0">
  </article>`;
}

(async () => {
  const cont = document.querySelector("#lista");
  try {
    const res = await fetch("/api/posts");
    const posts = await res.json();
    cont.innerHTML = posts.length
      ? posts.map(tarjeta).join("")
      : '<div class="vacio">Todavía no hay borradores generados.</div>';
  } catch (e) {
    cont.innerHTML = `<div class="aviso">Error cargando el histórico: ${escapar(e.message)}</div>`;
  }
})();
