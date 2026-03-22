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

st.title("🩺 PD Prescriber Pro")
st.caption("Sistema Integral Hibrido de Prescripción en DP (Adulto/Pediátrica)")

# --- 2. MOTORES DE CÁLCULO ---
def calcular_asc_adulto(peso, talla):
    return 0.007184 * math.pow(peso, 0.425) * math.pow(talla, 0.725)

def calcular_asc_pediatrica(peso, talla):
    # Fórmula de Haycock (Estándar en pediatría)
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

# --- 3. CAPTURA DEL PERFIL (SIDEBAR) ---
with st.sidebar:
    st.header("1. Clasificación")
    tipo_paciente = st.radio("Población", ["Adulto", "Pediátrico"])
    
    st.header("2. Antropometría")
    peso = st.number_input("Peso (kg)", min_value=0.1, value=70.0 if tipo_paciente == "Adulto" else 15.0, step=0.1)
    talla = st.number_input("Talla (cm)", min_value=10.0, value=170.0 if tipo_paciente == "Adulto" else 100.0, step=1.0)
    edad = st.number_input("Edad (años)", min_value=0, value=50 if tipo_paciente == "Adulto" else 8)
    sexo = st.selectbox("Sexo", ["Masculino", "Femenino"])
    
    st.header("3. Escenario y Membrana")
    escenario = st.radio("Contexto Clínico", ["LRA (Agudo)", "ERC (Crónico)"])
    if escenario == "LRA (Agudo)":
        cateter = st.radio("Días del Catéter", ["< 48h (Riesgo de fuga)", "> 48h (Maduro)"])
        frr_val = "Anuria" # En agudo se asume manejo pleno
        transporte_val = "Promedio"
    else:
        frr_val = st.radio("Diuresis Residual", ["> 100 ml/día", "Anuria"])
        transporte_val = st.selectbox("Perfil de Transporte (PET)", ["Promedio", "Alto (Rápido)", "Bajo (Lento)"])

    st.header("4. Volemia (POCUS / Clínica)")
    metodo_vol = st.selectbox("Método de Evaluación", ["POCUS (VCI / Líneas B)", "Examen Físico (Edema / Crépitos)"])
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

# --- 5. LÓGICA DE DECISIÓN CLÍNICA ---
if tipo_paciente == "Adulto":
    asc = calcular_asc_adulto(peso, talla)
    v_dist = calcular_v_watson(sexo, edad, peso, talla)
    techo_vol = 1500 # ml/m2
else:
    asc = calcular_asc_pediatrica(peso, talla)
    v_dist = calcular_v_pediatrico(sexo, peso, talla)
    techo_vol = 1000 if escenario == "LRA (Agudo)" else 1100

limite_asc = asc * techo_vol
urgencia = (k >= 6.0) or (ph < 7.20) or (hco3 < 15) or (bun > 70)
icodextrina_recomendada = (hallazgo_vol in ["Moderada", "Severa"]) or (glucosa > 200)

