"""Prueba básica del entorno: las bibliotecas se importan y la configuración es válida."""


def test_importaciones():
    import joblib  # noqa: F401
    import matplotlib  # noqa: F401
    import numpy  # noqa: F401
    import pandas  # noqa: F401
    import sklearn  # noqa: F401


def test_config():
    from src import config

    assert config.SEMILLA == 42
    assert config.DIR_DATOS.exists()
    assert config.DIR_FIGURAS.exists()
