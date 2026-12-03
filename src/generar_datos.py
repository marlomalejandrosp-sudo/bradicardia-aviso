"""Generador de datos sintéticos del cuestionario de bradicardia.

Principio de diseño (evita la circularidad):
    1. Primero se fija la ETIQUETA de cada paciente, ``riesgo_bradicardia``
       (1 = bradicardia que requiere valoración médica, 0 = no), con una
       prevalencia supuesta.
    2. Después se generan los factores de riesgo y los síntomas con
       probabilidades condicionadas a la etiqueta: P(síntoma | clase).
    3. La regla del 80 % (línea base) NO interviene en la generación.

Fuente de los síntomas y factores: Mayo Clinic, "Bradycardia: Symptoms and
causes" (actualizada el 24-11-2026), ver docs/fuentes_verificadas.md.
Todas las probabilidades son SUPUESTOS del autor, no estimaciones
epidemiológicas: sirven para construir un problema con solapamiento realista
entre clases, no para describir una población real.

Fuentes de solapamiento y ruido incluidas a propósito:
    * Bradicardia asintomática: la fuente indica que a veces no causa síntomas.
    * Pacientes sin bradicardia con síntomas por otras causas (ansiedad,
      anemia, enfermedad respiratoria...): mareo, cansancio y disnea son
      inespecíficos.
    * Deportistas: frecuencia baja fisiológica, etiqueta 0.
    * Ruido de respuesta: cada respuesta binaria se invierte con probabilidad
      ``PROB_ERROR_RESPUESTA``, que simula errores al llenar el cuestionario.

Uso:
    python -m src.generar_datos              # 5000 pacientes, semilla 42
    python -m src.generar_datos --n 10000 --semilla 7
"""

from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from src.config import DIR_DATOS, SEMILLA

# ---------------------------------------------------------------------------
# Supuestos del generador (documentados en data/diccionario_datos.md)
# ---------------------------------------------------------------------------
N_PACIENTES = 5000
PREVALENCIA = 0.20          # P(riesgo_bradicardia = 1), supuesto
PROB_ERROR_RESPUESTA = 0.03  # probabilidad de invertir una respuesta binaria

SINTOMAS = [
    "mareo",               # mareo o sensación de desvanecimiento
    "cansancio_esfuerzo",  # cansancio intenso, sobre todo con actividad física
    "falta_aliento",       # falta de aliento
    "desmayo",             # desmayo o casi desmayo
    "dolor_toracico",      # dolor en el pecho
    "confusion_memoria",   # confusión o problemas de memoria
]

FACTORES = [
    "farmacos_bradicardizantes",  # sedantes, opioides, ciertos fármacos cardíacos
    "cardiopatia_previa",
    "hipotiroidismo",
    "apnea_sueno",
    "hipertension",
    "deportista",
]

# P(factor = 1 | clase): (clase 0, clase 1)
P_FACTOR = {
    "farmacos_bradicardizantes": (0.10, 0.35),
    "cardiopatia_previa": (0.10, 0.40),
    "hipotiroidismo": (0.05, 0.15),
    "apnea_sueno": (0.08, 0.20),
    "hipertension": (0.30, 0.55),
    "deportista": (0.12, 0.03),
}

# P(síntoma = 1 | subgrupo). Cada clase se divide en dos subgrupos.
P_SINTOMA = {
    #                     clase 0          clase 0              clase 1          clase 1
    #                     sin síntomas     síntomas por otra    asintomática     sintomática
    #                     de otra causa    causa
    "mareo":              (0.10,           0.45,                0.12,            0.65),
    "cansancio_esfuerzo": (0.20,           0.60,                0.22,            0.70),
    "falta_aliento":      (0.08,           0.40,                0.10,            0.45),
    "desmayo":            (0.02,           0.08,                0.03,            0.30),
    "dolor_toracico":     (0.04,           0.20,                0.05,            0.20),
    "confusion_memoria":  (0.04,           0.12,                0.06,            0.30),
}
FRAC_OTRA_CAUSA = 0.25    # fracción de la clase 0 con síntomas por otras causas
FRAC_ASINTOMATICA = 0.20  # fracción de la clase 1 sin síntomas apreciables


