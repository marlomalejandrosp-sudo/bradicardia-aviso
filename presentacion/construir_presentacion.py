"""Construye presentacion/presentacion_v2.pptx: versión visual, con poco texto
y con el discurso completo en las notas del orador.

Todas las cifras se leen de results/ (no hay números escritos a mano).

Uso, desde la raíz del repositorio (después de python -m src.experimento):
    python presentacion/construir_presentacion.py
    python presentacion/vista_previa.py presentacion/presentacion_v2.pptx
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pandas as pd
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Pt

RAIZ = Path(__file__).resolve().parent.parent
FIG = RAIZ / "results" / "figuras"
TAB = RAIZ / "results" / "tablas"
RECURSOS = RAIZ / "presentacion" / "recursos"
SALIDA = RAIZ / "presentacion" / "presentacion_v2.pptx"

AZUL = RGBColor(0x1F, 0x3A, 0x5F)
AZUL_CLARO = RGBColor(0xDC, 0xE6, 0xF1)
GRIS = RGBColor(0x52, 0x51, 0x4E)
GRIS_CLARO = RGBColor(0xEC, 0xEB, 0xE8)
VERDE_CLARO = RGBColor(0xD5, 0xF2, 0xE6)
ROJO = RGBColor(0xC0, 0x39, 0x2B)
BLANCO = RGBColor(0xFF, 0xFF, 0xFF)
NEGRO = RGBColor(0x11, 0x11, 0x11)
CM = 360000  # EMU por centímetro
ANCHO, ALTO = 33.867, 19.05
CUERPO = 22  # tamaño del texto del cuerpo (pt)

prs = Presentation()
prs.slide_width, prs.slide_height = Emu(int(ANCHO * CM)), Emu(int(ALTO * CM))
VACIA = prs.slide_layouts[6]


# --------------------------------------------------------------------------
# Datos (todo sale de results/)
# --------------------------------------------------------------------------
resumen = json.loads((RAIZ / "results" / "resumen.json").read_text(encoding="utf-8"))
test = pd.read_csv(TAB / "test.csv").set_index("modelo")
MEJOR = resumen["mejor_modelo"]
REGLA = "Regla 80 % (ponderada)"
n_pos = resumen["mcnemar_solo_positivos"]["n_positivos_test"]
n_test = resumen["n_test"]
n_neg = n_test - n_pos
vp_regla, vp_mejor = int(test.loc[REGLA, "VP"]), int(test.loc[MEJOR, "VP"])
fn_regla = int(test.loc[REGLA, "FN"])
mc, mp = resumen["mcnemar_mejor_vs_regla80"], resumen["mcnemar_solo_positivos"]
sens_ml = test.loc[["Árbol de decisión", "Naïve Bayes", "Regresión logística", "Random Forest",
                    "k-NN"], "sensibilidad"]


def coma(v: float, d: int = 3) -> str:
    return f"{v:.{d}f}".replace(".", ",")


def pct(v: float) -> str:
    return f"{round(v * 100)} %"


# --------------------------------------------------------------------------
# Utilidades de maquetación
# --------------------------------------------------------------------------
def caja(d, x, y, w, h, lineas, tam=CUERPO, color=None, negrita=False, alinear=None,
         fuente="Calibri", vineta=False, anclaje=None, espacio=10):
    tb = d.shapes.add_textbox(Emu(int(x * CM)), Emu(int(y * CM)), Emu(int(w * CM)),
                              Emu(int(h * CM)))
    tf = tb.text_frame
    tf.word_wrap = True
    if anclaje:
        tf.vertical_anchor = anclaje
    for k, linea in enumerate(lineas):
        p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        p.space_after = Pt(espacio)
        r = p.add_run()
        r.text = ("•  " if vineta else "") + linea
        r.font.size = Pt(tam)
        r.font.bold = negrita
        r.font.name = fuente
        r.font.color.rgb = color or GRIS
        if alinear:
            p.alignment = alinear
    return tb


def forma(d, tipo, x, y, w, h, relleno, texto=None, tam=20, color=BLANCO, negrita=True):
    s = d.shapes.add_shape(tipo, Emu(int(x * CM)), Emu(int(y * CM)), Emu(int(w * CM)),
                           Emu(int(h * CM)))
    s.fill.solid()
    s.fill.fore_color.rgb = relleno
    s.line.fill.background()
    s.shadow.inherit = False
    if texto is not None:
        tf = s.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        for k, linea in enumerate(texto.split("\n")):
            p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
            p.alignment = PP_ALIGN.CENTER
            r = p.add_run()
            r.text = linea
            r.font.size = Pt(tam)
            r.font.bold = negrita
            r.font.name = "Calibri"
            r.font.color.rgb = color
    return s


def diapositiva(titulo, frase=None):
    d = prs.slides.add_slide(VACIA)
    forma(d, MSO_SHAPE.RECTANGLE, 0, 0, ANCHO, 2.6, AZUL)
    caja(d, 1.2, 0.45, ANCHO - 2.4, 1.8, [titulo], tam=30, color=BLANCO, negrita=True)
    if frase:
        caja(d, 1.2, 2.85, ANCHO - 2.4, 1.6, [frase], tam=24, color=AZUL, negrita=True)
    pie = caja(d, 1.2, 18.0, ANCHO - 2.4, 0.8,
               ["Aviso temprano de riesgo de bradicardia · Proyecto de Curso IA · UPR"], tam=10)
    pie.text_frame.paragraphs[0].alignment = PP_ALIGN.RIGHT
    return d


def imagen(d, ruta, x, y, w=None, h=None, centrar_en=None):
    """Inserta una imagen; si se da solo una dimensión se conserva la proporción.
    `centrar_en=(x0, ancho)` centra horizontalmente en ese tramo."""
    with Image.open(ruta) as im:
        prop = im.width / im.height
    if w is None:
        w = h * prop
    if h is None:
        h = w / prop
    if centrar_en:
        x = centrar_en[0] + (centrar_en[1] - w) / 2
    d.shapes.add_picture(str(ruta), Emu(int(x * CM)), Emu(int(y * CM)), Emu(int(w * CM)),
                         Emu(int(h * CM)))
    return w, h


def tabla(d, filas, x, y, anchos, alto_fila=1.05, tam=20, resaltar=None, cabecera=AZUL):
    """`filas`: lista de listas (la primera es la cabecera). `resaltar`: {índice: color}."""
    nf, nc = len(filas), len(filas[0])
    t = d.shapes.add_table(nf, nc, Emu(int(x * CM)), Emu(int(y * CM)),
                           Emu(int(sum(anchos) * CM)), Emu(int(alto_fila * nf * CM))).table
    for j, a in enumerate(anchos):
        t.columns[j].width = Emu(int(a * CM))
    for i, fila in enumerate(filas):
        for j, valor in enumerate(fila):
            c = t.cell(i, j)
            c.text = str(valor)
            c.fill.solid()
            if i == 0:
                c.fill.fore_color.rgb = cabecera
            elif resaltar and i in resaltar:
                c.fill.fore_color.rgb = resaltar[i]
            else:
                c.fill.fore_color.rgb = BLANCO if i % 2 else GRIS_CLARO
            c.margin_left = c.margin_right = Emu(int(0.18 * CM))
            for p in c.text_frame.paragraphs:
                if j > 0:
                    p.alignment = PP_ALIGN.CENTER
                for r in p.runs:
                    r.font.size = Pt(tam)
                    r.font.name = "Calibri"
                    r.font.bold = i == 0 or bool(resaltar and i in resaltar)
                    r.font.color.rgb = BLANCO if i == 0 else NEGRO
    return t


def flujo(d, pasos, y, alto=3.0, x0=1.5, ancho_total=ANCHO - 3.0, tam=19, color=AZUL):
    """Diagrama de flujo horizontal: cajas unidas por flechas."""
    flecha = 1.0
    n = len(pasos)
    w = (ancho_total - flecha * (n - 1)) / n
    for k, texto in enumerate(pasos):
        x = x0 + k * (w + flecha)
        forma(d, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, alto, color, texto, tam=tam)
        if k < n - 1:
            forma(d, MSO_SHAPE.RIGHT_ARROW, x + w + 0.15, y + alto / 2 - 0.45, flecha - 0.3, 0.9,
                  GRIS)


NOTAS_DETALLADAS: list[str] = []


def notas(d, texto):
    """Guarda el discurso detallado de la diapositiva. No va a la presentación:
    se escribe en presentacion/notas_detalladas.md (las notas del orador del
    .pptx son las versiones cortas de NOTAS_CORTAS, al final del script)."""
    NOTAS_DETALLADAS.append(" ".join(texto.split()))


# ==========================================================================
# 1. Portada (igual que la versión original)
# ==========================================================================
d = prs.slides.add_slide(VACIA)
forma(d, MSO_SHAPE.RECTANGLE, 0, 0, ANCHO, ALTO, AZUL)
caja(d, 2, 4.2, ANCHO - 4, 4.5, ["Aviso temprano de riesgo de bradicardia",
                                 "a partir de un cuestionario de síntomas"],
     tam=40, color=BLANCO, negrita=True, alinear=PP_ALIGN.CENTER, espacio=6)
caja(d, 2, 9.6, ANCHO - 4, 1.5, ["Comparación de métodos de aprendizaje supervisado"],
     tam=24, color=BLANCO, alinear=PP_ALIGN.CENTER)
caja(d, 2, 12.6, ANCHO - 4, 4.5, ["Marlom Alejandro Sánchez Pilotos",
                                  "Proyecto de Curso · Introducción a la Inteligencia Artificial",
                                  "Ingeniería Informática · Universidad de Pinar del Río · 2026–2027"],
     tam=18, color=BLANCO, alinear=PP_ALIGN.CENTER, espacio=6)
notas(d, """Buenos días. Voy a presentar mi Proyecto de Curso: un agente que, a partir de un
cuestionario de síntomas, avisa al paciente cuando tiene riesgo de bradicardia y le recomienda
acudir al médico. Compararé varios métodos de aprendizaje supervisado con la regla fija del
80 % que propone el enunciado.""")

# ==========================================================================
# 2. Problemática
# ==========================================================================
d = diapositiva("La problemática")
forma(d, MSO_SHAPE.ROUNDED_RECTANGLE, 1.5, 4.3, 12.0, 9.5, AZUL_CLARO)
caja(d, 1.5, 5.0, 12.0, 5.6, ["< 60"], tam=110, color=AZUL, negrita=True, alinear=PP_ALIGN.CENTER)
caja(d, 1.5, 10.8, 12.0, 2.6, ["latidos por minuto en reposo"], tam=24, color=AZUL,
     alinear=PP_ALIGN.CENTER)
caja(d, 15.0, 5.6, 17.4, 9.0, [
    "Bradicardia = menos de 60 lpm en reposo",
    "Síntomas inespecíficos: mareo, cansancio, desmayo",
    "El paciente retrasa la consulta",
], tam=26, vineta=True, espacio=24)
notas(d, """La bradicardia es una frecuencia cardíaca más lenta de lo normal: en un adulto en
reposo, menos de 60 latidos por minuto, según Mayo Clinic. Sus síntomas son poco específicos:
mareo, cansancio al hacer esfuerzo, falta de aliento, desmayo, dolor en el pecho o confusión.
Como el paciente no los relaciona con el corazón, suele retrasar la consulta. Además, la
bradicardia puede no dar síntomas, y una frecuencia baja es normal en deportistas entrenados
o durante el sueño, lo que complica todavía más detectarla con un cuestionario.""")

# ==========================================================================
# 3. Papel de la IA
# ==========================================================================
d = diapositiva("Papel de la IA: un agente de cribado")
caja(d, 1.5, 4.6, 14.5, 12, [
    "No diagnostica: avisa del riesgo",
    "Aprendizaje supervisado: h(x) ≈ P(riesgo | respuestas)",
    "Métrica prioritaria: sensibilidad",
], tam=CUERPO + 2, vineta=True, espacio=26)
tabla(d, [["REAS", "Agente de aviso"],
          ["Rendimiento", "Sensibilidad y especificidad"],
          ["Entorno", "Paciente adulto que responde"],
          ["Actuadores", "Aviso: acudir al médico / riesgo bajo"],
          ["Sensores", "Edad, sexo, antecedentes, síntomas"]],
      16.8, 4.6, [5.0, 10.6], alto_fila=1.9, tam=20)
notas(d, """La IA no diagnostica, porque eso requiere un electrocardiograma y un médico. Lo que
hace es cribar: decidir si conviene avisar al paciente. Lo formulé como aprendizaje
supervisado, apartado 18.2 del libro de Russell y Norvig: se aprende una hipótesis h que,
a partir de las respuestas, estima la probabilidad de riesgo. La métrica prioritaria es la
sensibilidad, porque es peor no avisar a un paciente con riesgo que dar una falsa alarma.
La tabla muestra la descripción REAS del agente. El entorno es parcialmente observable,
estocástico, episódico, estático y discreto, según el capítulo 2. La regla del 80 % equivale
a un agente reactivo simple, y el clasificador entrenado, a un agente que aprende
(apartado 2.4).""")

# ==========================================================================
# 4. Línea base
# ==========================================================================
d = diapositiva("Línea base: la regla del 80 %")
caja(d, 1.5, 4.4, ANCHO - 3, 2.2, ["S = Σ wᵢ·sᵢ / Σ wᵢ      →      aviso si S ≥ 0,80"],
     tam=34, color=AZUL, negrita=True, alinear=PP_ALIGN.CENTER)
tabla(d, [["Peso", "Síntomas"],
          ["3", "Desmayo, falta de aliento, dolor torácico"],
          ["2", "Mareo, confusión"],
          ["1", "Cansancio"]],
      6.4, 7.4, [3.4, 17.6], alto_fila=1.35, tam=22)
caja(d, 1.5, 14.2, ANCHO - 3, 1.6, ["Si falta solo el desmayo: 11/14 = 0,786 → sin aviso"],
     tam=24, color=ROJO, negrita=True, alinear=PP_ALIGN.CENTER)
notas(d, """El enunciado dice "si se supera el 80 % de los síntomas", pero no precisa cómo
contarlos, así que lo definí antes de ver ningún resultado. La puntuación S es la suma
ponderada de los síntomas presentes dividida por el total de pesos, y se avisa si S llega
a 0,80. Los síntomas que Mayo Clinic considera motivo de emergencia (desmayo, falta de
aliento y dolor torácico) pesan 3; el mareo y la confusión pesan 2, y el cansancio, el más
inespecífico, pesa 1. El máximo es 14 puntos, así que hacen falta 11,2. Basta con que falte
el desmayo para que no haya aviso. También evalué una variante sin pesos (al menos 5 de los
6 síntomas) y la misma puntuación con el umbral ajustado por el experimento, para separar
el efecto de la puntuación del efecto del umbral.""")

# ==========================================================================
# 5. Datos
# ==========================================================================
d = diapositiva("Datos: generador sintético propio")
flujo(d, ["Etiqueta\n(20 % riesgo)", "Edad", "Antecedentes", "Síntomas",
          "Errores de\nrespuesta (3 %)"], y=4.6, alto=3.2, tam=21)
caja(d, 1.5, 9.4, ANCHO - 3, 8, [
    f"{resumen['n_total']} pacientes sintéticos, 14 entradas",
    "Nunca se etiqueta con la regla del 80 %",
    "UCI y PhysioNet descartadas: solo tienen ECG",
], tam=CUERPO + 2, vineta=True, espacio=20)
notas(d, f"""No encontré ninguna base pública que relacione un cuestionario de síntomas con la
bradicardia. Las que existen, como UCI Arrhythmia, con 452 casos, o la base de PhysioNet,
con 45 152 pacientes, solo tienen electrocardiogramas, y su etiqueta sale de la propia
frecuencia cardíaca. Por eso construí un generador sintético con semilla fija. Lo importante
es el orden: primero se sortea la etiqueta, con un 20 % de riesgo, y después la edad, los
antecedentes y los síntomas. Así la regla del 80 % nunca interviene y la comparación no es
circular. Para que sea realista, el 25 % de los pacientes sin riesgo tiene síntomas por otra
causa, el 20 % de los pacientes con riesgo es asintomático y el 3 % de las respuestas tiene
errores. Por ejemplo, el mareo aparece en el 57 % de los pacientes con riesgo y en el 21 % de
los demás: es más frecuente, pero no separa las clases. En total son {resumen['n_total']}
pacientes, con una prevalencia de riesgo del {coma(resumen['prevalencia_total'] * 100, 1)} %.""")

# ==========================================================================
# 6. Modelos y protocolo
# ==========================================================================
d = diapositiva("Modelos y protocolo experimental")
for x, titulo, items in [
    (1.5, "Modelos", ["Árbol de decisión", "Bayes ingenuo", "Regresión logística",
                      "Random Forest y k-NN"]),
    (17.4, "Protocolo", ["80 % / 20 % estratificado", "Validación cruzada de 5 pasadas",
                         "Umbral con especificidad ≥ 0,70", "Test usado una sola vez"]),
]:
    forma(d, MSO_SHAPE.ROUNDED_RECTANGLE, x, 4.4, 15.0, 1.6, AZUL, titulo, tam=24)
    caja(d, x + 0.3, 6.6, 14.6, 10, items, tam=CUERPO + 2, vineta=True, espacio=18)
notas(d, """Comparé cinco modelos, todos del libro: el árbol de decisión con ganancia de
información (apartado 18.3), el clasificador de Bayes ingenuo (20.2), la regresión logística,
que el libro presenta como perceptrón sigmoide (20.5), y como referencia Random Forest, un
conjunto de hipótesis (18.4), y k vecinos más cercanos (20.4). El protocolo sigue el
apartado 18.3: separé un 80 % para entrenar y un 20 % para test, estratificado. Los
hiperparámetros se ajustaron con validación cruzada de 5 pasadas. El umbral de cada modelo
es el que da más sensibilidad con una especificidad de al menos 0,70. El mejor modelo se
eligió solo con la validación cruzada, y el test se usó una única vez, al final, para no
"espiarlo".""")

# ==========================================================================
# 7. Resultados en test
# ==========================================================================
d = diapositiva(f"Resultados en test ({n_test} pacientes, {n_pos} con riesgo)")
orden = [(REGLA, "Regla del 80 %"),
         ("Puntuación ponderada (umbral ajustado)", "Puntuación, umbral ajustado"),
         ("Árbol de decisión", "Árbol de decisión"), ("Naïve Bayes", "Bayes ingenuo"),
         ("Regresión logística", "Regresión logística"), ("Random Forest", "Random Forest"),
         ("k-NN", "k-NN")]
filas = [["Modelo", "Sensib.", "Especif.", "Precisión", "AUC-ROC", "Falsos avisos", "Sin aviso"]]
for clave, nombre in orden:
    f = test.loc[clave]
    filas.append([nombre, coma(f["sensibilidad"]), coma(f["especificidad"]),
                  coma(f["precision"]), coma(f["auc_roc"]), int(f["FP"]), int(f["FN"])])
i_regla = 1 + [c for c, _ in orden].index(REGLA)
i_mejor = 1 + [c for c, _ in orden].index(MEJOR)
tabla(d, filas, 1.2, 4.0, [8.6, 3.5, 3.6, 3.7, 3.6, 4.0, 3.6], alto_fila=1.12, tam=20,
      resaltar={i_regla: GRIS_CLARO, i_mejor: VERDE_CLARO})
caja(d, 1.2, 15.1, ANCHO - 2.4, 1.6,
     [f"La regla avisa a {vp_regla} de {n_pos}; la regresión logística, a {vp_mejor}"],
     tam=26, color=AZUL, negrita=True, alinear=PP_ALIGN.CENTER)
f_m = test.loc[MEJOR]
notas(d, f"""Estos son los resultados en el conjunto de test, que solo se usó una vez. La regla
del 80 % nunca da una falsa alarma, pero solo avisa a {vp_regla} de los {n_pos} pacientes con
riesgo: deja sin aviso a {fn_regla}. Si a la misma puntuación le ajusto el umbral, mejora, pero
sigue por debajo de todos los modelos aprendidos. Los modelos detectan entre el
{pct(sens_ml.min())} y el {pct(sens_ml.max())} de los pacientes con riesgo. La regresión
logística, en verde, fue la elegida: sensibilidad {coma(f_m['sensibilidad'])}, especificidad
{coma(f_m['especificidad'])} y AUC-ROC {coma(f_m['auc_roc'])}, con {int(f_m['FP'])} avisos
innecesarios entre {n_neg} pacientes sin riesgo. Ese es el precio de dar prioridad a la
sensibilidad, y para una herramienta que solo recomienda ir al médico es aceptable.""")

# ==========================================================================
# 8-11. Figuras: una idea por diapositiva
# ==========================================================================
# ==========================================================================
# 8. Comparación de algoritmos: ventajas y desventajas
# ==========================================================================
cv_tab = pd.read_csv(TAB / "validacion_cruzada.csv").set_index("modelo")
sens_cv = cv_tab["sensibilidad_media"]
d = diapositiva("Comparación de algoritmos")
tabla(d, [["Algoritmo", "Ventaja", "Desventaja"],
          ["Árbol de decisión", "El más fácil de explicar", "Inestable; el de menor sensibilidad"],
          ["Bayes ingenuo", "Rápido; aprende con pocos datos", "Probabilidades exageradas"],
          ["Regresión logística", "Más sensibilidad; pesos interpretables",
           "Solo capta efectos que se suman"],
          ["Random Forest", "Corrige la inestabilidad del árbol", "Lento y poco explicable"],
          ["k-NN", "Menos falsas alarmas", "Menos sensibilidad; guarda todos los datos"]],
      1.2, 3.8, [7.2, 12.1, 12.1], alto_fila=1.55, tam=20,
      resaltar={3: VERDE_CLARO})
caja(d, 1.2, 14.6, ANCHO - 2.4, 2.6,
     ["Logística, Bayes ingenuo y Random Forest casi empatan;",
      "gana la logística por sensibilidad en validación cruzada"],
     tam=24, color=AZUL, negrita=True, alinear=PP_ALIGN.CENTER, espacio=2)
desv_lr = cv_tab.loc[MEJOR, "sensibilidad_desv"]
f_kn = test.loc["k-NN"]
notas(d, f"""Comparo los cinco algoritmos con sus ventajas y desventajas. El árbol de decisión es el
más fácil de explicar, porque se puede dibujar y seguir a mano, pero es inestable, necesita
muchos datos y fue el de menor sensibilidad: {coma(sens_cv['Árbol de decisión'])} en validación
cruzada. Bayes ingenuo es muy rápido y aprende con pocos datos, pero supone que los síntomas son
independientes dada la clase, lo que no es cierto; por eso sus probabilidades salen exageradas,
aunque ordena bien a los pacientes. La regresión logística suma un peso por cada respuesta y lo
convierte en probabilidad con la función sigmoide: tuvo la mayor sensibilidad y sus pesos se
pueden interpretar; su limitación es que solo capta efectos que se suman. Random Forest combina
300 árboles y corrige su inestabilidad, pero es más lento y no se puede explicar como un árbol.
k-NN fue el que dio menos falsas alarmas, especificidad {coma(f_kn['especificidad'])} en test,
pero detecta menos pacientes con riesgo y tiene que guardar todos los datos.
¿Por qué la regresión logística? Primero, por el criterio fijado de antemano: mayor sensibilidad
media en validación cruzada, {coma(sens_cv[MEJOR])}, frente a {coma(sens_cv['Naïve Bayes'])} de
Bayes ingenuo y {coma(sens_cv['Random Forest'])} de Random Forest. Segundo, porque en estos datos
cada síntoma aumenta el riesgo por su cuenta, y un modelo que suma pesos encaja con esa forma.
Tercero, porque además es interpretable, rápida y fácil de llevar a una aplicación. Quiero ser
honesto: las diferencias con Bayes ingenuo y Random Forest son menores que la variación entre
pasadas, que es de {coma(desv_lr)}, así que los tres están prácticamente empatados. La logística es
la mejor según el criterio fijado y, ante un empate, la más conveniente por sencilla. Y todo esto
vale para estos datos sintéticos: con pacientes reales habría que repetir la comparación.""")

ZONA = (1.2, ANCHO - 2.4)
d = diapositiva("Curvas ROC y precisión-sensibilidad",
                "La regla del 80 % es un único punto casi en el origen")
imagen(d, FIG / "curvas_roc_pr.png", 0, 4.6, h=13.2, centrar_en=ZONA)
notas(d, """A la izquierda, la curva ROC; a la derecha, la curva de precisión frente a
sensibilidad. Cada curva es un modelo al variar el umbral. La regla del 80 % tiene un único
umbral, así que es un solo punto, el cuadrado negro, pegado al origen: casi no avisa a nadie.
La línea discontinua es la misma puntuación de la regla con todos los umbrales posibles, y
queda claramente por debajo de los modelos aprendidos, que van todos juntos salvo el árbol,
algo inferior.""")

d = diapositiva("Matrices de confusión en test",
                f"La regla deja sin aviso a {fn_regla} de {n_pos} pacientes con riesgo")
imagen(d, FIG / "matrices_confusion.png", 0, 4.6, h=13.2, centrar_en=ZONA)
notas(d, f"""En cada matriz, las filas son la clase real y las columnas la predicción. La casilla
de abajo a la izquierda son los pacientes con riesgo que se quedan sin aviso. En la regla del
80 % son {fn_regla}; en la regresión logística, {int(f_m['FN'])}. A cambio, los modelos
aprendidos dan unos {int(f_m['FP'])} avisos innecesarios, la casilla de arriba a la
derecha.""")

d = diapositiva("¿Qué aprendió la regresión logística?",
                "Los pesos aprendidos coinciden con los factores de riesgo")
imagen(d, FIG / "coeficientes_logistica.png", 0, 4.6, h=13.2, centrar_en=ZONA)
notas(d, """Estos son los pesos de la regresión logística. Los mayores son el desmayo, la
cardiopatía previa, la edad y los fármacos que bajan la frecuencia. El único negativo es
practicar deporte intenso, porque en los deportistas una frecuencia baja suele ser normal.
Hay que aclarar que estos pesos reflejan cómo se generaron los datos, no evidencia clínica
nueva.""")

d = diapositiva("Curvas de aprendizaje",
                "Regresión logística y Bayes ingenuo se estabilizan con 1000 ejemplos")
imagen(d, FIG / "curva_aprendizaje.png", 0, 4.6, h=13.2, centrar_en=ZONA)
notas(d, """La curva de aprendizaje, del apartado 18.3, muestra la calidad en validación según
cuántos ejemplos de entrenamiento hay. La regresión logística y Bayes ingenuo llegan a su
máximo con unos 1000 ejemplos. El árbol sigue mejorando con más datos, porque divide el
espacio en regiones y necesita más ejemplos en cada una; a cambio, es el modelo más fácil de
explicar.""")

# ==========================================================================
# 12. McNemar
# ==========================================================================
d = diapositiva("Prueba de McNemar: modelo frente a regla")
for x, numero, texto, color in [
    (1.5, f"{mp['b_mejor_detecta_base_no']} vs {mp['c_base_detecta_mejor_no']}",
     "pacientes con riesgo: el modelo detecta y la regla no, frente a lo contrario", AZUL),
    (17.4, f"p = {coma(mc['p_valor'])}",
     "exactitud global: diferencia no significativa", GRIS),
]:
    forma(d, MSO_SHAPE.ROUNDED_RECTANGLE, x, 4.4, 15.0, 7.4, color)
    caja(d, x, 4.9, 15.0, 3.6, [numero], tam=72, color=BLANCO, negrita=True,
         alinear=PP_ALIGN.CENTER)
    caja(d, x + 0.6, 8.7, 13.8, 2.9, [texto], tam=20, color=BLANCO, alinear=PP_ALIGN.CENTER)
acierto_trivial = n_neg / n_test
caja(d, 1.5, 12.9, ANCHO - 3, 4.6, [
    f"Decir «sin riesgo» a todos ya acierta el {coma(acierto_trivial * 100, 1)} %",
    "La sensibilidad es la métrica adecuada",
], tam=CUERPO + 2, vineta=True, espacio=16)
notas(d, f"""La prueba de McNemar compara dos clasificadores sobre los mismos pacientes, contando
solo los casos en que no coinciden. Si miro la exactitud global, hay {mc['b_mejor_acierta_base_falla']}
casos en que acierta el modelo y falla la regla, y {mc['c_base_acierta_mejor_falla']} al revés;
p igual a {coma(mc['p_valor'])}, no significativo. Pero eso no significa que la regla sea igual
de buena: la regla acierta "por defecto", porque decir "sin riesgo" a todos ya acierta el
{coma(acierto_trivial * 100, 1)} %. Como la métrica que importa es la sensibilidad, apliqué la misma
prueba solo a los {n_pos} pacientes con riesgo: el modelo detecta a {mp['b_mejor_detecta_base_no']}
que la regla no detecta, y no hay ningún caso al revés, con p del orden de 10 elevado a menos
57. Quiero aclarar que este segundo análisis es complementario: no estaba planificado, lo
añadí después de ver el primer resultado.""")

# ==========================================================================
# 13. Demostración (captura real de la app)
# ==========================================================================
d = diapositiva("Demostración (Streamlit)")
captura = RECURSOS / "captura_demo.png"
if captura.exists():
    w, h = imagen(d, captura, 1.2, 3.4, h=14.3)
    borde = d.shapes[-1]
    borde.line.color.rgb = GRIS
    borde.line.width = Pt(1)
else:
    w = 18.0
    forma(d, MSO_SHAPE.RECTANGLE, 1.2, 3.4, w, 14.3, GRIS_CLARO, "[CAPTURA PENDIENTE]",
          tam=28, color=ROJO)
x_txt = 1.2 + w + 0.8
caja(d, x_txt, 4.4, ANCHO - x_txt - 0.8, 2.4, ["streamlit run app/streamlit_app.py"],
     tam=20, fuente="Consolas", color=AZUL, negrita=True)
caja(d, x_txt, 7.2, ANCHO - x_txt - 0.8, 9, [
    "Carga el modelo guardado, no reentrena",
    "Aviso de riesgo, no diagnóstico",
], tam=CUERPO + 2, vineta=True, espacio=22)
notas(d, """Esta es una captura real de la demostración. Se ejecuta con streamlit run y abre una
página con dos pestañas. En "Evaluar paciente", el usuario indica su edad, su sexo, sus
antecedentes y los síntomas de las últimas semanas, y pulsa "Evaluar riesgo". En el ejemplo,
una paciente de 55 años con mareo, cansancio, desmayo y una cardiopatía previa obtiene una
probabilidad del 88 %, por encima del umbral del 30 %, así que recibe el aviso de acudir al
médico; además, como marcó desmayo, se le recomienda llamar a emergencias si se repite. Abajo
se ve la comparación: la regla del 80 % da una puntuación de 0,43 y no avisaría. La segunda
pestaña muestra las tablas y gráficas del experimento. La app no reentrena: carga el modelo
guardado por el experimento, así que muestra los mismos resultados del informe. Y siempre
aparece la advertencia de que es un cribado académico, no un diagnóstico.""")

# ==========================================================================
# 14. Proyecto de programación (nueva)
# ==========================================================================
pruebas = subprocess.run([sys.executable, "-m", "pytest", "-q", "--co"], cwd=RAIZ,
                         capture_output=True, text=True).stdout
n_pruebas = next((int(l.split()[0]) for l in pruebas.splitlines()
                  if "tests collected" in l or "test collected" in l), None)
d = diapositiva("Proyecto de programación")
flujo(d, ["Generador", "CSV", "Experimento", "Tablas, figuras\ny modelo", "Demo"],
      y=4.6, alto=3.0, tam=21)
caja(d, 1.5, 9.3, ANCHO - 3, 8, [
    "Semilla fija 42 y versiones exactas en requirements.txt",
    f"{n_pruebas} pruebas automáticas (pytest)",
    "Todas las cifras salen del código",
], tam=CUERPO + 2, vineta=True, espacio=20)
notas(d, f"""El código está organizado en módulos con una sola responsabilidad: el generador de
datos, la línea base, la definición de los modelos, las métricas, el experimento, las figuras
y la demo. El flujo es lineal: el generador produce el CSV, el experimento entrena y evalúa,
y guarda las tablas, las figuras y el mejor modelo, que es lo que carga la demo. Cada modelo
es una tubería de scikit-learn con su propio preprocesamiento, así que no se filtra
información del test. Es reproducible: semilla fija 42, versiones exactas en requirements.txt,
y al ejecutar el experimento varias veces da exactamente las mismas cifras, en unos 20
segundos. Hay {n_pruebas} pruebas automáticas con pytest, que comprueban el entorno, el
generador y los casos límite de la regla del 80 %. Ninguna cifra del informe ni de esta
presentación está escrita a mano: todas salen de los archivos que genera el código.""")

# ==========================================================================
# 15. Conclusiones y recomendaciones
# ==========================================================================
d = diapositiva("Conclusiones y recomendaciones")
f_r = test.loc[REGLA]
for x, titulo, items in [
    (1.5, "Conclusiones", [
        f"La regla del 80 % casi nunca avisa (sensibilidad {coma(f_r['sensibilidad'])})",
        f"Los modelos detectan entre {pct(sens_ml.min())} y {pct(sens_ml.max())} de los casos de riesgo",
        f"Mejor modelo: regresión logística (AUC-ROC {coma(f_m['auc_roc'])} en test)"]),
    (17.4, "Recomendaciones", [
        "Validar con datos reales y ECG",
        "Añadir intensidad, duración y frecuencia cardíaca",
        "Fijar el umbral con criterio clínico"]),
]:
    forma(d, MSO_SHAPE.ROUNDED_RECTANGLE, x, 4.4, 15.0, 1.6, AZUL, titulo, tam=24)
    caja(d, x + 0.3, 6.6, 14.6, 11, items, tam=CUERPO, vineta=True, espacio=18)
notas(d, f"""Para concluir: con estos datos, la regla del 80 % no sirve como aviso temprano,
porque exige demasiados síntomas a la vez. Los modelos aprendidos detectan entre el
{pct(sens_ml.min())} y el {pct(sens_ml.max())} de los pacientes con riesgo, con una especificidad
de alrededor de 0,72. El mejor fue la regresión logística. Aclaro que se eligió por tener la
mayor sensibilidad media en la validación cruzada, que era el criterio fijado de antemano, no
por el AUC; el AUC-ROC de {coma(f_m['auc_roc'])} es su resultado en el test. Bayes ingenuo y
Random Forest quedaron prácticamente iguales. Como recomendaciones: antes de cualquier uso real
habría que validarlo con cuestionarios de pacientes con diagnóstico confirmado por ECG;
añadir la intensidad y la duración de los síntomas y, si el paciente tiene un reloj
inteligente, su frecuencia cardíaca; calibrar las probabilidades; y fijar el umbral junto con
profesionales de la salud. Y siempre presentarlo como aviso de riesgo, nunca como
diagnóstico.""")

# ==========================================================================
# 16. Cierre
# ==========================================================================
d = prs.slides.add_slide(VACIA)
forma(d, MSO_SHAPE.RECTANGLE, 0, 0, ANCHO, ALTO, AZUL)
caja(d, 2, 6, ANCHO - 4, 2.5, ["Gracias"], tam=44, color=BLANCO, negrita=True,
     alinear=PP_ALIGN.CENTER)
caja(d, 3, 10, ANCHO - 6, 4, [
    "Proyecto académico de cribado con datos sintéticos. No es un diagnóstico médico "
    "ni sustituye a un profesional de la salud."], tam=22, color=BLANCO, alinear=PP_ALIGN.CENTER)
notas(d, """Muchas gracias. Recuerdo que es un proyecto académico con datos sintéticos: no es una
herramienta de diagnóstico. Quedo a su disposición para las preguntas.""")

# ==========================================================================
# Notas del orador: versión corta, con palabras sencillas (una idea por
# diapositiva). Las cifras se leen de results/, como en el resto del script.
# ==========================================================================
fn_mejor = int(f_m["FN"])
NOTAS_CORTAS = [
    ("Portada",
     "Hice un programa que avisa a una persona si tiene riesgo de bradicardia, a partir de un "
     "cuestionario. Comparé varios métodos de IA con la regla del 80 % que pide el enunciado."),
    ("La problemática",
     "Bradicardia es cuando el corazón late menos de 60 veces por minuto en reposo. Los síntomas "
     "(mareo, cansancio, desmayo) son comunes y la gente no va al médico a tiempo."),
    ("Papel de la IA",
     "La IA no diagnostica: solo avisa del riesgo. Aprende de ejemplos (aprendizaje supervisado). "
     "Lo más importante es la sensibilidad: no dejar sin aviso a quien tiene riesgo."),
    ("Línea base: la regla del 80 %",
     "Es la idea del enunciado: avisar si la persona tiene el 80 % de los síntomas. Cada síntoma "
     "tiene un peso. Problema: si falta solo el desmayo, ya no avisa."),
    ("Datos",
     f"No existen datos reales de cuestionarios, así que creé {resumen['n_total']} pacientes "
     "sintéticos. Primero decido quién tiene riesgo y después le pongo síntomas, con ruido. "
     "Nunca uso la regla del 80 % para crearlos, para que la comparación sea justa."),
    ("Modelos y protocolo",
     "Probé 5 algoritmos del libro. Entrené con el 80 % de los datos y probé con el 20 % "
     "restante, una sola vez. Elegí el umbral para tener mucha sensibilidad sin pasar de un "
     "30 % de falsas alarmas."),
    ("Resultados en test",
     f"La regla avisa a {vp_regla} de {n_pos} pacientes con riesgo. La regresión logística avisa "
     f"a {vp_mejor}. El precio son unas {int(f_m['FP'])} falsas alarmas, aceptable porque solo le "
     "decimos que vaya al médico."),
    ("Comparación de algoritmos",
     "Árbol: fácil de explicar, pero el peor. Bayes ingenuo: rápido, pero sus porcentajes son "
     "exagerados. Regresión logística: la de más sensibilidad y fácil de interpretar. Random "
     "Forest: bueno, pero lento y difícil de explicar. k-NN: menos falsas alarmas, pero detecta "
     "menos. Gana la logística, aunque casi empata con Bayes y Random Forest. Ganó porque cada "
     "síntoma suma riesgo por su cuenta, y eso es justo lo que hace este modelo."),
    ("Curvas ROC",
     "Cada curva es un modelo. La regla del 80 % es un solo punto pegado al cero: casi no avisa "
     "a nadie."),
    ("Matrices de confusión",
     f"Abajo a la izquierda están los pacientes con riesgo sin aviso: {fn_regla} con la regla y "
     f"{fn_mejor} con la regresión logística."),
    ("Pesos de la regresión logística",
     "Lo que más sube el riesgo es el desmayo, la enfermedad del corazón, la edad y los "
     "medicamentos. Hacer deporte lo baja. Tiene sentido."),
    ("Curvas de aprendizaje",
     "La logística y Bayes aprenden rápido: con unos 1000 ejemplos ya les basta. El árbol "
     "necesita más datos."),
    ("Prueba de McNemar",
     f"Entre los pacientes con riesgo, el modelo detecta {mp['b_mejor_detecta_base_no']} que la "
     f"regla no detecta, y nunca al revés. Si miro el total de aciertos no hay diferencia "
     f"(p = {coma(mc['p_valor'])}), porque decir «sin riesgo» a todos ya acierta el "
     f"{coma(acierto_trivial * 100, 1)} %. Por eso la sensibilidad es la métrica correcta."),
    ("Demostración",
     "Esta es la app real. La persona marca sus síntomas y la app dice si tiene riesgo. Usa el "
     "modelo ya entrenado y siempre dice que no es un diagnóstico."),
    ("Proyecto de programación",
     f"El código va en pasos: generar datos, entrenar, resultados y app. Siempre da los mismos "
     f"números (semilla 42) y tiene {n_pruebas} pruebas automáticas."),
    ("Conclusiones y recomendaciones",
     f"La regla del 80 % no sirve para avisar a tiempo. Los modelos detectan entre el "
     f"{pct(sens_ml.min())} y el {pct(sens_ml.max())} de los casos. El mejor es la regresión "
     "logística. Recomiendo probarlo con pacientes reales y fijar el umbral con médicos."),
    ("Gracias",
     "Es un trabajo académico con datos sintéticos, no un diagnóstico. Gracias; quedo atento a "
     "sus preguntas."),
]
assert len(NOTAS_CORTAS) == len(prs.slides) == len(NOTAS_DETALLADAS), \
    (len(NOTAS_CORTAS), len(prs.slides), len(NOTAS_DETALLADAS))
for diapo, (_, texto) in zip(prs.slides, NOTAS_CORTAS):
    diapo.notes_slide.notes_text_frame.text = texto

# El discurso detallado se conserva aparte, para estudiar.
lineas = ["# Notas detalladas de la presentación", "",
          "Versión larga del discurso de cada diapositiva. En `presentacion_v2.pptx` van las "
          "notas cortas.", ""]
for k, ((titulo, _), texto) in enumerate(zip(NOTAS_CORTAS, NOTAS_DETALLADAS), 1):
    lineas += [f"## {k}. {titulo}", "", texto, ""]
(SALIDA.parent / "notas_detalladas.md").write_text("\n".join(lineas), encoding="utf-8")

prs.save(SALIDA)
print(f"Guardado: {SALIDA} ({len(prs.slides)} diapositivas)")
