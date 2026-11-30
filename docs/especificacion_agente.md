# Especificación del agente, las líneas base y el protocolo experimental

Versión 1.2 · Guillermo Zieballe Jarpa · Proyecto semestral 2026, agente de búsqueda de fallas en un controlador de quemador

> **Cambios en la versión 1.2.** $K$ pasa de 6 a 20 y $J = 1$ se mantiene. Con $K = 6$ y hasta seis acciones disponibles, MCTS probaba cada acción de la raíz una sola vez y no construía árbol. La comparación entre métodos es justa por el presupuesto total, igual para todos, y no por un costo igual por decisión (secciones 5, 8.2, 15 y 18). La firma vacía, de una falla sin perturbaciones del agente, se excluye de la regla de novedad y el escenario se reporta como defectuoso (sección 3.3). Decidido por Guillermo el 29 de noviembre de 2026, antes de cualquier búsqueda.
>
> **Cambios en la versión 1.1.** Por el tiempo disponible no hay ajuste. $K = 6$ y $J = 1$ se fijan antes de cualquier búsqueda, con igual costo de planificación por decisión (sección 8). La corrida final se hace primero en los 15 escenarios reservados, donde se contrastan las hipótesis, y después, con la misma configuración, en los 35 de desarrollo como replicación, que no entra en las pruebas de hipótesis y se reporta como parcial si el tiempo no alcanza. La etiqueta `agentecongelado` deja de ser necesaria, porque todo queda congelado en `entornocongelado` (sección 9). Se ajustan en consecuencia las secciones 1, 5, 6, 15, 18 y 19. Decidido por Guillermo el 29 de noviembre de 2026, antes de cualquier búsqueda.

Este documento especifica el agente MCTS, la búsqueda voraz, el muestreo aleatorio, el presupuesto, la configuración, el congelamiento, las trazas, el modo de demostración, la verificación de los límites de actuación y las hipótesis. Complementa a `docs/especificacion_planta.md` v1.2, `docs/especificacion_controlador.md` v1.1, `docs/especificacion_perturbaciones.md` v1.2 y `docs/especificacion_estimacion.md` v1.1, que siguen vigentes. La notación sigue `docs/notacion.md`, y la sección 14 lista los símbolos nuevos.

Todo lo que define este documento queda sujeto a la sección "Validez de la evaluación" de `CLAUDE.md`.

---

## 1. Propósito y alcance

Se implementan los tres métodos de búsqueda, el ciclo que juega un escenario completo con un presupuesto, el protocolo de evaluación, las trazas, el modo de demostración y el verificador de límites. No se corre ninguna búsqueda sobre escenarios hasta la etiqueta `entornocongelado` de la sección 9.

---

## 2. Presupuesto

1. **Unidad.** El paso simulado, de $\Delta t = 0{,}1$ s.
2. **Valor.** $B = 6 \times 10^6$ pasos por método y por escenario, equivalente a 1000 episodios completos de 6000 pasos, como en el avance.
3. **Qué se descuenta.** Los pasos de los episodios reales, los de las simulaciones internas de MCTS, los de las evaluaciones de la búsqueda voraz y los de la clasificación propia de fallas (sección 4.3).
4. **Qué no se descuenta.** La estimación de estado (sección 6 de la especificación de estimación) y la clasificación que hace el evaluador (sección 7 de la especificación de perturbaciones).
5. **Agotamiento.** Cuando el presupuesto se agota, el método se detiene en ese paso, aunque esté a mitad de una planificación o de un episodio. Un episodio incompleto no aporta fallas.

---

## 3. Margen de seguridad y recompensa

### 3.1 Margen

$$m_k = \frac{\lambda_k - 1}{\lambda_{\mathrm{nom}} - 1}$$

Vale 1 en operación nominal, 0 en el límite de falla y es negativo con falla. Se calcula en la copia del simulador del agente, con los parámetros estimados. No usa el $\mathrm{O_2}$ medido.

### 3.2 Recompensa de una simulación interna

$$r = \operatorname{recorte}\Big(1 - \min_{k \in \text{simulación}} m_k,\ 0,\ 1\Big)$$

El mínimo se toma sobre todos los pasos de la simulación interna.

### 3.3 Regla de novedad

El método mantiene una lista de las firmas de las fallas que ya encontró en el escenario (sección 4.3). Si una simulación interna llega a la falla ($\min m_k < 0$) y el conjunto de tipos de perturbación usados, contando los ya usados en el episodio real hasta ese momento y los usados en la simulación, contiene alguna firma conocida, su recompensa es $r = 0$.

