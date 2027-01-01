const almacen = {
  guardar(clave, valor) { try { localStorage.setItem(clave, valor); } catch (e) {} },
};

// Tema
document.querySelector("[data-cambiar-tema]")?.addEventListener("click", () => {
  const nuevo = document.documentElement.dataset.tema === "oscuro" ? "claro" : "oscuro";
  document.documentElement.dataset.tema = nuevo;
  almacen.guardar("tema", nuevo);
});

// Confirmación de acciones importantes
const dialogo = document.getElementById("confirmar");
document.addEventListener("submit", (evento) => {
  const form = evento.target;
  if (!form.dataset.confirmar || form.dataset.confirmado || !dialogo?.showModal) return;
  evento.preventDefault();
  const pulsado = evento.submitter;
  dialogo.querySelector("p").textContent = form.dataset.confirmar;
  dialogo.returnValue = "";
  dialogo.showModal();
  dialogo.addEventListener("close", () => {
    if (dialogo.returnValue !== "si") return;
    form.dataset.confirmado = "1";
    form.requestSubmit(pulsado);
    delete form.dataset.confirmado;
  }, { once: true });
});

// Validación al salir de cada campo (el servidor vuelve a validar todo)
function revisar(campo) {
  const caja = campo.closest(".campo");
  const salida = caja?.querySelector("[data-error]");
  if (!salida) return true;
  let mensaje = "";
  if (campo.validity.valueMissing) mensaje = "Este campo es obligatorio.";
  else if (campo.validity.typeMismatch) mensaje = "Escribe un correo como nombre@dominio.com.";
  else if (campo.validity.tooShort) mensaje = `Usa al menos ${campo.minLength} caracteres.`;
  salida.textContent = mensaje;
  caja.classList.toggle("campo--error", Boolean(mensaje));
  caja.classList.toggle("campo--ok", !mensaje && Boolean(campo.value) && campo.type !== "checkbox");
  campo.setAttribute("aria-invalid", Boolean(mensaje));
  return !mensaje;
}

// Indicador de carga. Va al final: si algo canceló el envío, no se muestra.
document.addEventListener("submit", (evento) => {
  if (!evento.defaultPrevented && evento.target.method !== "dialog") {
    evento.submitter?.classList.add("cargando");
  }
});
addEventListener("pageshow", () => {
  document.querySelectorAll(".cargando").forEach((b) => b.classList.remove("cargando"));
});

// Aviso antes de perder cambios sin guardar
const editor = document.querySelector("[data-borrador]");
if (editor) {
  let cambios = false;
  editor.addEventListener("input", () => { cambios = true; });
  editor.addEventListener("submit", (e) => { if (!e.defaultPrevented) cambios = false; });
  addEventListener("beforeunload", (e) => { if (cambios) e.preventDefault(); });
}


// Lista desplegable compartida por el buscador y las menciones
let contadorListas = 0;
function crearLista(campo, ancla, alElegir) {
  const lista = document.createElement("ul");
  lista.className = "sugerencias";
  lista.id = `sugerencias-${++contadorListas}`;
  lista.setAttribute("role", "listbox");
  lista.hidden = true;
  ancla.after(lista);
  campo.setAttribute("aria-autocomplete", "list");
  campo.setAttribute("aria-controls", lista.id);
  let datos = [];
  let activo = -1;
  const marcar = (i) => {
    activo = i;
    [...lista.children].forEach((li, n) => li.setAttribute("aria-selected", String(n === i)));
    if (i >= 0) campo.setAttribute("aria-activedescendant", lista.children[i].id);
    else campo.removeAttribute("aria-activedescendant");
    lista.children[i]?.scrollIntoView({ block: "nearest" });
  };
  const cerrar = () => { lista.hidden = true; marcar(-1); };
  const aviso = (texto) => {
    datos = [];
    const li = document.createElement("li");
    li.className = "sugerencia-aviso";
    li.textContent = texto;
    lista.replaceChildren(li);
    lista.hidden = false;
  };
  const mostrar = (nuevos) => {
    datos = nuevos;
    if (!datos.length) return aviso("Sin resultados");
    lista.replaceChildren(...datos.map((d, i) => {
      const li = document.createElement("li");
      li.id = `${lista.id}-${i}`;
      li.setAttribute("role", "option");
      for (const [etiqueta, texto] of [["span", d.tipo], ["strong", d.titulo + (d.verificado ? " ✔" : "")], ["small", d.detalle]]) {
        const parte = document.createElement(etiqueta);
        parte.textContent = texto; // textContent: nunca se interpreta como HTML
        li.append(parte);
      }
      li.dataset.tipo = d.tipo;
      li.addEventListener("pointerdown", (e) => e.preventDefault());
      li.addEventListener("click", () => { cerrar(); alElegir(d); });
      return li;
    }));
    lista.hidden = false;
    marcar(-1);
  };
  campo.addEventListener("keydown", (e) => {
    if (lista.hidden) return;
    if (e.key === "Escape") { e.preventDefault(); cerrar(); }
    else if ((e.key === "ArrowDown" || e.key === "ArrowUp") && datos.length) {
      e.preventDefault();
      const paso = e.key === "ArrowDown" ? 1 : -1;
      marcar(activo < 0 && paso < 0 ? datos.length - 1 : (activo + paso + datos.length) % datos.length);
    } else if ((e.key === "Enter" || e.key === "Tab") && activo >= 0) {
      e.preventDefault();
      const elegido = datos[activo];
      cerrar();
      alElegir(elegido);
    }
  });
  campo.addEventListener("blur", () => setTimeout(cerrar, 150));
  return { mostrar, aviso, cerrar, elemento: lista };
}

