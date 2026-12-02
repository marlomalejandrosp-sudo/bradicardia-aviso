"""Métricas de evaluación y selección del umbral de decisión.

Terminología: "sensibilidad" es lo que el libro de texto (§23.2) llama
"memoria" (recall). Se usa "exactitud" para la proporción de aciertos, que el
libro llama "precisión" en el cap. 18, y se reserva "precisión" para VP/(VP+FP).
"""

from __future__ import annotations

import numpy as np
from sklearn.metrics import average_precision_score, confusion_matrix, roc_auc_score, roc_curve

# Criterio fijado ANTES de ver los resultados: la mayor sensibilidad posible
# manteniendo una especificidad de al menos 0.70.
ESPECIFICIDAD_MINIMA = 0.70


def calcular(y, pred, score=None) -> dict:
    """Métricas de una clasificación binaria (1 = riesgo)."""
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    sens = tp / (tp + fn) if tp + fn else 0.0
    esp = tn / (tn + fp) if tn + fp else 0.0
    prec = tp / (tp + fp) if tp + fp else 0.0
    f1 = 2 * prec * sens / (prec + sens) if prec + sens else 0.0
    m = {
        "sensibilidad": sens,
        "especificidad": esp,
        "precision": prec,
        "f1": f1,
        "exactitud": (tp + tn) / len(y),
        "VP": int(tp), "FP": int(fp), "FN": int(fn), "VN": int(tn),
    }
    if score is not None:
        m["auc_roc"] = roc_auc_score(y, score)
        m["auc_pr"] = average_precision_score(y, score)
    return m


def elegir_umbral(y, score, esp_min: float = ESPECIFICIDAD_MINIMA) -> float:
    """Umbral t (aviso si score >= t) que maximiza la sensibilidad con
    especificidad >= esp_min. En caso de empate, el de mayor especificidad."""
    fpr, tpr, thr = roc_curve(y, score)
    esp = 1 - fpr
    factible = (esp >= esp_min) & np.isfinite(thr)
    if not factible.any():
        return float(np.max(score))
    idx = np.flatnonzero(factible)
    mejor = idx[np.lexsort((-esp[idx], -tpr[idx]))[0]]
    return float(thr[mejor])