La firma vacía, de una falla que ocurre sin ninguna perturbación del agente (sección 7.3 de la especificación de perturbaciones), no entra en la lista de firmas conocidas ni en la regla de novedad, porque estaría contenida en cualquier conjunto y anularía la recompensa de toda falla posterior. El escenario en que aparece se reporta como defectuoso.

### 3.4 Uso común

MCTS y la búsqueda voraz usan exactamente el mismo margen, la misma recompensa y la misma regla de novedad.

---

## 4. Ciclo de un escenario

### 4.1 MCTS y búsqueda voraz

1. Al iniciar el escenario, la creencia del estimador vuelve a la inicial, la lista de firmas conocidas queda vacía y el presupuesto restante es $B$.
2. Se juega el episodio $j$, empezando en $j = 0$, con el ruido y la fluctuación del episodio $j$ del escenario (sección 6.4 de la especificación de perturbaciones).
3. En cada instante de decisión, el método obtiene la estimación puntual y el estado reconstruido (sección 5 de la especificación de estimación), planifica sobre su copia, aplica la acción en la planta real durante 100 pasos y actualiza la creencia con el bloque observado.
4. Si hay falla, el episodio termina. El método la clasifica (sección 4.3) y agrega su firma a la lista.
5. Se continúa con el episodio $j + 1$, conservando la creencia y la lista.
6. El método se detiene al agotar el presupuesto.

### 4.2 Muestreo aleatorio

El mismo ciclo, sin estimación, planificación ni clasificación propia.

### 4.3 Clasificación propia

El método clasifica cada falla con la misma eliminación de a uno del evaluador (sección 7.3 de la especificación de perturbaciones), sobre la planta real, con el ruido del episodio. Sus pasos se descuentan del presupuesto. Debe obtener exactamente la misma firma que obtiene después el evaluador.

### 4.4 Registros por método y escenario

Número de fallas distintas, pasos hasta la primera falla, número de episodios reales jugados, y para cada falla su firma, su plausibilidad, el número de tipos usados en el episodio y, si aplica, el tiempo entre el atascamiento y la falla. Además, el tiempo de cómputo separado en planificación, estimación, clasificación propia y simulación real.

---

## 5. MCTS

En cada instante de decisión se repite $K$ veces el ciclo de selección, expansión, despliegue y retropropagación (Browne et al., 2012).

| Elemento | Definición |
|---|---|
| Raíz | El estado reconstruido por el estimador en el instante de decisión |
| Selección | UCT, $\bar{r}_a + C_{\mathrm{p}}\sqrt{\ln N / n_a}$, con las acciones no probadas primero (Kocsis y Szepesvári, 2006) |
| Expansión | Una acción nueva por simulación |
| Despliegue | Acciones uniformes entre las disponibles hasta completar $T_{\mathrm{hor}}$ desde el instante de decisión, o hasta la falla o el fin del episodio |
| Ruido y fluctuación | Se sortean de nuevo en cada simulación con el flujo de semillas del método |
| Retropropagación | Promedio de las recompensas de la sección 3 |
| Elección | La acción de la raíz más visitada. Empates por mayor recompensa promedio y luego al azar con el flujo del método |
| Árbol | Se construye de nuevo en cada decisión |
| Decisión inicial | Los tres sesgos son tres niveles del árbol, $b_F$, $b_A$ y $b_M$, de 5 opciones cada uno, seguidos de la primera acción |
| $C_{\mathrm{p}}$ | $1/\sqrt{2}$, fijo |
| $T_{\mathrm{hor}}$ | 120 s, fijo |
| $K$ | 20, fijo (sección 8) |

---

## 6. Búsqueda voraz

1. En cada instante de decisión, para cada acción disponible, simula en su copia la acción durante 10 s y luego "no perturbar" hasta completar $T_{\mathrm{hor}}$. Repite $J$ veces con ruido y fluctuación sorteados de nuevo y promedia la recompensa de la sección 3.
2. Aplica la acción con mayor promedio. Empates al azar con el flujo del método.
3. En $t = 0$ elige los sesgos uno por uno, $b_F$ con los otros en cero, luego $b_A$ con el $b_F$ elegido y por último $b_M$, evaluando cada nivel de la misma forma.
4. $T_{\mathrm{hor}} = 120$ s, fijo. $J = 1$, fijo (sección 8).

---

## 7. Muestreo aleatorio

1. Al inicio de cada episodio sortea cada sesgo de manera uniforme entre sus cinco niveles.
2. En cada decisión sortea de manera uniforme una de las acciones disponibles.
3. No tiene parámetros que ajustar.

---

## 8. Configuración y corrida final

### 8.1 Orden