def _edad(rng: np.random.Generator, y: np.ndarray) -> np.ndarray:
    """Edad en años (18-90). La clase 1 es en promedio mayor (la edad es un
    factor de riesgo según la fuente), con solapamiento amplio."""
    media = np.where(y == 1, 66.0, 48.0)
    desv = np.where(y == 1, 13.0, 17.0)
    return np.clip(rng.normal(media, desv), 18, 90).round().astype(int)


def _factor_edad(edad: np.ndarray) -> np.ndarray:
    """Multiplicador suave de las probabilidades de síntomas según la edad:
    0.85 a los 18 años y 1.15 a los 90."""
    return 0.85 + 0.30 * (edad - 18) / (90 - 18)


def generar(n: int = N_PACIENTES, semilla: int = SEMILLA,
            frac_asintomatica: float = FRAC_ASINTOMATICA) -> pd.DataFrame:
    """Genera ``n`` pacientes sintéticos. Mismo ``semilla`` => mismos datos.

    ``frac_asintomatica`` (por defecto 0,20) solo se cambia en el análisis de
    sensibilidad (src/sensibilidad.py)."""
    rng = np.random.default_rng(semilla)

    # 1. Etiqueta primero.
    y = (rng.random(n) < PREVALENCIA).astype(int)

    datos: dict[str, np.ndarray] = {}
    datos["edad"] = _edad(rng, y)
    datos["sexo"] = (rng.random(n) < np.where(y == 1, 0.55, 0.48)).astype(int)  # 1 = hombre

    # 2. Factores de riesgo condicionados a la clase.
    for f in FACTORES:
        p0, p1 = P_FACTOR[f]
        datos[f] = (rng.random(n) < np.where(y == 1, p1, p0)).astype(int)

    # 3. Subgrupo dentro de cada clase (fuente de solapamiento).
    otra_causa = (y == 0) & (rng.random(n) < FRAC_OTRA_CAUSA)
    asintomatica = (y == 1) & (rng.random(n) < frac_asintomatica)
    subgrupo = np.select(
        [(y == 0) & ~otra_causa, otra_causa, asintomatica],
        [0, 1, 2],
        default=3,  # clase 1 sintomática
    )

    # 4. Síntomas condicionados al subgrupo y modulados por la edad.
    mult = _factor_edad(datos["edad"])
    for s in SINTOMAS:
        p = np.asarray(P_SINTOMA[s])[subgrupo] * mult
        datos[s] = (rng.random(n) < np.clip(p, 0, 1)).astype(int)

    # 5. Ruido de respuesta en las preguntas binarias del cuestionario.
    for col in FACTORES + SINTOMAS:
        error = rng.random(n) < PROB_ERROR_RESPUESTA
        datos[col] = np.where(error, 1 - datos[col], datos[col])

    df = pd.DataFrame(datos)
    df.insert(0, "id", np.arange(1, n + 1))
    df["riesgo_bradicardia"] = y
    return df


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--n", type=int, default=N_PACIENTES)
    parser.add_argument("--semilla", type=int, default=SEMILLA)
    parser.add_argument("--salida", default=str(DIR_DATOS / "pacientes_sinteticos.csv"))
    args = parser.parse_args()

    df = generar(args.n, args.semilla)
    df.to_csv(args.salida, index=False, encoding="utf-8")

    print(f"Guardado: {args.salida}")
    print(f"Pacientes: {len(df)} | columnas: {df.shape[1]}")
    print("Distribución de la etiqueta:")
    print(df["riesgo_bradicardia"].value_counts().sort_index().to_string())
    print("\nProporción de cada síntoma por clase:")
    print(df.groupby("riesgo_bradicardia")[SINTOMAS].mean().round(3).T.to_string())


if __name__ == "__main__":
    main()
