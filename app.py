import streamlit as st
import math

st.set_page_config(page_title="Prescripción DP", layout="wide", initial_sidebar_state="expanded")
st.title("Sistema Integral de Prescripción en Diálisis Peritoneal")

# --- MOTOR MATEMÁTICO ---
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

# --- CAPTURA DE VARIABLES CLÍNICAS (SIDEBAR) ---
with st.sidebar:
    st.header("1. Antropometría")
    peso = st.number_input("Peso (kg)", min_value=0.0, step=0.1, format="%.1f", value=70.0)
    talla = st.number_input("Talla (cm)", min_value=0.0, step=1.0, format="%.1f", value=170.0)
    edad = st.number_input("Edad (años)", min_value=0, step=1, value=50)
    sexo = st.selectbox("Sexo", ["Masculino", "Femenino"])
    
    st.header("2. Escenario y Membrana")
    escenario = st.radio("Contexto Dialítico", ["Lesión Renal Aguda (LRA)", "Enfermedad Renal Crónica (ERC)"])
    if escenario == "Lesión Renal Aguda (LRA)":
        cateter = st.radio("Tiempo de Catéter", ["< 48 horas (Riesgo de fuga)", "> 48 horas (Maduro/Sin fugas)"])
    else:
        frr = st.radio("Función Renal Residual", ["> 100 ml/día (Conservada)", "Anuria (< 100 ml/día)"])
        transporte = st.selectbox("Tipo de Transporte (PET)", ["Desconocido / Promedio", "Rápido (Alto)", "Lento (Bajo)"])

    st.header("3. Volemia (Clínica / POCUS)")
    eval_vol = st.radio("Método de Evaluación", ["POCUS (VCI, Líneas B)", "Examen Físico Tradicional"])
    volemia = st.selectbox("Estado de Volumen", ["Euvolémico", "Sobrecarga Leve/Moderada", "Sobrecarga Severa"])

    st.header("4. Laboratorios y Gasometría")
    with st.expander("Electrolitos Séricos", expanded=False):
        na = st.number_input("Sodio (mEq/L)", value=140.0, step=1.0)
        k = st.number_input("Potasio (mEq/L)", value=4.0, step=0.1)
        cl = st.number_input("Cloro (mEq/L)", value=100.0, step=1.0)
        ca = st.number_input("Calcio Total (mg/dL)", value=9.0, step=0.1)
        p_serico = st.number_input("Fósforo (mg/dL)", value=4.5, step=0.1)
        mg = st.number_input("Magnesio (mg/dL)", value=2.0, step=0.1)

    with st.expander("Química y Gasometría", expanded=False):
        urea_basal = st.number_input("BUN o Urea (mg/dL)", value=50.0, step=1.0)
        cr_basal = st.number_input("Creatinina (mg/dL)", value=2.0, step=0.1)
        glucosa = st.number_input("Glucosa (mg/dL)", value=100.0, step=1.0)
        st.markdown("---")
        ph = st.number_input("pH", value=7.40, step=0.01, format="%.2f")
        hco3 = st.number_input("HCO3 (mEq/L)", value=24.0, step=0.1)

    # Procesamiento interno de variables
    asc = calcular_asc(peso, talla)
    v = calcular_v(sexo, edad, peso, talla)
    limite_asc = asc * 1500
    
    # Gatillos de Urgencia Dialítica
    urgencia = (k >= 6.0) or (ph < 7.20) or (hco3 < 15) or (urea_basal >= 150)

    st.divider()
    st.metric(label="Superficie Corporal", value=f"{asc:.2f} m²" if asc > 0 else "--")
    st.metric(label="Límite Vol. Seguro", value=f"{limite_asc:.0f} ml" if limite_asc > 0 else "--")

# --- LÓGICA DE PRESCRIPCIÓN ALGORÍTMICA ---
def generar_alertas_metabolicas(na, k, glucosa, ca, p_serico, ph):
    alertas = []
    aditivos = "Heparina 500 UI/L por protocolo agudo." if escenario == "Lesión Renal Aguda (LRA)" else ""
    
    if na > 145: alertas.append("⚠️ HIPERNATREMIA: Evitar permanencias < 60 min para prevenir sodium sieving.")
    if k < 3.5: aditivos += f" Añadir KCl (3-4 mEq/L) por hipokalemia ({k} mEq/L)."
    if k >= 6.0: alertas.append("🚨 HIPERKALEMIA SEVERA: Indicación de terapia continua para máximo aclaramiento.")
    if glucosa > 250: alertas.append("⚠️ HIPERGLUCEMIA: Precaución con bolsas al 4.25%. Considerar insulina intraperitoneal o preferir Icodextrina.")
    if ph < 7.20: alertas.append("🚨 ACIDOSIS SEVERA: Maximizar volumen de recambio tolerado para aporte de buffer.")
    
    return alertas, aditivos

