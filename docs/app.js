// Interfaz de PD Prescriber Pro. No guarda ni envía datos: todo vive en memoria.
import * as C from "./calc.js";

const f = document.getElementById("f");
const fk = document.getElementById("fk");
const $ = (id) => document.getElementById(id);
// Campos que el médico puede escribir a mano (ajuste fino y urea). Como en app.py (Streamlit),
// el valor escrito a mano se conserva mientras su valor sugerido no cambie; si el sugerido
// cambia (por ejemplo, al pasar de adulto a pediátrico), el campo vuelve al nuevo sugerido.
const tocados = new Map(); // campo → clave del sugerido que había cuando se escribió a mano
const claves = new Map();  // campo → clave del último valor sugerido

const leer = (form, name) => parseFloat(form.elements[name].value); // NaN si está vacío
const num = (form, name) => {
  const v = leer(form, name);
  return Number.isFinite(v) ? v : 0;
};
const NOMBRES = {
  peso: "peso", talla: "talla", edad: "edad", na: "sodio", k: "potasio", bun: "BUN", ph: "pH",
  hco3: "HCO₃", glucosa: "glucosa", dpCr: "D/P de creatinina",
  volCiclo: "volumen por ciclo", tHoras: "tiempo de terapia", dwell: "estancia",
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

// Pone el valor sugerido, salvo que el usuario lo haya cambiado y el sugerido siga igual.
function sincronizar(name, valor, clave = valor) {
  if (tocados.has(name) && tocados.get(name) !== clave) tocados.delete(name);
  claves.set(name, clave);
  if (!tocados.has(name)) f.elements[name].value = valor;
}

// Un campo vacío no se toma como 0 (pH o HCO₃ vacíos darían "urgencia"): se pide el dato.
function faltantes(campos) {
  return campos.filter((n) => !Number.isFinite(leer(f, n)));
}
function requeridos() {
  const r = ["peso", "talla", "na", "k", "bun", "ph", "hco3", "glucosa"];
  if (val("tipo") === "Adulto" && val("sexo") === "Masculino") r.push("edad"); // solo Watson del hombre usa la edad
  if (val("escenario") === "ERC" && val("conocePet")) r.push("dpCr");
  return r;
}
function sinIndicacion(texto) {
  $("faltan").textContent = texto;
  $("faltan").hidden = false;
  document.querySelector(".res").hidden = true;
  $("resumen").hidden = true;
  $("heroVacio").hidden = false;
  $("urg").hidden = true; // sin datos completos no se sabe si hay urgencia
  $("avisos").replaceChildren();
}
// Dice también en qué paso está cada dato, porque con los pasos guiados ese paso puede estar oculto.
const textoFaltan = (campos) => {
  const pasos = [...new Set(campos.map(pasoDe).filter(Boolean))]
    .map((p) => `paso ${p}, ${document.querySelector(`#pasos [data-ir="${p}"]`).textContent.trim()}`);
  return `Faltan datos para calcular: ${campos.map((n) => NOMBRES[n]).join(", ")}${pasos.length ? ` (${pasos.join("; ")})` : ""}.`;
};

// El estado de los pasos se calcula al final: antes de sincronizar, los campos del ajuste fino
// pueden estar vacíos (al abrir la app) y el paso 5 salía marcado con datos faltantes.
function render() {
  calcular();
  estadoPasos();
}

function calcular() {
  visibilidad();
  sincronizar("urea", Math.floor(num(f, "bun") * 2.14));
  const paso = val("tipo") === "Adulto" ? 100 : 10;
  f.elements.volCiclo.step = paso;

  const p = leerPaciente();
  const petValido = p.escenario === "ERC" && val("conocePet") && Number.isFinite(leer(f, "dpCr"));
  $("petOut").textContent = petValido ? `Perfil de transporte: ${p.transporte}` : "";
  $("vexusOut").textContent = p.vexus !== null ? `VExUS grado ${p.vexus}. Estado: ${p.volemia}.` : "";
  $("vexus").hidden = p.vexus === null;
  if (p.vexus !== null) $("vexus").dataset.grado = p.vexus;

  let faltan = faltantes(requeridos());
  if (faltan.length) return sinIndicacion(textoFaltan(faltan));
  if (!(p.peso > 0 && p.talla > 0)) return sinIndicacion("El peso y la talla deben ser mayores de 0.");

  const s = C.sugerencia(p);
  sincronizar("volCiclo", s.volSugerido, `${s.volSugerido}|${paso}`);
  sincronizar("tHoras", s.tHoras);
  sincronizar("dwell", s.dwell);
  faltan = faltantes(["volCiclo", "tHoras", "dwell"]);
  if (faltan.length) return sinIndicacion(textoFaltan(faltan));
  $("faltan").hidden = true;
  document.querySelector(".res").hidden = false;
  $("resumen").hidden = false;
  $("heroVacio").hidden = true;

  // Enteros y con los mismos límites que los campos de app.py.
  const aj = {
    volCiclo: Math.trunc(num(f, "volCiclo")),
    tHoras: Math.min(24, Math.max(1, Math.trunc(num(f, "tHoras")))),
    dwell: Math.max(30, Math.trunc(num(f, "dwell"))),
  };
  const r = C.prescripcion(p, s, aj);
  sincronizarDeslizadores(p.tipo === "Adulto", aj);
  urgencia(p, s);
  $("rV").textContent = fmt(aj.volCiclo);
  $("rC").textContent = fmt(r.ciclos);
  $("rT").textContent = fmt(aj.tHoras);
  $("rVT").textContent = fmt(r.volTotal);
  lineaTiempo(aj, r);
  dial(aj, r);

  $("avisos").innerHTML = "";
  r.avisos.forEach((a) => {
    const el = document.createElement("p");
    el.className = a.nivel === "error" ? "err" : "warn";
    el.textContent = a.texto;
    $("avisos").append(el);
  });

  // s.transporte: en LRA es "Desconocido (Agudo)", aunque el selector oculto del ERC tenga otro valor.
  const alto = s.transporte === "Alto (Rápido)", lento = s.transporte === "Bajo (Lento)";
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
  // La meta de KDOQI 2006 es para la DP crónica del adulto: no se muestra en LRA ni en niños.
  // Tampoco sin urea del dializado, para no dar "por debajo de la meta" con datos a medias.
  const metaAplica = p.escenario === "ERC" && p.tipo === "Adulto" && k.volDrenado > 0 && k.ureaD > 0;
  metaKtv(a && metaAplica ? a.ktvTotal : null);

  $("nota").textContent = nota(p, s, r, aj);
}

// La urgencia la decide calc.js (s.urgencia) y solo cambia la pauta en LRA. Horas y estancia salen
// de la sugerencia: con Na > 145 la estancia mínima es 90 min, no 60.
// Los valores se muestran como se escribieron: redondeados podían leerse "BUN 70 (> 70)".
const dato = (x) => x.toLocaleString("es-MX", { maximumFractionDigits: 3 });
function urgencia(p, s) {
  const motivos = [];
  if (p.k >= 6) motivos.push(`K ${dato(p.k)} (≥ 6)`);
  if (p.ph < 7.2) motivos.push(`pH ${dato(p.ph)} (< 7.20)`);
  if (p.hco3 < 15) motivos.push(`HCO₃ ${dato(p.hco3)} (< 15)`);
  if (p.bun > 70) motivos.push(`BUN ${dato(p.bun)} (> 70)`);
  const ver = p.escenario === "LRA" && s.urgencia;
  $("urg").hidden = !ver;
  $("urg").textContent = ver ? `Criterios de urgencia de la app: ${motivos.join(", ")}. La sugerencia pasa a ${s.tHoras} h con estancias de ${s.dwell} min.` : "";
}

// Los deslizadores muestran el valor que entra al cálculo (aj): horas enteras de 1 a 24 y
// estancia ≥ 30 min. Así el de horas no crece más allá de 24 aunque se escriba 30 en el campo.
const DESLIZ = [...document.querySelectorAll(".desliz")];
function sincronizarDeslizadores(adulto, aj) {
  for (const d of DESLIZ) {
    if (d.dataset.par === "volCiclo") { d.step = adulto ? 100 : 10; d.min = adulto ? 100 : 50; }
    const v = aj[d.dataset.par];
    if (v > Number(d.max)) d.max = String(Math.ceil(v / Number(d.step)) * Number(d.step));
    d.value = String(v);
  }
}
DESLIZ.forEach((d) => d.addEventListener("input", (e) => {
  e.stopPropagation(); // el campo numérico dispara su propio evento
  const campo = f.elements[d.dataset.par];
  campo.value = d.value;
  campo.dispatchEvent(new Event("input", { bubbles: true }));
}));

// Barra de la sesión: cada ciclo es estancia + 20 min de recambio, como en calc.js.
function lineaTiempo(aj, r) {
  const total = aj.tHoras * 60;
  const barra = $("linea");
  barra.replaceChildren();
  const seg = (clase, min, titulo) => {
    const el = document.createElement("span");
    el.className = clase;
    el.style.flexGrow = String(min);
    el.title = titulo;
    barra.append(el);
  };
  for (let i = 0; i < r.ciclos; i++) {
    seg("est", aj.dwell, `Ciclo ${i + 1}: estancia ${aj.dwell} min`);
    seg("rec", 20, `Ciclo ${i + 1}: recambio 20 min`);
  }
  const libre = total - r.ciclos * (aj.dwell + 20);
  if (libre > 0) seg("lib", libre, `${libre} min sin ciclo completo`);
  barra.setAttribute("aria-label", `${r.ciclos} ${r.ciclos === 1 ? "ciclo" : "ciclos"} de ${aj.dwell} min de estancia más 20 min de recambio en ${aj.tHoras} h${libre > 0 ? `; sobran ${libre} min` : ""}.`);
}

// Meta de adecuación de las guías KDOQI de DP (2006): Kt/V semanal total ≥ 1.7.
function metaKtv(ktv) {
  const el = $("ktv");
  el.hidden = ktv === null;
  if (ktv === null) return;
  const max = Math.max(2.5, ktv * 1.1);
  const ok = ktv >= 1.7;
  el.innerHTML = `<div class="riel"><span class="relleno ${ok ? "si" : "no"}" style="width:${(ktv / max) * 100}%"></span><span class="objetivo" style="left:${(1.7 / max) * 100}%"></span></div>
    <p>${ok ? "Cumple" : "Por debajo de"} la meta de Kt/V semanal total ≥ 1.7 (guías KDOQI de adecuación en DP, 2006).</p>`;
}

// --- Pasos guiados ---
const CAMPOS_PASO = { 1: ["peso", "talla", "edad"], 2: ["dpCr"], 3: [], 4: ["na", "k", "bun", "ph", "hco3", "glucosa"], 5: ["volCiclo", "tHoras", "dwell"] };
const pasoDe = (campo) => Object.keys(CAMPOS_PASO).find((p) => CAMPOS_PASO[p].includes(campo));
let pasoActual = 1, verTodo = false;
function mostrarPaso(n) {
  pasoActual = Math.min(5, Math.max(1, n));
  document.querySelectorAll("fieldset[data-paso]").forEach((fs) => (fs.hidden = !verTodo && Number(fs.dataset.paso) !== pasoActual));
  document.querySelectorAll("#pasos [data-ir]").forEach((b) => {
    if (!verTodo && Number(b.dataset.ir) === pasoActual) b.setAttribute("aria-current", "step"); else b.removeAttribute("aria-current");
  });
  // Con todo a la vista, Anterior/Siguiente no harían nada visible.
  document.querySelectorAll(".nav-paso").forEach((nv) => (nv.hidden = verTodo));
  // En el teléfono la barra se desliza de lado: centra el paso actual para que no quede fuera de la vista.
  const nav = $("pasos"), activo = nav.querySelector(`[data-ir="${pasoActual}"]`);
  if (!verTodo && nav.scrollWidth > nav.clientWidth) nav.scrollLeft = Math.max(0, activo.offsetLeft - (nav.clientWidth - activo.offsetWidth) / 2);
}
// Lleva la vista al inicio del paso (la barra de pasos queda fija arriba: scroll-padding-top).
function verPaso(enfocar) {
  const fs = document.querySelector(`fieldset[data-paso="${pasoActual}"]`);
  fs.scrollIntoView?.({ block: "start" });
  if (enfocar) { fs.tabIndex = -1; fs.focus?.({ preventScroll: true }); } // el botón pulsado quedó oculto
}
function estadoPasos() {
  const req = new Set([...requeridos(), "volCiclo", "tHoras", "dwell"]);
  document.querySelectorAll("#pasos [data-ir]").forEach((b) => {
    const campos = CAMPOS_PASO[b.dataset.ir].filter((c) => req.has(c));
    const falta = faltantes(campos).length > 0;
    b.classList.toggle("falta", falta);
    b.classList.toggle("ok", !falta);
    // El punto de color no lo oye un lector de pantalla: el estado va también en el nombre.
    if (falta) b.setAttribute("aria-label", `${b.textContent.trim()}: faltan datos`); else b.removeAttribute("aria-label");
  });
}
document.querySelectorAll("#pasos [data-ir]").forEach((b) => b.addEventListener("click", () => {
  mostrarPaso(Number(b.dataset.ir));
  verPaso(false);
}));
document.querySelectorAll("[data-mover]").forEach((b) => b.addEventListener("click", () => {
  mostrarPaso(pasoActual + Number(b.dataset.mover));
  verPaso(true);
}));
$("todo").addEventListener("click", () => {
  verTodo = !verTodo;
  $("todo").setAttribute("aria-pressed", String(verTodo));
  $("todo").textContent = verTodo ? "Ver por pasos" : "Ver todo";
  mostrarPaso(pasoActual);
});

// Botones − / + en los datos del paciente, para ajustar sin teclado.
["peso", "talla", "edad", "dpCr"].forEach((n) => {
  const campo = f.elements[n];
  // La etiqueta debe apuntar al campo: sin "for", su control sería el primer botón (−) y un toque
  // en el texto de la etiqueta bajaría el valor sin avisar (y el campo se quedaría sin nombre).
  if (!campo.id) campo.id = `campo-${n}`;
  const etiqueta = campo.closest("label");
  if (etiqueta) etiqueta.htmlFor = campo.id;
  const caja = document.createElement("span");
  caja.className = "stepper";
  campo.replaceWith(caja);
  const boton = (signo) => {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = signo > 0 ? "+" : "−";
    b.setAttribute("aria-label", `${signo > 0 ? "Subir" : "Bajar"} ${NOMBRES[n] ?? n}`);
    b.addEventListener("click", () => {
      const paso = parseFloat(campo.step) || 1;
      const dec = (String(campo.step).split(".")[1] || "").length;
      let nuevo = Math.max(parseFloat(campo.min) || 0, (parseFloat(campo.value) || 0) + signo * paso);
      const max = parseFloat(campo.max); // D/P de creatinina: 0.10–1.10, como en app.py
      if (Number.isFinite(max)) nuevo = Math.min(max, nuevo);
      campo.value = nuevo.toFixed(dec);
      campo.dispatchEvent(new Event("input", { bubbles: true }));
    });
    return b;
  };
  caja.append(boton(-1), campo, boton(1));
});

// Carátula de la cicladora: la vuelta completa es el tiempo de terapia; cada ciclo es estancia + 20 min de recambio.
const SVGNS = "http://www.w3.org/2000/svg";
function dial(aj, r) {
  const svg = $("dial");
  svg.replaceChildren();
  const total = aj.tHoras * 60;
  const circulo = (clase) => {
    const c = document.createElementNS(SVGNS, "circle");
    c.setAttribute("cx", "120"); c.setAttribute("cy", "120"); c.setAttribute("r", "100");
    c.setAttribute("class", clase);
    svg.append(c);
    return c;
  };
  circulo("pista");
  let t = 0;
  const arco = (min, clase, titulo) => {
    const c = circulo(clase);
    c.setAttribute("pathLength", "1000");
    const largo = (min / total) * 1000, ini = (t / total) * 1000;
    c.setAttribute("stroke-dasharray", `${Math.max(0.5, largo - 3)} 1000`);
    c.setAttribute("stroke-dashoffset", String(-ini));
    const tt = document.createElementNS(SVGNS, "title"); tt.textContent = titulo; c.append(tt);
    t += min;
  };
  for (let i = 0; i < r.ciclos; i++) {
    arco(aj.dwell, "est", `Ciclo ${i + 1}: estancia de ${aj.dwell} min`);
    arco(20, "rec", `Ciclo ${i + 1}: recambio de 20 min`);
  }
  for (let h = 0; h < aj.tHoras; h++) {
    // Sin restar 90°: el SVG entero ya está girado −90° (CSS), igual que los arcos, que empiezan en 0°.
    const ang = (h / aj.tHoras) * 2 * Math.PI;
    const l = document.createElementNS(SVGNS, "line");
    l.setAttribute("x1", String(120 + 112 * Math.cos(ang))); l.setAttribute("y1", String(120 + 112 * Math.sin(ang)));
    l.setAttribute("x2", String(120 + 119 * Math.cos(ang))); l.setAttribute("y2", String(120 + 119 * Math.sin(ang)));
    l.setAttribute("class", "hora");
    svg.append(l);
  }
  svg.setAttribute("aria-label", `${r.ciclos === 1 ? "1 ciclo" : `${r.ciclos} ciclos`} de ${fmt(aj.volCiclo)} ml en ${aj.tHoras} h; ${fmt(r.volTotal)} ml en total.`);
  $("nivel").style.height = `${Math.min(100, (aj.volCiclo / 3000) * 100)}%`;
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
  const n = e.target.name;
  if (claves.has(n)) tocados.set(n, claves.get(n));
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

mostrarPaso(1);
render();
