import streamlit as st
import math

st.set_page_config(page_title="Prescripción DP", layout="wide", initial_sidebar_state="expanded")
st.title("Sistema de Prescripción y Adecuación en Diálisis Peritoneal")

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
    peso = st.number_input("Peso (kg)", min_value=0.0, step=0.1, format="%.1f")
    talla = st.number_input("Talla (cm)", min_value=0.0, step=1.0, format="%.1f")
    edad = st.number_input("Edad (años)", min_value=0, step=1)
    sexo = st.selectbox("Sexo", ["Masculino", "Femenino"])
    
    st.header("2. Escenario Clínico")
    escenario = st.radio("Contexto Dialítico", ["Lesión Renal Aguda (LRA)", "Enfermedad Renal Crónica (ERC)"])
    
    if escenario == "Lesión Renal Aguda (LRA)":
        cateter = st.radio("Tiempo de inserción del catéter", ["< 48 horas (Riesgo de fuga)", "> 48 horas (Maduro/Sin fugas)"])
    else:
        frr = st.radio("Función Renal Residual (FRR)", ["> 100 ml/día (Conservada)", "Anuria (< 100 ml/día)"])
        transporte = st.selectbox("Tipo de Transporte (PET)", ["Desconocido / Promedio", "Rápido (Alto)", "Lento (Bajo)"])

    st.header("3. Estado Metabólico y Volemia")
    volemia = st.selectbox("Estado de Volumen", ["Euvolémico", "Sobrecarga Leve/Moderada", "Sobrecarga Severa"])
    
    if escenario == "Lesión Renal Aguda (LRA)":
        urgencia = st.checkbox("Urgencia Dialítica (Hiperkalemia severa, acidosis refractaria, uremia grave)")
    
    # Cálculos dinámicos
    asc = calcular_asc(peso, talla)
    v = calcular_v(sexo, edad, peso, talla)
    limite_asc = asc * 1500

    st.divider()
    st.metric(label="Superficie Corporal", value=f"{asc:.2f} m²" if asc > 0 else "No disponible")
    st.metric(label="Límite Vol. Seguro", value=f"{limite_asc:.0f} ml" if limite_asc > 0 else "No disponible")

# --- LÓGICA DE PRESCRIPCIÓN ---
def recomendar_lra(peso, limite_asc, cateter, volemia, urgencia):
    # Restricción de volumen por catéter
    if cateter == "< 48 horas (Riesgo de fuga)":
        vol_ciclo = min(peso * 15, 1500, limite_asc)
        posicion = "Decúbito supino estricto"
    else:
        vol_ciclo = min(peso * 20, 2500, limite_asc)
        posicion = "Movilidad tolerada"
        
    # Asignación de tiempo y permanencia
    if urgencia:
        tiempo_horas = 24
        perm_min = 60 # Ciclos rápidos para aclaramiento agudo
    else:
        tiempo_horas = 12 if cateter == "< 48 horas (Riesgo de fuga)" else 16
        perm_min = 120 # Permite mayor ultrafiltración sostenida sin agotar membrana
        
    # Cálculo de ciclos totales (restando 20 min de infusión/drenaje por ciclo)
    tiempo_efectivo_ciclo = perm_min + 20
    ciclos = math.floor((tiempo_horas * 60) / tiempo_efectivo_ciclo)
    vol_total = vol_ciclo * ciclos
    
    # Soluciones
    if volemia == "Euvolémico":
        solucion = "Dextrosa 1.5%"
    elif volemia == "Sobrecarga Leve/Moderada":
        solucion = "Dextrosa 2.5%"
    else:
        solucion = "Dextrosa 4.25% (Vigilar Na+ sérico)"
        
    return vol_ciclo, ciclos, tiempo_horas, vol_total, perm_min, solucion, posicion

