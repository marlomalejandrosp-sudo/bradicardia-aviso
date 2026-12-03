"""Experimento principal: compara la regla del 80 % con los clasificadores.

Protocolo (Russell y Norvig, §18.3: conjunto de entrenamiento y de test,
validación cruzada de K pasadas, y no "espiar" el conjunto de test):

    1. Partición estratificada 80 % entrenamiento / 20 % test (semilla fija).
    2. En entrenamiento, para cada modelo:
       a. ajuste de hiperparámetros con validación cruzada estratificada de
          5 pasadas (métrica: área bajo la curva ROC);
       b. probabilidades fuera de pasada (cross_val_predict) para elegir el
          umbral de decisión: la mayor sensibilidad con especificidad >= 0.70;
       c. métricas por pasada con ese umbral (media ± desviación).
    3. Selección del mejor modelo SOLO con los resultados de validación
       cruzada: mayor sensibilidad media y, en caso de empate, mayor AUC.
    4. Evaluación final, una sola vez, de todos los modelos sobre el test.
    5. Prueba de McNemar (exacta) entre el mejor modelo y la línea base.

Uso:
    python -m src.experimento
"""

from __future__ import annotations

import json

import joblib
import numpy as np
import pandas as pd
from scipy.stats import binomtest
from sklearn.base import clone
from sklearn.model_selection import (GridSearchCV, StratifiedKFold, cross_val_predict,
                                     train_test_split)

from src import figuras, linea_base, metricas
from src.config import DIR_DATOS, DIR_MODELOS, DIR_RESULTADOS, DIR_TABLAS, SEMILLA
from src.generar_datos import generar
from src.modelos import ENTRADAS, SALIDA, definir_modelos

RUTA_DATOS = DIR_DATOS / "pacientes_sinteticos.csv"
METRICAS_TABLA = ["sensibilidad", "especificidad", "precision", "f1", "exactitud", "auc_roc", "auc_pr"]

NOMBRE_BASE = "Regla 80 % (ponderada)"
NOMBRE_BASE_SIMPLE = "Regla 80 % (sin pesos)"
NOMBRE_BASE_AJUSTADA = "Puntuación ponderada (umbral ajustado)"


def cargar_datos() -> pd.DataFrame:
    if not RUTA_DATOS.exists():
        generar().to_csv(RUTA_DATOS, index=False, encoding="utf-8")
    return pd.read_csv(RUTA_DATOS)


def _metricas_por_pasada(y, score, umbral, pasadas) -> pd.DataFrame:
    filas = []
    for _, idx_val in pasadas:
        yv, sv = y[idx_val], score[idx_val]
        filas.append(metricas.calcular(yv, (sv >= umbral).astype(int), sv))
    return pd.DataFrame(filas)


