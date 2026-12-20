// Interfaz de PD Prescriber Pro. No guarda ni envía datos: todo vive en memoria.
import * as C from "./calc.js";

const f = document.getElementById("f");
const fk = document.getElementById("fk");
const $ = (id) => document.getElementById(id);
const tocados = new Set(); // campos del ajuste fino o la urea que el usuario cambió a mano

const num = (form, name) => {
  const v = parseFloat(form.elements[name].value);
  return Number.isFinite(v) ? v : 0;
};
const val = (name) => {
  const el = f.elements[name];
  return el instanceof RadioNodeList ? el.value : el.type === "checkbox" ? el.checked : el.value;
};
const fmt = (x, d = 0) => (Number.isFinite(x) ? x.toLocaleString("es-MX", { minimumFractionDigits: d, maximumFractionDigits: d }) : "—");

function visibilidad() {
  document.querySelectorAll("[data-si],[data-no]").forEach((el) => {
    const cond = el.dataset.si ?? el.dataset.no;
    const [k, v] = cond.split("=");
    const actual = val(k);
    let cumple = v === undefined ? Boolean(actual) : String(actual) === v;
    if (el.dataset.no !== undefined) cumple = !cumple;
    el.hidden = !cumple;
  });
}

function leerPaciente() {
  const escenario = val("escenario");
  let transporte = val("transporteSel");
  if (escenario === "ERC" && val("conocePet")) transporte = C.clasificarPet(num(f, "dpCr"));
  let volemia, vexus = null;
  if (val("metodo") === "pocus") {
    vexus = C.gradoVexus(val("vci") === "1", +val("hep"), +val("port"), +val("ren"));
    volemia = C.volemiaPocus(vexus, +val("lus"));
  } else volemia = val("sev");
  return {
    tipo: val("tipo"), peso: num(f, "peso"), talla: num(f, "talla"), edad: num(f, "edad"), sexo: val("sexo"),
    escenario, cateterReciente: val("cateter") === "reciente", diuresisResidual: val("diuresisRes") === "si",
    transporte, volemia, vexus, metodo: val("metodo"),
    na: num(f, "na"), k: num(f, "k"), bun: num(f, "bun"), urea: num(f, "urea"), cr: num(f, "cr"),
    ph: num(f, "ph"), hco3: num(f, "hco3"), glucosa: num(f, "glucosa"),
  };
}

function render() {
  visibilidad();
  if (!tocados.has("urea")) f.elements.urea.value = Math.floor(num(f, "bun") * 2.14);
  f.elements.volCiclo.step = val("tipo") === "Adulto" ? 100 : 10;

  const p = leerPaciente();
  const ok = p.peso > 0 && p.talla > 0;
  document.querySelector(".res").hidden = !ok;
  if (!ok) return;

  const s = C.sugerencia(p);
  if (!tocados.has("volCiclo")) f.elements.volCiclo.value = s.volSugerido;
  if (!tocados.has("tHoras")) f.elements.tHoras.value = s.tHoras;
  if (!tocados.has("dwell")) f.elements.dwell.value = s.dwell;

  $("petOut").textContent = p.escenario === "ERC" && val("conocePet") ? `Perfil de transporte: ${p.transporte}` : "";
  $("vexusOut").textContent = p.vexus !== null ? `VExUS grado ${p.vexus}. Estado: ${p.volemia}.` : "";

  const aj = {
    volCiclo: num(f, "volCiclo"),
    tHoras: Math.min(24, Math.max(1, num(f, "tHoras"))),
    dwell: Math.max(30, num(f, "dwell")),
  };
  const r = C.prescripcion(p, s, aj);

  $("avisos").innerHTML = "";
  r.avisos.forEach((a) => {
    const el = document.createElement("p");
    el.className = a.nivel === "error" ? "err" : "warn";
    el.textContent = a.texto;
    $("avisos").append(el);
  });

  const alto = p.transporte === "Alto (Rápido)", lento = p.transporte === "Bajo (Lento)";
  msg("dpaMsg", alto ? ["ok", "Modalidad de elección: la DPA con ciclos cortos es ideal para el transportador rápido."]
    : lento ? ["warn", "En transportadores lentos la DPA puede dar infradiálisis: considera estancias muy largas o DPCA."] : null);
  msg("dpcaMsg", alto ? ["err", "Modalidad subóptima: riesgo muy alto de falla de ultrafiltración por reabsorción diurna. Requiere icodextrina."]
    : lento ? ["ok", "Modalidad de elección: las estancias largas de la DPCA dan buena depuración en transportadores lentos."] : null);

  $("oT").textContent = `${fmt(aj.tHoras)} h`;
  $("oC").textContent = fmt(r.ciclos);
  $("oVT").textContent = `${fmt(r.volTotal)} ml`;
  $("oV").textContent = `${fmt(aj.volCiclo)} ml`;
  $("oD").textContent = `${fmt(aj.dwell)} min`;
  $("oSol").textContent = s.solDpa;
  $("oLast").textContent = s.ultimaInfusion;

  $("oR").textContent = fmt(r.recambiosDpca);
  $("oVB").textContent = `${fmt(r.volDpca)} ml`;
  const erc = p.escenario === "ERC";
  $("oDwellD").textContent = erc ? `Estancia diurna: máximo ${fmt(r.dwellDiurnoDpca)} min por recambio para evitar reabsorción hídrica.` : "";
  $("oDwellD").hidden = !erc;
  $("oTope").textContent = erc && p.tipo === "Adulto" && aj.volCiclo > 2000 ? "Volumen limitado a 2000 ml en DPCA del adulto (prevención de aumento de la presión intraabdominal)." : "";
  $("oTope").className = $("oTope").textContent ? "warn" : "";
  $("oSolD").textContent = s.solDpcaDiurna;
  $("oSolN").textContent = s.solDpcaNocturna;

  const k = {
    volDrenado: num(fk, "volDrenado"), diuresis: num(fk, "diuresis"),
    ureaD: num(fk, "ureaD"), crD: num(fk, "crD"), ureaO: num(fk, "ureaO"), crO: num(fk, "crO"),
  };
  const a = C.adecuacion(s, { urea: p.urea, cr: p.cr }, k, r.volTotal);
  $("ade").innerHTML = a
    ? `<div><dt>Kt/V urea total</dt><dd>${fmt(a.ktvTotal, 2)}</dd></div>
       <div><dt>Aclaramiento de creatinina (L/sem/1.73 m²)</dt><dd>${fmt(a.ccrTotal, 1)}</dd></div>
       <div><dt>Ultrafiltración neta</dt><dd>${fmt(a.ufNeta)} ml</dd></div>`
    : "<div><dt>Faltan urea o creatinina séricas</dt><dd>—</dd></div>";

  $("nota").textContent = nota(p, s, r, aj);
}