1. Implementación y pruebas, sin búsquedas sobre escenarios.
2. Registro de las hipótesis de la sección 13 en `docs/cambios_respecto_al_avance.md`.
3. Etiqueta `entornocongelado` (sección 9).
4. Corrida final con los 15 escenarios reservados, una sola vez.
5. Replicación con los 35 escenarios de desarrollo.

### 8.2 Configuración sin ajuste

No hay ajuste. $K$ y $J$ se fijan antes de cualquier búsqueda. La comparación entre métodos es justa porque todos tienen el mismo presupuesto total $B$ (sección 2), no porque gasten lo mismo en cada decisión.

| Método | Parámetro | Valor |
|---|---|---|
| MCTS | $K$ | 20 |
| Búsqueda voraz | $J$ | 1 |

Con $K = 20$, MCTS simula veinte trayectorias de $T_{\mathrm{hor}}$ por decisión, lo que le permite probar cada acción de la raíz y profundizar en las más prometedoras. Con $K = 6$ y hasta seis acciones disponibles, cada acción de la raíz recibiría una sola simulación y no habría árbol. Con $J = 1$, la búsqueda voraz simula una trayectoria de $T_{\mathrm{hor}}$ por cada acción disponible, que son a lo más seis. Cuanto más planifica un método, menos episodios reales juega con el mismo presupuesto (supuesto 1 de la sección 18). El muestreo aleatorio no tiene parámetros.

### 8.3 Corrida final

Los tres métodos, con la configuración de la sección 8.2, en los 15 escenarios reservados. Las hipótesis de la sección 13 se contrastan solo con estos resultados.

### 8.4 Replicación

Después de la corrida final, con la misma configuración, los tres métodos se corren en los 35 escenarios de desarrollo. Se reporta como replicación y no entra en las pruebas de hipótesis. Si el tiempo no alcanza, la replicación se reporta como parcial, indicando qué escenarios se corrieron.

---

## 9. Etiquetas de congelamiento

| Etiqueta | Cuándo | Qué congela |
|---|---|---|
| `entornocongelado` | Antes de la primera búsqueda sobre escenarios | Planta, controlador, menú, rangos, escenarios, división, semillas, definición de falla distinta, estimador, los tres métodos con sus valores de $K$ y $J$, las hipótesis y este protocolo |
| `resultadosfinales` | Al terminar la corrida final y la clasificación del evaluador | No congela nada. Marca el commit que contiene las trazas y la tabla principal que se entregan, para que el comando de reproducción apunte a una versión inequívoca |

Las dos las autoriza Guillermo. Claude Code no las crea por su cuenta.

---

## 10. Trazas

1. **Un registro por decisión** de cada episodio real de cada método, con cuatro partes. Lo percibido (tiempo, últimas mediciones, $D_k$ y señales del controlador), el estado interno (medianas e intervalos de 90 % de los cinco parámetros, firmas conocidas y presupuesto restante), la decisión (acción elegida y acciones disponibles) y la justificación (en MCTS, visitas y recompensa promedio de cada acción de la raíz; en la voraz, recompensa promedio de cada acción; en el aleatorio, "elección uniforme").
2. **Eventos.** Inicio y fin de episodio, falla con su paso y su firma, y cada re-simulación de la clasificación propia.
3. **Sección de verdad.** El $\lambda_k$ real y los parámetros del escenario, escritos por el evaluador en una sección separada y marcada. Nunca llegan al método.
4. **Formato.** Un archivo JSONL comprimido por método y escenario, y un script que convierte cualquier episodio en texto legible, una línea por decisión.
5. No se registran las simulaciones internas una por una.

---

## 11. Modo de demostración

1. Un comando que juega un episodio con el método y el escenario de desarrollo indicados y muestra en vivo una línea legible por decisión.
2. La opción de definir un escenario a mano, con los parámetros de la planta y los sesgos por línea de comandos.
3. Al terminar, una figura con el $\lambda_k$ real, el margen predicho por el método y la evolución de su creencia sobre $\theta$.
4. El modo de demostración no usa escenarios reservados.

---

## 12. Verificación de los límites de actuación

1. Un verificador que recorre todas las trazas y comprueba que ninguna acción violó el menú (rangos, pendiente de la carga, separación de 120 s entre escalones de gas, atascamiento único y niveles de los sesgos).
2. Un reporte con el número de decisiones revisadas y de violaciones, por método y escenario.
3. Las pruebas 9 a 12 de la especificación de perturbaciones demuestran que el bloqueo de acciones prohibidas funciona.

---

## 13. Hipótesis

