# Borrador del informe


---

## Portada

**Aviso temprano de riesgo de bradicardia a partir de un cuestionario de síntomas: comparación de métodos de aprendizaje supervisado**

Proyecto de Curso, Introducción a la Inteligencia Artificial
Ingeniería Informática, Universidad de Pinar del Río
Curso 2026–2027

Autor: Marlom Alejandro Sánchez Pilotos

Pinar del Río, diciembre de 2026

---

## 1. Introducción

La bradicardia es una frecuencia cardíaca más lenta de lo normal. En un adulto en reposo, el corazón late normalmente entre 60 y 100 veces por minuto, y se habla de bradicardia cuando late menos de 60 veces (Mayo Clinic, 2026). Una frecuencia baja no siempre es un problema: es común en adultos jóvenes sanos, en deportistas entrenados y durante el sueño. Sin embargo, cuando el corazón no consigue bombear suficiente sangre oxigenada aparecen síntomas como mareo, cansancio intenso, falta de aliento, dolor en el pecho, confusión o desmayos. En sus formas graves puede provocar insuficiencia cardíaca o un paro cardíaco súbito (Mayo Clinic, 2026).

Estos síntomas son **inespecíficos**: el cansancio o el mareo tienen muchas causas posibles, así que el paciente rara vez los relaciona con un problema del ritmo cardíaco y retrasa la consulta. El banco de problemas de la asignatura plantea un agente que valore los síntomas previos del paciente mediante un cuestionario y, cuando se supere el 80 % de los síntomas, le indique que acuda urgentemente al médico.

**Papel de la IA.** La IA no se usa para diagnosticar, ya que eso requiere un electrocardiograma y una valoración clínica. Su aspecto concreto es el **cribado**: decidir, a partir de las respuestas de un cuestionario, si conviene emitir un **aviso de riesgo**. Se formula como un problema de **aprendizaje supervisado** (Russell y Norvig, 2004, §18.2): aprender una hipótesis *h* que, dado un vector de respuestas **x**, estime si el paciente pertenece a la clase de riesgo. Se compararán varios algoritmos de aprendizaje con la **regla fija del 80 %** que propone el enunciado, que actúa como línea base. La métrica prioritaria es la **sensibilidad**, porque el coste de no avisar a un paciente con riesgo es mayor que el de un falso aviso.

**Objetivos.**
1. Modelar el problema como un agente de cribado y como una tarea de clasificación supervisada.
2. Construir un conjunto de datos sintéticos documentado que no reproduzca la regla del 80 %.
3. Comparar experimentalmente la regla del 80 % con un árbol de decisión, un clasificador de Bayes ingenuo y una regresión logística (más Random Forest y k-NN como referencia).
4. Ofrecer una demostración interactiva del agente.

> **Advertencia.** Este trabajo es un ejercicio académico de cribado con datos sintéticos. No es una herramienta de diagnóstico ni sustituye a un profesional de la salud.

---

## 2. Desarrollo

### 2.1 Modelación del problema

#### 2.1.1 El agente de cribado

Siguiendo el enfoque del agente racional (Russell y Norvig, 2004, cap. 2), el sistema es un agente que percibe su entorno y actúa sobre él. Su descripción **REAS** (§2.3, Fig. 2.5, donde el libro incluye un «sistema de diagnóstico médico») es:

| | Agente de aviso de riesgo de bradicardia |
|---|---|
| **R**endimiento | Sensibilidad (no dejar sin aviso a pacientes con riesgo), especificidad (pocos avisos innecesarios). |
| **E**ntorno | Paciente adulto que responde el cuestionario. |
| **A**ctuadores | Mensaje en pantalla: aviso de acudir al médico, o mensaje de riesgo bajo. |
| **S**ensores | Respuestas del cuestionario: edad, sexo, antecedentes y síntomas. |

Propiedades del entorno (§2.3):
- **Parcialmente observable:** el cuestionario no mide la frecuencia cardíaca y el paciente puede responder con errores.
- **Estocástico:** los mismos síntomas pueden corresponder a pacientes de ambas clases.
- **Episódico:** cada evaluación es independiente de las anteriores.
- **Estático y discreto:** las respuestas son mayoritariamente binarias.
- **De agente individual.**

La regla del 80 % corresponde a un **agente reactivo simple** con una regla condición-acción (§2.4). Los modelos entrenados corresponden a un **agente que aprende** (§2.4, p. 59), cuyo elemento de actuación se obtiene a partir de ejemplos.

#### 2.1.2 Formulación como clasificación supervisada

Sea **x** = (x₁, …, x₁₄) el vector de entradas y *y* ∈ {0, 1} la salida, donde 1 indica riesgo de bradicardia que requiere valoración médica. A partir de un conjunto de entrenamiento E = {(**x**ⱼ, yⱼ)}, se busca una hipótesis *h* que aproxime la función desconocida *f* (§18.2). Los modelos probabilísticos devuelven una estimación de P(y = 1 | **x**), y el aviso se emite si esa probabilidad supera un umbral *t*:

  aviso(**x**) = 1 si P̂(y = 1 | **x**) ≥ t, y 0 en otro caso.

