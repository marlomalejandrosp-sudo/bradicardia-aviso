# Análisis de sensibilidad

Semillas: [1, 2, 3, 4, 5]. Pacientes con riesgo asintomáticos: 20%, 40%.

## 20% de pacientes con riesgo asintomáticos

| Modelo | Sensibilidad (test) | Especificidad (test) | AUC-ROC (test) |
|---|---|---|---|
| Regla 80 % (ponderada) | 0,012 ± 0,003 | 1,000 ± 0,001 | 0,780 ± 0,012 |
| Árbol de decisión | 0,854 ± 0,026 | 0,659 ± 0,061 | 0,859 ± 0,016 |
| Naïve Bayes | 0,911 ± 0,021 | 0,696 ± 0,019 | 0,909 ± 0,009 |
| Regresión logística | 0,919 ± 0,019 | 0,691 ± 0,018 | 0,912 ± 0,010 |
| Random Forest | 0,913 ± 0,016 | 0,698 ± 0,008 | 0,902 ± 0,010 |
| k-NN | 0,912 ± 0,013 | 0,709 ± 0,023 | 0,902 ± 0,011 |

Mejor modelo por semilla: 1: Regresión logística, 2: Regresión logística, 3: Regresión logística, 4: Regresión logística, 5: Random Forest
Todos los modelos superan a la regla en sensibilidad en 5 de 5 corridas.

## 40% de pacientes con riesgo asintomáticos

| Modelo | Sensibilidad (test) | Especificidad (test) | AUC-ROC (test) |
|---|---|---|---|
| Regla 80 % (ponderada) | 0,009 ± 0,002 | 1,000 ± 0,001 | 0,690 ± 0,016 |
| Árbol de decisión | 0,839 ± 0,037 | 0,687 ± 0,007 | 0,849 ± 0,015 |
| Naïve Bayes | 0,883 ± 0,021 | 0,688 ± 0,011 | 0,886 ± 0,007 |
| Regresión logística | 0,886 ± 0,018 | 0,698 ± 0,017 | 0,892 ± 0,008 |
| Random Forest | 0,875 ± 0,026 | 0,688 ± 0,014 | 0,882 ± 0,008 |
| k-NN | 0,870 ± 0,015 | 0,706 ± 0,020 | 0,881 ± 0,006 |

Mejor modelo por semilla: 1: Regresión logística, 2: Regresión logística, 3: Regresión logística, 4: Regresión logística, 5: Random Forest
Todos los modelos superan a la regla en sensibilidad en 5 de 5 corridas.