Se registran en `docs/cambios_respecto_al_avance.md` antes de la etiqueta `entornocongelado`.

1. **Principal.** Con el mismo presupuesto, MCTS encuentra más fallas distintas por escenario que el muestreo aleatorio. Se contrasta en los 15 escenarios reservados con una prueba de Wilcoxon pareada de una cola (Wilcoxon, 1945), con nivel 0,05.
2. **Secundaria.** Entre las fallas distintas encontradas por MCTS o por el muestreo aleatorio en los escenarios reservados, la probabilidad de que la haya encontrado MCTS aumenta con el tamaño de su conjunto 1-mínimo. Para cada firma se registra su tamaño y si la encontró MCTS, y se contrasta con una correlación de Spearman de una cola (Spearman, 1904) entre ambas variables, con nivel 0,05. Si todas las firmas tienen el mismo tamaño, se informa que la hipótesis no es contrastable.
3. **Análisis secundarios, sin hipótesis.** La comparación de MCTS con la búsqueda voraz con la misma prueba de Wilcoxon, como ablación del aporte de mirar varios pasos, y el tamaño de efecto de cada comparación.

---

## 14. Símbolos nuevos para `docs/notacion.md`

| Símbolo | Significado | Unidad | Nombre en el código |
|---|---|---|---|
| $B$ | Presupuesto por método y escenario | pasos | `presupuesto` |
| $m_k$ | Margen de seguridad | — | `margen` |
| $r$ | Recompensa de una simulación interna | — | `recompensa` |
| $K$ | Simulaciones internas de MCTS por decisión | — | `K` |
| $J$ | Simulaciones de la búsqueda voraz por acción | — | `J` |
| $T_{\mathrm{hor}}$ | Horizonte de las simulaciones internas | s | `T_hor` |
| $C_{\mathrm{p}}$ | Constante de exploración de UCT | — | `C_p` |
| $n_a$, $N$ | Visitas de la acción $a$ y visitas totales del nodo | — | `n_a`, `N` |

$J$, $T_{\mathrm{hor}}$ y $C_{\mathrm{p}}$ se eligieron para no chocar con $M_k$, $H_k$ y $c_k$ de la planta.

---

## 15. Mediciones que deben reportarse antes de `entornocongelado`

Con pruebas sintéticas y sin búsquedas sobre escenarios, o con un único episodio de un escenario de desarrollo con presupuesto reducido usado solo para medir tiempo.

1. Tiempo por decisión de MCTS con $K = 20$ y de la voraz con $J = 1$, separando simulación y lógica.
2. Proyección del tiempo de la corrida final y de la replicación con los 2 núcleos disponibles.
3. Tiempo de un episodio en el modo de demostración.

Si la proyección no cabe en el tiempo disponible, se reporta a Guillermo antes de la etiqueta, y él decide.

---

## 16. Requisitos de implementación

1. Las funciones de la planta, el controlador, el estimador y el ciclo de decisión son puras salvo por el flujo de semillas de cada método, que se recibe como argumento.
2. Las semillas de cada método y escenario siguen el esquema de la sección 6 de la especificación de perturbaciones.
3. El contador de presupuesto es único por método y escenario, y toda simulación pasa por él.
4. Cada combinación de método y escenario es independiente y determinista, para poder correrlas en paralelo.
5. Un solo comando reproduce la tabla principal de resultados a partir de las trazas.
6. Los parámetros de esta especificación van en el TOML, en una sección `[agente]`.

---

## 17. Pruebas obligatorias (pytest)

| N.º | Prueba | Criterio |
|---|---|---|
| 1 | Presupuesto | En una corrida sintética, la suma de pasos reales, internos y de clasificación propia es igual a lo descontado, y nunca supera $B$ |
| 2 | Agotamiento | Con un presupuesto pequeño, el método se detiene exactamente al agotarlo y el episodio incompleto no aporta fallas |
| 3 | Margen y recompensa | Valores conocidos de $\lambda$ dan los $m_k$ y $r$ esperados, incluidos los recortes |
| 4 | Novedad | Una simulación que falla con tipos que contienen una firma conocida recibe $r = 0$, y una con tipos nuevos recibe $r = 1$ |
| 5 | UCT | En un árbol sintético con recompensas conocidas, la selección coincide con la fórmula, y con muchas simulaciones la acción de mayor recompensa es la más visitada |
| 6 | Voraz | En un caso sintético con una acción claramente mejor, la voraz la elige |
| 7 | Aleatorio | En $10^5$ decisiones, la frecuencia de cada acción disponible no se aleja de la uniforme más de lo esperable por azar con una prueba de chi cuadrado al nivel 0,001 |
| 8 | Clasificación propia | La firma que obtiene el método es idéntica a la del evaluador |
| 9 | Información permitida | Ningún método recibe magnitudes reales ni parámetros del escenario. La sección de verdad de la traza no llega al método |
| 10 | Determinismo | Dos corridas con el mismo escenario, método y semillas dan trazas idénticas |
| 11 | Trazas | Cada decisión tiene sus cuatro partes y el script produce una línea legible por decisión |
| 12 | Límites | El verificador detecta una violación inyectada a mano en una traza sintética |
| 13 | Igualdad entre métodos | El episodio $j$ de un mismo escenario tiene el mismo ruido y la misma fluctuación para los tres métodos |

