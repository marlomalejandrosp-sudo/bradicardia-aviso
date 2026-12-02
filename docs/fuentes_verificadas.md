# Fuentes verificadas

Notas de trabajo: cada dato que se use en el informe debe figurar aquí con su fuente y la fecha de consulta.

## Síntomas y factores de riesgo de la bradicardia

**Mayo Clinic Staff. "Bradycardia: Symptoms and causes".** Mayo Clinic, actualizada el 24-11-2026. Consultada el 02-12-2026.
URL: https://www.mayoclinic.org/diseases-conditions/bradycardia/symptoms-causes/syc-20355474

- **Definición:** en el adulto en reposo, el corazón late normalmente entre 60 y 100 veces por minuto. En la bradicardia late menos de 60 veces por minuto.
- **Puede no dar síntomas:** la página indica que a veces la bradicardia no causa síntomas.
- **Frecuencia baja sin enfermedad:** una frecuencia en reposo de 40 a 60 lpm es común en algunas personas, sobre todo adultos jóvenes sanos y deportistas entrenados. También es común durante el sueño.
- **Síntomas listados:**
  - dolor torácico;
  - confusión o problemas de memoria;
  - mareo o sensación de desvanecimiento;
  - cansancio intenso, sobre todo durante la actividad física;
  - desmayo o casi desmayo (síncope o presíncope);
  - falta de aliento.
- **Causas:**
  - daño del tejido cardíaco por la edad, por enfermedad cardíaca o por infarto;
  - defecto congénito;
  - miocarditis;
  - cirugía cardíaca;
  - hipotiroidismo;
  - alteraciones de potasio o calcio;
  - apnea obstructiva del sueño;
  - medicamentos: sedantes, opioides y algunos fármacos cardíacos y de salud mental.
- **Factores de riesgo:**
  - edad avanzada;
  - hipertensión;
  - tabaquismo;
  - consumo elevado de alcohol;
  - consumo de drogas ilícitas;
  - estrés y ansiedad.
- **Cuándo acudir a urgencias:** desmayo, dificultad para respirar o dolor torácico de más de unos minutos.

## Bases de datos consideradas y descartadas

### UCI Arrhythmia (verificada el 02-12-2026)

URL: https://archive.ics.uci.edu/dataset/5/arrhythmia · DOI: 10.24432/C5BS32

- Donada el 31-12-1997. Tiene **452 instancias y 279 atributos** (206 lineales, el resto nominales) y valores faltantes.
- El atributo 15 es la **frecuencia cardíaca** (latidos por minuto). Los demás son medidas del ECG (QRS, PR, QT, amplitudes por canal) más edad, sexo, talla y peso.
- Hay 16 clases. La clase 06, "Sinus bradycardy", tiene 25 instancias. La clase 01, "Normal", tiene 245.
- **Motivo del descarte:** no contiene síntomas. La clase de bradicardia se define a partir del ECG y la frecuencia cardíaca, así que usarla como entrada haría el problema circular.
- Creadores: H. Guvenir, Burak Acar, Haldun Muderrisoglu y R. Quinlan. Licencia CC BY 4.0.

### PhysioNet: base de ECG de 12 derivaciones para arritmias (verificada el 02-12-2026)

URL: https://physionet.org/content/ecg-arrhythmia/1.0.0/

- Cita: Zheng, J., Guo, H. y Chu, H. (2022). *A large scale 12-lead electrocardiogram database for arrhythmia study* (versión 1.0.0). PhysioNet. https://doi.org/10.13026/wgex-er52. Publicada el 24-08-2022.
- Contiene ECG de 12 derivaciones de **45 152 pacientes**, a 500 Hz, en registros de reposo de 10 s.
- El ritmo y las demás condiciones los etiquetaron médicos sobre el ECG, con una segunda validación. Entre los ritmos figura la bradicardia sinusal (SB).
- **Motivo del descarte:** no hay síntomas; la etiqueta de bradicardia sale del propio ECG.

### No verificadas y excluidas del informe

CODE-15 % (Zenodo), el conjunto anotado de 827 ECG (Zenodo) y la base de recién nacidos prematuros de PhysioNet. No se pudieron abrir (zenodo.org no estaba accesible), así que no se citan.

## Referencias metodológicas (verificadas el 02-12-2026)

- Fawcett, T. (2006). An introduction to ROC analysis. *Pattern Recognition Letters*, 27(8), 861–874. DOI 10.1016/j.patrec.2005.10.010. Verificada en Crossref.
- Pedregosa, F. et al. (2011). Scikit-learn: Machine Learning in Python. *JMLR*, 12, 2825–2830. Verificada en la página «About us» de scikit-learn, que la indica como cita oficial.