function msg(id, m) {
  const el = $(id);
  el.className = m ? m[0] : "";
  el.textContent = m ? m[1] : "";
  el.hidden = !m;
}

function nota(p, s, r, aj) {
  const metodo = p.metodo === "pocus" ? "POCUS Avanzado (VExUS + LUS)" : "Examen Físico Clínico";
  const esc = p.escenario === "LRA" ? "LRA (Agudo)" : "ERC (Crónico)";
  return `INDICACIÓN DE DIÁLISIS PERITONEAL (${p.tipo} - ${esc})
--------------------------------------------------------
1. DATOS BIOMÉTRICOS Y CINÉTICOS:
- Peso: ${p.peso} kg | Talla: ${p.talla} cm | ASC: ${s.asc.toFixed(2)} m2 | V: ${s.vDist.toFixed(1)} L
- Perfil de Transporte (PET): ${s.transporte}

2. ESTADO CLÍNICO Y VOLEMIA:
- Volemia: ${p.volemia} (Evaluación: ${metodo})
- Glucosa: ${p.glucosa} mg/dL | K: ${p.k} mEq/L | BUN: ${p.bun} mg/dL | Na: ${p.na} mEq/L

3. PRESCRIPCIÓN AUTOMATIZADA (DPA):
- Tiempo de Terapia: ${aj.tHoras} horas
- Volumen Total: ${r.volTotal.toFixed(0)} ml
- Ciclos: ${r.ciclos}
- Volumen por Ciclo: ${aj.volCiclo.toFixed(0)} ml
- Estancia (Dwell): ${aj.dwell.toFixed(0)} min
- Solución en Ciclos: ${s.solDpa}
- Última Infusión: ${s.ultimaInfusion}

4. PRESCRIPCIÓN MANUAL (DPCA) [Sujeta a compatibilidad con PET]:
- Recambios: ${r.recambiosDpca}
- Volumen por Bolsa: ${r.volDpca.toFixed(0)} ml (Límite fisiológico de 2L aplicado)
- Estancia Diurna Máxima: ${r.dwellDiurnoDpca.toFixed(0)} min
- Solución Diurna: ${s.solDpcaDiurna}
- Solución Nocturna: ${s.solDpcaNocturna}
--------------------------------------------------------
*Validar los resultados otorgados acorde a juicio clínico experto*`;
}

// Al cambiar de población, propone valores base como la versión original.
f.addEventListener("change", (e) => {
  if (e.target.name === "tipo") {
    const ad = e.target.value === "Adulto";
    f.elements.peso.value = ad ? 70 : 15;
    f.elements.talla.value = ad ? 170 : 100;
    f.elements.edad.value = ad ? 50 : 8;
    f.elements.cr.value = ad ? "3.0" : "1.0";
  }
});
f.addEventListener("input", (e) => {
  if (["volCiclo", "tHoras", "dwell", "urea"].includes(e.target.name)) tocados.add(e.target.name);
  render();
});
f.addEventListener("change", render);
fk.addEventListener("input", render);
$("reset").addEventListener("click", () => {
  ["volCiclo", "tHoras", "dwell"].forEach((n) => tocados.delete(n));
  render();
});

document.querySelectorAll('[role="tab"]').forEach((b) =>
  b.addEventListener("click", () => {
    document.querySelectorAll('[role="tab"]').forEach((x) => x.setAttribute("aria-selected", String(x === b)));
    document.querySelectorAll("[data-panel]").forEach((pn) => (pn.hidden = pn.dataset.panel !== b.dataset.tab));
  })
);

$("copiar").addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText($("nota").textContent);
    $("copiado").textContent = "Nota copiada.";
  } catch {
    $("copiado").textContent = "No se pudo copiar: selecciona el texto y cópialo a mano.";
  }
});

if ("serviceWorker" in navigator && location.protocol === "https:") {
  navigator.serviceWorker.register("sw.js");
}

render();
