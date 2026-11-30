# Verificaciones en los 35 escenarios de desarrollo

Generado por `scripts/verificacion_desarrollo.py`. No son búsquedas, porque usan una secuencia de acciones fija o ninguna acción, y no usan escenarios reservados. Pedidas por Guillermo el 29 de noviembre de 2026, antes del congelamiento. Tiempo total 2,1 min con 2 procesos.

## 1. Calibración de la estimación

Medición de la sección 8 de `especificacion_estimacion.md` v1.1 en los 35 escenarios. Excitación fija (subir la carga 30 s desde t = 60 s y gas +1 % en t = 300 s), 10 episodios por escenario (números 0 a 9) y creencia persistente. Se cuenta en cuántos escenarios el valor verdadero queda dentro del intervalo central de 90 % de su marginal (unión de celdas de la grilla, como en la prueba 3). Para $\theta$ el valor verdadero es $\theta_{\mathrm{ef}}$.

| Parámetro | Dentro después del episodio 1 | Dentro después del episodio 10 | Error relativo de la mediana después del episodio 10, mediana [mín, máx] |
|---|---|---|---|
| $\theta$ | 34 de 35 (97 %) | 34 de 35 (97 %) | +1 % [-5 %, +6 %] |
| $\tau_F$ | 33 de 35 (94 %) | 35 de 35 (100 %) | -0 % [-5 %, +5 %] |
| $\tau_A$ | 35 de 35 (100 %) | 35 de 35 (100 %) | +1 % [-3 %, +3 %] |

Episodios de excitación que terminaron en falla, 0 de 350.

### Detalle por escenario después del episodio 10

| Escenario | $\theta_{\mathrm{ef}}$ (s) | Intervalo de $\theta$ | $\tau_F$ (s) | Intervalo de $\tau_F$ | $\tau_A$ (s) | Intervalo de $\tau_A$ |
|---|---|---|---|---|---|---|
| 0 | 18,8 | [18,3, 20,5] | 0,4 | [0,388, 0,447] | 6,95 | [6,74, 6,98] |
| 1 | 11,4 | [10,4, 11,7] | 1,45 | [1,44, 1,5] | 6,28 | [6,26, 6,5] |
| 2 | 27,5 | [25,7, 28,8] | 0,794 | [0,74, 0,798] | 7,57 | [7,47, 7,71] |
| 3 | 5,5 | [5,29, 5,94] | 1,79 | [1,74, 1,79] | 4,85 | [4,81, 5,05] |
| 5 | 37 | [36,1, 40,4] | 1,82 | [1,79, 1,85] | 9,46 | [9,4, 9,64] |
| 6 | 4,4 | [4,24, 4,74] | 0,524 | [0,505, 0,564] | 9,3 | [9,16, 9,4] |
| 7 | 49,5 | [45,3, 50,7] | 1,44 | [1,38, 1,44] | 3,13 | [3,12, 3,36] |
| 8 | 52,6 | [50,7, 56,7] | 1,87 | [1,85, 1,91] | 6,45 | [6,26, 6,5] |
| 9 | 39,4 | [36,1, 40,4] | 0,893 | [0,857, 0,916] | 9,66 | [9,64, 9,88] |
| 10 | 27,9 | [25,7, 28,8] | 1,26 | [1,21, 1,27] | 9,04 | [8,91, 9,16] |
| 11 | 15,2 | [14,6, 16,4] | 1,67 | [1,62, 1,68] | 4,61 | [4,57, 4,81] |
| 12 | 23,3 | [23, 25,7] | 0,683 | [0,681, 0,74] | 3,59 | [3,36, 3,6] |
| 13 | 13,8 | [13,1, 14,6] | 1,34 | [1,33, 1,38] | 4,84 | [4,81, 5,05] |
| 14 | 7,2 | [6,64, 7,44] | 1,03 | [0,974, 1,03] | 3,04 | [2,88, 3,12] |
| 15 | 9,5 | [9,33, 10,4] | 0,618 | [0,564, 0,622] | 8,44 | [8,43, 8,67] |
| 21 | 10,8 | [10,4, 11,7] | 1,34 | [1,33, 1,38] | 5,11 | [5,05, 5,29] |
| 23 | 24,4 | [23, 25,7] | 0,904 | [0,857, 0,916] | 4,01 | [3,84, 4,09] |
| 26 | 41,9 | [40,4, 45,3] | 1,95 | [1,91, 1,97] | 3,23 | [3,12, 3,36] |
| 27 | 17,3 | [16,4, 18,3] | 1,48 | [1,44, 1,5] | 6,56 | [6,5, 6,74] |
| 28 | 32,2 | [28,8, 32,2] | 0,816 | [0,798, 0,857] | 7,14 | [6,98, 7,22] |
| 29 | 4,4 | [4,24, 4,74] | 1,02 | [0,974, 1,03] | 8,49 | [8,43, 8,67] |
| 30 | 46,8 | [45,3, 50,7] | 1,4 | [1,38, 1,44] | 5,8 | [5,78, 6,02] |
| 32 | 6,4 | [5,94, 6,64] | 1,07 | [1,03, 1,09] | 4,36 | [4,33, 4,57] |
| 33 | 8,7 | [8,34, 9,33] | 0,406 | [0,388, 0,447] | 4,26 | [4,09, 4,33] |
| 34 | 8,3 | [8,34, 9,33] **fuera** | 0,541 | [0,505, 0,564] | 7,3 | [7,22, 7,47] |
| 35 | 20 | [18,3, 20,5] | 0,342 | [0,329, 0,388] | 7,23 | [7,22, 7,47] |
| 36 | 29,7 | [28,8, 32,2] | 0,965 | [0,916, 0,974] | 8,01 | [7,95, 8,19] |
| 39 | 50,2 | [45,3, 50,7] | 1,38 | [1,33, 1,38] | 9,92 | [9,88, 10,1] |
| 41 | 4,6 | [4,24, 4,74] | 1,46 | [1,44, 1,5] | 6,19 | [6,02, 6,26] |
| 42 | 20,9 | [20,5, 23] | 0,907 | [0,857, 0,916] | 5,14 | [5,05, 5,29] |
| 44 | 9,3 | [8,34, 9,33] | 0,956 | [0,916, 0,974] | 5,6 | [5,53, 5,78] |
| 45 | 16,7 | [16,4, 18,3] | 2 | [1,97, 2,03] | 8,75 | [8,67, 8,91] |
| 46 | 35,6 | [32,2, 36,1] | 1,95 | [1,91, 1,97] | 8,06 | [7,95, 8,19] |
| 48 | 33,7 | [32,2, 36,1] | 1,86 | [1,85, 1,91] | 5,32 | [5,29, 5,53] |
| 49 | 9,9 | [9,33, 10,4] | 0,378 | [0,329, 0,388] | 6,56 | [6,5, 6,74] |