El umbral *t* se elige con los datos de entrenamiento según el criterio de rendimiento (apartado 2.5).

#### 2.1.3 Modelo de datos

Cada paciente es una fila con 14 entradas y una salida (detalle en `data/diccionario_datos.md`):

- **Entrada numérica:** `edad` (18–90 años).
- **Entradas binarias, datos generales y antecedentes:** `sexo`, `farmacos_bradicardizantes`, `cardiopatia_previa`, `hipotiroidismo`, `apnea_sueno`, `hipertension`, `deportista`.
- **Entradas binarias, síntomas:** `mareo`, `cansancio_esfuerzo`, `falta_aliento`, `desmayo`, `dolor_toracico`, `confusion_memoria`.
- **Salida:** `riesgo_bradicardia` ∈ {0, 1}.

Los síntomas y antecedentes son los que recoge Mayo Clinic (2026) como síntomas, causas y factores de riesgo de la bradicardia.

#### 2.1.4 Línea base: la regla del 80 %

El enunciado no precisa qué significa «superar el 80 % de los síntomas», así que se fijaron, antes de ver ningún resultado, dos interpretaciones:

- **Ponderada (principal):** S = Σ wᵢ·sᵢ / Σ wᵢ, con aviso si S ≥ 0,80. Los pesos son:
  - 3 para desmayo, falta de aliento y dolor torácico, que Mayo Clinic señala como motivo de llamar a emergencias;
  - 2 para mareo y confusión;
  - 1 para el cansancio, el síntoma más inespecífico.
- **Sin pesos:** proporción de síntomas presentes ≥ 0,80, es decir, al menos 5 de 6.

Con la versión ponderada, el máximo es Σ wᵢ = 14 y el aviso exige S ≥ 11,2/14. Basta que falte el desmayo (S = 11/14 ≈ 0,786) para que no haya aviso. Como análisis complementario se evalúa también la **misma puntuación ponderada con el umbral ajustado** por el criterio del experimento. Así se separa el efecto de la puntuación del efecto del umbral del 80 %.

### 2.2 Recolección de datos

#### 2.2.1 Procedimiento: generador sintético propio

No se encontró ninguna base de datos pública que relacione las respuestas de un cuestionario de síntomas con un diagnóstico de bradicardia (ver 2.2.3). Por eso los datos se generan con un **algoritmo propio** (`src/generar_datos.py`) con semilla fija (42). La característica principal del diseño es que **la etiqueta se genera antes que los síntomas**:

1. Se sortea la etiqueta de cada paciente con una prevalencia del 20 %. Es un supuesto de diseño para tener un desbalance moderado y controlado, no un dato epidemiológico.
2. Se genera la edad. En la clase 1 es mayor en promedio (normal de media 66 y desviación 13, truncada a 18–90), porque la edad avanzada es un factor de riesgo; en la clase 0, media 48 y desviación 17.
3. Se generan los antecedentes con probabilidades P(antecedente | clase) diferentes en cada clase.
4. Se generan los síntomas con P(síntoma | subgrupo), en cuatro subgrupos que introducen **solapamiento** realista:
   - clase 0 sin otra causa de síntomas;
   - clase 0 con síntomas por otra causa (25 %);
   - clase 1 asintomática (20 %), porque la bradicardia puede no dar síntomas (Mayo Clinic, 2026);
   - clase 1 sintomática.

   Las probabilidades se modulan con la edad mediante un factor de 0,85 a 1,15.
5. Cada respuesta binaria se invierte con probabilidad 0,03 para simular errores al responder.

La regla del 80 % **no interviene** en ningún paso. Si las etiquetas se hubieran generado con la regla, los modelos solo podrían aprender esa misma regla y la comparación sería circular.

#### 2.2.2 Tamaño, formato y limitaciones

- **Tamaño:** 5000 pacientes y 16 columnas (identificador, 14 entradas y la etiqueta).
- **Formato:** CSV en UTF-8 (`data/pacientes_sinteticos.csv`), acompañado del diccionario de datos.
- **Limitaciones:**
  - Todas las probabilidades son supuestos del autor. Los resultados describen cómo se comportan los algoritmos sobre este modelo generativo y **no equivalen a rendimiento clínico**.
  - No hay frecuencia cardíaca ni historia clínica.
  - Los síntomas son binarios, sin intensidad ni duración.
  - Las dependencias entre síntomas solo existen a través de la clase, el subgrupo y la edad.
  - En particular, la independencia condicional que supone Naïve Bayes se cumple **dentro de cada subgrupo**, pero no dentro de cada clase.

#### 2.2.3 Fuentes consideradas y descartadas

