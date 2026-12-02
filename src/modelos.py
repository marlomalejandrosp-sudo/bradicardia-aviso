"""Definición de los modelos comparados y de sus rejillas de hiperparámetros.

Correspondencia con el libro de texto (Russell y Norvig, 2.ª ed. en español):
    * Árbol de decisión: §18.3. Se usa el criterio de entropía, es decir, la
      elección de atributos por ganancia de información.
    * Naïve Bayes: §20.2, "Modelos de Bayes simples". Atributos booleanos
      (BernoulliNB); la edad se discretiza en intervalos para que también sea
      booleana.
    * Regresión logística: §20.5, perceptrón sigmoide entrenado por máxima
      verosimilitud (ec. 20.13).
    * Random Forest (§18.4, conjuntos de hipótesis) y k-NN (§20.4, vecinos
      más cercanos) son opcionales y sirven de referencia adicional.
"""

from __future__ import annotations

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import BernoulliNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import KBinsDiscretizer, StandardScaler
from sklearn.tree import DecisionTreeClassifier

from src.generar_datos import FACTORES, SINTOMAS

ENTRADAS = ["edad", "sexo"] + FACTORES + SINTOMAS
SALIDA = "riesgo_bradicardia"


def _escalar_edad() -> ColumnTransformer:
    return ColumnTransformer([("edad", StandardScaler(), ["edad"])], remainder="passthrough")


def _discretizar_edad() -> ColumnTransformer:
    return ColumnTransformer(
        [("edad", KBinsDiscretizer(n_bins=4, encode="onehot-dense", strategy="quantile"), ["edad"])],
        remainder="passthrough",
    )


def definir_modelos(semilla: int) -> dict[str, tuple[Pipeline, dict]]:
    """Devuelve {nombre: (pipeline, rejilla de hiperparámetros)}.

    El desbalance de clases se trata con ``class_weight="balanced"`` donde el
    algoritmo lo admite, y en todos los casos con el ajuste posterior del
    umbral de decisión (ver experimento.py).
    """
    return {
        "Árbol de decisión": (
            Pipeline([("clf", DecisionTreeClassifier(
                criterion="entropy", class_weight="balanced", random_state=semilla))]),
            {"clf__max_depth": [3, 4, 5, 6, 8, None], "clf__min_samples_leaf": [1, 5, 20, 50]},
        ),
        "Naïve Bayes": (
            Pipeline([("prep", _discretizar_edad()), ("clf", BernoulliNB())]),
            {"clf__alpha": [0.1, 0.5, 1.0, 2.0]},
        ),
        "Regresión logística": (
            Pipeline([("prep", _escalar_edad()), ("clf", LogisticRegression(
                class_weight="balanced", max_iter=2000, random_state=semilla))]),
            {"clf__C": [0.01, 0.1, 1.0, 10.0]},
        ),
        "Random Forest": (
            Pipeline([("clf", RandomForestClassifier(
                n_estimators=300, class_weight="balanced", random_state=semilla, n_jobs=-1))]),
            {"clf__max_depth": [4, 6, 8, None], "clf__min_samples_leaf": [1, 5, 20]},
        ),
        "k-NN": (
            Pipeline([("prep", _escalar_edad()), ("clf", KNeighborsClassifier())]),
            {"clf__n_neighbors": [5, 15, 31, 51], "clf__weights": ["uniform", "distance"]},
        ),
    }
