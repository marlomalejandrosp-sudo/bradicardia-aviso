"""Pruebas del generador de datos y de la línea base."""

import pandas as pd

from src import linea_base
from src.generar_datos import FACTORES, SINTOMAS, generar


def test_reproducible():
    a = generar(500, semilla=1)
    b = generar(500, semilla=1)
    pd.testing.assert_frame_equal(a, b)


def test_forma_y_valores():
    df = generar(2000)
    assert len(df) == 2000
    for col in FACTORES + SINTOMAS + ["sexo", "riesgo_bradicardia"]:
        assert set(df[col].unique()) <= {0, 1}
    assert df["edad"].between(18, 90).all()


def test_prevalencia_aproximada():
    df = generar(5000)
    assert 0.17 < df["riesgo_bradicardia"].mean() < 0.23


def test_clases_solapadas():
    """El problema no debe ser trivial: hay pacientes de la clase 0 con
    síntomas y de la clase 1 sin ellos."""
    df = generar(5000)
    n_sint = df[SINTOMAS].sum(axis=1)
    assert (n_sint[df["riesgo_bradicardia"] == 0] >= 3).any()
    assert (n_sint[df["riesgo_bradicardia"] == 1] == 0).any()


def test_linea_base():
    todos = pd.DataFrame([{s: 1 for s in linea_base.PESOS}])
    ninguno = pd.DataFrame([{s: 0 for s in linea_base.PESOS}])
    assert linea_base.predecir(todos)[0] == 1
    assert linea_base.predecir(ninguno)[0] == 0
    # Sin desmayo (peso 3): S = 11/14 = 0.786 < 0.80, así que no hay aviso.
    sin_desmayo = todos.assign(desmayo=0)
    assert linea_base.predecir(sin_desmayo)[0] == 0
