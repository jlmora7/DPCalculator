# Fuentes de las fórmulas de PD Prescriber Pro

La versión web (`docs/`) reproduce la lógica de `app.py` sin cambios clínicos. Una prueba automática compara las dos versiones en 3000 casos al azar (`docs/test/equivalencia.test.mjs`).

## Fórmulas con fuente primaria verificada

| Cálculo | Fórmula en el código | Fuente | Estado |
|---|---|---|---|
| Superficie corporal (adulto) | 0.007184 × peso^0.425 × talla^0.725 | Du Bois D, Du Bois EF. Arch Intern Med, 1916 | Correcta |
| Superficie corporal (pediátrica) | 0.024265 × peso^0.5378 × talla^0.3964 | Haycock GB et al. J Pediatr, 1978 | Correcta |
| Agua corporal total, V (adulto) | Hombre: 2.447 − 0.09156·edad + 0.1074·talla + 0.3362·peso. Mujer: −2.097 + 0.1069·talla + 0.2466·peso | Watson PE et al. Am J Clin Nutr, 1980 | Correcta |
| Agua corporal total, V (pediátrica) | Ecuaciones por sexo con corte de talla 132.7 cm (niños) y 110.8 cm (niñas) | Mellits ED, Cheek DB. Monogr Soc Res Child Dev, 1970 | Coeficientes correctos. El código no cita la fuente |
| Categorías del PET | D/P creatinina 4 h: > 0.81 alto, 0.65–0.81 promedio alto, 0.50–0.64 promedio bajo, < 0.50 bajo | Twardowski ZJ et al. Perit Dial Bull, 1987 | Correcta |
| VExUS | VCI < 2 cm = grado 0; ≥ 2 cm con 0, 1 o ≥ 2 patrones graves = grados 1, 2 y 3. Hepática, porta (pulsatilidad 30 % y 50 %) e intrarrenal | Beaubien-Souligny W et al. Ultrasound J, 2020 | Correcta |
| Kt/V semanal (peritoneal y renal) | 7 × (D/P urea × volumen drenado) / V; 7 × (U/P urea × diuresis) / V | Guías KDOQI de adecuación en DP, 2006 | Correcta |
| Aclaramiento de creatinina semanal | Peritoneal: 7 × D/P Cr × volumen × 1.73/ASC. Renal: promedio de aclaramientos de urea y creatinina × 7 × 1.73/ASC | Guías KDOQI de adecuación en DP, 2006 | Correcta |
| Urea desde BUN | urea = BUN × 2.14 | Relación de pesos moleculares (60/28) | Correcta |

## Reglas de la app sin fuente citada (criterio del autor)

Son heurísticas razonables, pero ninguna guía las da como fórmula. Conviene decidir si se citan, se ajustan o se presentan como sugerencia del autor.

- Volumen de llenado = ASC × 1500 ml en el adulto (× 1000 con catéter < 48 h), con tope de 2500 ml; ASC × 1100 ml en el niño (× 600 con catéter < 48 h). Las guías pediátricas de la ISPD hablan de un llenado meta de alrededor de 1000–1200 ml/m², pero no como multiplicador fijo.
- Criterios de "urgencia" (K ≥ 6, pH < 7.20, HCO₃ < 15, BUN > 70) que cambian tiempo y estancia en LRA.
- Estancia y horas por tipo de transportador (60/100/150/180 min; 9–12 h).
- 20 min por recambio (llenado + drenaje) al calcular el número de ciclos.
- Na > 145 → estancia mínima de 90 min (fisiología del cribado de sodio).
- Elección de dextrosa e icodextrina según volemia, glucosa > 200 mg/dL y transportador rápido.
- Topes de DPCA: 2000 ml por bolsa en el adulto, 240 min de estancia diurna, 3 recambios con diuresis > 100 ml/día y 4 con anuria.
- Mapeo de líneas B y VExUS a sobrecarga leve, moderada o grave.

## Detalles de lógica para revisar (no se cambiaron)

1. En ERC la estancia diurna de la DPCA sale de la estancia de la DPA (`min(estancia, 240)`). Con un transportador promedio alto da 100 min por recambio con solo 3–4 recambios al día, lo que no corresponde a una DPCA habitual de 4–6 h por recambio.
2. La ultrafiltración neta resta el volumen total infundido por la DPA aunque el drenado de 24 h venga de una DPCA, y no cuenta la última infusión.
3. La nota dice "Límite fisiológico de 2L aplicado" aun cuando el volumen no llegó al tope.

## Elementos visuales

- Meta de Kt/V en la pestaña de adecuación: Kt/V semanal total ≥ 1.7, guías KDOQI de adecuación en DP (2006), guía 2 (adultos; en anuria, Kt/V peritoneal ≥ 1.7). Las guías ISPD 2020 piden una prescripción centrada en la persona y no fijan un número único; la meta se muestra como referencia.
  - Solo se muestra en ERC del adulto y cuando ya hay drenado y urea del dializado. No se muestra en LRA: las guías ISPD de DP en lesión renal aguda (actualización 2020, Perit Dial Int 2021) proponen otra meta (Kt/V semanal de 2.2). Tampoco en niños: una tabla de metas pediátricas (Pediatr Nephrol, 2009) da Kt/V ≥ 1.8; falta confirmarlo en la guía KDOQI pediátrica.
- La barra de la sesión de DPA solo dibuja los números ya calculados: cada ciclo es estancia + 20 min de recambio.
- El aviso de criterios de urgencia repite las reglas de la app (K ≥ 6, pH < 7.20, HCO₃ < 15, BUN > 70), que solo cambian la pauta en LRA. Las horas y la estancia del aviso salen de la sugerencia (con Na > 145 la estancia es de 90 min, no de 60).
- La carátula del encabezado dibuja la sesión como una vuelta completa que empieza arriba: cada arco es la estancia de un ciclo, cada tramo amarillo los 20 min de recambio y cada marca del borde una hora de terapia; el nivel de líquido del centro es proporcional al volumen por ciclo (hasta 3000 ml).
