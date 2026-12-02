"""Línea base: regla de umbral del 80 % de síntomas (agente reactivo simple).

La ficha del problema propone avisar "al superar el 80 % de los síntomas",
pero no define el cálculo. Aquí se fijan dos variantes, decididas ANTES de
ver los resultados:

* Ponderada (principal):
      S = sum(w_i * s_i) / sum(w_i),  aviso si S >= 0.80
  Pesos a priori: 3 para los signos que la fuente (Mayo Clinic) indica como
  motivo de llamar a emergencias (desmayo, dificultad respiratoria, dolor
  torácico), 2 para mareo y confusión, y 1 para el cansancio, que es el más
  inespecífico.
* Sin pesos: proporción de síntomas presentes >= 0.80.

Ninguna de las dos se usa para generar las etiquetas (ver generar_datos.py).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

UMBRAL = 0.80

PESOS = {
    "desmayo": 3,
    "falta_aliento": 3,
    "dolor_toracico": 3,
    "mareo": 2,
    "confusion_memoria": 2,
    "cansancio_esfuerzo": 1,
}


def puntuacion(X: pd.DataFrame, ponderada: bool = True) -> np.ndarray:
    """Puntuación S en [0, 1] de cada paciente."""
    cols = list(PESOS)
    w = np.array([PESOS[c] if ponderada else 1 for c in cols], dtype=float)
    return X[cols].to_numpy(dtype=float) @ w / w.sum()


def predecir(X: pd.DataFrame, ponderada: bool = True, umbral: float = UMBRAL) -> np.ndarray:
    """Aviso (1) si la puntuación alcanza el umbral."""
    return (puntuacion(X, ponderada) >= umbral).astype(int)
