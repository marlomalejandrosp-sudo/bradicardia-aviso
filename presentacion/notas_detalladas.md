# Notas detalladas de la presentación

Versión larga del discurso de cada diapositiva. En `presentacion_v2.pptx` van las notas cortas.

## 1. Portada

Buenos días. Voy a presentar mi Proyecto de Curso: un agente que, a partir de un cuestionario de síntomas, avisa al paciente cuando tiene riesgo de bradicardia y le recomienda acudir al médico. Compararé varios métodos de aprendizaje supervisado con la regla fija del 80 % que propone el enunciado.

## 2. La problemática

La bradicardia es una frecuencia cardíaca más lenta de lo normal: en un adulto en reposo, menos de 60 latidos por minuto, según Mayo Clinic. Sus síntomas son poco específicos: mareo, cansancio al hacer esfuerzo, falta de aliento, desmayo, dolor en el pecho o confusión. Como el paciente no los relaciona con el corazón, suele retrasar la consulta. Además, la bradicardia puede no dar síntomas, y una frecuencia baja es normal en deportistas entrenados o durante el sueño, lo que complica todavía más detectarla con un cuestionario.

## 3. Papel de la IA

La IA no diagnostica, porque eso requiere un electrocardiograma y un médico. Lo que hace es cribar: decidir si conviene avisar al paciente. Lo formulé como aprendizaje supervisado, apartado 18.2 del libro de Russell y Norvig: se aprende una hipótesis h que, a partir de las respuestas, estima la probabilidad de riesgo. La métrica prioritaria es la sensibilidad, porque es peor no avisar a un paciente con riesgo que dar una falsa alarma. La tabla muestra la descripción REAS del agente. El entorno es parcialmente observable, estocástico, episódico, estático y discreto, según el capítulo 2. La regla del 80 % equivale a un agente reactivo simple, y el clasificador entrenado, a un agente que aprende (apartado 2.4).

## 4. Línea base: la regla del 80 %

El enunciado dice "si se supera el 80 % de los síntomas", pero no precisa cómo contarlos, así que lo definí antes de ver ningún resultado. La puntuación S es la suma ponderada de los síntomas presentes dividida por el total de pesos, y se avisa si S llega a 0,80. Los síntomas que Mayo Clinic considera motivo de emergencia (desmayo, falta de aliento y dolor torácico) pesan 3; el mareo y la confusión pesan 2, y el cansancio, el más inespecífico, pesa 1. El máximo es 14 puntos, así que hacen falta 11,2. Basta con que falte el desmayo para que no haya aviso. También evalué una variante sin pesos (al menos 5 de los 6 síntomas) y la misma puntuación con el umbral ajustado por el experimento, para separar el efecto de la puntuación del efecto del umbral.

## 5. Datos

No encontré ninguna base pública que relacione un cuestionario de síntomas con la bradicardia. Las que existen, como UCI Arrhythmia, con 452 casos, o la base de PhysioNet, con 45 152 pacientes, solo tienen electrocardiogramas, y su etiqueta sale de la propia frecuencia cardíaca. Por eso construí un generador sintético con semilla fija. Lo importante es el orden: primero se sortea la etiqueta, con un 20 % de riesgo, y después la edad, los antecedentes y los síntomas. Así la regla del 80 % nunca interviene y la comparación no es circular. Para que sea realista, el 25 % de los pacientes sin riesgo tiene síntomas por otra causa, el 20 % de los pacientes con riesgo es asintomático y el 3 % de las respuestas tiene errores. Por ejemplo, el mareo aparece en el 57 % de los pacientes con riesgo y en el 21 % de los demás: es más frecuente, pero no separa las clases. En total son 5000 pacientes, con una prevalencia de riesgo del 20,5 %.

## 6. Modelos y protocolo

Comparé cinco modelos, todos del libro: el árbol de decisión con ganancia de información (apartado 18.3), el clasificador de Bayes ingenuo (20.2), la regresión logística, que el libro presenta como perceptrón sigmoide (20.5), y como referencia Random Forest, un conjunto de hipótesis (18.4), y k vecinos más cercanos (20.4). El protocolo sigue el apartado 18.3: separé un 80 % para entrenar y un 20 % para test, estratificado. Los hiperparámetros se ajustaron con validación cruzada de 5 pasadas. El umbral de cada modelo es el que da más sensibilidad con una especificidad de al menos 0,70. El mejor modelo se eligió solo con la validación cruzada, y el test se usó una única vez, al final, para no "espiarlo".

