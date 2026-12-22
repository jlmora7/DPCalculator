// Prueba de la interfaz con jsdom: carga index.html, ejecuta app.js y revisa
// que la pantalla muestre lo mismo que el motor de cálculo.
// Requiere jsdom (npm i jsdom) disponible en NODE_PATH o en node_modules.
import { readFileSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { createRequire } from "node:module";

const here = dirname(fileURLToPath(import.meta.url));
const web = join(here, "..");
const require = createRequire(process.env.JSDOM_FROM || import.meta.url);
const { JSDOM } = require("jsdom");

const dom = new JSDOM(readFileSync(join(web, "index.html"), "utf8"), { url: "http://localhost/", pretendToBeVisual: true });
const w = dom.window;
for (const k of ["window", "document", "RadioNodeList", "HTMLElement", "Event", "navigator", "location"]) {
  Object.defineProperty(globalThis, k, { value: k === "window" ? w : w[k], configurable: true, writable: true });
}
await import(pathToFileURL(join(web, "app.js")).href);
const C = await import(pathToFileURL(join(web, "calc.js")).href);

const $ = (id) => w.document.getElementById(id);
const f = $("f");
const set = (name, value) => {
  const el = f.elements[name];
  if (el instanceof w.RadioNodeList) {
    [...el].forEach((r) => (r.checked = r.value === value));
    [...el].find((r) => r.value === value).dispatchEvent(new w.Event("change", { bubbles: true }));
  } else if (el.type === "checkbox") {
    el.checked = value; el.dispatchEvent(new w.Event("change", { bubbles: true }));
  } else {
    el.value = String(value); el.dispatchEvent(new w.Event("input", { bubbles: true }));
  }
};
let fallas = 0;
const ok = (cond, msg) => { if (!cond) { fallas++; console.log("FALLA:", msg); } };
const n = (id) => Number($(id).textContent.replace(/[^\d.-]/g, ""));

// Caso por defecto: adulto 70 kg, 170 cm, LRA, catéter < 48 h
const s0 = C.sugerencia({ tipo: "Adulto", peso: 70, talla: 170, edad: 50, sexo: "Masculino", escenario: "LRA", cateterReciente: true, transporte: "", volemia: "Euvolémico", na: 140, k: 4.5, ph: 7.35, hco3: 20, bun: 25, glucosa: 110 });
ok(Number(f.elements.volCiclo.value) === s0.volSugerido, `volCiclo ${f.elements.volCiclo.value} vs ${s0.volSugerido}`);
ok(n("oT") === s0.tHoras, "tiempo");
ok(f.elements.urea.value === "53", "urea desde BUN");
ok($("nota").textContent.includes("INDICACIÓN DE DIÁLISIS PERITONEAL (Adulto - LRA (Agudo))"), "nota");
ok(w.document.querySelector('#pasos [data-ir="5"]').classList.contains("ok"), "al abrir, el paso 5 no sale con datos faltantes");

// Urgencia: K 6.5 → 16 h y estancia 60
set("k", 6.5);
ok(n("oT") === 16 && n("oD") === 60, "urgencia");

// ERC con transportador rápido: aviso y icodextrina en última infusión
set("escenario", "ERC");
ok(!w.document.querySelector('[data-si="escenario=ERC"]').hidden, "bloque ERC visible");
ok(w.document.querySelector('[data-si="escenario=LRA"]').hidden, "bloque LRA oculto");
set("conocePet", true);
set("dpCr", 0.9);
ok($("petOut").textContent.includes("Alto (Rápido)"), "PET alto");
ok($("oLast").textContent === "Icodextrina 7.5%", "icodextrina");
set("dwell", 120);
ok($("avisos").querySelector(".err"), "aviso de incongruencia cinética");
ok(n("oD") === 120, "estancia tocada se respeta");
$("reset").click();
ok(n("oD") === 60, "restablecer sugeridos");

// VExUS 3 con dos patrones graves
set("vci", "1"); set("hep", "2"); set("port", "2");
ok($("vexusOut").textContent.includes("grado 3"), "VExUS 3");
ok($("oSol").textContent.startsWith("Dextrosa 2.5% estricto"), "solución sobrecarga severa");

// Pediátrico: cambia valores base
set("tipo", "Pediátrico");
ok(f.elements.peso.value === "15", "peso pediátrico por defecto");

// Adecuación
set("tipo", "Adulto");
const fk = $("fk");
fk.elements.volDrenado.value = "8"; fk.elements.ureaD.value = "40"; fk.elements.crD.value = "2";
fk.elements.volDrenado.dispatchEvent(new w.Event("input", { bubbles: true }));
ok(/Kt\/V/.test($("ade").textContent), "adecuación calculada");

// En LRA no hay perfil de transporte: no deben verse los mensajes de modalidad del selector oculto del ERC
set("escenario", "ERC"); set("conocePet", false); set("transporteSel", "Alto (Rápido)");
ok(!$("dpaMsg").hidden && !$("dpcaMsg").hidden, "ERC rápido: mensajes de modalidad");
set("escenario", "LRA");
ok($("dpaMsg").hidden && $("dpcaMsg").hidden, "LRA: sin mensajes de modalidad (como app.py)");

// Ajuste a mano, como en Streamlit: se respeta mientras el sugerido no cambie; si cambia, vuelve al sugerido
set("k", 4.5); $("reset").click();
set("dwell", 150); set("na", 141);
ok(n("oD") === 150, "estancia escrita a mano se respeta si el sugerido no cambia");
set("k", 6.5);
ok(n("oD") === 60, "estancia escrita a mano se reemplaza si cambia el sugerido (urgencia)");
set("volCiclo", 2000); set("tipo", "Pediátrico");
ok(f.elements.volCiclo.value === "387", `el volumen del adulto no pasa al niño (${f.elements.volCiclo.value})`);
set("tipo", "Adulto");
set("urea", 80); set("bun", 30);
ok(f.elements.urea.value === "64", "la urea se recalcula si cambia el BUN");

// Un campo vacío no se toma como 0 (pH vacío daba "urgencia")
const res = w.document.querySelector(".res");
set("ph", "");
ok(res.hidden && /pH/.test($("faltan").textContent), "pH vacío: se pide el dato");
set("ph", 7.35);
ok(!res.hidden && $("faltan").hidden, "pH de nuevo: hay indicación");
set("escenario", "ERC"); set("conocePet", true); set("dpCr", "");
ok(res.hidden && /D\/P/.test($("faltan").textContent) && $("petOut").textContent === "", "D/P vacío: se pide el dato");
set("dpCr", 0.7); set("escenario", "LRA");
set("tHoras", "");
ok(res.hidden && /tiempo de terapia/.test($("faltan").textContent), "horas vacías: se pide el dato");
// Horas enteras, como el campo de app.py
set("tHoras", 9.5);
ok(!res.hidden && n("oT") === 9 && /Tiempo de Terapia: 9 horas/.test($("nota").textContent), "horas enteras");

// --- Mejoras visuales ---
set("tipo", "Adulto"); set("escenario", "LRA"); set("cateter", "reciente");
set("k", 4.5); set("ph", 7.35); set("hco3", 20); set("bun", 25); $("reset").click();
ok(!$("resumen").hidden, "resumen visible");
ok($("rV").textContent === $("oV").textContent.replace(/ ml$/, ""), "resumen = volumen por ciclo");
ok($("rC").textContent === $("oC").textContent, "resumen = ciclos");
const segs = $("linea").children.length, ciclos = n("oC");
ok(segs === 2 * ciclos || segs === 2 * ciclos + 1, `línea de tiempo ${segs} segmentos para ${ciclos} ciclos`);
ok($("urg").hidden, "sin urgencia con K 4.5");
set("k", 6.4);
ok(!$("urg").hidden && /K 6\.4/.test($("urg").textContent), "urgencia muestra el motivo");
ok(n("oT") === 16, "urgencia aplica 16 h");
set("k", 4.5);
const dz = w.document.querySelector('.desliz[data-par="dwell"]');
dz.value = "150"; dz.dispatchEvent(new w.Event("input", { bubbles: true }));
ok(f.elements.dwell.value === "150" && n("oD") === 150, "deslizador cambia la estancia");
ok(Number(w.document.querySelector('.desliz[data-par="tHoras"]').value) === n("oT"), "deslizador de horas sincronizado");
set("escenario", "ERC");
ok($("urg").hidden, "urgencia solo en LRA");
set("vci", "1"); set("hep", "2"); set("port", "2");
ok($("vexus").dataset.grado === "3" && !$("vexus").hidden, "escala VExUS grado 3");
set("metodo", "clinico");
ok($("vexus").hidden, "escala VExUS oculta sin POCUS");
const fk2 = $("fk");
fk2.elements.volDrenado.value = "10"; fk2.elements.ureaD.value = "45"; fk2.elements.diuresis.value = "0";
fk2.elements.volDrenado.dispatchEvent(new w.Event("input", { bubbles: true }));
ok(!$("ktv").hidden && /1\.7/.test($("ktv").textContent), "meta de Kt/V visible");
fk2.elements.volDrenado.value = "0"; fk2.elements.volDrenado.dispatchEvent(new w.Event("input", { bubbles: true }));
ok($("ktv").hidden, "meta de Kt/V oculta sin drenado");
set("peso", "");
ok($("resumen").hidden, "resumen oculto si faltan datos");
set("peso", 70);

// --- Revisión final de las mejoras ---
const kin = (campo, v) => { fk2.elements[campo].value = String(v); fk2.elements[campo].dispatchEvent(new w.Event("input", { bubbles: true })); };
kin("ureaD", 0); kin("volDrenado", 10);
ok($("ktv").hidden, "sin urea del dializado no se da veredicto de Kt/V");
kin("ureaD", 45);
ok(!$("ktv").hidden, "con drenado y urea del dializado sí hay meta (ERC, adulto)");
set("escenario", "LRA");
ok($("ktv").hidden, "la meta de KDOQI (DP crónica) no se muestra en LRA");
set("escenario", "ERC"); set("tipo", "Pediátrico");
ok($("ktv").hidden, "la meta de KDOQI del adulto no se muestra en niños");
set("tipo", "Adulto"); kin("volDrenado", 0);
set("escenario", "LRA"); set("na", 150); set("k", 6.5);
ok(n("oD") === 90 && /16 h con estancias de 90 min/.test($("urg").textContent), `aviso de urgencia con Na > 145 (${$("urg").textContent})`);
set("na", 140); set("k", 4.5);
set("tHoras", 30);
const dh = w.document.querySelector('.desliz[data-par="tHoras"]');
ok(dh.max === "24" && dh.value === "24" && n("oT") === 24, "el deslizador de horas no pasa de 24");
$("reset").click();
set("k", 7); set("ph", "");
ok($("urg").hidden, "sin datos completos no queda un aviso de urgencia viejo");
set("ph", 7.35); set("k", 4.5);
set("bun", 70.4);
ok(/BUN 70\.4 \(> 70\)/.test($("urg").textContent), "el aviso muestra el valor sin redondear");
set("bun", 25);
set("tHoras", 2); set("dwell", 90);
ok(/^1 ciclo de 90 min/.test($("linea").getAttribute("aria-label")), "singular en la barra de la sesión");
$("reset").click();

// --- Pasos guiados y carátula ---
{
  const visible = (n) => !w.document.querySelector(`fieldset[data-paso="${n}"]`).hidden;
  w.document.querySelector('#pasos [data-ir="4"]').click();
  ok(visible(4) && !visible(1), "ir al paso 4");
  ok(w.document.querySelector('#pasos [data-ir="4"]').getAttribute("aria-current") === "step", "paso actual marcado");
  w.document.querySelector('fieldset[data-paso="4"] [data-mover="1"]').click();
  ok(visible(5), "siguiente lleva al paso 5");
  $("todo").click();
  ok([1, 2, 3, 4, 5].every(visible), "ver todo muestra los cinco pasos");
  $("todo").click();
  ok(visible(5) && !visible(1), "ver por pasos vuelve al paso actual");
  ok($("dial").querySelectorAll("circle.est").length === n("oC"), "carátula: un arco de estancia por ciclo");
  set("k", "");
  ok(w.document.querySelector('#pasos [data-ir="4"]').classList.contains("falta"), "paso 4 marcado con dato faltante");
  ok(!$("heroVacio").hidden && $("resumen").hidden, "encabezado pide datos");
  set("k", 4.5);
  ok(w.document.querySelector('#pasos [data-ir="4"]').classList.contains("ok") && $("heroVacio").hidden, "paso 4 completo");
  const st = f.elements.peso.parentElement.querySelectorAll("button");
  const antes = Number(f.elements.peso.value);
  st[1].click();
  ok(Math.abs(Number(f.elements.peso.value) - (antes + 0.1)) < 1e-9, "botón + sube el peso");
  st[0].click();
  // Un toque en el texto de la etiqueta enfoca el campo; no debe pulsar el botón −.
  const pesoAntes = f.elements.peso.value;
  f.elements.peso.closest("label").click();
  ok(f.elements.peso.value === pesoAntes && f.elements.peso.labels.length === 1, "la etiqueta del peso apunta al campo, no al botón −");
  // Las marcas de hora empiezan donde empiezan los arcos (0° en el SVG, que está girado −90°).
  set("tHoras", 10);
  const h0 = $("dial").querySelector("line.hora");
  ok(Number(h0.getAttribute("y1")) === 120 && Number(h0.getAttribute("x1")) > 120, "marca de la hora 0 alineada con el inicio de los arcos");
  $("reset").click();
  ok(/paso 4, Laboratorio/.test((set("k", ""), $("faltan").textContent)), "el aviso dice en qué paso falta el dato");
  set("k", 4.5);
}
// Sin almacenamiento
ok(!/localStorage|sessionStorage|indexedDB|fetch\(/.test(readFileSync(join(web, "app.js"), "utf8")), "sin almacenamiento ni envíos");

console.log(fallas ? `FALLAS: ${fallas}` : "OK: interfaz");
process.exit(fallas ? 1 : 0);