def evaluar(df: pd.DataFrame, semilla: int = SEMILLA, verbose: bool = True) -> dict:
    """Pasos 1-4 del protocolo sobre `df` (sin guardar nada). Lo usan
    ejecutar() y el análisis de sensibilidad (src/sensibilidad.py)."""
    X, y = df[ENTRADAS], df[SALIDA].to_numpy()
    X_ent, X_test, y_ent, y_test = train_test_split(
        X, y, test_size=0.20, stratify=y, random_state=semilla)
    X_ent, X_test = X_ent.reset_index(drop=True), X_test.reset_index(drop=True)

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=semilla)
    pasadas = list(cv.split(X_ent, y_ent))

    resultados = {}  # nombre -> datos del modelo

    # --- Líneas base (sin entrenamiento) --------------------------------------
    for nombre, ponderada in [(NOMBRE_BASE, True), (NOMBRE_BASE_SIMPLE, False)]:
        s_ent = linea_base.puntuacion(X_ent, ponderada)
        resultados[nombre] = {
            "tipo": "linea_base", "umbral": linea_base.UMBRAL, "hiperparametros": {},
            "score_ent": s_ent, "score_test": linea_base.puntuacion(X_test, ponderada),
        }
    # Misma puntuación ponderada, pero con el umbral elegido por el criterio
    # del experimento: separa el efecto de la puntuación del efecto del 80 %.
    s_ent = linea_base.puntuacion(X_ent, True)
    resultados[NOMBRE_BASE_AJUSTADA] = {
        "tipo": "linea_base", "umbral": metricas.elegir_umbral(y_ent, s_ent),
        "hiperparametros": {}, "score_ent": s_ent,
        "score_test": linea_base.puntuacion(X_test, True),
    }

    # --- Modelos de aprendizaje ---------------------------------------------
    for nombre, (pipeline, rejilla) in definir_modelos(semilla).items():
        if verbose:
            print(f"Entrenando: {nombre} ...", flush=True)
        busqueda = GridSearchCV(pipeline, rejilla, scoring="roc_auc", cv=cv, n_jobs=-1)
        busqueda.fit(X_ent, y_ent)
        oof = cross_val_predict(clone(busqueda.best_estimator_), X_ent, y_ent,
                                cv=cv, method="predict_proba", n_jobs=-1)[:, 1]
        resultados[nombre] = {
            "tipo": "aprendizaje",
            "modelo": busqueda.best_estimator_,
            "hiperparametros": {k.replace("clf__", ""): v for k, v in busqueda.best_params_.items()},
            "umbral": metricas.elegir_umbral(y_ent, oof),
            "score_ent": oof,
            "score_test": busqueda.best_estimator_.predict_proba(X_test)[:, 1],
        }

    # --- Validación cruzada: métricas por pasada ------------------------------
    filas_cv = []
    for nombre, r in resultados.items():
        por_pasada = _metricas_por_pasada(y_ent, r["score_ent"], r["umbral"], pasadas)
        r["cv"] = por_pasada
        fila = {"modelo": nombre}
        for m in METRICAS_TABLA:
            fila[f"{m}_media"] = por_pasada[m].mean()
            fila[f"{m}_desv"] = por_pasada[m].std(ddof=1)
        filas_cv.append(fila)
    tabla_cv = pd.DataFrame(filas_cv)

    # --- Selección del mejor modelo (solo con validación cruzada) -------------
    candidatos = tabla_cv[tabla_cv["modelo"].map(lambda n: resultados[n]["tipo"] == "aprendizaje")]
    mejor = candidatos.sort_values(["sensibilidad_media", "auc_roc_media"], ascending=False).iloc[0]["modelo"]

    # --- Evaluación final en el conjunto de test ------------------------------
    filas_test = []
    for nombre, r in resultados.items():
        r["pred_test"] = (r["score_test"] >= r["umbral"]).astype(int)
        m = metricas.calcular(y_test, r["pred_test"], r["score_test"])
        filas_test.append({"modelo": nombre, "umbral": r["umbral"], **m})
    tabla_test = pd.DataFrame(filas_test)
    return {"resultados": resultados, "tabla_cv": tabla_cv, "tabla_test": tabla_test,
            "mejor": mejor, "X_ent": X_ent, "y_ent": y_ent, "y_test": y_test, "cv": cv,
            "n_ent": len(y_ent), "n_test": len(y_test), "prevalencia": float(y.mean())}