Las bases públicas sobre bradicardia y arritmias contienen señales o medidas de **electrocardiograma**, no respuestas a un cuestionario. Además, su etiqueta de bradicardia se define precisamente a partir de la frecuencia cardíaca. Usarlas obligaría a incluir la frecuencia como entrada, y el problema dejaría de ser un cribado por síntomas para convertirse en uno circular.

| Fuente | Contenido | Motivo del descarte |
|---|---|---|
| UCI *Arrhythmia* (DOI 10.24432/C5BS32) | 452 instancias, 279 atributos de ECG (el atributo 15 es la frecuencia cardíaca) más edad, sexo, talla y peso. 16 clases; «bradicardia sinusal» tiene 25 instancias. | Sin síntomas; la clase depende de la frecuencia y del ECG. |
| PhysioNet, base de ECG de 12 derivaciones para el estudio de arritmias (Zheng et al., 2022) | ECG de 12 derivaciones (10 s, 500 Hz) de 45 152 pacientes, etiquetados por médicos; entre los ritmos figura la bradicardia sinusal. | Sin síntomas; etiquetas derivadas del ECG. |

### 2.3 Revisión bibliográfica

La referencia primaria es Russell y Norvig (2004), la 2.ª edición en español que sigue la asignatura.

- **Aprendizaje inductivo (§18.2).** Aprender es buscar, en un espacio de hipótesis, una *h* consistente con los ejemplos que además generalice bien. La navaja de Ockham recomienda preferir la hipótesis más simple de las consistentes.
- **Árboles de decisión (§18.3).** Representan la hipótesis como una secuencia de pruebas sobre los atributos. El algoritmo de aprendizaje elige en cada nodo el atributo de mayor **ganancia de información**, basada en la entropía. Son interpretables, algo deseable en un contexto sanitario. Su principal riesgo es el **sobreajuste**, que se controla limitando la profundidad o con la poda.
- **Evaluación (§18.3).** El libro propone separar un **conjunto de entrenamiento** y un **conjunto de test**, medir la calidad con la **curva de aprendizaje** y usar la **validación cruzada de K pasadas** para elegir hiperparámetros. También advierte que mirar el test para tomar decisiones de diseño («espiar») invalida la medida. Este proyecto sigue exactamente ese protocolo.
- **Conjuntos de hipótesis (§18.4).** Combinar varias hipótesis reduce el error. Random Forest se incluye como representante de esta idea.
- **Regla de Bayes (§13.6) y modelo de Bayes simple (§20.2, p. 818).** La clase es la raíz y los atributos son hojas condicionalmente independientes dada la clase, de ahí que se llame «ingenuo». Así, P(C | x₁, …, xₙ) = α P(C) ∏ᵢ P(xᵢ | C). Con n atributos booleanos tiene 2n + 1 parámetros, que se estiman por máxima verosimilitud sin búsqueda. Se adapta de forma natural a un cuestionario de síntomas sí/no.
- **Perceptrón sigmoide / regresión logística (§20.5).** Una unidad con función de activación sigmoide, g(z) = 1/(1 + e^(−z)), devuelve una probabilidad. Entrenada maximizando el logaritmo de la verosimilitud, L = T log p + (1 − T) log(1 − p) (ec. 20.13), es el modelo que hoy se conoce como **regresión logística**. Sus pesos son interpretables: un peso positivo aumenta el riesgo estimado.
- **Vecinos más cercanos (§20.4).** Clasifican según la clase mayoritaria de los *k* ejemplos más próximos. Requieren estandarizar los atributos.
- **Métricas.** El libro define la **precisión** y la **memoria** (recall), y menciona la curva ROC, en el contexto de la recuperación de información (§23.2). En el cribado médico, la memoria se llama **sensibilidad**. La especificidad, el F1, la matriz de confusión y el área bajo la curva ROC se toman de Fawcett (2006) y de la documentación de scikit-learn (Pedregosa et al., 2011).
- **Terminología.** El libro usa «precisión» tanto para la proporción de aciertos (cap. 18) como para VP/(VP+FP) (cap. 23). Aquí se usa «**exactitud**» para la primera y «**precisión**» para la segunda.

### 2.4 Proyecto de programación

#### 2.4.1 Requisitos

El proyecto se desarrolló de forma incremental, en fases (modelación, datos, experimento, demostración y documentación), revisando al final de cada una los requisitos de la asignatura. Los requisitos que guiaron el diseño fueron:

- **Funcionales:**
  - RF1: generar el conjunto de datos sintéticos.
  - RF2: evaluar la regla del 80 %.
  - RF3: entrenar y comparar los clasificadores.
  - RF4: producir tablas, figuras y el modelo final.
  - RF5: permitir que un usuario responda el cuestionario y reciba un aviso.
- **No funcionales:**
  - **Reproducibilidad:** semilla fija (42) y versiones exactas de las bibliotecas en `requirements.txt`.
  - **Trazabilidad:** toda cifra del informe sale de un archivo generado por el código.
  - **Separación entre entrenamiento y uso:** la demostración no reentrena.
  - **Claridad:** el código, los comentarios y los mensajes están en español.

