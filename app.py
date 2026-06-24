import streamlit as st
import pandas as pd
import numpy as np

# Configuración visual minimalista y de ancho completo
st.set_page_config(page_title="Auditoría EPA M5 / 201A", page_icon="🔬", layout="wide")

st.title("🔬 Motor de Calibración Isocinética EPA (M5 / 201A)")
st.markdown("### Plataforma de Auditoría Termodinámica para Consolas de Muestreo")
st.divider()

# --- SECCIÓN 1: INGRESO DE ESTADO ---
st.subheader("1. Variable de Entorno")
col_pb, _ = st.columns([1, 3])
with col_pb:
    pb_input = st.number_input(
        "Presión Barométrica del día (Pb) [in. Hg]:",
        value=29.92, format="%.2f", step=0.01,
        help="Presión absoluta del laboratorio durante el ensayo."
    )

st.divider()

# --- SECCIÓN 2: MATRIZ DE DATOS (ESTILO EXCEL) ---
st.subheader("2. Matriz Bruta de Calibración (5 Puntos)")
st.caption("Tip de uso: Tipea los datos o haz Ctrl+C en tu Excel y Ctrl+V directamente sobre esta tabla.")

# Matriz sintética precargada con los valores exactos que dan DeltaH@ = 1.84
datos_por_defecto = pd.DataFrame({
    "Vol_Patron_ft3": [5.0, 5.0, 10.0, 10.0, 10.0],
    "Vol_Consola_ft3": [4.95, 4.96, 9.90, 9.92, 9.91],
    "Temp_Patron_F": [68.0, 68.0, 68.0, 68.0, 68.0],
    "Temp_Consola_F": [75.0, 76.0, 75.0, 77.0, 76.0],
    "Delta_H_inH2O": [0.5, 1.0, 1.5, 2.0, 2.5],
    "Tiempo_min": [12.8518, 9.0854, 14.8033, 12.8199, 11.4512]
})

# El "As bajo la manga": una grilla editable en pantalla
df_cargado = st.data_editor(
    datos_por_defecto,
    num_rows="fixed",
    use_container_width=True,
    hide_index=True
)

# --- SECCIÓN 3: DISPARADOR DE CÁLCULO ---
if st.button("⚡ PROCESAR AUDITORÍA METROLÓGICA", type="primary"):
   
    # Extracción matricial hacia float64 puro
    Vw = df_cargado["Vol_Patron_ft3"].values.astype(np.float64)
    Vm = df_cargado["Vol_Consola_ft3"].values.astype(np.float64)
    Tw = df_cargado["Temp_Patron_F"].values.astype(np.float64) + 460.0  # a Rankine
    Tm = df_cargado["Temp_Consola_F"].values.astype(np.float64) + 460.0 # a Rankine
    dH = df_cargado["Delta_H_inH2O"].values.astype(np.float64)
    theta = df_cargado["Tiempo_min"].values.astype(np.float64)
   
    Pb = float(pb_input)
    K1 = 0.0319 # Constante del orificio en unidades inglesas

    # --- NÚCLEO FÍSICO ---
    Pm = Pb + (dH / 13.6)
    Y_vec = (Vw * Pb * Tm) / (Vm * Pm * Tw)
    Y_promedio = float(np.mean(Y_vec))
   
    dH_arroba_vec = (K1 * dH * Tm * (theta**2)) / (Pb * (Y_vec**2) * (Vm**2))
    dH_arroba_promedio = float(np.mean(dH_arroba_vec))

    # Control de tolerancias EPA
    desvios_Y = np.abs(Y_vec - Y_promedio)
    max_desvio_Y = float(np.max(desvios_Y))
    aprobado = max_desvio_Y <= 0.02
   
    # Estimador de dispersión (Incertidumbre estándar s)
    s_Y = float(np.std(Y_vec, ddof=1))

    st.divider()
    st.subheader("3. Dictamen Oficial de Calibración")

    # Renderizado de métricas de alto impacto
    m1, m2, m3, m4 = st.columns(4)
   
    m1.metric("Factor Consola (Y)", f"{Y_promedio:.4f}", help="Debe estar entre 0.95 y 1.05")
   
    color_desvio = "normal" if aprobado else "inverse"
    m2.metric(
        "Máx Desvío de Y",
        f"{max_desvio_Y:.4f}",
        delta="CUMPLE NORMA (≤0.02)" if aprobado else "RECHAZADO (>0.02)",
        delta_color=color_desvio
    )
   
    m3.metric("Placa Orificio (ΔH@)", f"{dH_arroba_promedio:.2f} in.", help="Calibración del medidor de caudal.")
    m4.metric("Incertidumbre Est. s(Y)", f"{s_Y:.5f}", help="Desviación estándar muestral del factor Y.")

    st.markdown("#### Desglose de Puntos Individuales")
    tabla_salida = pd.DataFrame({
        "Punto ΔH": dH,
        "Factor Y_i calculado": np.round(Y_vec, 4),
        "Desvío absoluto |Y_i - Y_prom|": np.round(desvios_Y, 4),
        "ΔH@_i calculado": np.round(dH_arroba_vec, 2)
    })
    st.dataframe(tabla_salida, use_container_width=True, hide_index=True)
   
    if not aprobado:
        st.error("⚠️ ADVERTENCIA METROLÓGICA: La consola no mantiene la linealidad exigida por el Método 5 de la EPA. El equipo requiere mantenimiento mecánico en las levas o corrección de fugas antes de salir a campo.")
