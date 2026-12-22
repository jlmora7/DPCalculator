// Modo claro u oscuro. Se recuerda solo esta preferencia, en este dispositivo; ningún dato del paciente.
(function () {
  var CLAVE = "tema";
  var raiz = document.documentElement;
  function leer() { try { return localStorage.getItem(CLAVE) || "auto"; } catch (e) { return "auto"; } }
  function aplicar(t) {
    if (t === "claro") raiz.setAttribute("data-theme", "light");
    else if (t === "oscuro") raiz.setAttribute("data-theme", "dark");
    else raiz.removeAttribute("data-theme");
    var botones = document.querySelectorAll("[data-tema]");
    for (var i = 0; i < botones.length; i++) botones[i].setAttribute("aria-pressed", String(botones[i].getAttribute("data-tema") === t));
  }
  aplicar(leer());
  document.addEventListener("DOMContentLoaded", function () {
    aplicar(leer());
    document.addEventListener("click", function (e) {
      var b = e.target.closest && e.target.closest("[data-tema]");
      if (!b) return;
      var t = b.getAttribute("data-tema");
      try { localStorage.setItem(CLAVE, t); } catch (err) { /* sin almacenamiento: solo esta visita */ }
      aplicar(t);
    });
  });
})();
