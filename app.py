import streamlit as st
import math

# Configuración de página
st.set_page_config(page_title="Adecuación DP", layout="wide", initial_sidebar_state="expanded")
st.title("Calculadora Clínica de Diálisis Peritoneal")

# --- FUNCIONES MATEMÁTICAS ---
def calcular_asc(peso, talla):
    if peso > 0 and talla > 0:
        return 0.007184 * math.pow(peso, 0.425) * math.pow(talla, 0.725)
    return 0.0

def calcular_v(sexo, edad, peso, talla):
    if edad > 0 and peso > 0 and talla > 0:
        if sexo == 'Masculino':
            return 2.447 - (0.09156 * edad) + (0.1074 * talla) + (0.3362 * peso)
        else:
            return -2.097 + (0.1069 * talla) + (0.2466 * peso)
    return 0.0

# --- BARRA LATERAL: BIOMETRÍA ---
with st.sidebar:
    st.header("Perfil Biométrico")
    peso = st.number_input("Peso (kg)", min_value=0.0, step=0.1, format="%.1f")
    talla = st.number_input("Talla (cm)", min_value=0.0, step=1.0, format="%.1f")
    edad = st.number_input("Edad (años)", min_value=0, step=1)
    sexo = st.selectbox("Sexo", ["Masculino", "Femenino"])
    metodo_volumen = st.selectbox("Método de Volumen", ["ASC (Recomendado)", "Peso Seco"])

    # Cálculos biométricos en tiempo real
    asc = calcular_asc(peso, talla)
    v = calcular_v(sexo, edad, peso, talla)
    imc = (peso / math.pow(talla/100, 2)) if talla > 0 else 0

    st.divider()
    st.metric(label="Superficie Corporal", value=f"{asc:.2f} m²" if asc > 0 else "--")
    st.metric(label="Agua Corporal (V)", value=f"{v:.1f} L" if v > 0 else "--")
    
    # Límite de seguridad
    limite_volumen = (asc * 1500) if metodo_volumen == "ASC (Recomendado)" else (peso * 40)
    st.metric(label="Límite Vol./Ciclo", value=f"{limite_volumen:.0f} ml" if limite_volumen > 0 else "--")

# --- ÁREA PRINCIPAL: PESTAÑAS ---
tab1, tab2, tab3 = st.tabs(["DPA (Automatizada)", "DPCA (Manual)", "Cinética (24h)"])

# ==========================================
# PESTAÑA 1: DPA
# ==========================================
with tab1:
    st.subheader("Prescripción de Cicladora")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        vol_total = st.number_input("Volumen Total a Infundir (ml)", min_value=0, step=500)
        objetivo_uf = st.number_input("Objetivo UF (ml)", min_value=0, step=100)
    with col2:
        ciclos = st.number_input("Número de Ciclos", min_value=0, step=1)
        tiempo_horas = st.number_input("Tiempo de Tratamiento (Horas)", min_value=0.0, step=0.5)
    with col3:
        concentracion = st.selectbox("Concentración Inicial", ["1.5%", "2.5%", "4.25%"])
        ultima_infusion = st.number_input("Última Infusión (ml, 0 = Día Seco)", min_value=0, step=100)

    st.divider()
    
    # Resultados y Alertas DPA
    if vol_total > 0 and ciclos > 0 and tiempo_horas > 0:
        vol_ciclo = vol_total / ciclos
        tiempo_efectivo_minutos = (tiempo_horas * 60) - (ciclos * 20)
        tiempo_perm = tiempo_efectivo_minutos / ciclos if tiempo_efectivo_minutos > 0 else 0
        
        c1, c2 = st.columns(2)
        c1.metric("Volumen Calculado por Ciclo", f"{vol_ciclo:.0f} ml")
        c2.metric("Tiempo de Permanencia Estimado", f"{tiempo_perm:.0f} min")
        
        seguro = True
        if vol_ciclo > limite_volumen:
            st.error("⚠️ SOBREDISTENSIÓN: El volumen por ciclo excede la capacidad peritoneal segura.")
            seguro = False
        if 0 < tiempo_perm < 60:
            st.warning("⚠️ CRIBADO DE SODIO: Permanencias menores a 60 min aumentan riesgo de hipernatremia.")
            seguro = False
        if metodo_volumen == "Peso Seco" and imc >= 30:
            st.warning("⚠️ SESGO POR OBESIDAD: IMC ≥ 30. El cálculo por peso sobreestima la cavidad anatómica.")
            seguro = False
            
        if seguro:
            st.success("✅ Parámetros fisiológicos seguros.")

