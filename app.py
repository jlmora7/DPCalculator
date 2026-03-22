import streamlit as st
import math

# Configuración de la interfaz profesional
st.set_page_config(page_title="NefroPrescribe Pro", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
    <style>
    .main { background-color: #f4f7f9; }
    .stMetric { background-color: #ffffff; padding: 20px; border-radius: 12px; border-left: 6px solid #1e40af; box-shadow: 0 4px 6px rgba(0,0,0,0.05); }
    </style>
    """, unsafe_allow_input=True)

st.title("🩺 Sistema de Prescripción de Precisión en DP")
st.caption("Optimización basada en guías SEN 2024, AJKD 2023 y protocolos de LRA.")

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
    else:
        frr = st.radio("Diuresis Residual", ["> 100 ml/día", "Anuria"])
        transporte = st.selectbox("Perfil de Transporte (PET)", ["Promedio", "Alto (Rápido)", "Bajo (Lento)"])

    st.header("3. Volemia y POCUS")
    pocus_hallazgo = st.selectbox("Evaluación de Volemia", 
                                  ["Euvolémico", "Sobrecarga Leve", "Sobrecarga Moderada", "Sobrecarga Severa"])

# --- PANEL DE BIOMARCADORES ---
st.subheader("🧪 Perfil Bioquímico y Metabólico")
c1, c2, c3, c4 = st.columns(4)
with c1:
    na = st.number_input("Sodio (mEq/L)", value=140.0)
    k = st.number_input("Potasio (mEq/L)", value=4.5)
with c2:
    urea = st.number_input("BUN o Urea (mg/dL)", value=60.0)
    cr = st.number_input("Creatinina (mg/dL)", value=3.0)
with c3:
    ph = st.number_input("pH Gasométrico", value=7.35, format="%.2f")
    hco3 = st.number_input("HCO3 (mEq/L)", value=20.0)
with c4:
    glucosa = st.number_input("Glucosa (mg/dL)", value=110.0)
    p_serico = st.number_input("Fósforo (mg/dL)", value=4.0)

# --- LÓGICA DE DECISIÓN ---
asc = calcular_asc(peso, talla)
v_dist = calcular_v_watson(sexo, edad, peso, talla)
limite_asc = asc * 1500
urgencia = (k >= 6.0) or (ph < 7.20) or (hco3 < 15) or (urea > 150)

# Estrategia Icodextrina (Ahorro de glucosa)
icodextrina_recomendada = (hallazgo_vol in ["Sobrecarga Moderada", "Sobrecarga Severa"]) or (glucosa > 200)

# --- RECOMENDACIÓN DE PRESCRIPCIÓN ---
if peso > 0 and talla > 0:
    # Inicializamos variables para evitar UnboundLocalError
    vol_ciclo = 0; ciclos = 0; t_horas = 0; vol_total_infundir = 0; dwell_final = 0
    dia_dpa = ""; sol_dpca = ""; noc_dpca = ""; recambios_dpca = 0

    if escenario == "LRA (Agudo)":
        vol_ciclo = min(peso * (12 if cateter == "< 48h (Riesgo de fuga)" else 20), limite_asc)
        t_horas = 24 if urgencia else (12 if cateter == "< 48h (Riesgo de fuga)" else 16)
        dwell_final = 60 if urgencia else 120
        if na > 145: dwell_final = max(dwell_final, 90)
        ciclos = math.floor((t_horas * 60) / (dwell_final + 20))
        vol_total_infundir = vol_ciclo * ciclos
        recambios_dpca = 4
        sol_dpca = "Dextrosa 1.5% o 2.5%"
    else:
        vol_ciclo = min(asc * 1500, 2500)
        t_horas = 9
        ciclos = 3 if (frr == "> 100 ml/día" and hallazgo_vol == "Euvolémico") else (4 if vol_ciclo > 2000 else 5)
        dwell_final = ((t_horas * 60) - (ciclos * 20)) / ciclos
        vol_total_infundir = vol_ciclo * ciclos
        dia_dpa = "Icodextrina 7.5%" if icodextrina_recomendada else "Dextrosa 1.5%"
        recambios_dpca = 3 if frr == "> 100 ml/día" else 4
        sol_dpca = "Dextrosa 1.5%"
        noc_dpca = "Icodextrina 7.5%" if icodextrina_recomendada else "Dextrosa 2.5%"

    # --- TABS DE RESULTADOS ---
    tab1, tab2, tab3 = st.tabs(["🚀 DPA (Automatizada)", "💧 DPCA (Manual)", "📊 Adecuación"])

    with tab1:
        st.subheader("Sugerencia DPA")
        col_r1, col_r2, col_r3 = st.columns(3)
        col_r1.metric("Tiempo de Terapia", f"{t_horas} h")
        col_r2.metric("Ciclos Totales", f"{ciclos}")
        col_r3.metric("Volumen Total", f"{vol_total_infundir:.0f} ml")
        
        col_r4, col_r5 = st.columns(2)
        col_r4.metric("Volumen por Ciclo", f"{vol_ciclo:.0f} ml")
        col_r5.metric("Permanencia (Dwell)", f"{dwell_final:.0f} min")
        
        if icodextrina_recomendada:
            st.success("**Estrategia de Ahorro de Glucosa:** Se recomienda **Icodextrina 7.5%** para la última infusión.")

    with tab2:
        st.subheader("Sugerencia DPCA")
        c_d1, c_d2 = st.columns(2)
        c_d1.metric("Recambios/Día", f"{recambios_dpca}")
        c_d2.metric("Volumen/Bolsa", f"{vol_ciclo:.0f} ml")
        st.info(f"Esquema: {sol_dpca}. Nocturno: {noc_dpca if escenario == 'ERC (Crónico)' else 'Igual a diurno'}")

    with tab3:
        st.subheader("Cálculo de Adecuación")
        st.write("Introduzca datos de recolección de 24h para validar esta prescripción.")
        # Aquí irían los inputs de Kt/V (puedes mantener los del código anterior)

# --- ALERTAS LATERALES ---
if na > 145: st.sidebar.error(f"🚨 Riesgo de Sodium Sieving (Na {na})")
if k >= 6.0: st.sidebar.error("🚨 Hiperkalemia Crítica")
if icodextrina_recomendada: st.sidebar.info("💡 Sugerida Icodextrina 7.5%")