#### 2.4.2 Arquitectura y responsabilidades

El código se organiza en módulos con una responsabilidad cada uno. Las dependencias van en un solo sentido: los datos y la configuración no dependen de nada, y el experimento y la demostración dependen de los demás.

| Módulo | Responsabilidad | Produce |
|---|---|---|
| `src/config.py` | Semilla y rutas del proyecto. | — |
| `src/generar_datos.py` | Generador sintético (RF1). | `data/pacientes_sinteticos.csv` |
| `src/linea_base.py` | Regla del 80 %: puntuación ponderada y sin pesos (RF2). | — |
| `src/modelos.py` | Definición de los cinco clasificadores y de sus rejillas de hiperparámetros. | — |
| `src/metricas.py` | Métricas y elección del umbral de decisión. | — |
| `src/experimento.py` | Protocolo completo del experimento (RF3, RF4). | `results/tablas/*.csv`, `results/resumen.json`, `models/mejor_modelo.joblib` |
| `src/figuras.py` | Gráficas del experimento. | `results/figuras/*.png` |
| `src/sensibilidad.py` | Análisis de sensibilidad: repite el protocolo con otras semillas y niveles de ruido. | `results/sensibilidad/` |
| `app/streamlit_app.py` | Demostración interactiva (RF5). | — |
| `notebooks/experimento.ipynb` | Recorrido explicado del experimento. | — |
| `tests/` | Pruebas automáticas. | — |

El flujo es lineal:

**generador → CSV → experimento (líneas base + modelos) → tablas, figuras y modelo → demostración**

Cada clasificador se implementa como una tubería (`Pipeline` de scikit-learn) que incluye su propio preprocesamiento:

- **Regresión logística y k-NN:** estandarizan la edad.
- **Naïve Bayes:** discretiza la edad en cuatro intervalos, ya que el modelo trabaja con atributos binarios.

Así el preprocesamiento se ajusta solo con los datos de entrenamiento de cada pasada y no se filtra información del test. Lo mismo ocurre cuando el modelo se guarda: viaja junto con su preprocesamiento.

#### 2.4.3 Pruebas

Las pruebas automáticas (`pytest`) cubren el entorno y los datos:

- **Entorno:** las bibliotecas se importan y la configuración es correcta.
- **Generador reproducible:** la misma semilla produce el mismo conjunto.
- **Rangos válidos:** las variables binarias solo toman 0 o 1 y la edad queda entre 18 y 90.
- **Prevalencia controlada:** entre 0,17 y 0,23.
- **Solapamiento entre clases:** hay pacientes sin riesgo con síntomas y pacientes con riesgo sin ellos.
- **Casos límite de la regla del 80 %:**
  - todos los síntomas → aviso;
  - ningún síntoma → sin aviso;
  - todos menos el desmayo (11/14 < 0,80) → sin aviso.

Las 7 pruebas pasan. Además, el experimento se ejecutó varias veces y produjo exactamente las mismas cifras.

#### 2.4.4 Herramientas

- **Lenguaje:** Python 3.12.
- **Bibliotecas:**
  - pandas para los datos;
  - scikit-learn 1.6.1 para los modelos y la validación;
  - SciPy para la prueba de McNemar;
  - matplotlib para las figuras;
  - joblib para guardar el modelo;
  - Streamlit para la demostración;
  - Jupyter para el cuaderno.
- **Control de versiones:** git.

El experimento completo tarda unos 20 segundos en un portátil.

### 2.5 Descripción del experimento

#### 2.5.1 Hipótesis y diseño

**Hipótesis:** un clasificador aprendido de ejemplos detecta más pacientes con riesgo (mayor sensibilidad) que la regla del 80 %, manteniendo una especificidad aceptable.

Todas las decisiones de diseño se fijaron antes de ver los resultados:

- **Partición:** estratificada, con 80 % para entrenamiento (4000 pacientes) y 20 % para test (1000 pacientes, de ellos 205 con riesgo).
- **Hiperparámetros:** se ajustan con validación cruzada estratificada de 5 pasadas sobre el entrenamiento. La métrica es el área bajo la curva ROC (AUC-ROC).
- **Umbral de decisión de cada modelo:** el que da la **mayor sensibilidad con especificidad ≥ 0,70**. Se elige con las probabilidades «fuera de pasada» de la validación cruzada, nunca con el test.
- **Criterio de selección del mejor modelo:** mayor sensibilidad media en validación cruzada; en caso de empate, mayor AUC-ROC.
- **Uso del test:** se evalúa una sola vez, al final, siguiendo la advertencia del libro sobre no «espiar» el conjunto de test (§18.3).
- **Prueba estadística:** prueba de McNemar exacta (binomial) entre el mejor modelo y la regla del 80 %.

Los hiperparámetros elegidos fueron:

