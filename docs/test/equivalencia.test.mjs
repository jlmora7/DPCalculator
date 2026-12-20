// Compara el motor JS (docs/calc.js) contra app.py original ejecutado con un
// Streamlit simulado, en miles de casos aleatorios. Requiere python3.
// Uso: node docs/test/equivalencia.test.mjs [ruta_harness]
import { execFileSync } from "node:child_process";
import { writeFileSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import * as C from "../calc.js";

const here = dirname(fileURLToPath(import.meta.url));
const repo = join(here, "..", "..");
const harness = process.argv[2] || join(here, "fake_st.py");

// mulberry32: generador de 32 bits exacto en JS (Math.imul). El LCG anterior multiplicaba por
// encima de 2^53, perdía precisión y entraba en un ciclo corto: solo ~770 de los 3000 casos eran distintos.
let seed = 12345;
const rnd = () => {
  seed = (seed + 0x6d2b79f5) | 0;
  let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
};
const pick = (a) => a[Math.floor(rnd() * a.length)];
const num = (lo, hi, dec = 1) => +(lo + rnd() * (hi - lo)).toFixed(dec);

const LUS = ["Líneas A (Patrón Seco)", "Líneas B Focales (< 3 por espacio)", "Líneas B Difusas (≥ 3 bilaterales)", "Líneas B Difusas + Derrame Pleural"];
const HEP = ["Normal (S > D)", "Leve (S < D)", "Severo (Reversión onda S)"];
const POR = ["Normal (< 30%)", "Leve (30 - 49%)", "Severo (≥ 50%)"];
const REN = ["Normal (Continuo)", "Leve (Bifásico discontinuo)", "Severo (Monofásico diastólico)"];
const PET = ["Promedio Alto", "Promedio Bajo", "Alto (Rápido)", "Bajo (Lento)"];
const SEV = ["Euvolémico", "Leve", "Moderada", "Severa"];

function caso() {
  const adulto = rnd() < 0.7;
  const c = {
    tipo: adulto ? "Adulto" : "Pediátrico",
    peso: adulto ? num(35, 140) : num(3, 60),
    talla: adulto ? num(140, 200, 0) : num(50, 170, 0),
    edad: adulto ? Math.floor(num(18, 90, 0)) : Math.floor(num(0, 17, 0)),
    sexo: pick(["Masculino", "Femenino"]),
    escenario: pick(["LRA", "ERC"]),
    cateterReciente: rnd() < 0.5,
    diuresisResidual: rnd() < 0.5,
    conocePet: rnd() < 0.5,
    dpCr: num(0.3, 1.05, 2),
    transporteSel: pick(PET),
    pocus: rnd() < 0.6,
    lus: Math.floor(rnd() * 4),
    vci: rnd() < 0.6,
    hep: Math.floor(rnd() * 3), port: Math.floor(rnd() * 3), ren: Math.floor(rnd() * 3),
    sev: pick(SEV),
    na: Math.floor(num(120, 160, 0)), k: num(2.5, 7.5), cl: 100,
    bun: Math.floor(num(5, 150, 0)), cr: num(0.3, 15),
    ph: num(6.9, 7.6, 2), hco3: num(5, 32), glucosa: Math.floor(num(50, 450, 0)),
    sobreescribir: rnd() < 0.4,
    volCicloAj: Math.floor(num(200, 3000, 0) / 10) * 10, tHorasAj: Math.floor(num(1, 24, 0)) || 1,
    dwellAj: Math.floor(num(30, 300, 0) / 10) * 10,
    volDrenado: rnd() < 0.2 ? 0 : num(0, 15), diuresis: rnd() < 0.4 ? 0 : num(0, 3),
    ureaD: num(0, 200), crD: num(0, 15), ureaO: num(0, 1500), crO: num(0, 150),
  };
  c.urea = Math.floor(c.bun * 2.14);
  return c;
}

function aPython(c) {
  const d = {
    "Población": c.tipo, "Peso (kg)": c.peso, "Talla (cm)": c.talla, "Edad (años)": c.edad, "Sexo": c.sexo,
    "Contexto Clínico": c.escenario === "LRA" ? "LRA (Agudo)" : "ERC (Crónico)",
    "Días del Catéter": c.cateterReciente ? "< 48h (Riesgo de fuga)" : "> 48h (Maduro)",
    "Diuresis Residual": c.diuresisResidual ? "> 100 ml/día" : "Anuria",
    "¿Conoce D/P Creatinina (4h)?": c.conocePet, "Valor D/P Creatinina": c.dpCr,
    "Perfil de Transporte": c.transporteSel,
    "Método de Evaluación": c.pocus ? "POCUS Avanzado (VExUS + LUS)" : "Examen Físico Clínico",
    "Patrón Pleuropulmonar": LUS[c.lus],
    "Diámetro VCI": c.vci ? "≥ 2 cm (Plétora)" : "< 2 cm (Grado 0 automático)",
    "Vena Hepática": HEP[c.hep], "Vena Porta": POR[c.port], "Vena Intrarenal": REN[c.ren],
    "Severidad de Sobrecarga": c.sev,
    "Sodio (mEq/L)": c.na, "Potasio (mEq/L)": c.k, "Cloro (mEq/L)": c.cl, "BUN (mg/dL)": c.bun,
    "Urea (mg/dL)": c.urea, "Creatinina (mg/dL)": c.cr, "pH Gasométrico": c.ph, "HCO3 (mEq/L)": c.hco3,
    "Glucosa (mg/dL)": c.glucosa,
    "Vol. Drenado Peritoneal 24h (L)": c.volDrenado, "Diuresis Residual 24h (L)": c.diuresis,
    "Urea Dializado (mg/dL)": c.ureaD, "Cr Dializado (mg/dL)": c.crD, "Urea Orina (mg/dL)": c.ureaO, "Cr Orina (mg/dL)": c.crO,
  };
  if (c.sobreescribir) {
    d["Volumen a Infundir por Ciclo (ml)"] = c.volCicloAj;
    d["Tiempo de Terapia (Horas)"] = c.tHorasAj;
    d["Estancia en Cavidad (min)"] = c.dwellAj;
  }
  return d;
}

function enJs(c) {
  let transporte = c.transporteSel;
  if (c.escenario === "ERC" && c.conocePet) transporte = C.clasificarPet(c.dpCr);
  let volemia, vexus = null;
  if (c.pocus) {
    vexus = C.gradoVexus(c.vci, c.hep, c.port, c.ren);
    volemia = C.volemiaPocus(vexus, c.lus);
  } else volemia = c.sev;
  const p = { ...c, transporte, volemia };
  const s = C.sugerencia(p);
  const aj = c.sobreescribir
    ? { volCiclo: c.volCicloAj, tHoras: c.tHorasAj, dwell: c.dwellAj }
    : { volCiclo: s.volSugerido, tHoras: s.tHoras, dwell: s.dwell };
  const r = C.prescripcion(p, s, aj);
  const a = C.adecuacion(s, { urea: c.urea, cr: c.cr }, c, r.volTotal);
  return { s, r, a, volemia, vexus, aj };
}

const N = 3000;
const casos = Array.from({ length: N }, caso);
const dir = mkdtempSync(join(tmpdir(), "dpeq-"));
writeFileSync(join(dir, "casos.json"), JSON.stringify(casos.map(aPython)));
const py = JSON.parse(execFileSync("python3", ["-I", harness, join(repo, "app.py"), join(dir, "casos.json")], { maxBuffer: 1 << 28 }).toString());

const close = (a, b) => Math.abs(a - b) <= 1e-9 * Math.max(1, Math.abs(a), Math.abs(b));
let fallos = 0;
const fallo = (i, campo, js, pyv) => { if (fallos++ < 15) console.log(`caso ${i} ${campo}: js=${js} py=${pyv}`); };

casos.forEach((c, i) => {
  const j = enJs(c), v = py[i].vars;
  const nums = [["asc", j.s.asc], ["v_dist", j.s.vDist], ["t_horas_sugerido", j.s.tHoras], ["dwell_sugerido", j.s.dwell],
    ["ciclos_final", j.r.ciclos], ["vol_total_final", j.r.volTotal], ["vol_dpca_final", j.r.volDpca],
    ["dwell_diurno_dpca", j.r.dwellDiurnoDpca], ["recambios_dpca", j.r.recambiosDpca]];
  for (const [k, val] of nums) if (!close(val, Number(v[k]))) fallo(i, k, val, v[k]);
  if (Math.trunc(Number(v.vol_sugerido)) !== j.s.volSugerido) fallo(i, "vol_sugerido", j.s.volSugerido, v.vol_sugerido);
  for (const [k, val] of [["hallazgo_vol", j.volemia], ["transporte_val", j.s.transporte], ["sol_dpa_ciclos", j.s.solDpa],
    ["sol_dpca_diurna", j.s.solDpcaDiurna], ["last_fill", j.s.ultimaInfusion], ["noc_dpca", j.s.solDpcaNocturna]])
    if (val !== v[k]) fallo(i, k, val, v[k]);
  if (String(j.s.urgencia) !== String(v.urgencia).toLowerCase()) fallo(i, "urgencia", j.s.urgencia, v.urgencia);
  if (String(j.s.icodextrina) !== String(v.icodextrina_recomendada).toLowerCase()) fallo(i, "icodextrina", j.s.icodextrina, v.icodextrina_recomendada);
  if (j.vexus !== null && j.vexus !== v.vexus_grade) fallo(i, "vexus", j.vexus, v.vexus_grade);
  if (Boolean(j.a) !== (v.ktv_p != null)) fallo(i, "adecuación calculada", Boolean(j.a), v.ktv_p != null);
  if (j.a) {
    for (const [k, val] of [["ktv_p", j.a.ktvP], ["ktv_r", j.a.ktvR], ["ccr_p", j.a.ccrP], ["ccr_r", j.a.ccrR], ["uf_neta", j.a.ufNeta]])
      if (!close(val, Number(v[k]))) fallo(i, k, val, v[k]);
  }
  // Avisos: mismo número de errores/advertencias de cinética y volumen
  const pyAvisos = py[i].msgs.filter(([t, m]) => (t === "error" || t === "warning") && /Incongruencia|excede/.test(m)).length;
  if (pyAvisos !== j.r.avisos.length) fallo(i, "avisos", j.r.avisos.length, pyAvisos);
});

const distintos = new Set(casos.map((c) => JSON.stringify(c))).size;
if (distintos < N) fallo("-", "casos distintos", distintos, N);
console.log(fallos === 0 ? `OK: ${N} casos distintos, idénticos a app.py` : `FALLOS: ${fallos}`);
process.exit(fallos === 0 ? 0 : 1);