// Pide sugerencias con una pequeña espera y descarta respuestas atrasadas.
function consultor(url, lista) {
  let espera;
  let turno = 0;
  return (texto) => {
    clearTimeout(espera);
    const mio = ++turno;
    if (texto.length < 2) return lista.cerrar();
    espera = setTimeout(async () => {
      lista.aviso("Buscando…");
      try {
        const respuesta = await fetch(url + encodeURIComponent(texto), { credentials: "same-origin" });
        if (!respuesta.ok) throw new Error();
        const { resultados } = await respuesta.json();
        if (mio === turno) lista.mostrar(resultados);
      } catch (e) {
        if (mio === turno) lista.aviso("No se pudo buscar. Revisa tu conexión.");
      }
    }, 200);
  };
}

// Distancia vertical hasta el cursor, medida con una copia invisible del texto.
function alturaDelCursor(area) {
  const estilo = getComputedStyle(area);
  const copia = document.createElement("div");
  for (const propiedad of ["font", "letterSpacing", "lineHeight", "padding", "border", "boxSizing", "width"]) {
    copia.style[propiedad] = estilo[propiedad];
  }
  Object.assign(copia.style, { position: "absolute", visibility: "hidden", whiteSpace: "pre-wrap", overflowWrap: "break-word" });
  copia.textContent = area.value.slice(0, area.selectionStart);
  const marca = document.createElement("span");
  marca.textContent = "|";
  copia.append(marca);
  document.body.append(copia);
  const y = marca.offsetTop + marca.offsetHeight - area.scrollTop;
  copia.remove();
  return Math.min(Math.max(y, 0), area.offsetHeight);
}

// Lo que necesita cada elemento. Se repite en lo que llega con la actualización automática.
function mejorar(raiz) {
  // Incluye al propio elemento, no solo a sus descendientes.
  const todos = (selector) => [...(raiz.matches?.(selector) ? [raiz] : []), ...raiz.querySelectorAll(selector)];
  for (const form of todos("form[data-validar]")) {
    const campos = [...form.querySelectorAll("input:not([type=hidden]), textarea")];
    for (const campo of campos) {
      campo.addEventListener("blur", () => { if (campo.value) revisar(campo); });
    }
    form.addEventListener("submit", (evento) => {
      if (evento.submitter?.formNoValidate) return;
      const malos = campos.filter((campo) => !revisar(campo));
      if (malos.length) {
        evento.preventDefault();
        malos[0].focus();
      }
    });
  }

  // Mostrar u ocultar contraseña
  for (const caja of todos(".clave")) {
    const campo = caja.querySelector("input");
    const boton = document.createElement("button");
    boton.type = "button";
    boton.className = "ver-clave";
    boton.textContent = "Mostrar";
    boton.setAttribute("aria-pressed", "false");
    boton.setAttribute("aria-label", "Mostrar contraseña");
    boton.addEventListener("click", () => {
      const ver = campo.type === "password";
      campo.type = ver ? "text" : "password";
      boton.textContent = ver ? "Ocultar" : "Mostrar";
      boton.setAttribute("aria-pressed", String(ver));
    });
    caja.append(boton);
  }

  // Requisitos de contraseña en vivo (solo en el registro)
  const nueva = todos('.escenario--registro input[autocomplete="new-password"]')[0];
  if (nueva) {
    const lista = document.createElement("ul");
    lista.className = "requisitos";
    const reglas = [
      ["Al menos 8 caracteres", (v) => v.length >= 8],
      ["No son solo números", (v) => v !== "" && !/^\d+$/.test(v)],
    ].map(([texto, cumple]) => {
      const item = document.createElement("li");
      item.textContent = texto;
      lista.append(item);
      return { item, cumple };
    });
    nueva.closest(".clave").after(lista);
    nueva.addEventListener("input", () => {
      for (const { item, cumple } of reglas) item.classList.toggle("cumplido", cumple(nueva.value));
    });
  }

  // Contador de caracteres en textos largos
  for (const area of todos(".editor textarea[maxlength], .panel-formulario textarea[maxlength]")) {
    const contador = document.createElement("p");
    contador.className = "ayuda";
    const pintar = () => { contador.textContent = `${area.value.length} de ${area.maxLength} caracteres`; };
    area.after(contador);
    area.addEventListener("input", pintar);
    pintar();
  }

  for (const form of todos("[data-buscador]")) {
    const campo = form.querySelector("input");
    const lista = crearLista(campo, campo, (d) => { location.href = d.url; });
    const pedir = consultor(`${form.dataset.buscador}?q=`, lista);
    campo.addEventListener("input", () => pedir(campo.value.trim()));
  }

  // Menciones: al escribir @ se sugieren personas y grupos
  for (const area of todos("textarea[data-menciones]")) {
    const fragmento = () => area.value.slice(0, area.selectionStart).match(/(^|[^\w.@/])@([\w-]{0,30})$/);
    const lista = crearLista(area, area, (d) => {
      const hallado = fragmento();
      if (!hallado) return;
      const inicio = area.selectionStart - hallado[2].length - 1;
      area.setRangeText(`@${d.alias} `, inicio, area.selectionStart, "end");
      area.focus();
      area.dispatchEvent(new Event("input", { bubbles: true }));
    });
    const pedir = consultor("/explorar/sugerencias/?menciones=1&q=", lista);
    area.addEventListener("input", () => {
      // El menú aparece justo debajo de la línea que se está escribiendo.
      lista.elemento.style.top = `${area.offsetTop + alturaDelCursor(area)}px`;
      pedir(fragmento()?.[2] ?? "");
    });
  }
}
window.mejorar = mejorar;
mejorar(document);
