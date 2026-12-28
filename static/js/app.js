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
