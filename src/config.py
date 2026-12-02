"""Configuración común del proyecto: rutas y semilla aleatoria.

Todos los scripts importan desde aquí para que el experimento sea reproducible:
la misma semilla y las mismas rutas en cualquier ejecución.
"""

from pathlib import Path

# Semilla única para el generador de datos, las particiones y los modelos.
SEMILLA = 42

# Rutas del repositorio (relativas a la raíz, sea cual sea el directorio actual).
RAIZ = Path(__file__).resolve().parent.parent
DIR_DATOS = RAIZ / "data"
DIR_MODELOS = RAIZ / "models"
DIR_RESULTADOS = RAIZ / "results"
DIR_FIGURAS = DIR_RESULTADOS / "figuras"
DIR_TABLAS = DIR_RESULTADOS / "tablas"

for _d in (DIR_DATOS, DIR_MODELOS, DIR_FIGURAS, DIR_TABLAS):
    _d.mkdir(parents=True, exist_ok=True)
