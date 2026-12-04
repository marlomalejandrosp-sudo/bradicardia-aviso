# Lista de comprobación frente a los requisitos

Revisada el 02-12-2026.

| # | Requisito | Estado | Dónde |
|---|---|---|---|
| 1 | Informe en .docx | ✅ índice con campo TOC, listas que reinician en 1 | `informe/informe_v2.docx` |
| 2 | Informe en PDF | ✅ 20 páginas, 7 figuras, índice con páginas, análisis de sensibilidad | `informe/informe_v2.pdf` |
| 3 | Portada | ✅ | Informe, portada |
| 4 | Introducción con el papel de la IA | ✅ | Informe §1 |
| 5 | Modelación (REAS, entorno, formulación, línea base) | ✅ | Informe §2.1 |
| 6 | Recolección de datos y fuentes consideradas y descartadas, con cifras verificadas | ✅ UCI (452 instancias) y PhysioNet (45 152 pacientes); las no verificadas se excluyeron | Informe §2.2, `docs/fuentes_verificadas.md` |
| 7 | Revisión bibliográfica (libro de la asignatura como referencia primaria) | ✅ Russell y Norvig (2004), con secciones | Informe §2.3 |
| 8 | Proyecto de programación descrito con métodos de ingeniería de software | ✅ requisitos, arquitectura, responsabilidades, pruebas | Informe §2.4 |
| 9 | Experimento | ✅ hipótesis, diseño, tablas, figuras, prueba estadística, limitaciones | Informe §2.5 |
| 10 | Conclusiones y recomendaciones | ✅ | Informe §3 |
| 11 | Cómo usar la demo y de dónde vienen los datos | ✅ | Informe, Anexo A; README |
| 12 | Proyecto reproducible: código y generador de datos | ✅ semilla 42; versiones fijadas; resultados idénticos en ejecuciones repetidas | `src/`, `requirements.txt` |
| 13 | Línea base: regla del 80 % definida con precisión | ✅ ponderada y sin pesos | `src/linea_base.py`, Informe §2.1.4 |
| 14 | Árbol de decisión, regresión logística y Naïve Bayes (+ RF y k-NN opcionales) | ✅ los cinco | `src/modelos.py` |
| 15 | Datos sintéticos no etiquetados con la regla, con ruido, solapamiento y desbalance controlado | ✅ | `src/generar_datos.py`, `tests/test_datos.py` |
| 16 | Métricas: sensibilidad prioritaria, especificidad, precisión, F1, FP, matriz de confusión, validación cruzada, test separado, ROC/PR | ✅ | `results/` |
| 17 | Redacción como aviso de riesgo, nunca diagnóstico, con advertencia | ✅ | Informe, demo, README, presentación |
| 18 | Cuaderno Jupyter más scripts | ✅ el cuaderno se ejecuta sin errores | `notebooks/experimento.ipynb` |
| 19 | Demo Streamlit con dos pestañas que carga el joblib sin reentrenar | ✅ probada con dos casos | `app/streamlit_app.py` |
| 20 | Presentación .pptx | ✅ 17 diapositivas (incluye comparación de algoritmos), poco texto, discurso en las notas | `presentacion/presentacion_v2.pptx` |
| 21 | README con 12 secciones en el orden pedido | ✅ | `README.md` |
| 22 | Pruebas automáticas | ✅ 7 de 7 pasan | `tests/` |

## Pendiente del autor

- Revisar `presentacion/presentacion_v2.pptx` en PowerPoint: solo se revisó con una vista previa aproximada (`presentacion/vista_previa.py`) porque la licencia de Office ha caducado.
- Opcional: distribución real de edad y sexo; versión en Flutter.