| Modelo | Hiperparámetros | Umbral |
|---|---|---|
| Árbol de decisión | profundidad máxima 8, al menos 20 ejemplos por hoja, criterio de entropía | 0,313 |
| Naïve Bayes (Bernoulli) | suavizado α = 0,1 | 0,081 |
| Regresión logística | C = 1 | 0,298 |
| Random Forest | 300 árboles, profundidad 8, al menos 5 ejemplos por hoja | 0,345 |
| k-NN | k = 51, pesos uniformes | 0,118 |

El umbral tan bajo de Naïve Bayes se debe a que, al suponer independencia, sus probabilidades son extremas (mal calibradas). Aun así, ordena bien a los pacientes, que es lo que mide el AUC-ROC.

Con los datos generados, cada síntoma es más frecuente en la clase de riesgo que en la otra, pero ninguno separa las clases. Por ejemplo, el mareo aparece en el 57 % de los pacientes con riesgo y en el 21 % de los demás. El desmayo aparece en el 27 % frente al 6 %.

#### 2.5.2 Resultados en validación cruzada

Tabla 1. Validación cruzada de 5 pasadas sobre el entrenamiento (media ± desviación típica).

| Modelo | Sensibilidad | Especificidad | Precisión | F1 | AUC-ROC |
|---|---|---|---|---|---|
| Regla 80 % (ponderada) | 0,023 ± 0,003 | 1,000 ± 0,001 | 0,960 ± 0,089 | 0,045 ± 0,005 | 0,778 ± 0,012 |
| Regla 80 % (sin pesos) | 0,059 ± 0,008 | 0,999 ± 0,001 | 0,925 ± 0,078 | 0,110 ± 0,015 | 0,786 ± 0,010 |
| Puntuación ponderada (umbral ajustado) | 0,611 ± 0,012 | 0,805 ± 0,016 | 0,448 ± 0,022 | 0,517 ± 0,017 | 0,778 ± 0,012 |
| Árbol de decisión | 0,859 ± 0,033 | 0,710 ± 0,030 | 0,434 ± 0,024 | 0,576 ± 0,022 | 0,873 ± 0,013 |
| Naïve Bayes | 0,916 ± 0,023 | 0,701 ± 0,016 | 0,442 ± 0,010 | 0,596 ± 0,009 | 0,909 ± 0,008 |
| **Regresión logística** | **0,922 ± 0,026** | 0,701 ± 0,014 | 0,443 ± 0,010 | 0,599 ± 0,011 | **0,912 ± 0,007** |
| Random Forest | 0,916 ± 0,028 | 0,706 ± 0,020 | 0,446 ± 0,012 | 0,599 ± 0,010 | 0,908 ± 0,004 |
| k-NN | 0,896 ± 0,019 | 0,743 ± 0,010 | 0,474 ± 0,007 | 0,620 ± 0,007 | 0,909 ± 0,007 |

Según el criterio fijado, el mejor modelo es la **regresión logística**: tiene la mayor sensibilidad media (0,922). Las diferencias con Naïve Bayes y Random Forest son menores que la desviación entre pasadas, así que los tres modelos tienen, en la práctica, un rendimiento equivalente.

![Figura 1. Sensibilidad frente a 1 − especificidad en validación cruzada (media ± desviación). A la izquierda, la vista completa, con la regla del 80 % casi en el origen; a la derecha, una ampliación de los modelos aprendidos.](../results/figuras/validacion_cruzada.png)

#### 2.5.3 Resultados en el conjunto de test

Tabla 2. Evaluación final en el conjunto de test (1000 pacientes: 205 con riesgo y 795 sin riesgo). FP = falsos avisos; FN = pacientes con riesgo sin aviso.

| Modelo | Umbral | Sensibilidad | Especificidad | Precisión | F1 | AUC-ROC | FP | FN |
|---|---|---|---|---|---|---|---|---|
| Regla 80 % (ponderada) | 0,800 | 0,015 | 1,000 | 1,000 | 0,029 | 0,781 | 0 | 202 |
| Regla 80 % (sin pesos) | 0,800 | 0,034 | 1,000 | 1,000 | 0,066 | 0,792 | 0 | 198 |
| Puntuación ponderada (umbral ajustado) | 0,286 | 0,624 | 0,787 | 0,431 | 0,510 | 0,781 | 169 | 77 |
| Árbol de decisión | 0,313 | 0,859 | 0,721 | 0,442 | 0,584 | 0,866 | 222 | 29 |
| Naïve Bayes | 0,081 | 0,932 | 0,716 | 0,458 | 0,614 | 0,917 | 226 | 14 |
| **Regresión logística** | 0,298 | **0,937** | 0,722 | 0,465 | 0,621 | **0,920** | 221 | **13** |
| Random Forest | 0,345 | 0,927 | 0,719 | 0,460 | 0,615 | 0,908 | 223 | 15 |
| k-NN | 0,118 | 0,898 | 0,764 | 0,495 | 0,638 | 0,911 | 188 | 21 |

