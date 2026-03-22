import streamlit as st
import math

# Configuración de la interfaz profesional
st.set_page_config(page_title="NefroPrescribe Pro", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
    <style>
    .main { background-color: #f4f7f9; }
    .stMetric { background-color: #ffffff; padding: 20px; border-radius: 12px; border-left: 6px solid #1e40af; box-shadow: 0 4px 6px rgba(0,0,0,0.05); }
    .stAlert { border-radius: 10px; }
    </style>
    """, unsafe_allow_input=True)

st.title("🩺 Sistema de Prescripción de Precisión en Diálisis Peritoneal")
st.caption("Optimización basada en guías SEN 2024, AJKD 2023 y protocolos de LRA en el paciente crítico.")

# --- MOTORES DE CÁLCULO ---
def calcular_asc(peso, talla):
    return 0.007184 * math.pow(peso, 0.425) * math.pow(talla, 0.725) if peso > 0 and talla > 0 else 0

def calcular_v_watson(sexo, edad, peso, talla):
    if peso > 0 and talla > 0:
        if sexo == 'Masculino':
            return 2.447 - (0.09156 * edad) + (0.1074 * talla) + (0.3362 * peso)
        return -2.097 + (0.1069 * talla) + (0.2466 * peso)
    return 0

# --- CAPTURA DEL PERFIL INTEGRAL DEL PACIENTE (SIDEBAR) ---
with st.sidebar:
    st.header("1. Antropometría")
    peso = st.number_input("Peso Actual (kg)", min_value=0.0, value=70.0, step=0.1)
    talla = st.number_input("Talla (cm)", min_value=0.0, value=170.0, step=1.0)
    edad = st.number_input("Edad (años)", min_value=0, value=50)
    sexo = st.selectbox("Sexo", ["Masculino", "Femenino"])
    
    st.header("2. Escenario y Membrana")
    escenario = st.radio("Contexto Clínico", ["LRA (Paciente Crítico)", "ERC (Mantenimiento)"])
    if escenario == "LRA (Paciente Crítico)":
        cateter = st.radio("Días del Catéter", ["< 48h (Riesgo de fuga)", "> 48h (Maduro)"])
    else:
        frr = st.radio("Diuresis Residual", ["> 100 ml/día", "Anuria"])
        transporte = st.selectbox("Perfil de Transporte (PET)", ["Promedio", "Alto (Rápido)", "Bajo (Lento)"])

    st.header("3. Volemia y POCUS")
    pocus_hallazgo = st.selectbox("Evaluación de Volemia", 
                                  ["Euvolémico (VCI normal / Sin líneas B)", 
                                   "Sobrecarga Leve (Edema leve)", 
                                   "Sobrecarga Moderada (VCI fija / Líneas B < 3)", 
                                   "Sobrecarga Severa (Edema pulmonar / Líneas B > 3)"])

# --- PANEL DE BIOMARCADORES Y GASOMETRÍA ---
st.subheader("🧪 Perfil Bioquímico y Metabólico")
c1, c2, c3, c4 = st.columns(4)

with c1:
    na = st.number_input("Sodio (mEq/L)", value=140.0, step=1.0)
    k = st.number_input("Potasio (mEq/L)", value=4.5, step=0.1)
    cl = st.number_input("Cloro (mEq/L)", value=100.0, step=1.0)
with c2:
    urea = st.number_input("BUN o Urea (mg/dL)", value=60.0, step=1.0)
    cr = st.number_input("Creatinina (mg/dL)", value=3.0, step=0.1)
    glucosa = st.number_input("Glucosa Sérica (mg/dL)", value=110.0, step=5.0)
with c3:
    ph = st.number_input("pH Gasométrico", value=7.35, step=0.01, format="%.2f")
    hco3 = st.number_input("HCO3 (mEq/L)", value=20.0, step=1.0)
    p_serico = st.number_input("Fósforo (mg/dL)", value=4.0, step=0.1)
with c4:
    ca = st.number_input("Calcio (mg/dL)", value=9.0, step=0.1)
    mg = st.number_input("Magnesio (mg/dL)", value=2.0, step=0.1)

# --- LÓGICA DE DECISIÓN CLÍNICA (RAZONAMIENTO PASO A PASO) ---
asc = calcular_asc(peso, talla)
v_dist = calcular_v_watson(sexo, edad, peso, talla)
limite_asc = asc * 1500

# 1. Definición de Urgencia Dialítica
urgencia = (k >= 6.0) or (ph < 7.20) or (hco3 < 15) or (urea > 150)

# 2. Estrategia de Selección de Solución (Glucose Sparing Strategy)
# Basado en la necesidad de ultrafiltración y protección de membrana
icodextrina_recomendada = False
if "Moderada" in pocus_hallazgo or "Severa" in pocus_hallazgo or glucosa > 200:
    icodextrina_recomendada = True

# 3. Ajuste de Tiempos de Tratamiento
if escenario == "LRA (Paciente Crítico)":
    t_horas = 24 if urgencia else (12 if cateter == "< 48h (Riesgo de fuga)" else 16)
else:
    t_horas = 9 # Estándar DPA crónica

# 4. Ajuste de Volumen de Llenado (Fill Volume)
if escenario == "LRA (Paciente Crítico)":
    # Limitación estricta por riesgo de fuga pericatéter
    vol_ciclo = min(peso * (12 if cateter == "< 48h (Riesgo de fuga)" else 20), limite_asc)
else:
    vol_ciclo = min(asc * 1500, 2500)

# 5. Seguridad: Prevención de Sodium Sieving
dwell_minimo = 90 if na > 145 else 60
dwell_sugerido = 60 if urgencia else 120
dwell_final = max(dwell_minimo, dwell_sugerido)

# --- PRESENTACIÓN DE RESULTADOS PERSONALIZADOS ---
st.divider()
tab1, tab2, tab3 = st.tabs(["🚀 Propuesta DPA (Automatizada)", "💧 Propuesta DPCA (Manual)", "📊 Cinética y Adecuación"])

with tab1:
    st.subheader(f"Prescripción DPA Personalizada: {'Urgencia (24h)' if urgencia else 'Intermitente'}")
    
    # Cálculo de ciclos efectivos (considerando 20 min de infusión/drenaje por ciclo)
    ciclos = math.floor((t_horas * 60) / (dwell_final + 20))
    vol_total_infundir = vol_ciclo * ciclos
    
    c_res1, c_res2, c_res3 = st.columns(3)
    c_res1.metric("Tiempo de Terapia", f"{t_horas} h")
    c_res2.metric("Ciclos Totales", f"{ciclos}")
    c_res3.metric("Volumen Total", f"{vol_total_infundir:.0f} ml")
    
    c_res4, c_res5 = st.columns(2)
    c_res4.metric("Volumen por Ciclo", f"{vol_ciclo:.0f} ml")
    c_res5.metric("Permanencia (Dwell)", f"{dwell_final} min")
    
    st.markdown("### 🧬 Selección de Agentes Osmóticos")
    if icodextrina_recomendada:
        st.success("**Estrategia de Preservación de Membrana:** Se recomienda **Icodextrina 7.5%** para la última infusión (Día húmedo en DPA) para optimizar la ultrafiltración y evitar fibrosis por glucosa al 4.25%.")
        st.write("- **Ciclos nocturnos:** Dextrosa 1.5% o 2.5% según balance.")
        st.write("- **Última Infusión:** Icodextrina 7.5% (Efecto coloidal sostenido).")
    else:
        st.info("**Estrategia Estándar:** Dextrosa 1.5% en todos los ciclos nocturnos y última infusión.")

with tab2:
    st.subheader("Prescripción DPCA Personalizada")
    # Lógica incremental para ERC o frecuencia máxima para LRA
    recambios = 4 if (escenario == "LRA (Paciente Crítico)" or "Severa" in pocus_hallazgo) else 3
    
    c_dpca1, c_dpca2 = st.columns(2)
    c_dpca1.metric("Recambios al día", f"{recambios}")
    c_dpca2.metric("Volumen por Bolsa", f"{vol_ciclo:.0f} ml")
    
    if icodextrina_recomendada:
        st.success("**Recomendación Biocompatible:** Usar Icodextrina 7.5% en el recambio nocturno (permanencia > 8h).")
        st.write(f"- **Día:** {recambios - 1} bolsas de Dextrosa 1.5%.")
    else:
        st.write(f"- **Esquema:** {recambios} bolsas de Dextrosa 1.5% en 24h.")

with tab3:
    st.subheader("Cálculo de Adecuación (Resultados Reales)")
    st.caption("Complete con datos de laboratorio del dializado y orina de 24h.")
    
    c_lab1, c_lab2 = st.columns(2)
    vol_drenado = c_lab1.number_input("Vol. Drenado Peritoneal 24h (L)", value=0.0, step=0.1)
    diuresis_24 = c_lab2.number_input("Diuresis 24h (L)", value=0.0, step=0.1)
    
    l_c1, l_c2, l_c3, l_c4 = st.columns(4)
    u_d = l_c1.number_input("Urea Dializado", value=0.0)
    cr_d = l_c2.number_input("Cr Dializado", value=0.0)
    u_o = l_c3.number_input("Urea Orina", value=0.0)
    cr_o = l_c4.number_input("Cr Orina", value=0.0)
    
    if v_dist > 0 and urea > 0:
        ktv_p = 7 * ((u_d / urea) * vol_drenado) / v_dist
        ktv_r = 7 * ((u_o / urea) * diuresis_24) / v_dist
        ktv_t = ktv_p + ktv_r
        
        st.metric("Kt/V Urea Semanal Total", f"{ktv_t:.2f}", delta="Meta ≥ 1.7", delta_color="normal" if ktv_t >= 1.7 else "inverse")
        st.progress(min(ktv_t / 2.0, 1.0))

# --- ALERTAS CLÍNICAS CRÍTICAS ---
st.sidebar.divider()
if k < 3.5:
    st.sidebar.warning(f"⚠️ **HIPOKALEMIA ({k} mEq/L):** Sugerida adición de KCl 4 mEq/L a las bolsas de dializado.")
if na > 145:
    st.sidebar.error(f"🚨 **RIESGO DE SODIUM SIEVING:** Sodio sérico de {na}. Se han bloqueado permanencias menores a 90 min.")
if ph < 7.2 or hco3 < 15:
    st.sidebar.error(f"🚨 **ACIDOSIS SEVERA:** Terapia ajustada a 24h para optimizar depuración de hidrogeniones.")
if "Severa" in pocus_hallazgo:
    st.sidebar.warning("🌊 **SOBRECARGA HÍDRICA SEVERA:** Se ha activado la recomendación de Icodextrina.")

st.divider()
st.caption("Este código constituye una herramienta de apoyo clínico. La decisión final siempre debe ser validada por el médico internista/nefrólogo a cargo.")