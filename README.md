# Bradicardia: aviso temprano de riesgo a partir de síntomas

Agente de cribado que, a partir de un cuestionario de síntomas, estima el riesgo de bradicardia y recomienda acudir al médico. El proyecto compara clasificadores supervisados con una regla fija de umbral del 80 %.

## Autoría y contexto

- **Autor:** Marlom Alejandro Sánchez Pilotos
- **Asignatura:** Introducción a la Inteligencia Artificial
- **Carrera:** Ingeniería Informática
- **Universidad:** Universidad de Pinar del Río
- **Curso:** 2026–2027
- **Tipo de trabajo:** Proyecto de Curso (evaluación individual)

## Propósito

Este repositorio es el Proyecto de Curso de la asignatura. Siguiendo el método experimental que pide la asignatura, plantea una problemática, genera los datos, compara varios algoritmos de aprendizaje de máquina y evalúa cuál funciona mejor.

La problemática es el aviso temprano de riesgo de bradicardia, una frecuencia cardíaca en reposo inferior a 60 lpm en el adulto. Sus síntomas (mareo, fatiga, falta de aliento) a menudo no se asocian a un problema cardíaco, lo que retrasa la consulta. El papel de la IA es aprender, mediante clasificación supervisada, una hipótesis *h* que estime a partir del cuestionario la probabilidad de riesgo. Esa hipótesis se compara con la regla de umbral que propone el enunciado.

## Advertencia

Este es un proyecto **académico de cribado**. **No es un diagnóstico médico ni sustituye a un profesional de la salud.** Los datos son **sintéticos** y los resultados **no equivalen a rendimiento clínico real**.

## Origen de los datos

Los datos son **sintéticos**: los genera un algoritmo propio (`src/generar_datos.py`) con semilla 42. Ningún dato corresponde a una persona real.

- **Tamaño y formato:** 5000 pacientes y 16 columnas, en CSV UTF-8 (`data/pacientes_sinteticos.csv`).
- **Columnas:** identificador, edad, sexo, 6 antecedentes, 6 síntomas y la etiqueta `riesgo_bradicardia`. El detalle está en `data/diccionario_datos.md`.
- **Prevalencia de riesgo:** 20,5 %.
- **Cómo se genera:** primero la etiqueta y después la edad, los antecedentes y los síntomas, con solapamiento entre clases: pacientes sin riesgo con síntomas por otra causa, pacientes con riesgo asintomáticos y un 3 % de errores de respuesta. **Nunca se etiqueta con la regla del 80 %.**
- **Fuentes:** la lista de síntomas y factores de riesgo procede de Mayo Clinic (2026). Las probabilidades son supuestos del autor, así que los resultados **no equivalen a rendimiento clínico**.
- **Bases descartadas:** las bases públicas consultadas (UCI Arrhythmia, PhysioNet) contienen ECG, no cuestionarios de síntomas. Ver `docs/fuentes_verificadas.md`.

## Estructura del repositorio

```
bradicardia-aviso/
├── README.md
├── requirements.txt
├── data/            # dataset generado y diccionario de datos
├── src/             # generador de datos, entrenamiento, evaluación, utilidades
├── notebooks/       # experimento.ipynb
├── models/          # mejor modelo guardado (joblib)
├── results/         # tablas/ y figuras/ del experimento
├── app/             # streamlit_app.py (demo)
├── informe/         # informe (.docx y .pdf)
├── presentacion/    # presentación (.pptx)
├── docs/            # notas de trabajo
└── tests/           # pruebas básicas
```

## Requisitos e instalación

- Python 3.12 (probado con 3.12.10 en Windows 11).