# Procesamiento de Prescripción
if peso > 0 and talla > 0:
    # Variables DPA
    if escenario == "LRA (Agudo)":
        base_kg = 10 if tipo_paciente == "Pediátrico" else (12 if cateter == "< 48h (Riesgo de fuga)" else 20)
        vol_ciclo = min(peso * base_kg, limite_asc)
        t_horas = 24 if urgencia else 12
        dwell = 60 if urgencia else 120
        if na > 145: dwell = max(dwell, 90)
        
        ciclos = math.floor((t_horas * 60) / (dwell + 20))
        vol_total = vol_ciclo * ciclos
        last_fill = "Icodextrina 7.5%" if icodextrina_recomendada else "Dextrosa 1.5%"
        
        # Variables DPCA
        recambios_dpca = 4 if tipo_paciente == "Adulto" else 5
        sol_dpca = "Dextrosa 1.5% o 2.5% según balance"
        noc_dpca = "Icodextrina 7.5%" if icodextrina_recomendada else "Igual a diurno"
        
    else: # ERC
        vol_ciclo = min(limite_asc, 2500 if tipo_paciente == "Adulto" else 1200 * asc)
        t_horas = 9
        ciclos = 3 if (frr_val == "> 100 ml/día" and hallazgo_vol == "Euvolémico" and tipo_paciente == "Adulto") else 5
        dwell = ((t_horas * 60) - (ciclos * 20)) / ciclos
        vol_total = vol_ciclo * ciclos
        last_fill = "Icodextrina 7.5%" if icodextrina_recomendada else "Dextrosa 1.5% o Día Seco"
        
        # Variables DPCA
        recambios_dpca = 3 if frr_val == "> 100 ml/día" else 4
        sol_dpca = "Dextrosa 1.5%"
        noc_dpca = "Icodextrina 7.5%" if icodextrina_recomendada else "Dextrosa 2.5%"

    # --- 6. RENDERIZADO DE RESULTADOS ---
    st.divider()
    tab1, tab2, tab3 = st.tabs(["🚀 DPA (Cicladora)", "💧 DPCA (Manual)", "📊 Adecuación Semanal"])

    with tab1:
        st.subheader(f"Prescripción DPA ({tipo_paciente})")
        c_r1, c_r2, c_r3 = st.columns(3)
        c_r1.metric("Tiempo de Terapia", f"{t_horas} h")
        c_r2.metric("Ciclos Totales", f"{ciclos}")
        c_r3.metric("Volumen Total", f"{vol_total:.0f} ml")
        
        c_r4, c_r5 = st.columns(2)
        c_r4.metric("Volumen por Ciclo", f"{vol_ciclo:.0f} ml")
        c_r5.metric("Permanencia (Dwell)", f"{dwell:.0f} min")
        
        st.markdown(f"**Última Infusión:** :blue[{last_fill}]")
        if icodextrina_recomendada:
            st.success("**Preservación Peritoneal:** Icodextrina sugerida por datos de sobrecarga y/o hiperglucemia.")

    with tab2:
        st.subheader(f"Prescripción DPCA ({tipo_paciente})")
        cd1, cd2 = st.columns(2)
        cd1.metric("Recambios al Día", f"{recambios_dpca}")
        cd2.metric("Volumen por Bolsa", f"{vol_ciclo:.0f} ml")
        
        st.markdown(f"**Esquema Diurno:** {sol_dpca}")
        st.markdown(f"**Esquema Nocturno (Larga permanencia):** {noc_dpca}")

    with tab3:
        st.subheader("Cálculo Cinético (Kt/V y Ccr)")
        st.caption("Ingrese los datos de la recolección de 24 horas para evaluar el aclaramiento.")
        
        c_a1, c_a2 = st.columns(2)
        vol_drenado = c_a1.number_input("Vol. Drenado Peritoneal 24h (L)", value=0.0, step=0.1)
        diuresis_24 = c_a2.number_input("Diuresis Residual 24h (L)", value=0.0, step=0.1)
        
        c_l1, c_l2, c_l3, c_l4 = st.columns(4)
        u_d = c_l1.number_input("Urea Dializado", value=0.0)
        cr_d = c_l2.number_input("Cr Dializado", value=0.0)
        u_o = c_l3.number_input("Urea Orina", value=0.0)
        cr_o = c_l4.number_input("Cr Orina", value=0.0)
        
        if v_dist > 0 and urea > 0 and cr > 0:
            # Kt/V Semanal
            ktv_p = 7 * ((u_d / urea) * vol_drenado) / v_dist
            ktv_r = 7 * ((u_o / urea) * diuresis_24) / v_dist if diuresis_24 > 0 else 0
            ktv_total = ktv_p + ktv_r
            
            # Ccr Semanal estandarizado a 1.73m2
            ccr_p = 7 * ((cr_d / cr) * vol_drenado) * (1.73 / asc)
            ccr_r = 7 * ((((cr_o / cr) * diuresis_24) + ((u_o / urea) * diuresis_24)) / 2) * (1.73 / asc) if diuresis_24 > 0 else 0
            ccr_total = ccr_p + ccr_r
            
            st.divider()
            res1, res2 = st.columns(2)
            res1.metric("Kt/V Urea Total", f"{ktv_total:.2f}", delta="Meta ≥ 1.7", delta_color="normal" if ktv_total >= 1.7 else "inverse")
            res2.metric("Aclaramiento Cr (L/sem/1.73m²)", f"{ccr_total:.1f}", delta="Meta ≥ 45", delta_color="normal" if ccr_total >= 45 else "inverse")
            
            st.caption(f"ASC ({'Haycock' if tipo_paciente == 'Pediátrico' else 'Du Bois'}): {asc:.2f} m² | V ({'Mellits-Cheek' if tipo_paciente == 'Pediátrico' else 'Watson'}): {v_dist:.1f} L")

# --- 7. ALERTAS LATERALES ---
st.sidebar.divider()
if urgencia: st.sidebar.error("🚨 Urgencia Dialítica (BUN > 70, K ≥ 6 o Acidosis)")
if na > 145: st.sidebar.warning("⚠️ Riesgo de Sodium Sieving")
if cl > 110: st.sidebar.warning("⚠️ Hipercloremia: Considere impacto en acidosis metabólica.")
if p_serico > 5.5: st.sidebar.info("💡 Hiperfosfatemia: Considere ajuste de quelantes, depuración peritoneal limitada para fósforo.")