def ejecutar() -> dict:
    df = cargar_datos()
    ev = evaluar(df)
    resultados, tabla_cv, tabla_test, mejor = (ev["resultados"], ev["tabla_cv"],
                                               ev["tabla_test"], ev["mejor"])
    X_ent, y_ent, y_test, cv = ev["X_ent"], ev["y_ent"], ev["y_test"], ev["cv"]
    y = df[SALIDA].to_numpy()

    # --- McNemar: mejor modelo frente a la regla del 80 % ---------------------
    acierto_mejor = resultados[mejor]["pred_test"] == y_test
    acierto_base = resultados[NOMBRE_BASE]["pred_test"] == y_test
    b = int(np.sum(acierto_mejor & ~acierto_base))
    c = int(np.sum(~acierto_mejor & acierto_base))
    p_mcnemar = binomtest(min(b, c), b + c, 0.5).pvalue if b + c else 1.0
    # Complementaria: misma prueba solo sobre los pacientes con riesgo real
    # (compara la sensibilidad, que es la métrica prioritaria).
    pos = y_test == 1
    b_pos = int(np.sum(acierto_mejor[pos] & ~acierto_base[pos]))
    c_pos = int(np.sum(~acierto_mejor[pos] & acierto_base[pos]))
    p_mcnemar_pos = binomtest(min(b_pos, c_pos), b_pos + c_pos, 0.5).pvalue if b_pos + c_pos else 1.0

    # --- Guardar tablas, figuras y modelo -------------------------------------
    tabla_cv.to_csv(DIR_TABLAS / "validacion_cruzada.csv", index=False, float_format="%.6f")
    tabla_test.to_csv(DIR_TABLAS / "test.csv", index=False, float_format="%.6f")
    pd.DataFrame([{"modelo": n, "umbral": r["umbral"], **r["hiperparametros"]}
                  for n, r in resultados.items()]).to_csv(
        DIR_TABLAS / "hiperparametros_umbrales.csv", index=False, float_format="%.6f")
    _tabla_markdown(tabla_cv, tabla_test)

    figuras.generar_todas(resultados, y_test, X_ent, y_ent, cv, mejor)

    r_mejor = resultados[mejor]
    joblib.dump({
        "nombre": mejor,
        "modelo": r_mejor["modelo"],
        "umbral": r_mejor["umbral"],
        "entradas": ENTRADAS,
        "hiperparametros": r_mejor["hiperparametros"],
        "metricas_test": tabla_test.set_index("modelo").loc[mejor].to_dict(),
        "semilla": SEMILLA,
    }, DIR_MODELOS / "mejor_modelo.joblib")

    resumen = {
        "n_total": int(len(df)), "n_entrenamiento": int(len(y_ent)), "n_test": int(len(y_test)),
        "prevalencia_total": float(y.mean()),
        "mejor_modelo": mejor,
        "criterio_seleccion": "mayor sensibilidad media en validación cruzada "
                              f"(umbral con especificidad >= {metricas.ESPECIFICIDAD_MINIMA}); "
                              "desempate por AUC-ROC",
        "mcnemar_mejor_vs_regla80": {"b_mejor_acierta_base_falla": b,
                                     "c_base_acierta_mejor_falla": c, "p_valor": p_mcnemar},
        "mcnemar_solo_positivos": {"n_positivos_test": int(pos.sum()),
                                   "b_mejor_detecta_base_no": b_pos,
                                   "c_base_detecta_mejor_no": c_pos, "p_valor": p_mcnemar_pos},
    }
    (DIR_RESULTADOS / "resumen.json").write_text(
        json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"resumen": resumen, "tabla_cv": tabla_cv, "tabla_test": tabla_test,
            "resultados": resultados}


def _tabla_markdown(tabla_cv: pd.DataFrame, tabla_test: pd.DataFrame) -> None:
    lineas = ["## Validación cruzada (5 pasadas, media ± desviación)", "",
              "| Modelo | Sensibilidad | Especificidad | Precisión | F1 | AUC-ROC |",
              "|---|---|---|---|---|---|"]
    for _, f in tabla_cv.iterrows():
        celdas = [f"{f[m + '_media']:.3f} ± {f[m + '_desv']:.3f}"
                  for m in ["sensibilidad", "especificidad", "precision", "f1", "auc_roc"]]
        lineas.append(f"| {f['modelo']} | " + " | ".join(celdas) + " |")
    lineas += ["", "## Conjunto de test", "",
               "| Modelo | Umbral | Sensibilidad | Especificidad | Precisión | F1 | AUC-ROC | FP | FN |",
               "|---|---|---|---|---|---|---|---|---|"]
    for _, f in tabla_test.iterrows():
        lineas.append(
            f"| {f['modelo']} | {f['umbral']:.3f} | {f['sensibilidad']:.3f} | {f['especificidad']:.3f} | "
            f"{f['precision']:.3f} | {f['f1']:.3f} | {f['auc_roc']:.3f} | {f['FP']} | {f['FN']} |")
    (DIR_TABLAS / "resumen_tablas.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")


def main() -> None:
    salida = ejecutar()
    pd.set_option("display.width", 200)
    print("\n=== Validación cruzada (medias) ===")
    cols = [f"{m}_media" for m in METRICAS_TABLA]
    print(salida["tabla_cv"].set_index("modelo")[cols].round(3).to_string())
    print("\n=== Conjunto de test ===")
    print(salida["tabla_test"].set_index("modelo")[["umbral", *METRICAS_TABLA, "FP", "FN"]]
          .round(3).to_string())
    print("\n=== Resumen ===")
    print(json.dumps(salida["resumen"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
