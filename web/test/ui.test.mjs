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

// Sin almacenamiento
ok(!/localStorage|sessionStorage|indexedDB|fetch\(/.test(readFileSync(join(web, "app.js"), "utf8")), "sin almacenamiento ni envíos");

console.log(fallas ? `FALLAS: ${fallas}` : "OK: interfaz");
process.exit(fallas ? 1 : 0);
