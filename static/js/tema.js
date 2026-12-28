// Se carga antes de pintar la página para evitar el parpadeo de tema.
(function () {
  var guardado = null;
  try { guardado = localStorage.getItem("tema"); } catch (e) {}
  var oscuro = guardado ? guardado === "oscuro" : matchMedia("(prefers-color-scheme: dark)").matches;
  document.documentElement.dataset.tema = oscuro ? "oscuro" : "claro";
})();