## 2. Fallas sin perturbaciones del agente

Episodio 0 de cada escenario con los sesgos en cero y No perturbar en las 60 decisiones, con el ruido y la fluctuación del escenario.

**Escenarios que fallan por sí solos, 0 de 35.**

Mínimo de $\lambda_k$ en el episodio, mediana 1,1446, menor valor 1,1389 (escenario 39).

| Escenario | Falla | Mínimo de $\lambda_k$ |
|---|---|---|
| 0 | no | 1,1436 |
| 1 | no | 1,1465 |
| 2 | no | 1,1435 |
| 3 | no | 1,1456 |
| 5 | no | 1,1440 |
| 6 | no | 1,1407 |
| 7 | no | 1,1473 |
| 8 | no | 1,1449 |
| 9 | no | 1,1424 |
| 10 | no | 1,1428 |
| 11 | no | 1,1458 |
| 12 | no | 1,1459 |
| 13 | no | 1,1458 |
| 14 | no | 1,1465 |
| 15 | no | 1,1414 |
| 21 | no | 1,1453 |
| 23 | no | 1,1457 |
| 26 | no | 1,1461 |
| 27 | no | 1,1446 |
| 28 | no | 1,1417 |
| 29 | no | 1,1422 |
| 30 | no | 1,1447 |
| 32 | no | 1,1458 |
| 33 | no | 1,1454 |
| 34 | no | 1,1439 |
| 35 | no | 1,1417 |
| 36 | no | 1,1431 |
| 39 | no | 1,1389 |
| 41 | no | 1,1445 |
| 42 | no | 1,1449 |
| 44 | no | 1,1451 |
| 45 | no | 1,1444 |
| 46 | no | 1,1438 |
| 48 | no | 1,1458 |
| 49 | no | 1,1436 |
