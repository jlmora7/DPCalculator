import streamlit as st
import math

# 1. Configuración de la interfaz (Debe ser la primera instrucción)
st.set_page_config(page_title="PD Prescribe Pro", layout="wide", initial_sidebar_state="expanded")

# CSS para legibilidad en modo oscuro y claro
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

st.title("🩺 Sistema de Prescripción de Precisión en DP")
st.caption("Optimización de Tiempos y Preservación de Membrana.")

# --- MOTORES DE CÁLCULO ---
def calcular_asc(peso, talla):
    return 0.007184 * math.pow(peso, 0.425) * math.pow(talla, 0.725) if peso > 0 and talla > 0 else 0

def calcular_v_watson(sexo, edad, peso, talla):
    if peso > 0 and talla > 0:
        if sexo == 'Masculino':
            return 2.447 - (0.09156 * edad) + (0.1074 * talla) + (0.3362 * peso)
        return -2.097 + (0.1069 * talla) + (0.2466 * peso)
    return 0

# --- CAPTURA DEL PERFIL (SIDEBAR) ---
with st.sidebar:
    st.header("1. Antropometría")
    peso = st.number_input("Peso Actual (kg)", min_value=0.0, value=70.0, step=0.1)
    talla = st.number_input("Talla (cm)", min_value=0.0, value=170.0, step=1.0)
    edad = st.number_input("Edad (años)", min_value=0, value=50)
    sexo = st.selectbox("Sexo", ["Masculino", "Femenino"])
    
    st.header("2. Escenario y Membrana")
    escenario = st.radio("Contexto Clínico", ["LRA (Agudo)", "ERC (Crónico)"])
    if escenario == "LRA (Agudo)":
        cateter = st.radio("Días del Catéter", ["< 48h (Riesgo de fuga)", "> 48h (Maduro)"])
        frr_val = "Anuria"
    else:
        frr_val = st.radio("Diuresis Residual", ["> 100 ml/día", "Anuria"])
        transporte_val = st.selectbox("Perfil de Transporte (PET)", ["Promedio", "Alto (Rápido)", "Bajo (Lento)"])

    st.header("3. Volemia y POCUS")
    hallazgo_vol = st.selectbox("Evaluación de Volemia", 
                                  ["Euvolémico", "Sobrecarga Leve", "Sobrecarga Moderada", "Sobrecarga Severa"])

# --- PANEL DE BIOMARCADORES ---
st.subheader("🧪 Perfil Bioquímico y Metabólico")
c1, c2, c3, c4 = st.columns(4)

with c1:
    # Ajuste a Enteros: Sodio
    na = st.number_input("Sodio (mEq/L)", value=140, step=1, format="%d")
    k = st.number_input("Potasio (mEq/L)", value=4.5, step=0.1)
with c2:
    # Adición de BUN y Urea
    bun = st.number_input("BUN (mg/dL)", value=25, step=1, format="%d")
    urea = st.number_input("Urea (mg/dL)", value=int(bun * 2.14), step=1)
    cr = st.number_input("Creatinina (mg/dL)", value=3.0, step=0.1)
with c3:
    ph = st.number_input("pH Gasométrico", value=7.35, step=0.01, format="%.2f")
    hco3 = st.number_input("HCO3 (mEq/L)", value=20.0, step=0.1)
with c4:
    # Ajuste a Enteros: Glucosa
    glucosa = st.number_input("Glucosa (mg/dL)", value=110, step=1, format="%d")
    p_serico = st.number_input("Fósforo (mg/dL)", value=4.0, step=0.1)

# --- LÓGICA DE DECISIÓN CLÍNICA ---
asc = calcular_asc(peso, talla)
v_dist = calcular_v_watson(sexo, edad, peso, talla)
limite_asc = asc * 1500

# Gatillos de Urgencia Dialítica (Urea > 150 o BUN > 70)
urgencia = (k >= 6.0) or (ph < 7.20) or (hco3 < 15) or (urea > 150) or (bun > 70)

# Estrategia Icodextrina (Ahorro de glucosa para preservación peritoneal)
icodextrina_recomendada = (hallazgo_vol in ["Sobrecarga Moderada", "Sobrecarga Severa"]) or (glucosa > 200)