## 7. Resultados en test

Estos son los resultados en el conjunto de test, que solo se usó una vez. La regla del 80 % nunca da una falsa alarma, pero solo avisa a 3 de los 205 pacientes con riesgo: deja sin aviso a 202. Si a la misma puntuación le ajusto el umbral, mejora, pero sigue por debajo de todos los modelos aprendidos. Los modelos detectan entre el 86 % y el 94 % de los pacientes con riesgo. La regresión logística, en verde, fue la elegida: sensibilidad 0,937, especificidad 0,722 y AUC-ROC 0,920, con 221 avisos innecesarios entre 795 pacientes sin riesgo. Ese es el precio de dar prioridad a la sensibilidad, y para una herramienta que solo recomienda ir al médico es aceptable.

## 8. Comparación de algoritmos

Comparo los cinco algoritmos con sus ventajas y desventajas. El árbol de decisión es el más fácil de explicar, porque se puede dibujar y seguir a mano, pero es inestable, necesita muchos datos y fue el de menor sensibilidad: 0,859 en validación cruzada. Bayes ingenuo es muy rápido y aprende con pocos datos, pero supone que los síntomas son independientes dada la clase, lo que no es cierto; por eso sus probabilidades salen exageradas, aunque ordena bien a los pacientes. La regresión logística suma un peso por cada respuesta y lo convierte en probabilidad con la función sigmoide: tuvo la mayor sensibilidad y sus pesos se pueden interpretar; su limitación es que solo capta efectos que se suman. Random Forest combina 300 árboles y corrige su inestabilidad, pero es más lento y no se puede explicar como un árbol. k-NN fue el que dio menos falsas alarmas, especificidad 0,764 en test, pero detecta menos pacientes con riesgo y tiene que guardar todos los datos. ¿Por qué la regresión logística? Primero, por el criterio fijado de antemano: mayor sensibilidad media en validación cruzada, 0,922, frente a 0,916 de Bayes ingenuo y 0,916 de Random Forest. Segundo, porque en estos datos cada síntoma aumenta el riesgo por su cuenta, y un modelo que suma pesos encaja con esa forma. Tercero, porque además es interpretable, rápida y fácil de llevar a una aplicación. Quiero ser honesto: las diferencias con Bayes ingenuo y Random Forest son menores que la variación entre pasadas, que es de 0,026, así que los tres están prácticamente empatados. La logística es la mejor según el criterio fijado y, ante un empate, la más conveniente por sencilla. Y todo esto vale para estos datos sintéticos: con pacientes reales habría que repetir la comparación.

## 9. Curvas ROC

A la izquierda, la curva ROC; a la derecha, la curva de precisión frente a sensibilidad. Cada curva es un modelo al variar el umbral. La regla del 80 % tiene un único umbral, así que es un solo punto, el cuadrado negro, pegado al origen: casi no avisa a nadie. La línea discontinua es la misma puntuación de la regla con todos los umbrales posibles, y queda claramente por debajo de los modelos aprendidos, que van todos juntos salvo el árbol, algo inferior.

## 10. Matrices de confusión

En cada matriz, las filas son la clase real y las columnas la predicción. La casilla de abajo a la izquierda son los pacientes con riesgo que se quedan sin aviso. En la regla del 80 % son 202; en la regresión logística, 13. A cambio, los modelos aprendidos dan unos 221 avisos innecesarios, la casilla de arriba a la derecha.

## 11. Pesos de la regresión logística

Estos son los pesos de la regresión logística. Los mayores son el desmayo, la cardiopatía previa, la edad y los fármacos que bajan la frecuencia. El único negativo es practicar deporte intenso, porque en los deportistas una frecuencia baja suele ser normal. Hay que aclarar que estos pesos reflejan cómo se generaron los datos, no evidencia clínica nueva.

## 12. Curvas de aprendizaje

