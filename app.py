import streamlit as st
import math

# 1. Configuración de la interfaz
st.set_page_config(page_title="NefroPrescribe Pro", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
    <style>
    .main { background-color: #f4f7f9; }
    .stMetric { background-color: #ffffff; padding: 20px; border-radius: 12px; border-left: 6px solid #1e40af; box-shadow: 0 4px 6px rgba(0,0,0,0.05); }
    </style>
    """, unsafe_allow_input=True)

st.title("🩺 Sistema de Prescripción de Precisión en DP")
st.caption("Basado en Guías SEN 2024 y AJKD 2023. Optimizado para el Hospital Gea González.")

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
        frr = "Anuria" # Por defecto en agudo para cálculos
        transporte = "Promedio"
    else:
        frr = st.radio("Diuresis Residual", ["> 100 ml/día", "Anuria"])
        transporte = st.selectbox("Perfil de Transporte (PET)", ["Promedio", "Alto (Rápido)", "Bajo (Lento)"])

    st.header("3. Volemia y POCUS")
    # VARIABLE CORREGIDA: hallazgo_vol
    hallazgo_vol = st.selectbox("Evaluación de Volemia", 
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

# --- LÓGICA DE DECISIÓN CLÍNICA ---
asc = calcular_asc(peso, talla)
v_dist = calcular_v_watson(sexo, edad, peso, talla)
limite_asc = asc * 1500

# Gatillos de Urgencia Dialítica
urgencia = (k >= 6.0) or (ph < 7.20) or (hco3 < 15) or (urea > 150)

# Estrategia de ahorro de glucosa e Icodextrina
icodextrina_recomendada = (hallazgo_vol in ["Sobrecarga Moderada", "Sobrecarga Severa"]) or (glucosa > 200)

# --- PROCESAMIENTO DE LA PRESCRIPCIÓN ---
if peso > 0 and talla > 0:
    # Inicialización de variables de salida
    vol_ciclo = 0; ciclos = 0; t_horas = 0; vol_total_infundir = 0; dwell_final = 0
    sol_dpa = ""; sol_dpca = ""; noc_dpca = ""; recambios_dpca = 0; last_fill = ""

    if escenario == "LRA (Agudo)":
        # Ajuste de volumen por seguridad de catéter
        vol_ciclo = min(peso * (12 if cateter == "< 48h (Riesgo de fuga)" else 20), limite_asc)
        # Ajuste de tiempo por gravedad clínica
        t_horas = 24 if urgencia else (12 if cateter == "< 48h (Riesgo de fuga)" else 16)
        # Ajuste de permanencia
        dwell_final = 60 if urgencia else 120
        if na > 145: dwell_final = max(dwell_final, 90) # Prevención sodium sieving
        
        ciclos = math.floor((t_horas * 60) / (dwell_final + 20))
        vol_total_infundir = vol_ciclo * ciclos
        recambios_dpca = 4
        sol_dpca = "Dextrosa 1.5% o 2.5% según balance"
        last_fill = "Icodextrina 7.5%" if icodextrina_recomendada else "Dextrosa 1.5%"
    else:
        # ERC (Crónico)
        vol_ciclo = min(asc * 1500, 2500)
        t_horas = 9
        # Diálisis incremental vs estándar
        ciclos = 3 if (frr == "> 100 ml/día" and hallazgo_vol == "Euvolémico") else (4 if vol_ciclo > 2000 else 5)
        dwell_final = ((t_horas * 60) - (ciclos * 20)) / ciclos
        vol_total_infundir = vol_ciclo * ciclos
        
        last_fill = "Icodextrina 7.5%" if icodextrina_recomendada else "Dextrosa 1.5% / Día Seco"
        sol_dpca = "Dextrosa 1.5%"
        noc_dpca = "Icodextrina 7.5%" if icodextrina_recomendada else "Dextrosa 2.5%"

    # --- RENDERIZADO DE RESULTADOS ---
    st.divider()
    tab1, tab2, tab3 = st.tabs(["🚀 DPA (Automatizada)", "💧 DPCA (Manual)", "📊 Adecuación"])

    with tab1:
        st.subheader(f"Sugerencia DPA ({'Urgencia Dialítica' if urgencia else 'Estándar'})")
        c_r1, c_r2, c_r3 = st.columns(3)
        c_r1.metric("Tiempo de Terapia", f"{t_horas} h")
        c_r2.metric("Ciclos Totales", f"{ciclos}")
        c_r3.metric("Volumen Total", f"{vol_total_infundir:.0f} ml")
        
        c_r4, c_r5 = st.columns(2)
        c_r4.metric("Volumen por Ciclo", f"{vol_ciclo:.0f} ml")
        c_r5.metric("Dwell (Permanencia)", f"{dwell_final:.0f} min")
        
        st.info(f"**Última Infusión:** {last_fill}")
        if icodextrina_recomendada:
            st.success("**Estrategia Anti-Fibrosis:** Se prioriza Icodextrina para ahorro de glucosa.")

    with tab2:
        st.subheader("Sugerencia DPCA")
        cd1, cd2 = st.columns(2)
        cd1.metric("Recambios/Día", f"{recambios_dpca}")
        cd2.metric("Volumen/Bolsa", f"{vol_ciclo:.0f} ml")
        st.markdown(f"**Soluciones Diurnas:** {sol_dpca}")
        if escenario == "ERC (Crónico)":
            st.markdown(f"**Bolsa Nocturna:** {noc_dpca}")

    with tab3:
        st.subheader("Cálculo de Kt/V Semanal")
        st.write("Datos para validación de la prescripción actual:")
        cl1, cl2 = st.columns(2)
        vd = cl1.number_input("Vol. Drenado 24h (L)", value=0.0)
        diu = cl2.number_input("Diuresis 24h (L)", value=0.0)
        
        if v_dist > 0 and urea > 0:
            st.caption(f"ASC: {asc:.2f} m² | V: {v_dist:.1f} L")

# --- ALERTAS DE SEGURIDAD ---
st.sidebar.divider()
if na > 145: st.sidebar.error(f"🚨 Sodium Sieving (Na {na})")
if k >= 6.0: st.sidebar.error("🚨 Hiperkalemia Severa")
if ph < 7.20: st.sidebar.error(f"🚨 Acidosis Metabólica (pH {ph})")
if icodextrina_recomendada: st.sidebar.info("💡 Sugerida Icodextrina 7.5%")