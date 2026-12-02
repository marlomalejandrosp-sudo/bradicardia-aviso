# Diccionario de datos: `pacientes_sinteticos.csv`

- **Origen:** datos **sintéticos** generados por `src/generar_datos.py` (algoritmo propio). Semilla 42.
- **Tamaño:** 5000 filas (pacientes) y 16 columnas.
- **Formato:** CSV, UTF-8, separador coma, con cabecera.
- **Unidad de observación:** un paciente adulto que responde el cuestionario.

## Variables

| Columna | Tipo | Valores | Descripción |
|---|---|---|---|
| `id` | entero | 1…N | Identificador del registro (no se usa para aprender). |
| `edad` | entero | 18–90 | Edad en años. |
| `sexo` | binaria | 0 = mujer, 1 = hombre | Sexo declarado. |
| `farmacos_bradicardizantes` | binaria | 0/1 | Toma sedantes, opioides o fármacos cardíacos que pueden reducir la frecuencia. |
| `cardiopatia_previa` | binaria | 0/1 | Enfermedad cardíaca o infarto previo. |
| `hipotiroidismo` | binaria | 0/1 | Diagnóstico de hipotiroidismo. |
| `apnea_sueno` | binaria | 0/1 | Apnea obstructiva del sueño. |
| `hipertension` | binaria | 0/1 | Hipertensión arterial. |
| `deportista` | binaria | 0/1 | Practica deporte de forma intensa y regular (frecuencia baja fisiológica). |
| `mareo` | binaria | 0/1 | Mareo o sensación de desvanecimiento. |
| `cansancio_esfuerzo` | binaria | 0/1 | Cansancio intenso, sobre todo con actividad física. |
| `falta_aliento` | binaria | 0/1 | Falta de aliento. |
| `desmayo` | binaria | 0/1 | Desmayo o casi desmayo. |
| `dolor_toracico` | binaria | 0/1 | Dolor en el pecho. |
| `confusion_memoria` | binaria | 0/1 | Confusión o problemas de memoria. |
| `riesgo_bradicardia` | binaria | 0/1 | **Etiqueta (salida).** 1 = bradicardia que requiere valoración médica. |

Los síntomas, factores y causas proceden de Mayo Clinic, "Bradycardia: Symptoms and causes" (actualizada el 24-11-2026). Ver `docs/fuentes_verificadas.md`.

## Supuestos del generador

1. **La etiqueta se genera primero**, con prevalencia del 20 %. Es un supuesto de diseño para controlar el desbalance, no un dato epidemiológico.
2. La **edad** sigue una normal truncada en [18, 90]: media 66 y desviación 13 en la clase 1; media 48 y desviación 17 en la clase 0.
3. Los **factores de riesgo** se generan con P(factor | clase) distinta en cada clase (ver `P_FACTOR` en el código).
4. Los **síntomas** dependen de cuatro subgrupos:
   - Clase 0, sin otra causa (75 %): síntomas poco frecuentes.
   - Clase 0, con síntomas por otra causa (25 %): mareo, cansancio y disnea frecuentes.
   - Clase 1, asintomática (20 %): la fuente indica que la bradicardia a veces no da síntomas.
   - Clase 1, sintomática (80 %).

   Las probabilidades se multiplican por un factor de edad que va de 0,85 a los 18 años a 1,15 a los 90.
5. **Ruido de respuesta:** cada respuesta binaria del cuestionario se invierte con probabilidad 0,03.
6. **La regla del 80 % no interviene en el etiquetado**, para evitar una comparación circular.

## Limitaciones

- Todas las probabilidades son **supuestos del autor**. Los resultados miden el comportamiento de los algoritmos sobre este modelo generativo y **no equivalen a rendimiento clínico real**.
- No hay frecuencia cardíaca, ECG ni historia clínica. La etiqueta representa una condición que, en la realidad, solo se confirma con pruebas médicas.
- Los síntomas son binarios: no se modelan la intensidad, la duración ni la frecuencia.
- Las dependencias entre síntomas solo se inducen a través de la clase, el subgrupo y la edad.
