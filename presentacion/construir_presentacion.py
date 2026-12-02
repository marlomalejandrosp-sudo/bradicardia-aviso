"""Construye presentacion/presentacion.pptx con los resultados reales.

Uso, desde la raíz del repositorio (después de python -m src.experimento):
    python presentacion/construir_presentacion.py
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Emu, Pt

RAIZ = Path(__file__).resolve().parent.parent
FIG = RAIZ / "results" / "figuras"
TAB = RAIZ / "results" / "tablas"
SALIDA = RAIZ / "presentacion" / "presentacion.pptx"

AZUL = RGBColor(0x1F, 0x3A, 0x5F)
GRIS = RGBColor(0x52, 0x51, 0x4E)
VERDE = RGBColor(0x1B, 0xAF, 0x7A)
BLANCO = RGBColor(0xFF, 0xFF, 0xFF)
CM = 360000  # EMU por centímetro

prs = Presentation()
prs.slide_width, prs.slide_height = Emu(33.867 * CM), Emu(19.05 * CM)  # 16:9
VACIA = prs.slide_layouts[6]
ANCHO = 33.867


def caja(diapo, x, y, w, h, lineas, tam=20, color=None, negrita=False, alinear=None):
    """Caja de texto. `lineas` es una lista de str; '• ' al inicio = viñeta,
    '  • ' = viñeta de segundo nivel."""
    tb = diapo.shapes.add_textbox(Emu(x * CM), Emu(y * CM), Emu(w * CM), Emu(h * CM))
    tf = tb.text_frame
    tf.word_wrap = True
    for k, linea in enumerate(lineas):
        p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        nivel2 = linea.startswith("  • ")
        texto = linea.strip()
        p.space_after = Pt(6)
        r = p.add_run()
        r.text = texto
        r.font.size = Pt(tam - 3 if nivel2 else tam)
        r.font.bold = negrita
        r.font.color.rgb = color or GRIS
        r.font.name = "Calibri"
        if nivel2:
            p.level = 1
        if alinear:
            p.alignment = alinear
    return tb


def diapositiva(titulo, subtitulo=None):
    d = prs.slides.add_slide(VACIA)
    barra = d.shapes.add_shape(1, 0, 0, prs.slide_width, Emu(2.6 * CM))
    barra.fill.solid()
    barra.fill.fore_color.rgb = AZUL
    barra.line.fill.background()
    caja(d, 1.2, 0.45, ANCHO - 2.4, 1.8, [titulo], tam=30, color=BLANCO, negrita=True)
    if subtitulo:
        caja(d, 1.2, 2.9, ANCHO - 2.4, 1.2, [subtitulo], tam=18, color=AZUL)
    pie = caja(d, 1.2, 18.0, ANCHO - 2.4, 0.8,
               ["Aviso temprano de riesgo de bradicardia · Proyecto de Curso IA · UPR"], tam=10)
    pie.text_frame.paragraphs[0].alignment = PP_ALIGN.RIGHT
    return d


def imagen(d, archivo, x, y, w=None, h=None):
    d.shapes.add_picture(str(FIG / archivo), Emu(x * CM), Emu(y * CM),
                         Emu(w * CM) if w else None, Emu(h * CM) if h else None)


def notas(d, texto):
    d.notes_slide.notes_text_frame.text = texto


def tabla(d, df, x, y, w, alto_fila=0.85, tam=14, resaltar=None):
    filas, cols = df.shape[0] + 1, df.shape[1]
    t = d.shapes.add_table(filas, cols, Emu(x * CM), Emu(y * CM), Emu(w * CM),
                           Emu(alto_fila * filas * CM)).table
    for j, c in enumerate(df.columns):
        t.cell(0, j).text = str(c)
    for i, (_, fila) in enumerate(df.iterrows(), start=1):
        for j, v in enumerate(fila):
            t.cell(i, j).text = str(v)
    for i in range(filas):
        for j in range(cols):
            for p in t.cell(i, j).text_frame.paragraphs:
                for r in p.runs:
                    r.font.size = Pt(tam)
                    r.font.bold = i == 0 or (resaltar is not None and i - 1 == resaltar)
    t.columns[0].width = Emu(int(w * 0.34 * CM))
    resto = int(w * 0.66 * CM / (cols - 1))
    for j in range(1, cols):
        t.columns[j].width = Emu(resto)


resumen = json.loads((RAIZ / "results" / "resumen.json").read_text(encoding="utf-8"))
test = pd.read_csv(TAB / "test.csv")
cv = pd.read_csv(TAB / "validacion_cruzada.csv")
mejor = resumen["mejor_modelo"]
fm = test.set_index("modelo").loc[mejor]
base = test.set_index("modelo").loc["Regla 80 % (ponderada)"]
coma = lambda v, d=3: f"{v:.{d}f}".replace(".", ",")  # noqa: E731

# 1. Portada ------------------------------------------------------------------
d = prs.slides.add_slide(VACIA)
fondo = d.shapes.add_shape(1, 0, 0, prs.slide_width, prs.slide_height)
fondo.fill.solid()
fondo.fill.fore_color.rgb = AZUL
fondo.line.fill.background()
caja(d, 2, 4.2, ANCHO - 4, 4.5, ["Aviso temprano de riesgo de bradicardia",
                                 "a partir de un cuestionario de síntomas"],
     tam=40, color=BLANCO, negrita=True, alinear=PP_ALIGN.CENTER)
caja(d, 2, 9.6, ANCHO - 4, 1.5, ["Comparación de métodos de aprendizaje supervisado"],
     tam=24, color=BLANCO, alinear=PP_ALIGN.CENTER)
caja(d, 2, 12.6, ANCHO - 4, 4.5, ["Marlom Alejandro Sánchez Pilotos",
                                  "Proyecto de Curso · Introducción a la Inteligencia Artificial",
                                  "Ingeniería Informática · Universidad de Pinar del Río · 2026–2027"],
     tam=18, color=BLANCO, alinear=PP_ALIGN.CENTER)

# 2. Problemática -----------------------------------------------------------
d = diapositiva("La problemática")
caja(d, 1.5, 3.6, 30, 13, [
    "• Bradicardia: frecuencia cardíaca en reposo menor de 60 latidos por minuto (Mayo Clinic, 2026).",
    "• Síntomas inespecíficos: mareo, cansancio al esforzarse, falta de aliento, desmayo, "
    "dolor torácico, confusión.",
    "  • El paciente no los relaciona con el corazón y retrasa la consulta.",
    "• Puede no dar síntomas, y una frecuencia baja es normal en deportistas o durante el sueño.",
    "• El enunciado propone: si el paciente presenta más del 80 % de los síntomas, "
    "avisarle de que acuda urgentemente al médico.",
], tam=22)
notas(d, "Presentar el problema y la regla del 80 % que propone el banco de problemas.")

# 3. Papel de la IA ---------------------------------------------------------
d = diapositiva("Papel de la IA: un agente de cribado")
caja(d, 1.5, 3.6, 15, 13, [
    "• No diagnostica: emite un aviso de riesgo.",
    "• Aprendizaje supervisado (§18.2): aprender h(x) ≈ P(riesgo | respuestas).",
    "• Regla del 80 % = agente reactivo simple (§2.4).",
    "• Clasificador entrenado = agente que aprende (§2.4).",
    "• Métrica prioritaria: sensibilidad (no dejar sin aviso a quien tiene riesgo).",
], tam=20)
df_reas = pd.DataFrame({"REAS": ["Rendimiento", "Entorno", "Actuadores", "Sensores"],
                        "Agente de aviso": ["Sensibilidad y especificidad",
                                            "Paciente adulto que responde",
                                            "Mensaje: acudir al médico / riesgo bajo",
                                            "Edad, sexo, antecedentes, síntomas"]})
tabla(d, df_reas, 17.3, 4.0, 15.2, alto_fila=1.6, tam=15)
caja(d, 17.3, 12.4, 15.2, 4, ["Entorno parcialmente observable, estocástico, episódico, "
                              "estático y discreto (Russell y Norvig, 2004, cap. 2)."], tam=15)

# 4. Línea base -------------------------------------------------------------
d = diapositiva("Línea base: la regla del 80 %, definida con precisión")
caja(d, 1.5, 3.6, 30.5, 13, [
    "• Puntuación ponderada S = Σ wᵢ·sᵢ / Σ wᵢ; aviso si S ≥ 0,80.",
    "  • Peso 3: desmayo, falta de aliento, dolor torácico (motivos de emergencia).",
    "  • Peso 2: mareo, confusión.   Peso 1: cansancio (el más inespecífico).",
    "• Máximo 14 puntos: hace falta S ≥ 11,2. Si falta solo el desmayo, S = 11/14 = 0,786 → sin aviso.",
    "• Variante sin pesos: al menos 5 de los 6 síntomas.",
    "• Control adicional: la misma puntuación con el umbral ajustado por el experimento.",
    "• Todo se fijó antes de ver ningún resultado.",
], tam=21)

# 5. Datos ------------------------------------------------------------------
d = diapositiva("Datos: generador sintético propio")
caja(d, 1.5, 3.6, 30.5, 13, [
    "• No existe una base pública que relacione cuestionarios de síntomas con bradicardia.",
    "  • UCI Arrhythmia (452 casos) y PhysioNet (45 152 pacientes) solo tienen ECG: descartadas.",
    "• 5000 pacientes, 14 entradas, prevalencia de riesgo del 20 % (semilla 42).",
    "• La etiqueta se genera primero; luego la edad, los antecedentes y los síntomas.",
    "  • Nunca se etiqueta con la regla del 80 %: la comparación no es circular.",
    "• Realismo: el 25 % de los pacientes sin riesgo tiene síntomas por otra causa, el 20 % de los "
    "pacientes con riesgo es asintomático, y el 3 % de las respuestas tiene errores.",
    "• Ejemplo: mareo en el 57 % de los pacientes con riesgo y en el 21 % de los demás.",
], tam=20)
notas(d, "Insistir en que los datos son sintéticos y en por qué no se usa la regla para etiquetar.")

# 6. Modelos y protocolo ----------------------------------------------------
d = diapositiva("Modelos y protocolo experimental")
caja(d, 1.5, 3.6, 15, 13, [
    "Modelos (Russell y Norvig, 2004):",
    "• Árbol de decisión, ganancia de información (§18.3)",
    "• Bayes ingenuo (§20.2)",
    "• Regresión logística = perceptrón sigmoide (§20.5)",
    "• Random Forest (§18.4) y k-NN (§20.4)",
], tam=20)
caja(d, 17.3, 3.6, 15.2, 13, [
    "Protocolo (§18.3):",
    "• 80 % entrenamiento / 20 % test, estratificado",
    "• Validación cruzada de 5 pasadas para los hiperparámetros",
    "• Umbral: máxima sensibilidad con especificidad ≥ 0,70",
    "• Mejor modelo elegido solo con la validación cruzada",
    "• El test se usa una única vez",
], tam=20)

# 7. Resultados en test -----------------------------------------------------
d = diapositiva("Resultados en el conjunto de test (1000 pacientes, 205 con riesgo)")
orden = ["Regla 80 % (ponderada)", "Puntuación ponderada (umbral ajustado)", "Árbol de decisión",
         "Naïve Bayes", "Regresión logística", "Random Forest", "k-NN"]
t = test.set_index("modelo").loc[orden].reset_index()
df = pd.DataFrame({
    "Modelo": t["modelo"].replace({"Puntuación ponderada (umbral ajustado)": "Puntuación (umbral ajustado)"}),
    "Sensibilidad": t["sensibilidad"].map(coma), "Especificidad": t["especificidad"].map(coma),
    "Precisión": t["precision"].map(coma), "AUC-ROC": t["auc_roc"].map(coma),
    "Avisos falsos": t["FP"].astype(int), "Sin aviso": t["FN"].astype(int)})
tabla(d, df, 1.5, 3.7, 30.8, alto_fila=1.05, tam=15, resaltar=orden.index(mejor))
caja(d, 1.5, 12.6, 30.8, 5, [
    f"• La regla del 80 % solo avisa a {int(205 - base['FN'])} de los 205 pacientes con riesgo.",
    f"• {mejor}: avisa a {int(205 - fm['FN'])} de 205 (sensibilidad {coma(fm['sensibilidad'])}), "
    f"con {int(fm['FP'])} avisos innecesarios entre 795 pacientes sin riesgo.",
], tam=19)

# 8. Curvas -----------------------------------------------------------------
d = diapositiva("Curvas ROC y precisión-sensibilidad")
imagen(d, "curvas_roc_pr.png", 2.4, 3.3, w=29.0)
notas(d, "El cuadrado negro es la regla del 80 %: un único punto, casi en el origen.")

# 9. Matrices ---------------------------------------------------------------
d = diapositiva("Matrices de confusión (test)")
imagen(d, "matrices_confusion.png", 6.5, 2.9, h=14.9)

# 10. Interpretación --------------------------------------------------------
d = diapositiva("¿Qué aprendieron los modelos?")
imagen(d, "coeficientes_logistica.png", 1.0, 3.6, w=15.5)
imagen(d, "curva_aprendizaje.png", 17.3, 3.2, w=15.0)
caja(d, 17.3, 14.2, 15.5, 3.6, [
    "• Pesos coherentes: desmayo, cardiopatía, edad y fármacos suben el riesgo; el deporte lo baja.",
    "• La regresión logística y Naïve Bayes se estabilizan con unos 1000 ejemplos.",
], tam=14)

# 11. Prueba estadística ----------------------------------------------------
mc = resumen["mcnemar_mejor_vs_regla80"]
mp = resumen["mcnemar_solo_positivos"]
d = diapositiva("Prueba de McNemar: modelo frente a regla del 80 %")
caja(d, 1.5, 3.6, 30.5, 13, [
    f"• Sobre la exactitud (1000 pacientes): {mc['b_mejor_acierta_base_falla']} frente a "
    f"{mc['c_base_acierta_mejor_falla']} discrepancias, p = {coma(mc['p_valor'])} → no significativa.",
    "  • La regla acierta «por defecto»: decir «sin riesgo» a todos ya acierta el 79,5 %.",
    f"• Solo sobre los {mp['n_positivos_test']} pacientes con riesgo (análisis complementario): "
    f"el modelo detecta {mp['b_mejor_detecta_base_no']} que la regla no detecta, y "
    f"{mp['c_base_detecta_mejor_no']} en sentido contrario; p ≈ {mp['p_valor']:.1e}.".replace(".", ",", 1),
    "• Conclusión: la exactitud es engañosa con clases desbalanceadas; la sensibilidad es "
    "la métrica adecuada.",
], tam=21)

# 12. Demo ------------------------------------------------------------------
d = diapositiva("Demostración (Streamlit)")
caja(d, 1.5, 3.6, 30.5, 13, [
    "• streamlit run app/streamlit_app.py",
    "• Pestaña «Evaluar paciente»: edad, sexo, antecedentes y síntomas → probabilidad, umbral y "
    "aviso de riesgo elevado o bajo.",
    "  • Si hay desmayo o dolor torácico: recomendación de llamar a emergencias.",
    "  • Muestra también la puntuación de la regla del 80 % para comparar.",
    "• Pestaña «Resultados del experimento»: tablas y gráficas.",
    "• No reentrena: carga el modelo guardado (models/mejor_modelo.joblib).",
    "• Siempre con la advertencia: es un cribado académico, no un diagnóstico.",
], tam=21)

# 13. Conclusiones ----------------------------------------------------------
d = diapositiva("Conclusiones y recomendaciones")
caja(d, 1.5, 3.6, 15.3, 13, [
    "Conclusiones",
    f"• La regla del 80 % no sirve como aviso temprano (sensibilidad {coma(base['sensibilidad'])}).",
    "• Los modelos aprendidos detectan entre el 86 % y el 94 % de los pacientes con riesgo, "
    "con especificidad de alrededor de 0,72.",
    f"• Mejor modelo: {mejor} (AUC-ROC {coma(fm['auc_roc'])}); Naïve Bayes y Random Forest, "
    "prácticamente iguales.",
], tam=18)
caja(d, 17.3, 3.6, 15.3, 13, [
    "Recomendaciones",
    "• Validar con cuestionarios reales y diagnóstico por ECG.",
    "• Añadir intensidad y duración de los síntomas y la frecuencia cardíaca de un reloj.",
    "• Calibrar las probabilidades y fijar el umbral con criterio clínico.",
    "• Mantener siempre el lenguaje de aviso de riesgo, nunca de diagnóstico.",
], tam=18)

# 14. Cierre ----------------------------------------------------------------
d = prs.slides.add_slide(VACIA)
fondo = d.shapes.add_shape(1, 0, 0, prs.slide_width, prs.slide_height)
fondo.fill.solid()
fondo.fill.fore_color.rgb = AZUL
fondo.line.fill.background()
caja(d, 2, 6, ANCHO - 4, 2.5, ["Gracias"], tam=44, color=BLANCO, negrita=True,
     alinear=PP_ALIGN.CENTER)
caja(d, 3, 10, ANCHO - 6, 4, [
    "Proyecto académico de cribado con datos sintéticos. No es un diagnóstico médico "
    "ni sustituye a un profesional de la salud."], tam=18, color=BLANCO, alinear=PP_ALIGN.CENTER)

prs.save(SALIDA)
print(f"Guardado: {SALIDA} ({len(prs.slides)} diapositivas)")