def recomendar_lra(peso, limite_asc, cateter, volemia, urgencia):
    vol_ciclo = min(peso * 15, 1500, limite_asc) if cateter == "< 48 horas (Riesgo de fuga)" else min(peso * 20, 2500, limite_asc)
    
    if urgencia:
        tiempo_horas = 24
        perm_min = 60 
    else:
        tiempo_horas = 12 if cateter == "< 48 horas (Riesgo de fuga)" else 16
        perm_min = 120 
        
    tiempo_efectivo_ciclo = perm_min + 20
    ciclos = math.floor((tiempo_horas * 60) / tiempo_efectivo_ciclo)
    vol_total = vol_ciclo * ciclos
    
    solucion = "Dextrosa 1.5%" if volemia == "Euvolémico" else "Dextrosa 2.5%" if volemia == "Sobrecarga Leve/Moderada" else "Dextrosa 4.25%"
        
    return vol_ciclo, ciclos, tiempo_horas, vol_total, perm_min, solucion

def recomendar_erc(limite_asc, frr, volemia, transporte):
    vol_ciclo = min(limite_asc, 2500)
    tiempo_horas_dpa = 9
    
    if frr == "> 100 ml/día (Conservada)" and volemia != "Sobrecarga Severa":
        ciclos_dpa = 3 
        dia_dpa = "Día Seco (Cavidad vacía)"
        r_dpca = 3
    else:
        ciclos_dpa = 4 if vol_ciclo > 2000 else 5
        dia_dpa = "Última Infusión: Icodextrina 7.5%" if (volemia != "Euvolémico" or transporte == "Rápido (Alto)") else f"Última Infusión: {vol_ciclo:.0f} ml al 1.5% o 2.5%"
        r_dpca = 4
        
    vol_total_dpa = vol_ciclo * ciclos_dpa
    perm_dpa = ((tiempo_horas_dpa * 60) - (ciclos_dpa * 20)) / ciclos_dpa
    
    if volemia == "Sobrecarga Severa":
        sol_dpca = "2 bolsas al 2.5% + 1 bolsa al 1.5%"
    elif volemia == "Sobrecarga Leve/Moderada":
        sol_dpca = "2 bolsas al 1.5% + 1 bolsa al 2.5%"
    else:
        sol_dpca = "Bolsas al 1.5%"
        
    noc_dpca = "Icodextrina 7.5%" if (transporte == "Rápido (Alto)" or volemia == "Sobrecarga Severa") else "Dextrosa 2.5%"
    
    return vol_ciclo, ciclos_dpa, tiempo_horas_dpa, vol_total_dpa, perm_dpa, dia_dpa, r_dpca, sol_dpca, noc_dpca

