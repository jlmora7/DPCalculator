// Motor de cálculo de PD Prescriber Pro (versión web).
// Traducción fiel de la lógica de app.py (Streamlit). Funciones puras, sin DOM,
// para poder probarlas en Node y reutilizarlas en la futura app móvil.
// Fuentes de las fórmulas: ver docs/FUENTES.md.

// Superficie corporal, Du Bois & Du Bois (Arch Intern Med, 1916). Peso kg, talla cm.
export function ascAdulto(peso, talla) {
  return 0.007184 * Math.pow(peso, 0.425) * Math.pow(talla, 0.725);
}

// Superficie corporal pediátrica, Haycock et al. (J Pediatr, 1978).
export function ascPediatrica(peso, talla) {
  return 0.024265 * Math.pow(peso, 0.5378) * Math.pow(talla, 0.3964);
}

// Agua corporal total (V), Watson et al. (Am J Clin Nutr, 1980). Litros.
export function vWatson(sexo, edad, peso, talla) {
  if (sexo === "Masculino") {
    return 2.447 - 0.09156 * edad + 0.1074 * talla + 0.3362 * peso;
  }
  return -2.097 + 0.1069 * talla + 0.2466 * peso;
}

// Agua corporal total pediátrica, ecuaciones de Mellits & Cheek (1970). Litros.
export function vPediatrico(sexo, peso, talla) {
  const tallaM = talla / 100;
  if (sexo === "Masculino") {
    if (tallaM < 1.327) return -1.927 + 0.465 * peso + 0.045 * talla;
    return -21.993 + 0.406 * peso + 0.209 * talla;
  }
  if (tallaM < 1.108) return 0.076 + 0.507 * peso + 0.013 * talla;
  return -10.313 + 0.252 * peso + 0.154 * talla;
}

// Categorías del PET por D/P de creatinina a 4 h, Twardowski et al. (Perit Dial Bull, 1987).
export function clasificarPet(dpCr) {
  if (dpCr > 0.81) return "Alto (Rápido)";
  if (dpCr >= 0.65) return "Promedio Alto";
  if (dpCr >= 0.5) return "Promedio Bajo";
  return "Bajo (Lento)";
}

// VExUS, Beaubien-Souligny et al. (Ultrasound J, 2020).
// vciDilatada: VCI ≥ 2 cm. hep/port/ren: 0 normal, 1 leve, 2 grave.
export function gradoVexus(vciDilatada, hep, port, ren) {
  if (!vciDilatada) return 0;
  const graves = [hep, port, ren].filter((x) => x === 2).length;
  if (graves >= 2) return 3;
  if (graves === 1) return 2;
  return 1;
}

// lus: 0 líneas A, 1 B focales, 2 B difusas, 3 B difusas + derrame.
export function volemiaPocus(vexus, lus) {
  if (vexus === 3 || lus === 3) return "Sobrecarga Severa";
  if (vexus === 2 || lus === 2) return "Sobrecarga Moderada";
  if (vexus === 1 || lus === 1) return "Sobrecarga Leve";
  return "Euvolémico";
}