```powershell
cd bradicardia-aviso
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Cómo reproducir el experimento

Se usa la semilla fija `SEMILLA = 42` (`src/config.py`). Con el entorno activado, desde la raíz:

```powershell
python -m src.generar_datos      # crea data/pacientes_sinteticos.csv
python -m pytest                 # 7 pruebas
python -m src.experimento        # entrena y evalúa (unos 20 s)
```

El experimento escribe:

- `results/tablas/`: `validacion_cruzada.csv`, `test.csv`, `hiperparametros_umbrales.csv` y `resumen_tablas.md`.
- `results/figuras/`: 7 gráficas PNG.
- `results/resumen.json`.
- `models/mejor_modelo.joblib`.

El cuaderno `notebooks/experimento.ipynb` recorre los mismos pasos con explicaciones.

Para regenerar los documentos:

```powershell
python informe/construir_informe.py --pdf                           # informe_v2.docx e informe_v2.pdf (PDF con Edge)
python presentacion/construir_presentacion.py                       # presentacion_v2.pptx
python presentacion/vista_previa.py presentacion/presentacion_v2.pptx   # vista previa aproximada (PNG y PDF)
python -m src.sensibilidad                                          # opcional: análisis de sensibilidad
```

## Cómo usar la demo

```powershell
streamlit run app/streamlit_app.py
```

Se abre en http://localhost:8501. Antes hay que haber ejecutado `python -m src.experimento`.

- **Evaluar paciente:** se responden la edad, el sexo, los antecedentes y los síntomas de las últimas semanas. La app muestra la probabilidad estimada, el umbral y un aviso de **riesgo elevado** o **bajo**. Si se marca desmayo o dolor torácico, recomienda llamar a emergencias. Muestra también la puntuación de la regla del 80 % para comparar.
- **Resultados del experimento:** muestra las tablas y las gráficas.

La app **no reentrena**: carga el modelo guardado.

## Resultados principales

Conjunto de test: 1000 pacientes, de los cuales 205 tienen riesgo. El umbral de cada modelo da la máxima sensibilidad con especificidad ≥ 0,70 y se elige en validación cruzada.

| Modelo | Sensibilidad | Especificidad | Precisión | AUC-ROC | Avisos falsos | Sin aviso |
|---|---|---|---|---|---|---|
| Regla 80 % (línea base) | 0,015 | 1,000 | 1,000 | 0,781 | 0 | 202 |
| Árbol de decisión | 0,859 | 0,721 | 0,442 | 0,866 | 222 | 29 |
| Naïve Bayes | 0,932 | 0,716 | 0,458 | 0,917 | 226 | 14 |
| **Regresión logística** (mejor) | **0,937** | 0,722 | 0,465 | **0,920** | 221 | **13** |
| Random Forest | 0,927 | 0,719 | 0,460 | 0,908 | 223 | 15 |
| k-NN | 0,898 | 0,764 | 0,495 | 0,911 | 188 | 21 |

**Conclusión:** la regla del 80 % casi nunca avisa (3 de 205 pacientes con riesgo). Los clasificadores aprendidos detectan entre el 86 % y el 94 %, a cambio de unos 220 avisos innecesarios entre 795 pacientes sin riesgo.

- **Mejor modelo:** la regresión logística, elegida por la mayor sensibilidad en validación cruzada.
- **Prueba de McNemar sobre los pacientes con riesgo:** el modelo detecta 189 que la regla no detecta y la regla no detecta ninguno que el modelo no detecte (p ≈ 2,5·10⁻⁵⁷).
- **Prueba de McNemar sobre la exactitud global:** la diferencia no es significativa (p = 0,126), porque decir «sin riesgo» a todos ya acierta el 79,5 %.

Detalles en `informe/informe_v2.pdf`. El análisis de sensibilidad (5 semillas y dos niveles de pacientes asintomáticos) está en `results/sensibilidad/`.

## Referencias

- Russell, S. J. y Norvig, P. (2004). *Inteligencia Artificial. Un Enfoque Moderno* (2.ª ed.). Pearson Educación, Madrid. ISBN 978-84-205-4003-0.
- Mayo Clinic Staff (2026). *Bradycardia: Symptoms and causes*. https://www.mayoclinic.org/diseases-conditions/bradycardia/symptoms-causes/syc-20355474 (consultada el 02-12-2026).
- UCI Machine Learning Repository. *Arrhythmia*. DOI: 10.24432/C5BS32.
- Zheng, J., Guo, H. y Chu, H. (2022). *A large scale 12-lead electrocardiogram database for arrhythmia study* (v1.0.0). PhysioNet. https://doi.org/10.13026/wgex-er52

## Licencia y uso

Trabajo académico realizado para la asignatura Introducción a la Inteligencia Artificial de la Universidad de Pinar del Río. Uso educativo.
