"""Demo del Proyecto de Curso: aviso temprano de riesgo de bradicardia.

Ejecutar desde la raíz del repositorio:
    streamlit run app/streamlit_app.py

La app NO reentrena: carga el mejor modelo guardado por src/experimento.py
(models/mejor_modelo.joblib) y lee las tablas y figuras de results/.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import joblib
import pandas as pd
import streamlit as st

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from src import linea_base  # noqa: E402

RUTA_MODELO = RAIZ / "models" / "mejor_modelo.joblib"
DIR_RES = RAIZ / "results"

ADVERTENCIA = (
    "**Proyecto académico de cribado.** Esta herramienta no realiza diagnósticos médicos "
    "ni sustituye a un profesional de la salud. El modelo se entrenó con datos sintéticos "
    "y sus resultados no equivalen a rendimiento clínico real."
)

SINTOMAS = {
    "mareo": "Mareo o sensación de desvanecimiento",
    "cansancio_esfuerzo": "Cansancio intenso, sobre todo al hacer actividad física",
    "falta_aliento": "Falta de aliento",
    "desmayo": "Desmayo o casi desmayo",
    "dolor_toracico": "Dolor en el pecho",
    "confusion_memoria": "Confusión o problemas de memoria",
}
FACTORES = {
    "farmacos_bradicardizantes": "Toma sedantes, opioides o medicamentos para el corazón",
    "cardiopatia_previa": "Ha tenido enfermedad cardíaca o infarto",
    "hipotiroidismo": "Tiene hipotiroidismo",
    "apnea_sueno": "Tiene apnea del sueño",
    "hipertension": "Tiene hipertensión arterial",
    "deportista": "Practica deporte intenso de forma regular",
}

st.set_page_config(page_title="Aviso de riesgo de bradicardia", page_icon="🩺", layout="wide")
st.title("Aviso temprano de riesgo de bradicardia")
st.caption("Proyecto de Curso · Introducción a la Inteligencia Artificial · Universidad de Pinar del Río")


@st.cache_resource
def cargar_modelo():
    return joblib.load(RUTA_MODELO) if RUTA_MODELO.exists() else None


paquete = cargar_modelo()
tab_eval, tab_res = st.tabs(["Evaluar paciente", "Resultados del experimento"])

# ---------------------------------------------------------------------------
with tab_eval:
    st.warning(ADVERTENCIA)
    if paquete is None:
        st.error("No se encontró el modelo. Ejecute primero: `python -m src.experimento`")
        st.stop()

    with st.form("cuestionario"):
        c1, c2 = st.columns(2)
        with c1:
            st.subheader("Datos generales")
            edad = st.slider("Edad (años)", 18, 90, 55)
            sexo = st.radio("Sexo", ["Mujer", "Hombre"], horizontal=True)
            st.subheader("Antecedentes")
            factores = {k: st.checkbox(v, key=k) for k, v in FACTORES.items()}
        with c2:
            st.subheader("Síntomas en las últimas semanas")
            sintomas = {k: st.checkbox(v, key=k) for k, v in SINTOMAS.items()}
        enviado = st.form_submit_button("Evaluar riesgo", type="primary")

    if enviado:
        fila = {"edad": edad, "sexo": int(sexo == "Hombre"),
                **{k: int(v) for k, v in factores.items()},
                **{k: int(v) for k, v in sintomas.items()}}
        X = pd.DataFrame([fila])[paquete["entradas"]]
        prob = float(paquete["modelo"].predict_proba(X)[0, 1])
        umbral = float(paquete["umbral"])
        aviso = prob >= umbral

        st.divider()
        c1, c2, c3 = st.columns(3)
        c1.metric("Probabilidad estimada de riesgo", f"{prob:.0%}")
        c2.metric("Umbral de aviso del modelo", f"{umbral:.0%}")
        c3.markdown(f"Modelo  \n**{paquete['nombre']}**")

        if aviso:
            st.error("⚠️ **Riesgo elevado.** Sus respuestas se parecen a las de pacientes con "
                     "bradicardia que requiere valoración. **Acuda al médico lo antes posible.**")
        else:
            st.success("✅ **Riesgo bajo según el cuestionario.** Si los síntomas persisten o "
                       "empeoran, consulte a su médico.")
        if sintomas["desmayo"] or sintomas["dolor_toracico"]:
            st.info("Si se desmaya, tiene dificultad para respirar o dolor en el pecho que dura "
                    "más de unos minutos, llame a los servicios de emergencia.")

        s = float(linea_base.puntuacion(X)[0])
        st.caption(f"Comparación con la regla del 80 % (línea base): puntuación ponderada "
                   f"S = {s:.2f}".replace(".", ",") + f" →{'aviso' if s >= linea_base.UMBRAL else 'sin aviso'}.")

# ---------------------------------------------------------------------------
with tab_res:
    ruta_resumen = DIR_RES / "resumen.json"
    if not ruta_resumen.exists():
        st.error("No hay resultados. Ejecute primero: `python -m src.experimento`")
        st.stop()
    resumen = json.loads(ruta_resumen.read_text(encoding="utf-8"))

    c1, c2, c3 = st.columns(3)
    c1.metric("Pacientes sintéticos", resumen["n_total"])
    c2.metric("Entrenamiento / test", f"{resumen['n_entrenamiento']} / {resumen['n_test']}")
    c3.markdown(f"Mejor modelo  \n**{resumen['mejor_modelo']}**")
    st.caption(f"Criterio de selección: {resumen['criterio_seleccion']}.")

    st.subheader("Métricas en el conjunto de test")
    test = pd.read_csv(DIR_RES / "tablas" / "test.csv")
    cols = ["modelo", "umbral", "sensibilidad", "especificidad", "precision", "f1",
            "auc_roc", "FP", "FN"]
    st.dataframe(test[cols].round(3), hide_index=True, use_container_width=True)

    st.subheader("Validación cruzada (5 pasadas)")
    cv = pd.read_csv(DIR_RES / "tablas" / "validacion_cruzada.csv")
    st.dataframe(cv.round(3), hide_index=True, use_container_width=True)

    st.subheader("Gráficas")
    figuras = [
        ("curvas_roc_pr.png", "Curvas ROC y precisión-sensibilidad"),
        ("metricas_test.png", "Métricas en test"),
        ("matrices_confusion.png", "Matrices de confusión"),
        ("validacion_cruzada.png", "Validación cruzada"),
        ("curva_aprendizaje.png", "Curvas de aprendizaje"),
        ("arbol_decision.png", "Árbol de decisión"),
        ("coeficientes_logistica.png", "Pesos de la regresión logística"),
    ]
    for archivo, titulo in figuras:
        ruta = DIR_RES / "figuras" / archivo
        if ruta.exists():
            st.markdown(f"**{titulo}**")
            st.image(str(ruta), use_container_width=True)
