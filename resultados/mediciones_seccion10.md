# Mediciones de la sección 10 (especificacion_perturbaciones.md v1.0)

Generado por `scripts/mediciones_seccion10.py`. Python 3.14.3, numpy 2.4.3, Intel64 Family 6 Model 78 Stepping 3, GenuineIntel. Solo escenarios de desarrollo; el escenario de los puntos 2 y 3 es el 0.

## 1. Tiempo por episodio

Episodio completo de 6000 pasos, con rampas, sesgos y ruido, en 5 escenarios de desarrollo y 3 repeticiones.

| Medida | Valor |
|---|---|
| Mediana por episodio | 0,166 s |
| Mínimo y máximo | 0,131 s y 0,225 s |
| Pasos por segundo | 36141 |
| Episodios del experimento (50 × 3 × 1000) | 150000 |
| Tiempo estimado de las búsquedas, en un núcleo | 6,9 h |

La estimación no incluye la clasificación de las fallas ni el costo propio de cada método, y supone que cada simulación es un episodio completo.

## 2. Clasificación por falla, peor caso

Todas las simulaciones de largo completo. Exhaustiva, el original, el conjunto vacío y los $2^n - 1$ subconjuntos. Eliminación de a un tipo, a lo más el original, el vacío y $n$ más.

| Tipos usados | Simulaciones, exhaustiva | Tiempo, exhaustiva | Simulaciones, eliminación | Tiempo, eliminación |
|---|---|---|---|---|
| 3 | 9 | 1,33 s | 5 | 0,737 s |
| 4 | 17 | 2,38 s | 6 | 0,841 s |
| 5 | 33 | 5,19 s | 7 | 1,1 s |
| 6 | 65 | 9,14 s | 8 | 1,13 s |

## 3. Selector activo con ruido de medición

Escenario 0 con su ruido y sus parámetros ocultos, sin fluctuación de carga ni sesgos. Selector de mínimo activo si $C_{kF} < P_{kF}$, de máximo si $C_{kA} > P_{kA}$. La rampa sube 3 decisiones, espera 2, baja 3 y espera 2. Se agrega el mismo caso sin ruido como referencia.

| Medida | Nominal, con ruido | Nominal, sin ruido | Rampas, con ruido | Rampas, sin ruido |
|---|---|---|---|---|
| Cambios del selector activo por minuto | 393,4 | 0 | 64,7 | 1,8 |
| Fracción de pasos, ninguno | 0,425 | 1,000 | 0,110 | 0,006 |
| Fracción de pasos, mínimo | 0,093 | 0,000 | 0,498 | 0,499 |
| Fracción de pasos, máximo | 0,396 | 0,000 | 0,391 | 0,494 |
| Fracción de pasos, ambos | 0,086 | 0,000 | 0,001 | 0,000 |
| Media de $C_{kF} - P_{kF}$ | -4,990e-05 | 0,000e+00 | -1,580e-02 | -1,582e-02 |
| Media de $C_{kA} - P_{kA}$ | 5,195e-03 | 0,000e+00 | 1,233e-02 | 1,121e-02 |
| Media de $\lambda_k - \lambda_{\mathrm{nom}}$ | 7,469e-05 | 0,000e+00 | 3,458e-03 | 3,447e-03 |
| Desviación de $C_{kF} - P_{kF}$ | 1,441e-04 | 0,000e+00 | 2,022e-02 | 2,023e-02 |
| Desviación de $C_{kA} - P_{kA}$ | 7,972e-03 | 0,000e+00 | 1,910e-02 | 1,720e-02 |
| Desviación de $\lambda_k$ | 1,952e-04 | 4,441e-16 | 2,451e-02 | 2,449e-02 |
| Mínimo de $\lambda_k$ | 1,1498 | 1,1500 | 1,1288 | 1,1294 |