# --- PROCESAMIENTO ---
if peso > 0 and talla > 0:
    vol_ciclo = 0; ciclos = 0; t_horas = 0; vol_total_infundir = 0; dwell_final = 0
    last_fill = ""; sol_dpca = ""; noc_dpca = ""; recambios_dpca = 0

    if escenario == "LRA (Agudo)":
        vol_ciclo = min(peso * (12 if cateter == "< 48h (Riesgo de fuga)" else 20), limite_asc)
        t_horas = 24 if urgencia else (12 if cateter == "< 48h (Riesgo de fuga)" else 16)
        dwell_final = 60 if urgencia else 120
        if na > 145: dwell_final = max(dwell_final, 90) # Prevención Sodium Sieving
        
        ciclos = math.floor((t_horas * 60) / (dwell_final + 20))
        vol_total_infundir = vol_ciclo * ciclos
        recambios_dpca = 4
        sol_dpca = "Dextrosa 1.5% o 2.5%"
        last_fill = "Icodextrina 7.5%" if icodextrina_recomendada else "Dextrosa 1.5%"
    else:
        # Escenario ERC
        vol_ciclo = min(asc * 1500, 2500)
        t_horas = 9
        ciclos = 3 if (frr_val == "> 100 ml/día" and hallazgo_vol == "Euvolémico") else (4 if vol_ciclo > 2000 else 5)
        dwell_final = ((t_horas * 60) - (ciclos * 20)) / ciclos
        vol_total_infundir = vol_ciclo * ciclos
        last_fill = "Icodextrina 7.5%" if icodextrina_recomendada else "Dextrosa 1.5% / Día Seco"
        sol_dpca = "Dextrosa 1.5%"
        noc_dpca = "Icodextrina 7.5%" if icodextrina_recomendada else "Dextrosa 2.5%"

    # --- RENDERIZADO DE RESULTADOS ---
    tab1, tab2, tab3 = st.tabs(["🚀 DPA", "💧 DPCA", "📊 Análisis de Adecuación"])

    with tab1:
        st.subheader(f"Propuesta DPA ({'Urgencia Dialítica' if urgencia else 'Estándar'})")
        c_r1, c_r2, c_r3 = st.columns(3)
        c_r1.metric("Tiempo Total", f"{t_horas} h")
        c_r2.metric("Ciclos Totales", f"{ciclos}")
        c_r3.metric("Volumen Total", f"{vol_total_infundir:.0f} ml")
        
        c_r4, c_r5 = st.columns(2)
        c_r4.metric("Volumen por Ciclo", f"{vol_ciclo:.0f} ml")
        c_r5.metric("Permanencia (Dwell)", f"{dwell_final:.0f} min")
        
        st.markdown(f"**Última Infusión (Last Fill):** :blue[{last_fill}]")
        if icodextrina_recomendada:
            st.success("**Estrategia Biocompatible:** Icodextrina sugerida para evitar fibrosis y descontrol glucémico.")

    with tab2:
        st.subheader("Propuesta DPCA")
        cd1, cd2 = st.columns(2)
        cd1.metric("Recambios Diarios", f"{recambios_dpca}")
        cd2.metric("Volumen por Bolsa", f"{vol_ciclo:.0f} ml")
        st.markdown(f"**Solución Diurna:** {sol_dpca}")
        if escenario == "ERC (Crónico)": 
            st.markdown(f"**Recambio Nocturno:** {noc_dpca}")

    with tab3:
        st.subheader("Análisis Cinético")
        st.info("Utilice los laboratorios de recolección de 24h para validar el Kt/V.")
        st.caption(f"ASC calculada: {asc:.2f} m² | Volumen Watson (V): {v_dist:.1f} L")

# --- ALERTAS LATERALES ---
st.sidebar.divider()
if na > 145: st.sidebar.error(f"🚨 Riesgo de Sodium Sieving (Na {na})")
if k >= 6.0: st.sidebar.error(f"🚨 Hiperkalemia Crítica (K+ {k})")
if bun > 70: st.sidebar.error(f"🚨 Azotemia Elevada (BUN {bun})")
if ph < 7.20: st.sidebar.error(f"🚨 Acidosis Metabólica (pH {ph})")