// Prescripción sugerida (antes del ajuste fino).
export function sugerencia(p) {
  const adulto = p.tipo === "Adulto";
  const lra = p.escenario === "LRA";
  const catReciente = lra && p.cateterReciente;
  let asc, vDist, volSugerido;
  if (adulto) {
    asc = ascAdulto(p.peso, p.talla);
    vDist = vWatson(p.sexo, p.edad, p.peso, p.talla);
    const volBase = asc * (catReciente ? 1000 : 1500);
    volSugerido = Math.floor(Math.min(volBase, 2500) / 100) * 100;
  } else {
    asc = ascPediatrica(p.peso, p.talla);
    vDist = vPediatrico(p.sexo, p.peso, p.talla);
    volSugerido = asc * (catReciente ? 600 : 1100);
  }

  const transporte = lra ? "Desconocido (Agudo)" : p.transporte;
  const urgencia = p.k >= 6.0 || p.ph < 7.2 || p.hco3 < 15 || p.bun > 70;

  let tHoras, dwell;
  if (lra) {
    tHoras = urgencia ? 16 : 12;
    dwell = urgencia ? 60 : 120;
  } else if (transporte === "Alto (Rápido)") {
    dwell = 60; tHoras = 9;
  } else if (transporte === "Promedio Alto") {
    dwell = 100; tHoras = 9;
  } else if (transporte === "Promedio Bajo") {
    dwell = 150; tHoras = 10;
  } else if (transporte === "Bajo (Lento)") {
    dwell = 180; tHoras = 12;
  } else {
    dwell = 120; tHoras = 9;
  }
  if (p.na > 145) dwell = Math.max(dwell, 90);

  const vol = p.volemia;
  const alto = transporte === "Alto (Rápido)";
  const icodextrina =
    vol.includes("Moderada") || vol.includes("Severa") || p.glucosa > 200 || (alto && !lra);

  let solDpa, solDpcaDiurna, ultimaInfusion, solDpcaNocturna;
  if (vol.includes("Euvolémico")) {
    solDpa = "Dextrosa 1.5%";
    solDpcaDiurna = "Dextrosa 1.5% en todos los recambios";
    ultimaInfusion = alto ? "Icodextrina 7.5%" : (!lra ? "Dextrosa 1.5% o Día Seco" : "Dextrosa 1.5%");
    solDpcaNocturna = alto ? "Icodextrina 7.5%" : "Dextrosa 1.5%";
  } else if (vol.includes("Leve")) {
    solDpa = "Dextrosa 2.5% (o mixto 1.5% / 2.5%)";
    solDpcaDiurna = "Bolsas alternas de Dextrosa 1.5% y 2.5%";
    ultimaInfusion = alto ? "Icodextrina 7.5%" : "Dextrosa 2.5%";
    solDpcaNocturna = alto ? "Icodextrina 7.5%" : "Dextrosa 2.5%";
  } else {
    solDpa = "Dextrosa 2.5% estricto (Evitar 4.25%)";
    solDpcaDiurna = "Dextrosa 2.5% en todos los recambios";
    ultimaInfusion = icodextrina ? "Icodextrina 7.5%" : "Dextrosa 2.5%";
    solDpcaNocturna = icodextrina ? "Icodextrina 7.5%" : "Dextrosa 2.5%";
  }

  return {
    asc, vDist, transporte, urgencia, icodextrina,
    volSugerido: Math.trunc(volSugerido), // como int() en Streamlit
    tHoras, dwell,
    solDpa, solDpcaDiurna, ultimaInfusion, solDpcaNocturna,
  };
}

// Prescripción final con los valores ajustados por el médico.
export function prescripcion(p, s, ajuste) {
  const adulto = p.tipo === "Adulto";
  const lra = p.escenario === "LRA";
  const { volCiclo, tHoras, dwell } = ajuste;
  const avisos = [];

  if (s.transporte === "Alto (Rápido)" && dwell > 90 && !lra) {
    avisos.push({ nivel: "error", texto: "Incongruencia cinética: en un transportador rápido, estancias mayores de 90 min disipan el gradiente osmótico, con pérdida de ultrafiltración y reabsorción hídrica." });
  }
  if (s.transporte === "Bajo (Lento)" && dwell < 120 && !lra) {
    avisos.push({ nivel: "warning", texto: "Incongruencia cinética: en un transportador lento, estancias cortas darán un aclaramiento de urea y creatinina (Kt/V) insuficiente." });
  }
  if (volCiclo > (adulto ? s.asc * 1500 : s.asc * 1200)) {
    avisos.push({ nivel: "warning", texto: `El volumen excede el límite anatómico seguro para una ASC de ${s.asc.toFixed(2)} m².` });
  }

  const ciclos = Math.floor((tHoras * 60) / (dwell + 20));
  const volTotal = volCiclo * ciclos;

  let volDpca, dwellDiurnoDpca, recambiosDpca;
  if (!lra) {
    volDpca = adulto ? Math.min(volCiclo, 2000) : volCiclo;
    dwellDiurnoDpca = Math.min(dwell, 240);
    recambiosDpca = p.diuresisResidual ? 3 : 4;
  } else {
    volDpca = volCiclo;
    dwellDiurnoDpca = dwell;
    recambiosDpca = Math.floor(24 / ((dwellDiurnoDpca + 20) / 60));
  }

  return { avisos, ciclos, volTotal, volDpca, dwellDiurnoDpca, recambiosDpca };
}

// Adecuación semanal. Urea y creatinina en las mismas unidades en plasma, dializado y orina.
// Volúmenes en litros/24 h. Devuelve null si faltan datos base.
export function adecuacion(s, plasma, k, volTotalDpa) {
  const { urea, cr } = plasma;
  if (!(s.vDist > 0 && urea > 0 && cr > 0)) return null;
  const ktvP = (7 * ((k.ureaD / urea) * k.volDrenado)) / s.vDist;
  const ktvR = k.diuresis > 0 ? (7 * ((k.ureaO / urea) * k.diuresis)) / s.vDist : 0;
  const ccrP = 7 * ((k.crD / cr) * k.volDrenado) * (1.73 / s.asc);
  const ccrR = k.diuresis > 0
    ? 7 * ((((k.crO / cr) * k.diuresis) + ((k.ureaO / urea) * k.diuresis)) / 2) * (1.73 / s.asc)
    : 0;
  const ufNeta = k.volDrenado * 1000 - volTotalDpa;
  return { ktvP, ktvR, ktvTotal: ktvP + ktvR, ccrP, ccrR, ccrTotal: ccrP + ccrR, ufNeta };
}
