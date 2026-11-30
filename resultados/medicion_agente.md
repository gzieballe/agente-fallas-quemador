# Mediciones de la sección 15 (especificacion_agente.md v1.2)

Generado por `scripts/medicion_agente.py`. Equipo Intel64 Family 6 Model 78 Stepping 3, GenuineIntel, Python 3.14.3. Escenarios sintéticos con los parámetros nominal, mínimo y máximo de las pruebas de estimación. No se usó ningún escenario de la división. $K = 20$, $J = 1$, $B = 6 \times 10^6$ pasos.

## 1. Tiempo por decisión

Un episodio completo por método y escenario sintético. *Simulación* son los pasos de la copia y de la planta real. *Lógica* es el resto, árbol o comparación de acciones, recompensas, estimación y reconstrucción del estado. La decisión en t = 0 incluye la elección de los sesgos (tres árboles más en MCTS, 15 niveles en la voraz).

| Método | Escenario | Decisiones | Pasos por decisión | Simulación por decisión (s) | Lógica por decisión (s) | Episodio (s) | µs por paso de presupuesto |
|---|---|---|---|---|---|---|---|
| mcts | nominal | 60 | 23089 | 0,521 | 0,031 | 33,1 | 23,9 |
| mcts | minimo | 60 | 23091 | 0,519 | 0,031 | 33,0 | 23,8 |
| mcts | maximo | 60 | 23100 | 0,628 | 0,032 | 39,6 | 28,6 |
| voraz | nominal | 60 | 3920 | 0,081 | 0,010 | 5,5 | 23,3 |
| voraz | minimo | 60 | 3943 | 0,083 | 0,010 | 5,6 | 23,5 |
| voraz | maximo | 60 | 4423 | 0,118 | 0,012 | 7,8 | 29,2 |
| aleatorio | nominal | 60 | 100 | 0,002 | 0,000 | 0,1 | 21,8 |
| aleatorio | minimo | 60 | 100 | 0,002 | 0,000 | 0,1 | 22,5 |
| aleatorio | maximo | 60 | 100 | 0,003 | 0,000 | 0,2 | 27,1 |

Eficiencia con 2 procesos, aceleración medida 1,72 (dos trabajos iguales de 40 episodios, 10,3 s en serie y 6,0 s en paralelo).

Clasificación del evaluador de una falla sintética con 6 tipos usados, 9 simulaciones, 0,39 s.

## 2. Proyección con 2 núcleos

Cada corrida de un método en un escenario consume exactamente $B$ pasos, así que su tiempo es $B$ por el costo medio por paso de presupuesto medido arriba (promedio de los tres escenarios sintéticos). El aleatorio suma la clasificación del evaluador, que no se descuenta y depende del número de fallas. El tiempo de pared es el tiempo de CPU dividido por la aceleración medida, 1,72.

| Método | µs por paso | Minutos por escenario |
|---|---|---|
| mcts | 25,4 | 2,5 |
| voraz | 25,3 | 2,5 |
| aleatorio | 23,8 | 2,4 |

| Fallas del aleatorio por escenario | Corrida final, 15 escenarios (h) | Replicación, 35 escenarios (h) | Total (h) |
|---|---|---|---|
| 0 | 1,1 | 2,5 | 3,6 |
| 250 | 1,3 | 3,1 | 4,4 |
| 1000 | 2,0 | 4,7 | 6,7 |

## 3. Modo de demostración

Un episodio de MCTS en el escenario sintético nominal, con su clasificación propia si hay falla, 34,9 s.

Tiempo total de esta medición, 3,0 min.
