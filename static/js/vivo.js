// Actualiza solo las partes que cambiaron, sin recargar la página.
(() => {
  const CADA = 7000;
  const COMPLETA_CADA = 60000; // Refresca también las fechas ("hace 3 min").
  let version = document.body.dataset.version;
  if (!version) return;

  // Cómo llegó cada elemento del servidor, para saber si de verdad cambió.
  const origen = new WeakMap();
  const huella = (nodo) => {
    const copia = nodo.cloneNode(true);
    copia.querySelectorAll("input[name=csrfmiddlewaretoken]").forEach((c) => c.setAttribute("value", ""));
    return copia.outerHTML;
  };
  const recordar = (nodo) => {
    origen.set(nodo, huella(nodo));
    if (nodo.dataset?.vivo) [...nodo.children].forEach(recordar);
  };
  document.querySelectorAll("[data-vivo]").forEach(recordar);

  const clave = (nodo) =>
    nodo.dataset?.vivo || nodo.dataset?.clave || nodo.querySelector("form[action]")?.getAttribute("action") ||
    (nodo.tagName === "A" && nodo.getAttribute("href")) || origen.get(nodo) || huella(nodo);

  // Nunca se toca lo que la persona está usando.
  const ocupado = (nodo) =>
    (nodo.contains(document.activeElement) && document.activeElement !== document.body) ||
    nodo.matches("[data-fijo]") ||
    Boolean(nodo.querySelector("details[open], .campo--error, [aria-invalid=true]")) ||
    (nodo.matches("details[open]") && !nodo.dataset.vivo) ||
    [...nodo.querySelectorAll("input:not([type=hidden]), textarea, select")].some((c) => {
      if (c.type === "file") return c.value !== "";
      if (c.type === "checkbox" || c.type === "radio") return c.checked !== c.defaultChecked;
      if (c.tagName === "SELECT") return [...c.options].some((o) => o.selected !== o.defaultSelected) && c.selectedIndex > 0;
      return c.value !== c.defaultValue;
    });

  function fusionar(actual, nuevo) {
    const previos = new Map();
    for (const hijo of actual.children) {
      if (!origen.has(hijo)) continue; // Lo añadió el propio navegador.
      const k = clave(hijo);
      previos.set(k, [...(previos.get(k) || []), hijo]);
    }
    let anterior = null;
    for (const llegado of [...nuevo.children]) {
      const marca = huella(llegado);
      const igual = previos.get(llegado.dataset.vivo || llegado.dataset.clave ||
        llegado.querySelector("form[action]")?.getAttribute("action") ||
        (llegado.tagName === "A" && llegado.getAttribute("href")) || marca);
      let nodo = igual?.shift();
      if (nodo && nodo.dataset.vivo) {
        const etiqueta = llegado.getAttribute("aria-label");
        if (etiqueta) nodo.setAttribute("aria-label", etiqueta);
        fusionar(nodo, llegado);
      } else if (!nodo || (origen.get(nodo) !== marca && !ocupado(nodo))) {
        const fresco = document.importNode(llegado, true);
        recordar(fresco);
        if (nodo) {
          fresco.classList.add("sin-entrada");
          nodo.replaceWith(fresco);
        } else if (anterior) {
          anterior.after(fresco);
        } else {
          actual.prepend(fresco);
        }
        window.mejorar?.(fresco);
        nodo = fresco;
      }
      anterior = nodo;
    }
    for (const sobrantes of previos.values()) {
      sobrantes.filter((n) => !ocupado(n)).forEach((n) => n.remove());
    }
  }

  let ultima = Date.now();
  let espera = CADA;
  let reloj;

  async function revisar() {
    clearTimeout(reloj);
    let seguir = true;
    try {
      if (!document.hidden && !document.querySelector("dialog[open], .cargando")) {
        const aviso = await fetch("/cambios/", { credentials: "same-origin" });
        if (aviso.redirected) seguir = false; // La sesión terminó.
        else if (!aviso.ok) throw new Error();
        else {
          const { v } = await aviso.json();
          if (String(v) !== version || Date.now() - ultima > COMPLETA_CADA) {
            const respuesta = await fetch(location.href, { credentials: "same-origin", headers: { "X-Actualizacion": "1" } });
            if (respuesta.redirected) seguir = false;
            else if (respuesta.ok) {
              const pagina = new DOMParser().parseFromString(await respuesta.text(), "text/html");
              for (const region of document.querySelectorAll("body > [data-vivo], .barra > [data-vivo]")) {
                const nueva = pagina.querySelector(`[data-vivo="${region.dataset.vivo}"]`);
                if (nueva) fusionar(region, nueva);
              }
            }
            version = String(v);
            ultima = Date.now();
          }
          espera = CADA;
        }
      }
    } catch (e) {
      espera = Math.min(espera * 2, 60000); // Sin conexión o servidor saturado: insiste menos.
    }
    // Un pequeño margen aleatorio evita que todos pregunten a la vez.
    if (seguir) reloj = setTimeout(revisar, espera + Math.random() * 1000);
  }

  reloj = setTimeout(revisar, CADA);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) revisar(); });
})();
