import streamlit as st
import math

# --- 1. CONFIGURACIÓN DE INTERFAZ ---
st.set_page_config(page_title="PD Prescriber Pro", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
    <style>
    .stMetric {
        border: 1px solid #1e40af;
        padding: 15px;
        border-radius: 10px;
        background-color: rgba(30, 64, 175, 0.05);
    }
    div[data-testid="metric-container"] {
        text-align: center;
    }
    </style>
    """, unsafe_allow_html=True)

st.title("🩺 PD Prescriber 💧")
st.caption("Herramienta Integral Híbrida de Prescripción en DP")

# --- 2. MOTORES DE CÁLCULO ---
def calcular_asc_adulto(peso, talla):
    return 0.007184 * math.pow(peso, 0.425) * math.pow(talla, 0.725)

def calcular_asc_pediatrica(peso, talla):
    return 0.024265 * math.pow(peso, 0.5378) * math.pow(talla, 0.3964)

def calcular_v_watson(sexo, edad, peso, talla):
    if sexo == 'Masculino':
        return 2.447 - (0.09156 * edad) + (0.1074 * talla) + (0.3362 * peso)
    return -2.097 + (0.1069 * talla) + (0.2466 * peso)

def calcular_v_pediatrico(sexo, peso, talla):
    talla_m = talla / 100
    if sexo == 'Masculino':
        if talla_m < 1.327: return -1.927 + 0.465 * peso + 0.045 * talla
        return -21.993 + 0.406 * peso + 0.209 * talla
    else:
        if talla_m < 1.108: return 0.076 + 0.507 * peso + 0.013 * talla
        return -10.313 + 0.252 * peso + 0.154 * talla

def clasificar_pet(dp_cr):
    if dp_cr > 0.81: return "Alto (Rápido)"
    elif dp_cr >= 0.65: return "Promedio Alto"
    elif dp_cr >= 0.50: return "Promedio Bajo"
    else: return "Bajo (Lento)"

# --- 3. CAPTURA DEL PERFIL (SIDEBAR) ---
with st.sidebar:
    st.header("1. Clasificación")
    tipo_paciente = st.radio("Población", ["Adulto", "Pediátrico"])
    
    st.header("2. Antropometría")
    peso = st.number_input("Peso (kg)", min_value=0.1, value=70.0 if tipo_paciente == "Adulto" else 15.0, step=0.1)
    talla = st.number_input("Talla (cm)", min_value=10.0, value=170.0 if tipo_paciente == "Adulto" else 100.0, step=1.0)
    edad = st.number_input("Edad (años)", min_value=0, value=50 if tipo_paciente == "Adulto" else 8)
    sexo = st.selectbox("Sexo", ["Masculino", "Femenino"])
    
    st.header("3. Escenario y Membrana (PET)")
    escenario = st.radio("Contexto Clínico", ["LRA (Agudo)", "ERC (Crónico)"])
    if escenario == "LRA (Agudo)":
        cateter = st.radio("Días del Catéter", ["< 48h (Riesgo de fuga)", "> 48h (Maduro)"])
        frr_val = "Anuria" 
        transporte_val = "Desconocido (Agudo)"
    else:
        frr_val = st.radio("Diuresis Residual", ["> 100 ml/día", "Anuria"])
        conoce_pet = st.checkbox("¿Conoce D/P Creatinina (4h)?")
        if conoce_pet:
            dp_cr_input = st.number_input("Valor D/P Creatinina", min_value=0.10, max_value=1.10, value=0.65, step=0.01)
            transporte_val = clasificar_pet(dp_cr_input)
            st.success(f"Perfil determinado: **{transporte_val}**")
        else:
            transporte_val = st.selectbox("Perfil de Transporte", ["Promedio Alto", "Promedio Bajo", "Alto (Rápido)", "Bajo (Lento)"])

    st.header("4. Volemia (POCUS / Clínica)")
    metodo_vol = st.radio("Método de Evaluación", ["POCUS Avanzado (VExUS + LUS)", "Examen Físico Clínico"])
    
    if metodo_vol == "POCUS Avanzado (VExUS + LUS)":
        st.subheader("Lung Ultrasound (LUS)")
        lus = st.selectbox("Patrón Pleuropulmonar", [
            "Líneas A (Patrón Seco)", 
            "Líneas B Focales (< 3 por espacio)", 
            "Líneas B Difusas (≥ 3 bilaterales)", 
            "Líneas B Difusas + Derrame Pleural"
        ])
        st.subheader("VExUS Score")
        vci = st.selectbox("Diámetro VCI", ["< 2 cm (Grado 0 automático)", "≥ 2 cm (Plétora)"])
        if "≥" in vci:
            flujo_hep = st.selectbox("Vena Hepática", ["Normal (S > D)", "Leve (S < D)", "Severo (Reversión onda S)"])
            flujo_port = st.selectbox("Vena Porta", ["Normal (< 30%)", "Leve (30 - 49%)", "Severo (≥ 50%)"])
            flujo_ren = st.selectbox("Vena Intrarenal", ["Normal (Continuo)", "Leve (Bifásico discontinuo)", "Severo (Monofásico diastólico)"])
            
            patrones_severos = sum(1 for f in [flujo_hep, flujo_port, flujo_ren] if "Severo" in f)
            if patrones_severos >= 2: vexus_grade = 3
            elif patrones_severos == 1: vexus_grade = 2
            else: vexus_grade = 1
        else:
            vexus_grade = 0
            
        if vexus_grade == 3 or "Derrame" in lus: hallazgo_vol = "Sobrecarga Severa"
        elif vexus_grade == 2 or "Difusas" in lus: hallazgo_vol = "Sobrecarga Moderada"
        elif vexus_grade == 1 or "Focales" in lus: hallazgo_vol = "Sobrecarga Leve"
        else: hallazgo_vol = "Euvolémico"
        st.info(f"**VExUS Grado {vexus_grade}**. Estado calculado: **{hallazgo_vol}**.")
    else:
        hallazgo_vol = st.select_slider("Severidad de Sobrecarga", options=["Euvolémico", "Leve", "Moderada", "Severa"])

# --- 4. PANEL DE BIOMARCADORES ---
st.subheader("🧪 Perfil Bioquímico y Gasométrico")
c1, c2, c3, c4 = st.columns(4)

with c1:
    na = st.number_input("Sodio (mEq/L)", value=140, step=1, format="%d")
    k = st.number_input("Potasio (mEq/L)", value=4.5, step=0.1)
    cl = st.number_input("Cloro (mEq/L)", value=100, step=1, format="%d")
with c2:
    bun = st.number_input("BUN (mg/dL)", value=25, step=1, format="%d")
    urea = st.number_input("Urea (mg/dL)", value=int(bun * 2.14), step=1)
    cr = st.number_input("Creatinina (mg/dL)", value=3.0 if tipo_paciente == "Adulto" else 1.0, step=0.1)
with c3:
    ph = st.number_input("pH Gasométrico", value=7.35, step=0.01, format="%.2f")
    hco3 = st.number_input("HCO3 (mEq/L)", value=20.0, step=0.1)
    p_serico = st.number_input("Fósforo (mg/dL)", value=4.0, step=0.1)
with c4:
    glucosa = st.number_input("Glucosa (mg/dL)", value=110, step=1, format="%d")
    ca = st.number_input("Calcio (mg/dL)", value=9.0, step=0.1)
    mg = st.number_input("Magnesio (mg/dL)", value=2.0, step=0.1)

# --- 5. LÓGICA DE PRESCRIPCIÓN BASE Y REDONDEO ---
if tipo_paciente == "Adulto":
    asc = calcular_asc_adulto(peso, talla)
    v_dist = calcular_v_watson(sexo, edad, peso, talla)
    vol_base = asc * (1000 if escenario == "LRA (Agudo)" and "Riesgo" in cateter else 1500)
    vol_sugerido = min(vol_base, 2500)
    vol_sugerido = math.floor(vol_sugerido / 100) * 100 # Redondeo estricto a múltiplos de 100 ml
else:
    asc = calcular_asc_pediatrica(peso, talla)
    v_dist = calcular_v_pediatrico(sexo, peso, talla)
    vol_base = asc * (600 if escenario == "LRA (Agudo)" and "Riesgo" in cateter else 1100)
    vol_sugerido = vol_base

urgencia = (k >= 6.0) or (ph < 7.20) or (hco3 < 15) or (bun > 70)

# Ajuste Preciso de Dwell y Tiempos por Tipo de Transportador (PET)
if escenario == "LRA (Agudo)":
    t_horas_sugerido = 16 if urgencia else 12
    dwell_sugerido = 60 if urgencia else 120
else:
    if transporte_val == "Alto (Rápido)":
        dwell_sugerido = 60
        t_horas_sugerido = 9
    elif transporte_val == "Promedio Alto":
        dwell_sugerido = 100
        t_horas_sugerido = 9
    elif transporte_val == "Promedio Bajo":
        dwell_sugerido = 150
        t_horas_sugerido = 10 # Requiere más tiempo total para depurar
    elif transporte_val == "Bajo (Lento)":
        dwell_sugerido = 180
        t_horas_sugerido = 12 # DPA muy extendida para lograr metas
    else:
        dwell_sugerido = 120
        t_horas_sugerido = 9

if na > 145: dwell_sugerido = max(dwell_sugerido, 90)

# Estrategia Fisiológica de Soluciones
icodextrina_recomendada = ("Moderada" in hallazgo_vol or "Severa" in hallazgo_vol) or (glucosa > 200) or (transporte_val == "Alto (Rápido)" and escenario == "ERC (Crónico)")

if "Euvolémico" in hallazgo_vol:
    sol_dpa_ciclos = "Dextrosa 1.5%"
    sol_dpca_diurna = "Dextrosa 1.5% en todos los recambios"
    last_fill = "Icodextrina 7.5%" if transporte_val == "Alto (Rápido)" else ("Dextrosa 1.5% o Día Seco" if escenario == "ERC (Crónico)" else "Dextrosa 1.5%")
    noc_dpca = "Icodextrina 7.5%" if transporte_val == "Alto (Rápido)" else "Dextrosa 1.5%"
elif "Leve" in hallazgo_vol:
    sol_dpa_ciclos = "Dextrosa 2.5% (o mixto 1.5% / 2.5%)"
    sol_dpca_diurna = "Bolsas alternas de Dextrosa 1.5% y 2.5%"
    last_fill = "Icodextrina 7.5%" if transporte_val == "Alto (Rápido)" else "Dextrosa 2.5%"
    noc_dpca = "Icodextrina 7.5%" if transporte_val == "Alto (Rápido)" else "Dextrosa 2.5%"
else: 
    sol_dpa_ciclos = "Dextrosa 2.5% estricto (Evitar 4.25%)"
    sol_dpca_diurna = "Dextrosa 2.5% en todos los recambios"
    last_fill = "Icodextrina 7.5%" if icodextrina_recomendada else "Dextrosa 2.5%"
    noc_dpca = "Icodextrina 7.5%" if icodextrina_recomendada else "Dextrosa 2.5%"

# --- 6. AJUSTE CLÍNICO INTERACTIVO ---
if peso > 0 and talla > 0:
    st.divider()
    st.subheader("⚙️ Ajuste Fino de Prescripción (Juicio Clínico)")
    
    col_aj1, col_aj2, col_aj3 = st.columns(3)
    step_vol = 100 if tipo_paciente == "Adulto" else 10
    vol_ciclo_final = col_aj1.number_input("Volumen a Infundir por Ciclo (ml)", value=int(vol_sugerido), step=step_vol)
    t_horas_final = col_aj2.number_input("Tiempo de Terapia (Horas)", value=int(t_horas_sugerido), min_value=1, max_value=24, step=1)
    dwell_final = col_aj3.number_input("Estancia en Cavidad (min)", value=int(dwell_sugerido), min_value=30, step=10)

    # Validaciones Cinéticas Cruzadas
    if transporte_val == "Alto (Rápido)" and dwell_final > 90 and escenario == "ERC (Crónico)":
        st.error("🚨 Incongruencia Cinética: En un transportador rápido, estancias > 90 min disipan el gradiente osmótico, causando pérdida de ultrafiltración y reabsorción hídrica.")
    if transporte_val == "Bajo (Lento)" and dwell_final < 120 and escenario == "ERC (Crónico)":
        st.warning("⚠️ Incongruencia Cinética: En un transportador lento, estancias cortas generarán un aclaramiento de urea y creatinina (Kt/V) insuficiente.")
    if vol_ciclo_final > (asc * 1500 if tipo_paciente == "Adulto" else asc * 1200):
        st.warning(f"⚠️ El volumen excede el límite anatómico seguro para un ASC de {asc:.2f} m².")

    ciclos_final = math.floor((t_horas_final * 60) / (dwell_final + 20))
    vol_total_final = vol_ciclo_final * ciclos_final

    # Restricciones Fisiológicas estrictas para DPCA (Manual)
    if escenario == "ERC (Crónico)":
        vol_dpca_final = min(vol_ciclo_final, 2000) if tipo_paciente == "Adulto" else vol_ciclo_final
        dwell_diurno_dpca = min(dwell_final, 240) # Tope fisiológico de 4 horas en bipedestación
        recambios_dpca = 3 if frr_val == "> 100 ml/día" else 4
    else:
        vol_dpca_final = vol_ciclo_final
        dwell_diurno_dpca = dwell_final
        recambios_dpca = math.floor(24 / ((dwell_diurno_dpca + 20)/60))

    # --- 7. RENDERIZADO DE RESULTADOS ---
    st.divider()
    tab1, tab2, tab3 = st.tabs(["🚀 DPA (Cicladora)", "💧 DPCA (Manual)", "📊 Adecuación Semanal y UF"])

    with tab1:
        st.subheader(f"Indicación Médica: DPA ({tipo_paciente})")
        if transporte_val == "Alto (Rápido)":
            st.success("✅ **Modalidad de Elección:** La DPA con ciclos cortos es ideal para el transportador rápido.")
        elif transporte_val == "Bajo (Lento)":
            st.warning("⚠️ **Alerta:** En transportadores lentos la DPA puede generar infradiálisis, se recomiendan estancias muy largas o migrar a DPCA.")
        
        c_r1, c_r2, c_r3 = st.columns(3)
        c_r1.metric("Tiempo de Terapia", f"{t_horas_final} h")
        c_r2.metric("Ciclos Totales", f"{ciclos_final}")
        c_r3.metric("Volumen Total", f"{vol_total_final:.0f} ml")
        
        c_r4, c_r5 = st.columns(2)
        c_r4.metric("Volumen de Llenado", f"{vol_ciclo_final:.0f} ml")
        c_r5.metric("Estancia (Dwell)", f"{dwell_final:.0f} min")
        
        st.markdown(f"**Solución en Ciclos:** {sol_dpa_ciclos}")
        st.markdown(f"**Última Infusión:** :blue[{last_fill}]")

    with tab2:
        st.subheader(f"Indicación Médica: DPCA ({tipo_paciente})")
        if transporte_val == "Alto (Rápido)":
            st.error("⛔ **Modalidad Subóptima:** Riesgo muy alto de fallo de ultrafiltración por reabsorción diurna. Requiere icodextrina estricta.")
        elif transporte_val == "Bajo (Lento)":
            st.success("✅ **Modalidad de Elección:** Las permanencias largas de la DPCA permiten excelente depuración en transportadores lentos.")

        cd1, cd2 = st.columns(2)
        cd1.metric("Recambios Diurnos", f"{recambios_dpca}")
        cd2.metric("Volumen por Bolsa", f"{vol_dpca_final:.0f} ml")
        
        if escenario == "ERC (Crónico)":
            st.info(f"**Estancia Diurna (Dwell):** Máximo {dwell_diurno_dpca:.0f} min por recambio para evitar reabsorción hídrica.")
            if tipo_paciente == "Adulto" and vol_ciclo_final > 2000:
                st.warning("⚠️ Volumen topado algorítmicamente a 2000 ml para modalidad DPCA en adulto (prevención de aumento de PIA).")
                
        st.markdown(f"**Solución Diurna:** {sol_dpca_diurna}")
        st.markdown(f"**Solución Nocturna:** {noc_dpca}")

    with tab3:
        st.subheader("Cálculo Cinético (Kt/V, Ccr y UF)")
        c_a1, c_a2 = st.columns(2)
        vol_drenado = c_a1.number_input("Vol. Drenado Peritoneal 24h (L)", value=0.0, step=0.1)
        diuresis_24 = c_a2.number_input("Diuresis Residual 24h (L)", value=0.0, step=0.1)
        
        c_l1, c_l2, c_l3, c_l4 = st.columns(4)
        u_d = c_l1.number_input("Urea Dializado (mg/dL)", value=0.0)
        cr_d = c_l2.number_input("Cr Dializado (mg/dL)", value=0.0)
        u_o = c_l3.number_input("Urea Orina (mg/dL)", value=0.0)
        cr_o = c_l4.number_input("Cr Orina (mg/dL)", value=0.0)
        
        if v_dist > 0 and urea > 0 and cr > 0:
            ktv_p = 7 * ((u_d / urea) * vol_drenado) / v_dist
            ktv_r = 7 * ((u_o / urea) * diuresis_24) / v_dist if diuresis_24 > 0 else 0
            ccr_p = 7 * ((cr_d / cr) * vol_drenado) * (1.73 / asc)
            ccr_r = 7 * ((((cr_o / cr) * diuresis_24) + ((u_o / urea) * diuresis_24)) / 2) * (1.73 / asc) if diuresis_24 > 0 else 0
            uf_neta = (vol_drenado * 1000) - vol_total_final
            
            st.divider()
            res1, res2, res3 = st.columns(3)
            res1.metric("Kt/V Urea Total", f"{ktv_p + ktv_r:.2f}")
            res2.metric("Acl. Cr (L/sem/1.73m²)", f"{ccr_p + ccr_r:.1f}")
            res3.metric("Ultrafiltración Neta", f"{uf_neta:.0f} ml")

    # --- 8. EXPORTACIÓN A EXPEDIENTE CLÍNICO ---
    st.divider()
    st.subheader("📋 Exportar Indicación para Expediente Clínico")
    
    nota_medica = f"""INDICACIÓN DE DIÁLISIS PERITONEAL ({tipo_paciente} - {escenario})
--------------------------------------------------------
1. DATOS BIOMÉTRICOS Y CINÉTICOS:
- Peso: {peso} kg | Talla: {talla} cm | ASC: {asc:.2f} m2 | V: {v_dist:.1f} L
- Perfil de Transporte (PET): {transporte_val}

2. ESTADO CLÍNICO Y VOLEMIA:
- Volemia: {hallazgo_vol} (Evaluación: {metodo_vol})
- Glucosa: {glucosa} mg/dL | K: {k} mEq/L | BUN: {bun} mg/dL | Na: {na} mEq/L

3. PRESCRIPCIÓN AUTOMATIZADA (DPA):
- Tiempo de Terapia: {t_horas_final} horas
- Volumen Total: {vol_total_final:.0f} ml
- Ciclos: {ciclos_final}
- Volumen por Ciclo: {vol_ciclo_final:.0f} ml
- Estancia (Dwell): {dwell_final:.0f} min
- Solución en Ciclos: {sol_dpa_ciclos}
- Última Infusión: {last_fill}

4. PRESCRIPCIÓN MANUAL (DPCA) [Sujeta a compatibilidad con PET]:
- Recambios: {recambios_dpca}
- Volumen por Bolsa: {vol_dpca_final:.0f} ml (Límite fisiológico de 2L aplicado)
- Estancia Diurna Máxima: {dwell_diurno_dpca:.0f} min
- Solución Diurna: {sol_dpca_diurna}
- Solución Nocturna: {noc_dpca}
--------------------------------------------------------
*Validado mediante parámetros cinéticos ISPD y lineamientos SEN 2024.*"""

    st.code(nota_medica, language="text")

# --- 10. DESCARGO DE RESPONSABILIDAD (Módulo final) ---
st.divider()

st.markdown("""
    <div style='background-color: #6a6e5a; color: #ffffff; padding: 25px; border-radius: 10px; margin-top: 20px; margin-bottom: 20px;'>
        <h3 style='color: #ffffff; margin-bottom: 15px;'>⚠️ **Descargo de Responsabilidad:**</h3>
        <ul style='list-style-type: disc; padding-left: 20px;'>
            <li style='margin-bottom: 10px;'>Esta herramienta tiene fines <b>exclusivamente educativos e informativos</b>. No sustituye el <b>juicio clínico de profesionales de la salud</b>.</li>
            <li style='margin-bottom: 10px;'>Las decisiones relacionadas con el tratamiento deben ser tomadas únicamente por <b>personal médico calificado</b>, basándose en una <b>evaluación integral del paciente</b> y en los <b>lineamientos de su institución</b>.</li>
            <li style='margin-bottom: 10px;'>No debe utilizarse esta calculadora como <b>única referencia para decisiones médicas</b>. <b>Verifique siempre los resultados obtenidos</b> y tenga en cuenta el <b>contexto clínico completo</b>.</li>
            <li style='margin-bottom: 10px;'>Los autores declinan toda responsabilidad por el uso inapropiado de esta herramienta o por las consecuencias derivadas de su aplicación.</li>
        </ul>
    </div>
""", unsafe_allow_html=True)

st.markdown("<div style='text-align: center; color: rgba(255,255,255,0.6); margin-top: 20px;'>© 2026 PD Prescriber Pro.</div>", unsafe_allow_html=True)
st.markdown("<div style='text-align: center; color: rgba(255,255,255,0.6); margin-top: 10px; margin-bottom: 30px;'>Creado por José Luis Mora Loján</div>", unsafe_allow_html=True)

# Finalizar el bloque principal (si existe)