Los resultados en test coinciden con los de la validación cruzada, lo que indica que no hubo sobreajuste en la selección.

![Figura 2. Matrices de confusión en el conjunto de test.](../results/figuras/matrices_confusion.png)

![Figura 3. Sensibilidad, especificidad, precisión y F1 en el conjunto de test.](../results/figuras/metricas_test.png)

![Figura 4. Curvas ROC y de precisión-sensibilidad en el conjunto de test. El cuadrado negro es el punto de operación de la regla del 80 %.](../results/figuras/curvas_roc_pr.png)

#### 2.5.4 Análisis

**La regla del 80 % casi nunca avisa.** De los 205 pacientes con riesgo del test, solo avisa a 3 (sensibilidad 0,015). Nunca da una falsa alarma, pero deja sin aviso a 202. El motivo es que exigir el 80 % de los síntomas solo se cumple en casos extremos: incluso entre los pacientes sintomáticos, es raro que coincidan casi todos los síntomas.

**El problema es el umbral, no solo la regla.** Con la misma puntuación ponderada y el umbral ajustado (0,286 en lugar de 0,80), la sensibilidad sube a 0,624 con especificidad 0,787. Aun así, esa puntuación queda por debajo de todos los modelos aprendidos (AUC-ROC 0,781 frente a 0,87–0,92), porque solo usa los síntomas e ignora la edad y los antecedentes.

**Los modelos aprendidos detectan entre el 86 % y el 94 % de los pacientes con riesgo.** El precio es emitir unos 220 avisos innecesarios entre 795 pacientes sin riesgo (especificidad ≈ 0,72), una consecuencia directa de dar prioridad a la sensibilidad. Por eso la precisión ronda 0,46: algo menos de la mitad de los avisos corresponden a pacientes con riesgo. Para una herramienta de cribado que solo recomienda consultar al médico, se consideró un intercambio aceptable.

**Comparación de los algoritmos.** La Tabla 3 resume las ventajas y desventajas de cada algoritmo, según su funcionamiento (Russell y Norvig, 2004) y los resultados de las Tablas 1 y 2.

Tabla 3. Ventajas y desventajas de los algoritmos comparados.

| Algoritmo | Cómo decide | Ventajas | Desventajas |
|---|---|---|---|
| Árbol de decisión (§18.3) | Secuencia de preguntas sobre los atributos, elegidas por ganancia de información. | El más interpretable: se puede dibujar y seguir a mano. | Inestable y propenso al sobreajuste; necesita más datos. Menor sensibilidad (0,859 en validación cruzada). |
| Bayes ingenuo (§20.2) | Regla de Bayes suponiendo atributos independientes dada la clase. | Muy rápido; aprende con pocos datos; adecuado para respuestas sí/no. | La independencia no se cumple, así que sus probabilidades son extremas (umbral 0,081), aunque ordena bien a los pacientes. |
| **Regresión logística** (§20.5) | Suma ponderada de las entradas transformada en probabilidad por la función sigmoide. | Mayor sensibilidad (0,922 en validación cruzada); pesos interpretables; probabilidades razonables; modelo pequeño y rápido. | Solo capta efectos que se suman; las interacciones entre síntomas tendrían que añadirse explícitamente. |
| Random Forest (§18.4) | Votación de 300 árboles entrenados sobre muestras distintas. | Corrige la inestabilidad del árbol y capta interacciones. | Más lento; no se puede interpretar como un único árbol. No mejoró a la regresión logística. |
| k-NN (§20.4) | Clase mayoritaria de los 51 pacientes más parecidos. | Sin suposiciones sobre la forma de los datos; mayor especificidad (0,764 en test). | Menor sensibilidad (0,898 en test); guarda todos los datos y compara con todos en cada predicción; no explica sus decisiones. |

**Por qué la regresión logística.** Se eligió por el criterio fijado de antemano: la mayor sensibilidad media en validación cruzada (0,922, frente a 0,916 de Bayes ingenuo y de Random Forest). En el test también quedó primera (sensibilidad 0,937; AUC-ROC 0,920). Su ventaja tiene una explicación: en estos datos cada síntoma y cada factor aumentan el riesgo por su cuenta, y un modelo que suma pesos encaja con esa estructura, de modo que los modelos más flexibles no tienen nada adicional que aprender. Además, es interpretable, rápida y fácil de trasladar a una aplicación. Sin embargo, la diferencia con Bayes ingenuo y Random Forest es menor que la desviación entre pasadas (± 0,026), por lo que los tres tienen un rendimiento prácticamente equivalente: la regresión logística es la mejor según el criterio establecido y, ante un empate práctico, la más conveniente por su sencillez. Esta conclusión es válida para los datos sintéticos de este trabajo; con datos reales la comparación debería repetirse.