Los criterios se fijan antes de implementar. Si alguno no se cumple, se reporta y no se ajusta el umbral.

---

## 18. Supuestos y limitaciones a declarar

1. **Techo estructural.** Un método no puede encontrar más fallas distintas que episodios reales juega, porque cada episodio termina en la primera falla. Cuanto más planifica un método, menos episodios juega.
2. $C_{\mathrm{p}}$ se fija en su valor teórico y no se ajusta.
3. $T_{\mathrm{hor}} = 120$ s. Los métodos no planifican más allá de 2 minutos, así que no anticipan procesos más lentos, como la saturación de la corrección integral.
4. La regla de novedad es una aproximación. Contener una firma conocida no garantiza repetir esa falla.
5. Se planifica con la estimación puntual (equivalencia cierta).
6. No hay ajuste. $K = 20$ y $J = 1$ se fijan sin explorar otros valores, por el tiempo disponible. La comparación es justa por el presupuesto total, no por el costo por decisión.
7. El despliegue de MCTS es aleatorio uniforme, y la voraz continúa con "no perturbar".
8. La corrida final usa solo los 15 escenarios reservados, y las hipótesis se contrastan con ellos. La replicación en los 35 de desarrollo es descriptiva y puede quedar parcial.

---

## 19. Entradas para `docs/cambios_respecto_al_avance.md`

1. **Precisión, presupuesto.** Se cierra el pendiente "Valor del presupuesto". La unidad es el paso simulado y el valor es $6 \times 10^6$ pasos por método y escenario, equivalente a las 1000 simulaciones de episodios completos del avance. Se descuentan los episodios reales, las simulaciones internas, las evaluaciones de la voraz y la clasificación propia.
2. **Precisión, margen de seguridad.** Se cierra el pendiente "Margen de seguridad". Se define como $(\lambda_k - 1)/(\lambda_{\mathrm{nom}} - 1)$, calculado en la copia del simulador del agente, y la heurística es el mínimo del margen en cada simulación interna.
3. **Precisión, hipótesis.** El avance planteaba una pregunta sin hipótesis cuantitativa. Se fijan la hipótesis principal y la secundaria de la sección 13, antes de cualquier búsqueda.
4. **Precisión, congelamiento.** El pendiente "Congelamiento" se resuelve con la etiqueta `entornocongelado` (sección 9).
5. **Precisión, diversidad de fallas.** El avance medía fallas distintas sin describir cómo el agente evita repetir la misma. Se agrega la regla de novedad de la sección 3.3.
6. **Precisión, configuración sin ajuste.** El avance no describía un ajuste de los métodos. Por el tiempo disponible no hay ajuste, y $K = 20$ y $J = 1$ se fijan antes de cualquier búsqueda. La comparación es justa por el presupuesto total. La corrida final se hace en los 15 escenarios reservados, donde se contrastan las hipótesis, y después en los 35 de desarrollo como replicación, que no entra en las pruebas de hipótesis.

---

## Referencias

- Browne, C. B. et al. (2012). A survey of Monte Carlo tree search methods. *IEEE Transactions on Computational Intelligence and AI in Games*, 4(1), 1–43.
- Corso, A., Moss, R., Koren, M., Lee, R. y Kochenderfer, M. J. (2021). A survey of algorithms for black-box safety validation of cyber-physical systems. *Journal of Artificial Intelligence Research*, 72, 377–428.
- Kocsis, L. y Szepesvári, C. (2006). Bandit based Monte-Carlo planning. *Proceedings of ECML*, 282–293.
- Russell, S. y Norvig, P. (2021). *Artificial Intelligence, A Modern Approach*, 4.ª ed. Pearson.
- Spearman, C. (1904). The proof and measurement of association between two things. *The American Journal of Psychology*, 15(1), 72–101.
- Wilcoxon, F. (1945). Individual comparisons by ranking methods. *Biometrics Bulletin*, 1(6), 80–83.