def recomendar_erc(limite_asc, frr, volemia, transporte):
    vol_ciclo = min(limite_asc, 2500)
    
    # DPA
    tiempo_horas_dpa = 9
    if frr == "> 100 ml/día (Conservada)" and volemia != "Sobrecarga Severa":
        ciclos_dpa = 3 # Prescripción incremental
        dia_dpa = "Día Seco (Cavidad vacía)"
    else:
        ciclos_dpa = 4 if vol_ciclo > 2000 else 5
        if volemia != "Euvolémico" or transporte == "Rápido (Alto)":
            dia_dpa = "Última Infusión: Icodextrina 7.5% (Evita reabsorción en permanencia larga)"
        else:
            dia_dpa = f"Última Infusión: {vol_ciclo:.0f} ml al 1.5% o 2.5%"
            
    vol_total_dpa = vol_ciclo * ciclos_dpa
    perm_dpa = ((tiempo_horas_dpa * 60) - (ciclos_dpa * 20)) / ciclos_dpa
    
    # DPCA
    recambios_dpca = 3 if (frr == "> 100 ml/día (Conservada)" and volemia == "Euvolémico") else 4
    if volemia == "Sobrecarga Severa":
        sol_dpca = "2 bolsas al 2.5% + 1 bolsa al 1.5%"
    elif volemia == "Sobrecarga Leve/Moderada":
        sol_dpca = "2 bolsas al 1.5% + 1 bolsa al 2.5%"
    else:
        sol_dpca = "Bolsas al 1.5%"
        
    noc_dpca = "Icodextrina 7.5%" if (transporte == "Rápido (Alto)" or volemia == "Sobrecarga Severa") else "Dextrosa 2.5%"
    
    return vol_ciclo, ciclos_dpa, tiempo_horas_dpa, vol_total_dpa, perm_dpa, dia_dpa, recambios_dpca, sol_dpca, noc_dpca