**El árbol de decisión es el modelo más débil.** Las curvas de aprendizaje (Figura 5) muestran que la regresión logística y Naïve Bayes se estabilizan con unos 1000 ejemplos, mientras que el árbol sigue mejorando al aumentar el entrenamiento. Es lo esperable: el árbol divide los datos en regiones y necesita más ejemplos por región. A cambio, es el modelo más fácil de explicar (Figura 6). Su primera prueba es la edad (≤ 50,5 años) y las siguientes son el mareo, el desmayo y los antecedentes cardíacos.

![Figura 5. Curvas de aprendizaje (AUC-ROC en validación frente al número de ejemplos de entrenamiento).](../results/figuras/curva_aprendizaje.png)

![Figura 6. Primeros niveles del árbol de decisión aprendido.](../results/figuras/arbol_decision.png)

**Los pesos de la regresión logística son coherentes con el conocimiento del dominio** (Figura 7):
- Los mayores son el desmayo, la cardiopatía previa, la edad y los fármacos bradicardizantes.
- El único peso negativo es el de practicar deporte intenso, ya que en los deportistas una frecuencia baja suele ser normal (Mayo Clinic, 2026).

Estos pesos reflejan las probabilidades con que se generaron los datos, no evidencia clínica nueva.

![Figura 7. Pesos de la regresión logística.](../results/figuras/coeficientes_logistica.png)

#### 2.5.5 Prueba estadística

La prueba de McNemar compara dos clasificadores sobre los mismos pacientes, contando solo los casos en que discrepan. Entre la regresión logística y la regla del 80 %, sobre los 1000 pacientes del test:

- en 189 casos acierta el modelo y falla la regla;
- en 221 casos acierta la regla y falla el modelo.

La diferencia en exactitud **no es significativa** (p = 0,126). Esto no contradice lo anterior: la regla acierta mucho «por defecto», porque decir «sin riesgo» a todos ya acierta en el 79,5 % de los casos. La exactitud no es una buena medida cuando las clases están desbalanceadas.

Como la métrica prioritaria es la sensibilidad, se aplicó la misma prueba **solo a los 205 pacientes con riesgo**. Este análisis se añadió después de ver el resultado anterior, así que es complementario y no estaba planificado. El modelo detecta a 189 pacientes que la regla no detecta, y no hay ningún caso en sentido contrario (p ≈ 2,5·10⁻⁵⁷). La mejora en sensibilidad es, por tanto, clara.

#### 2.5.6 Limitaciones del experimento

- **Validez externa:** los datos son sintéticos. Las cifras miden qué tan bien recuperan los algoritmos el modelo generativo, no su rendimiento con pacientes reales.
- **Un solo modelo generativo:** el análisis de sensibilidad (a continuación) varía la semilla y la proporción de pacientes asintomáticos, pero no el resto de probabilidades del generador.
- **Restricción de especificidad mínima:** el valor de 0,70 es una elección del autor. Otro valor cambiaría el equilibrio entre avisos perdidos y falsas alarmas.

**Análisis de sensibilidad.** Para comprobar la robustez de las conclusiones, el protocolo completo se repitió con cinco semillas distintas y con dos niveles de ruido: 20 % y 40 % de pacientes con riesgo asintomáticos (`src/sensibilidad.py`; resultados en `results/sensibilidad/`). En todas las corridas, todos los modelos aprendidos superaron a la regla del 80 %, cuya sensibilidad media en test fue de 0,012 y 0,009, respectivamente. Con un 40 % de asintomáticos, la sensibilidad de los modelos bajó (regresión logística: 0,919 → 0,886; AUC-ROC: 0,912 → 0,892), pero el orden se mantuvo. La regresión logística fue elegida en 8 de las 10 corridas (Random Forest en las otras 2) y el árbol de decisión quedó último en todas. La conclusión principal no depende, por tanto, de la semilla ni de este nivel de ruido.

---

## 3. Conclusiones y recomendaciones

### Conclusiones

1. El problema se modeló como un **agente de cribado** y como una tarea de **clasificación supervisada**. La regla del 80 % del enunciado corresponde a un agente reactivo simple, y los clasificadores, a un agente que aprende (Russell y Norvig, 2004).
2. Al no existir datos públicos de cuestionarios de síntomas de bradicardia, se construyó un **generador sintético documentado y reproducible**. Genera la etiqueta antes que los síntomas e incluye solapamiento, pacientes asintomáticos y errores de respuesta. No usa la regla del 80 %, lo que evita una comparación circular.
3. Con estos datos, **la regla del 80 % no sirve como aviso temprano**: detectó al 1,5 % de los pacientes con riesgo del test. Su umbral es demasiado exigente, e incluso con un umbral ajustado no alcanza a los modelos aprendidos.
4. Los **modelos aprendidos detectaron entre el 86 % y el 94 %** de los pacientes con riesgo, con una especificidad de alrededor de 0,72.
   - La **regresión logística** fue la mejor según el criterio fijado de antemano: sensibilidad 0,937, especificidad 0,722 y AUC-ROC 0,920 en test.
   - Naïve Bayes y Random Forest obtuvieron resultados prácticamente iguales.
   - El árbol de decisión fue algo inferior, pero es el más interpretable.