# --- INTERFAZ PRINCIPAL ---
if peso > 0 and talla > 0:
    alertas, aditivos = generar_alertas_metabolicas(na, k, glucosa, ca, p_serico, ph)
    
    if alertas:
        st.error("**Focos Rojos Clínicos Detectados:**\n" + "\n".join([f"- {a}" for a in alertas]))
    
    tab1, tab2, tab3 = st.tabs(["💡 DPA (Automatizada)", "🤲 DPCA (Manual)", "📊 Cinética de 24h"])
    
    if escenario == "Lesión Renal Aguda (LRA)":
        v_ciclo, ciclos, t_horas, v_total, perm_min, solucion = recomendar_lra(peso, limite_asc, cateter, volemia, urgencia)
        
        with tab1:
            st.subheader(f"Esquema DPA {'(Modalidad Continua por Urgencia)' if urgencia else '(Modalidad Intermitente)'}")
            c1, c2, c3 = st.columns(3)
            c1.metric("Volumen Total", f"{v_total:.0f} ml")
            c2.metric("Tiempo de Terapia", f"{t_horas} horas")
            c3.metric("Número de Ciclos", f"{ciclos}")
            
            c4, c5 = st.columns(2)
            c4.metric("Volumen de Infusión", f"{v_ciclo:.0f} ml")
            c5.metric("Tiempo de Permanencia", f"{perm_min:.0f} min")
            
            st.info(f"**Solución Sugerida:** {solucion}\n\n**Aditivos Recomendados:** {aditivos if aditivos else 'Ninguno específico.'}")
            
        with tab2:
            st.subheader("Esquema DPCA para LRA")
            recambios_dia = math.floor(24 / ((perm_min + 20) / 60))
            st.metric("Volumen por Bolsa", f"{v_ciclo:.0f} ml")
            st.metric("Frecuencia", f"1 recambio cada {round((perm_min + 20) / 60, 1)} horas (Total: {recambios_dia}/día)")
            st.info(f"**Solución Base:** {solucion}\n\n**Aditivos:** {aditivos if aditivos else 'Ninguno específico.'}")

    else:
        v_ciclo, c_dpa, t_dpa, vt_dpa, p_dpa, dia_dpa, r_dpca, sol_dpca, noc_dpca = recomendar_erc(limite_asc, frr, volemia, transporte)
        
        with tab1:
            st.subheader("Esquema DPA para ERC")
            c1, c2, c3 = st.columns(3)
            c1.metric("Volumen Total Nocturno", f"{vt_dpa:.0f} ml")
            c2.metric("Tiempo Nocturno", f"{t_dpa} horas")
            c3.metric("Ciclos", f"{c_dpa}")
            
            c4, c5 = st.columns(2)
            c4.metric("Volumen de Infusión", f"{v_ciclo:.0f} ml")
            c5.metric("Permanencia Est.", f"{p_dpa:.0f} min")
            
            st.info(f"**Concentración Nocturna:** Ajustar (1.5% o 2.5%) según metas de UF.\n\n**Terapia Diurna:** {dia_dpa}\n\n**Aditivos:** {aditivos if aditivos else 'Según requerimiento crónico.'}")
                
        with tab2:
            st.subheader("Esquema DPCA para ERC")
            c1, c2 = st.columns(2)
            c1.metric("Volumen por Bolsa", f"{v_ciclo:.0f} ml")
            c2.metric("Recambios Diurnos", f"{r_dpca}")
            st.info(f"**Soluciones Diurnas:** {sol_dpca}\n\n**Bolsa Nocturna:** {noc_dpca}")

    # Cinética de 24h
    with tab3:
        st.subheader("Adecuación (Kt/V y Ccr Semanal)")
        col_v, col_d = st.columns(2)
        vol_drenado = col_v.number_input("Volumen Drenado Total 24h (L)", min_value=0.0, step=0.1)
        diuresis = col_d.number_input("Diuresis 24h (L)", min_value=0.0, step=0.1)
        
        st.write("Introduzca urea y creatinina en líquidos recolectados:")
        c_dl, c_or = st.columns(2)
        with c_dl:
            d_urea = st.number_input("Urea Dializado (mg/dL)", min_value=0.0, step=1.0)
            d_cr = st.number_input("Cr Dializado (mg/dL)", min_value=0.0, step=0.1)
        with c_or:
            o_urea = st.number_input("Urea Orina (mg/dL)", min_value=0.0, step=1.0)
            o_cr = st.number_input("Cr Orina (mg/dL)", min_value=0.0, step=0.1)
            
        if asc > 0 and v > 0 and urea_basal > 0 and cr_basal > 0:
            ktv_p = 7 * ((d_urea / urea_basal) * vol_drenado) / v
            ktv_r = 7 * ((o_urea / urea_basal) * diuresis) / v if diuresis > 0 else 0
            
            ccr_p = 7 * ((d_cr / cr_basal) * vol_drenado) * (1.73 / asc)
            ccr_r = 7 * ((((o_cr / cr_basal) * diuresis) + ((o_urea / urea_basal) * diuresis)) / 2) * (1.73 / asc) if diuresis > 0 else 0
            
            st.divider()
            r1, r2 = st.columns(2)
            r1.metric("Kt/V Urea Total", f"{(ktv_p + ktv_r):.2f}", delta="Meta ≥ 1.7", delta_color="normal" if (ktv_p + ktv_r) >= 1.7 else "inverse")
            r2.metric("Ccr Total (L/sem/1.73m²)", f"{(ccr_p + ccr_r):.1f}", delta="Meta ≥ 45", delta_color="normal" if (ccr_p + ccr_r) >= 45 else "inverse")