# ==========================================
# PESTAÑA 2: DPCA
# ==========================================
with tab2:
    st.subheader("Prescripción Manual")
    col1, col2 = st.columns(2)
    
    with col1:
        vol_bolsa = st.number_input("Volumen por Bolsa (ml)", min_value=0, step=500)
    with col2:
        recambios = st.number_input("Recambios en 24h", min_value=0, step=1)
        
    st.divider()
    
    if vol_bolsa > 0 and recambios > 0:
        vol_total_dpca = vol_bolsa * recambios
        minutos_totales = (1440 / recambios) - 40
        
        c1, c2 = st.columns(2)
        c1.metric("Volumen Total Diario", f"{vol_total_dpca:.0f} ml")
        if minutos_totales > 0:
            horas = int(minutos_totales // 60)
            minutos = int(minutos_totales % 60)
            c2.metric("Permanencia Estimada", f"{horas}h {minutos}m")
        else:
            c2.metric("Permanencia Estimada", "Esquema Inviable")
            
        if vol_bolsa > limite_volumen and limite_volumen > 0:
            st.error("⚠️ SOBREDISTENSIÓN: El volumen por bolsa excede el límite fisiológico.")
        else:
            st.success("✅ Indicación DPCA Segura.")

# ==========================================
# PESTAÑA 3: CINÉTICA Y ADECUACIÓN
# ==========================================
with tab3:
    st.subheader("Cálculo de Aclaramiento Semanal")
    st.info("Ingrese los valores de la recolección de 24 horas. (Requiere SC y V del panel izquierdo).")
    
    col_v, col_d = st.columns(2)
    with col_v:
        vol_drenado = st.number_input("Volumen Drenado Total (L)", min_value=0.0, step=0.1)
    with col_d:
        diuresis = st.number_input("Diuresis (L, 0 si anuria)", min_value=0.0, step=0.1)
        
    st.write("**Laboratorios (mg/dL)**")
    col_p, col_dial, col_o = st.columns(3)
    with col_p:
        st.markdown("**Plasma**")
        p_urea = st.number_input("Urea Plasmática", min_value=0.0, step=1.0)
        p_cr = st.number_input("Cr Plasmática", min_value=0.0, step=0.1)
    with col_dial:
        st.markdown("**Dializado**")
        d_urea = st.number_input("Urea Dializado", min_value=0.0, step=1.0)
        d_cr = st.number_input("Cr Dializado", min_value=0.0, step=0.1)
    with col_o:
        st.markdown("**Orina**")
        o_urea = st.number_input("Urea Orina", min_value=0.0, step=1.0)
        o_cr = st.number_input("Cr Orina", min_value=0.0, step=0.1)
        
    st.divider()
    
    # Motor de Cálculo Cinético
    if asc > 0 and v > 0 and p_urea > 0 and p_cr > 0:
        # Kt/V
        ktv_p = 7 * ((d_urea / p_urea) * vol_drenado) / v
        ktv_r = 7 * ((o_urea / p_urea) * diuresis) / v if diuresis > 0 else 0
        ktv_total = ktv_p + ktv_r
        
        # Ccr
        ccr_p = 7 * ((d_cr / p_cr) * vol_drenado) * (1.73 / asc)
        ccr_r = 7 * ((((o_cr / p_cr) * diuresis) + ((o_urea / p_urea) * diuresis)) / 2) * (1.73 / asc) if diuresis > 0 else 0
        ccr_total = ccr_p + ccr_r
        
        c1, c2 = st.columns(2)
        with c1:
            st.metric(label="Kt/V Urea Total", value=f"{ktv_total:.2f}", delta="Meta ≥ 1.7", delta_color="normal" if ktv_total >= 1.7 else "inverse")
            st.caption(f"Peritoneal: {ktv_p:.2f} | Renal: {ktv_r:.2f}")
        with c2:
            st.metric(label="Ccr Total (L/sem/1.73m²)", value=f"{ccr_total:.1f}", delta="Meta ≥ 45", delta_color="normal" if ccr_total >= 45 else "inverse")
            st.caption(f"Peritoneal: {ccr_p:.1f} | Renal: {ccr_r:.1f}")
    else:
        st.warning("Complete el perfil biométrico y los niveles plasmáticos para calcular los índices.")