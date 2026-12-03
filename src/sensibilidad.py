"""Análisis de sensibilidad del experimento (opcional; no modifica los
resultados principales).

Repite el protocolo completo de src/experimento.py (partición, validación
cruzada, umbral con especificidad >= 0,70, selección y test) con:
    - 5 semillas distintas (datos, partición y pasadas cambian a la vez), y
    - 2 niveles de ruido: 20 % (valor del experimento) y 40 % de pacientes
      con riesgo asintomáticos.
y comprueba si se mantienen el orden de los modelos y la conclusión sobre la
regla del 80 %.

Uso:
    python -m src.sensibilidad
Salida: results/sensibilidad/
"""

from __future__ import annotations

import time

import pandas as pd

from src.config import DIR_RESULTADOS
from src.experimento import NOMBRE_BASE, evaluar
from src.generar_datos import generar

SEMILLAS = [1, 2, 3, 4, 5]
NIVELES_ASINTOMATICOS = [0.20, 0.40]
MODELOS_ML = ["Árbol de decisión", "Naïve Bayes", "Regresión logística", "Random Forest", "k-NN"]
DIR_SALIDA = DIR_RESULTADOS / "sensibilidad"


def main() -> None:
    DIR_SALIDA.mkdir(exist_ok=True)
    filas, corridas = [], []
    for frac in NIVELES_ASINTOMATICOS:
        for semilla in SEMILLAS:
            t0 = time.time()
            ev = evaluar(generar(semilla=semilla, frac_asintomatica=frac), semilla, verbose=False)
            cv = ev["tabla_cv"].set_index("modelo")
            te = ev["tabla_test"].set_index("modelo")
            for nombre in [NOMBRE_BASE] + MODELOS_ML:
                filas.append({
                    "frac_asintomatica": frac, "semilla": semilla, "modelo": nombre,
                    "sensibilidad_cv": cv.loc[nombre, "sensibilidad_media"],
                    "auc_cv": cv.loc[nombre, "auc_roc_media"],
                    "sensibilidad_test": te.loc[nombre, "sensibilidad"],
                    "especificidad_test": te.loc[nombre, "especificidad"],
                    "auc_test": te.loc[nombre, "auc_roc"],
                })
            orden = cv.loc[MODELOS_ML].sort_values(["sensibilidad_media", "auc_roc_media"],
                                                   ascending=False).index.tolist()
            sens_regla = te.loc[NOMBRE_BASE, "sensibilidad"]
            corridas.append({
                "frac_asintomatica": frac, "semilla": semilla, "mejor_modelo": ev["mejor"],
                "orden_por_sensibilidad_cv": " > ".join(orden),
                "sens_test_regla80": sens_regla,
                "sens_test_min_modelos": te.loc[MODELOS_ML, "sensibilidad"].min(),
                "todos_superan_regla": bool((te.loc[MODELOS_ML, "sensibilidad"] > sens_regla).all()),
            })
            print(f"asintomáticos={frac:.0%} semilla={semilla}: mejor={ev['mejor']}, "
                  f"regla={sens_regla:.3f} ({time.time() - t0:.0f} s)", flush=True)

    detalle = pd.DataFrame(filas)
    resumen_corridas = pd.DataFrame(corridas)
    detalle.to_csv(DIR_SALIDA / "detalle.csv", index=False, float_format="%.6f")
    resumen_corridas.to_csv(DIR_SALIDA / "corridas.csv", index=False, float_format="%.6f")

    # Media y desviación por nivel de ruido y modelo (sobre las 5 semillas).
    agregado = (detalle.groupby(["frac_asintomatica", "modelo"], sort=False)
                [["sensibilidad_cv", "sensibilidad_test", "especificidad_test", "auc_test"]]
                .agg(["mean", "std"]))
    agregado.to_csv(DIR_SALIDA / "agregado.csv", float_format="%.6f")

    c = lambda v: f"{v:.3f}".replace(".", ",")  # noqa: E731
    lineas = ["# Análisis de sensibilidad", "",
              f"Semillas: {SEMILLAS}. Pacientes con riesgo asintomáticos: "
              f"{', '.join(f'{f:.0%}' for f in NIVELES_ASINTOMATICOS)}.", ""]
    for frac in NIVELES_ASINTOMATICOS:
        lineas += [f"## {frac:.0%} de pacientes con riesgo asintomáticos", "",
                   "| Modelo | Sensibilidad (test) | Especificidad (test) | AUC-ROC (test) |",
                   "|---|---|---|---|"]
        for nombre in [NOMBRE_BASE] + MODELOS_ML:
            a = agregado.loc[(frac, nombre)]
            lineas.append(f"| {nombre} | {c(a[('sensibilidad_test', 'mean')])} ± "
                          f"{c(a[('sensibilidad_test', 'std')])} | "
                          f"{c(a[('especificidad_test', 'mean')])} ± "
                          f"{c(a[('especificidad_test', 'std')])} | "
                          f"{c(a[('auc_test', 'mean')])} ± {c(a[('auc_test', 'std')])} |")
        sub = resumen_corridas[resumen_corridas["frac_asintomatica"] == frac]
        lineas += ["", "Mejor modelo por semilla: " +
                   ", ".join(f"{s}: {m}" for s, m in zip(sub["semilla"], sub["mejor_modelo"])),
                   f"Todos los modelos superan a la regla en sensibilidad en "
                   f"{int(sub['todos_superan_regla'].sum())} de {len(sub)} corridas.", ""]
    (DIR_SALIDA / "resumen.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print("\n".join(lineas))


if __name__ == "__main__":
    main()
