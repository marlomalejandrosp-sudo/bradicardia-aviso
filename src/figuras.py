"""Gráficas del experimento (PNG para el informe y la presentación).

Cada modelo tiene siempre el mismo color en todas las figuras. La línea base
se dibuja en gris como referencia.
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.metrics import (ConfusionMatrixDisplay, precision_recall_curve,  # noqa: E402
                             roc_curve)
from sklearn.model_selection import learning_curve  # noqa: E402
from sklearn.tree import plot_tree  # noqa: E402

from src.config import DIR_FIGURAS  # noqa: E402
from src.modelos import ENTRADAS  # noqa: E402

TEXTO = "#0b0b0b"
TEXTO_2 = "#52514e"
REJILLA = "#e4e3df"
GRIS_BASE = "#8a8984"

COLORES = {
    "Árbol de decisión": "#2a78d6",
    "Naïve Bayes": "#eb6834",
    "Regresión logística": "#1baf7a",
    "Random Forest": "#6250d6",
    "k-NN": "#e87ba4",
    "Regla 80 % (ponderada)": GRIS_BASE,
    "Regla 80 % (sin pesos)": "#b5b4ae",
    "Puntuación ponderada (umbral ajustado)": "#52514e",
}

plt.rcParams.update({
    "figure.dpi": 110, "savefig.dpi": 200, "savefig.bbox": "tight",
    "font.size": 10, "axes.edgecolor": TEXTO_2, "axes.labelcolor": TEXTO,
    "xtick.color": TEXTO_2, "ytick.color": TEXTO_2, "axes.grid": True,
    "grid.color": REJILLA, "grid.linewidth": 0.8, "axes.spines.top": False,
    "axes.spines.right": False, "legend.frameon": False, "lines.linewidth": 2,
})

MODELOS_ML = ["Árbol de decisión", "Naïve Bayes", "Regresión logística", "Random Forest", "k-NN"]
BASE = "Regla 80 % (ponderada)"


def _guardar(fig, nombre: str) -> None:
    fig.savefig(DIR_FIGURAS / nombre)
    plt.close(fig)


def curvas_roc_pr(resultados: dict, y_test) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.6))
    for nombre in MODELOS_ML + ["Puntuación ponderada (umbral ajustado)"]:
        s = resultados[nombre]["score_test"]
        fpr, tpr, _ = roc_curve(y_test, s)
        prec, rec, _ = precision_recall_curve(y_test, s)
        estilo = "--" if nombre not in MODELOS_ML else "-"
        etiqueta = "Puntuación ponderada (regla)" if nombre not in MODELOS_ML else nombre
        ax1.plot(fpr, tpr, estilo, color=COLORES[nombre], label=etiqueta)
        ax2.plot(rec, prec, estilo, color=COLORES[nombre], label=etiqueta)
    # Punto de operación de la regla del 80 % (es un único umbral).
    pred = resultados[BASE]["pred_test"]
    sens = pred[y_test == 1].mean()
    fpr_b = pred[y_test == 0].mean()
    prec_b = y_test[pred == 1].mean() if pred.sum() else 0
    ax1.plot(fpr_b, sens, "s", ms=9, color=TEXTO, label="Regla 80 % (punto de operación)")
    ax2.plot(sens, prec_b, "s", ms=9, color=TEXTO, label="Regla 80 % (punto de operación)")
    ax1.plot([0, 1], [0, 1], ":", color=GRIS_BASE, lw=1)
    ax2.axhline(y_test.mean(), ls=":", color=GRIS_BASE, lw=1)
    ax1.set(xlabel="1 − especificidad (tasa de falsos positivos)", ylabel="Sensibilidad",
            title="Curvas ROC (conjunto de test)", xlim=(0, 1), ylim=(0, 1.01))
    ax2.set(xlabel="Sensibilidad (memoria)", ylabel="Precisión",
            title="Curvas precisión-sensibilidad (test)", xlim=(0, 1), ylim=(0, 1.01))
    ax2.legend(loc="lower left", fontsize=8)
    _guardar(fig, "curvas_roc_pr.png")


def matrices_confusion(resultados: dict, y_test) -> None:
    nombres = [BASE] + MODELOS_ML
    fig, ejes = plt.subplots(2, 3, figsize=(11, 7))
    for ax, nombre in zip(ejes.ravel(), nombres):
        ConfusionMatrixDisplay.from_predictions(
            y_test, resultados[nombre]["pred_test"], display_labels=["Sin riesgo", "Riesgo"],
            cmap="Blues", colorbar=False, ax=ax)
        ax.set_title(nombre, fontsize=10)
        ax.set_xlabel("Predicción")
        ax.set_ylabel("Real")
        ax.grid(False)
    fig.suptitle("Matrices de confusión en el conjunto de test", fontsize=12)
    fig.tight_layout()
    _guardar(fig, "matrices_confusion.png")


def barras_metricas(tabla_test: pd.DataFrame) -> None:
    metricas = ["sensibilidad", "especificidad", "precision", "f1"]
    etiquetas = ["Sensibilidad", "Especificidad", "Precisión", "F1"]
    nombres = [BASE] + MODELOS_ML
    t = tabla_test.set_index("modelo").loc[nombres]
    x = np.arange(len(metricas))
    ancho = 0.8 / len(nombres)
    fig, ax = plt.subplots(figsize=(11, 4.6))
    for i, nombre in enumerate(nombres):
        ax.bar(x + i * ancho - 0.4 + ancho / 2, t.loc[nombre, metricas], ancho * 0.92,
               color=COLORES[nombre], label=nombre)
    ax.set_xticks(x, etiquetas)
    ax.set(ylim=(0, 1), ylabel="Valor", title="Métricas en el conjunto de test")
    ax.grid(axis="x", visible=False)
    ax.legend(ncol=3, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.08))
    _guardar(fig, "metricas_test.png")


def validacion_cruzada(resultados: dict) -> None:
    """Dos paneles: vista completa (con las líneas base) y ampliación de los
    modelos aprendidos, que quedan muy juntos."""
    ajustada = "Puntuación ponderada (umbral ajustado)"
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.8),
                                   gridspec_kw={"width_ratios": [1, 1.15]})

    def punto(ax, nombre, etiqueta=None):
        cv = resultados[nombre]["cv"]
        ax.errorbar(1 - cv["especificidad"].mean(), cv["sensibilidad"].mean(),
                    xerr=cv["especificidad"].std(ddof=1), yerr=cv["sensibilidad"].std(ddof=1),
                    fmt="o", ms=8, capsize=3, color=COLORES[nombre], label=etiqueta or nombre)

    for nombre in [BASE, ajustada] + MODELOS_ML:
        punto(ax1, nombre)
    ax1.set(xlabel="1 − especificidad", ylabel="Sensibilidad", xlim=(-0.02, 0.6),
            ylim=(-0.02, 1.02), title="Vista completa")
    ax1.annotate("Regla del 80 %", xy=(0, 0.023), xytext=(0.12, 0.12), fontsize=9,
                 color=TEXTO, arrowprops={"arrowstyle": "->", "color": TEXTO_2})
    ax1.annotate("Modelos aprendidos\n(ampliados a la derecha)", xy=(0.29, 0.9),
                 xytext=(0.3, 0.55), fontsize=9, color=TEXTO,
                 arrowprops={"arrowstyle": "->", "color": TEXTO_2})
    ax1.add_patch(plt.Rectangle((0.22, 0.82), 0.12, 0.14, fill=False, ls="--",
                                ec=TEXTO_2, lw=1))

    for nombre in MODELOS_ML:
        punto(ax2, nombre)
    ax2.set(xlabel="1 − especificidad", xlim=(0.22, 0.34), ylim=(0.82, 0.96),
            title="Ampliación: modelos aprendidos")
    ax2.legend(fontsize=8, loc="lower right")
    h, l = ax1.get_legend_handles_labels()
    fig.legend(h[:2], l[:2], loc="lower center", ncol=2, fontsize=8, bbox_to_anchor=(0.3, -0.04))
    fig.suptitle("Validación cruzada de 5 pasadas (media ± desviación)", fontsize=12)
    fig.tight_layout()
    _guardar(fig, "validacion_cruzada.png")


def curva_aprendizaje(resultados: dict, X_ent, y_ent, cv) -> None:
    """Curva de aprendizaje (Russell y Norvig, §18.3): calidad en validación
    frente al tamaño del conjunto de entrenamiento."""
    fig, ax = plt.subplots(figsize=(7, 4.6))
    for nombre in ["Árbol de decisión", "Naïve Bayes", "Regresión logística"]:
        tam, _, val = learning_curve(resultados[nombre]["modelo"], X_ent, y_ent, cv=cv,
                                     scoring="roc_auc", train_sizes=np.linspace(0.05, 1, 10),
                                     n_jobs=-1)
        m, d = val.mean(axis=1), val.std(axis=1)
        ax.plot(tam, m, "-o", ms=4, color=COLORES[nombre], label=nombre)
        ax.fill_between(tam, m - d, m + d, color=COLORES[nombre], alpha=0.15, lw=0)
    ax.set(xlabel="Ejemplos de entrenamiento", ylabel="AUC-ROC en validación",
           title="Curvas de aprendizaje")
    ax.legend(fontsize=8, loc="lower right")
    _guardar(fig, "curva_aprendizaje.png")


def arbol(resultados: dict) -> None:
    clf = resultados["Árbol de decisión"]["modelo"].named_steps["clf"]
    fig, ax = plt.subplots(figsize=(13, 6.5))
    plot_tree(clf, feature_names=ENTRADAS, class_names=["Sin riesgo", "Riesgo"], max_depth=2,
              filled=True, rounded=True, impurity=False, proportion=True, fontsize=10, ax=ax)
    ax.set_title("Árbol de decisión aprendido (primeros niveles)")
    _guardar(fig, "arbol_decision.png")


def coeficientes_logistica(resultados: dict) -> None:
    pipe = resultados["Regresión logística"]["modelo"]
    coef = pipe.named_steps["clf"].coef_.ravel()
    nombres = [n.split("__")[-1] for n in pipe.named_steps["prep"].get_feature_names_out()]
    s = pd.Series(coef, index=nombres).sort_values()
    fig, ax = plt.subplots(figsize=(7, 5.5))
    ax.barh(s.index, s.values, color=[COLORES["Regresión logística"] if v > 0 else GRIS_BASE
                                       for v in s.values])
    ax.axvline(0, color=TEXTO_2, lw=1)
    ax.set(xlabel="Peso w (escala logit; edad estandarizada)",
           title="Regresión logística: pesos de cada entrada")
    ax.grid(axis="y", visible=False)
    _guardar(fig, "coeficientes_logistica.png")


def generar_todas(resultados: dict, y_test, X_ent, y_ent, cv, mejor: str) -> None:
    import pandas as _pd

    tabla_test = _pd.read_csv(DIR_FIGURAS.parent / "tablas" / "test.csv")
    curvas_roc_pr(resultados, y_test)
    matrices_confusion(resultados, y_test)
    barras_metricas(tabla_test)
    validacion_cruzada(resultados)
    curva_aprendizaje(resultados, X_ent, y_ent, cv)
    arbol(resultados)
    coeficientes_logistica(resultados)
