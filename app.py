import streamlit as st
import math

# 1. Configuración de la interfaz
st.set_page_config(page_title="PD Prescribe Pro", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
    <style>
    .stMetric {
        border: 1px solid #1e40af;
        padding: 15px;
        border-radius: 10px;
        background-color: rgba(30, 64, 175, 0.05);
    }
    </style>
    """, unsafe_allow_html=True)

st.title("🩺 PD Prescribe Pro")
st.caption("Ajuste dinámico de DP.")

# --- MOTORES DE CÁLCULO DIFERENCIADOS ---

def calcular_asc_adulto(peso, talla):
    return 0.007184 * math.pow(peso, 0.425) * math.pow(talla, 0.725)

def calcular_asc_pediatrica(peso, talla):
    # Fórmula de Haycock: Específica para pacientes pediátricos
    return 0.024265 * math.pow(peso, 0.5378) * math.pow(talla, 0.3964)

def calcular_v_watson(sexo, edad, peso, talla):
    if sexo == 'Masculino':
        return 2.447 - (0.09156 * edad) + (0.1074 * talla) + (0.3362 * peso)
    return -2.097 + (0.1069 * talla) + (0.2466 * peso)

def calcular_v_pediatrico(sexo, peso, talla):
    # Fórmula de Mellits-Cheek
    talla_m = talla / 100
    if sexo == 'Masculino':
        if talla_m < 1.327:
            return -1.927 + 0.465 * peso + 0.045 * talla
        return -21.993 + 0.406 * peso + 0.209 * talla
    else:
        if talla_m < 1.108:
            return 0.076 + 0.507 * peso + 0.013 * talla
        return -10.313 + 0.252 * peso + 0.154 * talla

# --- CAPTURA DEL PERFIL (SIDEBAR) ---
with st.sidebar:
    st.header("1. Clasificación del Paciente")
    tipo_paciente = st.radio("Población", ["Adulto", "Pediátrico"])
    
    st.header("2. Antropometría")
    peso = st.number_input("Peso (kg)", min_value=0.1, value=70.0 if tipo_paciente == "Adulto" else 15.0, step=0.1)
    talla = st.number_input("Talla (cm)", min_value=10.0, value=170.0 if tipo_paciente == "Adulto" else 100.0, step=1.0)
    edad = st.number_input("Edad (años)", min_value=0, value=50 if tipo_paciente == "Adulto" else 8)
    sexo = st.selectbox("Sexo", ["Masculino", "Femenino"])
    
    st.header("3. Escenario Clínico")
    escenario = st.radio("Contexto", ["LRA (Agudo)", "ERC (Crónico)"])
    hallazgo_vol = st.selectbox("Volemia", ["Euvolémico", "Sobrecarga Leve", "Sobrecarga Moderada", "Sobrecarga Severa"])

# --- PANEL DE BIOMARCADORES ---
st.subheader("🧪 Bioquímica y Gasometría")
c1, c2, c3, c4 = st.columns(4)
with c1:
    na = st.number_input("Sodio (mEq/L)", value=140, step=1, format="%d")
    k = st.number_input("Potasio (mEq/L)", value=4.5, step=0.1)
with c2:
    bun = st.number_input("BUN (mg/dL)", value=25, step=1, format="%d")
    urea = st.number_input("Urea (mg/dL)", value=int(bun * 2.14))
with c3:
    ph = st.number_input("pH Gasométrico", value=7.35, step=0.01, format="%.2f")
    hco3 = st.number_input("HCO3 (mEq/L)", value=20.0, step=0.1)
with c4:
    glucosa = st.number_input("Glucosa (mg/dL)", value=110, step=1, format="%d")
    cr = st.number_input("Creatinina (mg/dL)", value=1.0 if tipo_paciente == "Pediátrico" else 3.0)

# --- LÓGICA DE PRESCRIPCIÓN DIFERENCIADA ---

# Cálculos de Superficie y Volumen según población
if tipo_paciente == "Adulto":
    asc = calcular_asc_adulto(peso, talla)
    v_dist = calcular_v_watson(sexo, edad, peso, talla)
    techo_vol = 1500 # ml/m2
else:
    asc = calcular_asc_pediatrica(peso, talla)
    v_dist = calcular_v_pediatrico(sexo, peso, talla)
    # En pediatría se inicia bajo (800-1000) para evitar PIA alta
    techo_vol = 1000 if escenario == "LRA (Agudo)" else 1100

limite_asc = asc * techo_vol
urgencia = (k >= 6.0) or (ph < 7.20) or (hco3 < 15) or (bun > 70)
icodextrina_recomendada = (hallazgo_vol in ["Sobrecarga Moderada", "Sobrecarga Severa"]) or (glucosa > 200)

if peso > 0 and talla > 0:
    # Determinación de Prescripción
    if escenario == "LRA (Agudo)":
        vol_ciclo = min(peso * (10 if tipo_paciente == "Pediátrico" else 20), limite_asc)
        t_horas = 24 if urgencia else 12
        dwell = 60 if urgencia else 120
    else:
        vol_ciclo = min(limite_asc, 2500 if tipo_paciente == "Adulto" else 1200 * asc)
        t_horas = 9
        dwell = 90 # Promedio pediátrico nocturno

    if na > 145: dwell = max(dwell, 90)
    ciclos = math.floor((t_horas * 60) / (dwell + 20))
    vol_total = vol_ciclo * ciclos

    # --- RESULTADOS ---
    tab1, tab2 = st.tabs(["🚀 Prescripción DPA", "📊 Biometría y Seguridad"])
    
    with tab1:
        st.subheader(f"Propuesta para Paciente {tipo_paciente}")
        c_r1, c_r2, c_r3 = st.columns(3)
        c_r1.metric("Tiempo Total", f"{t_horas} h")
        c_r2.metric("Ciclos", f"{ciclos}")
        c_r3.metric("Vol. Total", f"{vol_total:.0f} ml")
        
        c_r4, c_r5 = st.columns(2)
        c_r4.metric("Volumen/Ciclo", f"{vol_ciclo:.0f} ml")
        c_r5.metric("Dwell Sugerido", f"{dwell} min")

        if icodextrina_recomendada:
            st.success("✅ Estrategia de ahorro de glucosa: Usar Icodextrina 7.5% en recambio largo.")

    with tab2:
        st.write(f"**ASC ({'Haycock' if tipo_paciente == 'Pediátrico' else 'DuBois'}):** {asc:.2f} m²")
        st.write(f"**V ({'Mellits-Cheek' if tipo_paciente == 'Pediátrico' else 'Watson'}):** {v_dist:.1f} L")
        st.progress(min(vol_ciclo/limite_asc, 1.0))
        st.caption(f"Seguridad: Utilizando {vol_ciclo:.0f} ml de un máximo seguro de {limite_asc:.0f} ml.")

# --- ALERTAS ---
st.sidebar.divider()
if urgencia: st.sidebar.error("🚨 Urgencia Dialítica Detectada")
if na > 145: st.sidebar.warning("⚠️ Riesgo de Sodium Sieving")