# --- INTERFAZ PRINCIPAL ---
if peso > 0 and talla > 0:
    tab1, tab2, tab3 = st.tabs(["💡 Propuesta DPA", "🤲 Propuesta DPCA", "📊 Cinética y Adecuación (24h)"])
    
    if escenario == "Lesión Renal Aguda (LRA)":
        v_ciclo, ciclos, t_horas, v_total, perm_min, solucion, posicion = recomendar_lra(peso, limite_asc, cateter, volemia, urgencia)
        
        with tab1:
            st.subheader("Esquema Automatizado (DPA) para LRA")
            c1, c2, c3 = st.columns(3)
            c1.metric("Volumen Total", f"{v_total:.0f} ml")
            c2.metric("Tiempo de Terapia", f"{t_horas} horas")
            c3.metric("Número de Ciclos", f"{ciclos}")
            
            c4, c5 = st.columns(2)
            c4.metric("Volumen de Infusión (Fill Vol)", f"{v_ciclo:.0f} ml")
            c5.metric("Tiempo de Permanencia", f"{perm_min:.0f} min")
            
            st.info(f"**Solución Base:** {solucion}\n\n**Aditivos:** Añadir Heparina 500 UI/L por riesgo de fibrina aguda.\n\n**Indicación Médica:** {posicion}")
            
        with tab2:
            st.subheader("Esquema Manual (DPCA) para LRA")
            st.warning("En LRA hipercatabólica o hiperkalémica, la DPCA puede ser insuficiente comparada con la DPA. Usar solo si cicladora no disponible.")
            recambios_dia = math.floor(24 / ((perm_min + 20) / 60))
            st.metric("Volumen por Bolsa", f"{v_ciclo:.0f} ml")
            st.metric("Frecuencia", f"1 recambio cada {round((perm_min + 20) / 60, 1)} horas (Total: {recambios_dia}/día)")
            st.info(f"**Solución Base:** {solucion}")
            
    else:
        v_ciclo, c_dpa, t_dpa, vt_dpa, p_dpa, dia_dpa, r_dpca, sol_dpca, noc_dpca = recomendar_erc(limite_asc, frr, volemia, transporte)
        
        with tab1:
            st.subheader("Esquema Automatizado (DPA) para ERC")
            c1, c2, c3 = st.columns(3)
            c1.metric("Volumen Total Nocturno", f"{vt_dpa:.0f} ml")
            c2.metric("Tiempo de Terapia", f"{t_dpa} horas")
            c3.metric("Número de Ciclos", f"{c_dpa}")
            
            c4, c5 = st.columns(2)
            c4.metric("Volumen de Infusión", f"{v_ciclo:.0f} ml")
            c5.metric("Permanencia Est.", f"{p_dpa:.0f} min")
            
            st.info(f"**Concentración Nocturna:** Ajustar a 1.5% o 2.5% según metas de ultrafiltración diaria.\n\n**Manejo Diurno:** {dia_dpa}")
            if p_dpa < 60:
                st.error("Riesgo de cribado de sodio (Sodium Sieving). Considere aumentar tiempo total o reducir ciclos.")
                
        with tab2:
            st.subheader("Esquema Manual (DPCA) para ERC")
            c1, c2 = st.columns(2)
            c1.metric("Volumen por Bolsa", f"{v_ciclo:.0f} ml")
            c2.metric("Recambios Diurnos", f"{r_dpca}")
            
            st.info(f"**Esquema de Soluciones:** {sol_dpca}\n\n**Bolsa Nocturna (Permanencia Larga):** {noc_dpca}")

    # Módulo de Validación Cinética (Estadística Aplicada)
    with tab3:
        st.subheader("Cálculo de Aclaramiento Semanal")
        col_v, col_d = st.columns(2)
        vol_drenado = col_v.number_input("Volumen Drenado Total 24h (L)", min_value=0.0, step=0.1)
        diuresis = col_d.number_input("Diuresis 24h (L)", min_value=0.0, step=0.1)
        
        c_pl, c_dl, c_or = st.columns(3)
        with c_pl:
            p_urea = st.number_input("Urea Plasmática", min_value=0.0, step=1.0)
            p_cr = st.number_input("Cr Plasmática", min_value=0.0, step=0.1)
        with c_dl:
            d_urea = st.number_input("Urea Dializado", min_value=0.0, step=1.0)
            d_cr = st.number_input("Cr Dializado", min_value=0.0, step=0.1)
        with c_or:
            o_urea = st.number_input("Urea Orina", min_value=0.0, step=1.0)
            o_cr = st.number_input("Cr Orina", min_value=0.0, step=0.1)
            
        if asc > 0 and v > 0 and p_urea > 0 and p_cr > 0:
            ktv_p = 7 * ((d_urea / p_urea) * vol_drenado) / v
            ktv_r = 7 * ((o_urea / p_urea) * diuresis) / v if diuresis > 0 else 0
            
            ccr_p = 7 * ((d_cr / p_cr) * vol_drenado) * (1.73 / asc)
            ccr_r = 7 * ((((o_cr / p_cr) * diuresis) + ((o_urea / p_urea) * diuresis)) / 2) * (1.73 / asc) if diuresis > 0 else 0
            
            st.divider()
            r1, r2 = st.columns(2)
            r1.metric("Kt/V Urea Total", f"{(ktv_p + ktv_r):.2f}", delta="Meta ≥ 1.7", delta_color="normal" if (ktv_p + ktv_r) >= 1.7 else "inverse")
            r2.metric("Ccr Total (L/sem/1.73m²)", f"{(ccr_p + ccr_r):.1f}", delta="Meta ≥ 45", delta_color="normal" if (ccr_p + ccr_r) >= 45 else "inverse")
            st.caption("Fórmulas estandarizadas según la Sociedad Española de Nefrología.")
else:
    st.info("Complete el perfil antropométrico en el panel lateral para iniciar el razonamiento clínico.")