5. La mejora en sensibilidad frente a la regla es estadísticamente significativa. La exactitud global, en cambio, no distingue entre ambos, lo que confirma que la **sensibilidad es la métrica adecuada** para este problema.

### Recomendaciones

1. **Validar con datos reales.** Antes de cualquier uso práctico, el enfoque debe probarse con cuestionarios reales de pacientes con diagnóstico confirmado por ECG, con la aprobación ética correspondiente.
2. **Enriquecer el cuestionario:**
   - frecuencia, duración e intensidad de los síntomas;
   - más factores de riesgo de la fuente consultada, como el tabaquismo o el consumo de alcohol;
   - si el paciente dispone de un reloj o una pulsera que la mida, la frecuencia cardíaca en reposo.
3. **Calibrar las probabilidades**, sobre todo las de Naïve Bayes, si se quiere mostrar al usuario un porcentaje de riesgo interpretable.
4. **Ajustar el umbral con criterio clínico.** La especificidad mínima debería decidirse junto con profesionales de la salud, según el coste real de cada tipo de error.
5. **Mantener la redacción como aviso de riesgo, nunca como diagnóstico**, junto con la advertencia y la recomendación de acudir a emergencias ante desmayo, dificultad para respirar o dolor torácico prolongado (Mayo Clinic, 2026; Russell y Norvig, 2004, §26.3 sobre las implicaciones éticas de la IA).

---

## Anexo A. Uso de la demostración y origen de los datos

### A.1 Instalación y ejecución

Requisitos: Python 3.12. Desde la carpeta raíz del proyecto:

```
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # Linux y macOS (en lugar de la línea anterior)
pip install -r requirements.txt
python -m src.generar_datos
python -m src.experimento
streamlit run app/streamlit_app.py
```

- `src.generar_datos` crea `data/pacientes_sinteticos.csv`.
- `src.experimento` entrena los modelos y crea las tablas, las figuras y `models/mejor_modelo.joblib`.
- La demostración se abre en el navegador en http://localhost:8501.

### A.2 Uso

La aplicación tiene dos pestañas:

- **Evaluar paciente:**
  1. El usuario indica su edad y su sexo, marca sus antecedentes y los síntomas de las últimas semanas, y pulsa «Evaluar riesgo».
  2. La aplicación muestra:
     - la probabilidad estimada por el mejor modelo y su umbral de aviso;
     - un mensaje de **riesgo elevado** (acudir al médico) o de **riesgo bajo**;
     - si se marcó desmayo o dolor en el pecho, la recomendación de llamar a emergencias;
     - como comparación, la puntuación de la regla del 80 %.
- **Resultados del experimento:** muestra las tablas de validación cruzada y de test y todas las figuras de este informe.

La aplicación no reentrena: carga el modelo guardado por el experimento, de modo que siempre muestra los mismos resultados que se describen aquí.

### A.3 Origen de los datos

Todos los datos son **sintéticos**. Los produce `src/generar_datos.py` con semilla 42, siguiendo el procedimiento del apartado 2.2.1. El significado de cada columna y los supuestos del generador están en `data/diccionario_datos.md`. La lista de síntomas y factores de riesgo procede de Mayo Clinic (2026); las probabilidades son supuestos del autor. Ningún dato corresponde a una persona real.

---

## Referencias

- Mayo Clinic Staff (2026). *Bradycardia: Symptoms and causes*. Mayo Clinic. Actualizada el 24-11-2026. https://www.mayoclinic.org/diseases-conditions/bradycardia/symptoms-causes/syc-20355474 (consultada el 02-12-2026).
- Russell, S. J. y Norvig, P. (2004). *Inteligencia Artificial. Un Enfoque Moderno* (2.ª ed.). Pearson Educación, Madrid. ISBN 978-84-205-4003-0.
- Zheng, J., Guo, H. y Chu, H. (2022). *A large scale 12-lead electrocardiogram database for arrhythmia study* (versión 1.0.0). PhysioNet. https://doi.org/10.13026/wgex-er52
- Guvenir, H., Acar, B., Muderrisoglu, H. y Quinlan, R. (1997). *Arrhythmia* [conjunto de datos]. UCI Machine Learning Repository. https://doi.org/10.24432/C5BS32
- Fawcett, T. (2006). An introduction to ROC analysis. *Pattern Recognition Letters*, 27(8), 861–874. https://doi.org/10.1016/j.patrec.2005.10.010
- Pedregosa, F. et al. (2011). Scikit-learn: Machine Learning in Python. *Journal of Machine Learning Research*, 12, 2825–2830.
- Material del curso: Introducción a la IA, Universidad de Pinar del Río. https://malayibiri.github.io/curso-ia-upr/
