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
  dialogo.querySelector("p").textContent = form.dataset.confirmar;
  dialogo.returnValue = "";
  dialogo.showModal();
  dialogo.addEventListener("close", () => {
    if (dialogo.returnValue !== "si") return;
    form.dataset.confirmado = "1";
    form.requestSubmit();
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

for (const form of document.querySelectorAll("form[data-validar]")) {
  const campos = [...form.querySelectorAll("input:not([type=hidden]), textarea")];
  for (const campo of campos) {
    campo.addEventListener("blur", () => { if (campo.value) revisar(campo); });
  }
  form.addEventListener("submit", (evento) => {
    const malos = campos.filter((campo) => !revisar(campo));
    if (malos.length) {
      evento.preventDefault();
      malos[0].focus();
    }
  });
}

// Mostrar u ocultar contraseña
for (const caja of document.querySelectorAll(".clave")) {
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
const nueva = document.querySelector('.escenario--registro input[autocomplete="new-password"]');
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

// Indicador de carga. Va al final: si algo canceló el envío, no se muestra.
document.addEventListener("submit", (evento) => {
  if (!evento.defaultPrevented && evento.target.method !== "dialog") {
    evento.submitter?.classList.add("cargando");
  }
});
addEventListener("pageshow", () => {
  document.querySelectorAll(".cargando").forEach((b) => b.classList.remove("cargando"));
});

// Contador de caracteres en textos largos
for (const area of document.querySelectorAll(".editor textarea[maxlength], .panel-formulario textarea[maxlength]")) {
  const contador = document.createElement("p");
  contador.className = "ayuda";
  const pintar = () => { contador.textContent = `${area.value.length} de ${area.maxLength} caracteres`; };
  area.after(contador);
  area.addEventListener("input", pintar);
  pintar();
}

// Aviso antes de perder cambios sin guardar
const editor = document.querySelector("[data-borrador]");
if (editor) {
  let cambios = false;
  editor.addEventListener("input", () => { cambios = true; });
  editor.addEventListener("submit", (e) => { if (!e.defaultPrevented) cambios = false; });
  addEventListener("beforeunload", (e) => { if (cambios) e.preventDefault(); });
}

// Copiar enlace de invitación
for (const boton of document.querySelectorAll("[data-copiar]")) {
  boton.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(boton.dataset.copiar);
      boton.textContent = "Enlace copiado";
    } catch (e) {
      prompt("Copia el enlace:", boton.dataset.copiar);
    }
  });
}