La curva de aprendizaje, del apartado 18.3, muestra la calidad en validación según cuántos ejemplos de entrenamiento hay. La regresión logística y Bayes ingenuo llegan a su máximo con unos 1000 ejemplos. El árbol sigue mejorando con más datos, porque divide el espacio en regiones y necesita más ejemplos en cada una; a cambio, es el modelo más fácil de explicar.

## 13. Prueba de McNemar

La prueba de McNemar compara dos clasificadores sobre los mismos pacientes, contando solo los casos en que no coinciden. Si miro la exactitud global, hay 189 casos en que acierta el modelo y falla la regla, y 221 al revés; p igual a 0,126, no significativo. Pero eso no significa que la regla sea igual de buena: la regla acierta "por defecto", porque decir "sin riesgo" a todos ya acierta el 79,5 %. Como la métrica que importa es la sensibilidad, apliqué la misma prueba solo a los 205 pacientes con riesgo: el modelo detecta a 189 que la regla no detecta, y no hay ningún caso al revés, con p del orden de 10 elevado a menos 57. Quiero aclarar que este segundo análisis es complementario: no estaba planificado, lo añadí después de ver el primer resultado.

## 14. Demostración

Esta es una captura real de la demostración. Se ejecuta con streamlit run y abre una página con dos pestañas. En "Evaluar paciente", el usuario indica su edad, su sexo, sus antecedentes y los síntomas de las últimas semanas, y pulsa "Evaluar riesgo". En el ejemplo, una paciente de 55 años con mareo, cansancio, desmayo y una cardiopatía previa obtiene una probabilidad del 88 %, por encima del umbral del 30 %, así que recibe el aviso de acudir al médico; además, como marcó desmayo, se le recomienda llamar a emergencias si se repite. Abajo se ve la comparación: la regla del 80 % da una puntuación de 0,43 y no avisaría. La segunda pestaña muestra las tablas y gráficas del experimento. La app no reentrena: carga el modelo guardado por el experimento, así que muestra los mismos resultados del informe. Y siempre aparece la advertencia de que es un cribado académico, no un diagnóstico.

## 15. Proyecto de programación

El código está organizado en módulos con una sola responsabilidad: el generador de datos, la línea base, la definición de los modelos, las métricas, el experimento, las figuras y la demo. El flujo es lineal: el generador produce el CSV, el experimento entrena y evalúa, y guarda las tablas, las figuras y el mejor modelo, que es lo que carga la demo. Cada modelo es una tubería de scikit-learn con su propio preprocesamiento, así que no se filtra información del test. Es reproducible: semilla fija 42, versiones exactas en requirements.txt, y al ejecutar el experimento varias veces da exactamente las mismas cifras, en unos 20 segundos. Hay 7 pruebas automáticas con pytest, que comprueban el entorno, el generador y los casos límite de la regla del 80 %. Ninguna cifra del informe ni de esta presentación está escrita a mano: todas salen de los archivos que genera el código.

## 16. Conclusiones y recomendaciones

Para concluir: con estos datos, la regla del 80 % no sirve como aviso temprano, porque exige demasiados síntomas a la vez. Los modelos aprendidos detectan entre el 86 % y el 94 % de los pacientes con riesgo, con una especificidad de alrededor de 0,72. El mejor fue la regresión logística. Aclaro que se eligió por tener la mayor sensibilidad media en la validación cruzada, que era el criterio fijado de antemano, no por el AUC; el AUC-ROC de 0,920 es su resultado en el test. Bayes ingenuo y Random Forest quedaron prácticamente iguales. Como recomendaciones: antes de cualquier uso real habría que validarlo con cuestionarios de pacientes con diagnóstico confirmado por ECG; añadir la intensidad y la duración de los síntomas y, si el paciente tiene un reloj inteligente, su frecuencia cardíaca; calibrar las probabilidades; y fijar el umbral junto con profesionales de la salud. Y siempre presentarlo como aviso de riesgo, nunca como diagnóstico.

## 17. Gracias

Muchas gracias. Recuerdo que es un proyecto académico con datos sintéticos: no es una herramienta de diagnóstico. Quedo a su disposición para las preguntas.
