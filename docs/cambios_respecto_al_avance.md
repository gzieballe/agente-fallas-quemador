# Cambios respecto al avance

Registro de todo lo que difiere del avance entregado el 19 de octubre de 2026. El enunciado exige justificar por escrito cualquier cambio en la medida de desempeño, y este archivo sirve de base para la sección correspondiente del informe. Cada entrada indica qué decía el avance, qué se hace ahora y por qué.

Las entradas se agrupan en tres tipos. Los **cambios** modifican algo declarado. Las **precisiones** concretan algo que el avance dejaba abierto o ambiguo, sin cambiar su sentido. Los **pendientes** son decisiones previstas que todavía no se toman.

---

## 1. Cambios

### 1.1 Definición de falla

| | |
|---|---|
| **Avance** | Falla cuando el margen de seguridad es menor que cero, por "$\mathrm{O_2}$ en gases bajo el límite inferior o pérdida del indicador de estabilidad de llama" |
| **Ahora** | Falla cuando la razón de aire real es menor que uno, $\lambda_k < 1$, evaluada sobre el estado verdadero de la planta y nunca sobre la medición |
| **Justificación** | La redacción del avance era ambigua entre el $\mathrm{O_2}$ real y el medido. Si la falla se evaluara sobre la medición, un sesgo del analizador produciría fallas que no existen físicamente, y el agente aprendería a engañar al instrumento en lugar de encontrar condiciones peligrosas. La mezcla rica es la condición que los límites cruzados deben impedir (Lipták, 2006, p. 1577) y la que puede acumular combustible sin quemar |
| **Fecha** | 28 de noviembre de 2026, antes de evaluar el agente |

### 1.2 Exclusión de la pérdida de llama

| | |
|---|---|
| **Avance** | La pérdida del indicador de estabilidad de llama era una segunda condición de falla |
| **Ahora** | Se excluye como tipo de falla y se declara como limitación del modelo |
| **Justificación** | La pérdida de llama ocurre principalmente cuando los reactantes salen del quemador más rápido de lo que avanza la llama, y depende del diseño del quemador (Baukal y Schwartz, 2003, sección 4.10). El modelo de orden reducido no representa velocidades ni geometría, de modo que cualquier umbral en $\lambda$ sería arbitrario. Además, la estabilidad con exceso de aire varía enormemente entre diseños de quemadores, desde límites cercanos al de inflamabilidad hasta miles de por ciento de exceso de aire (Baukal y Schwartz, 2003, p. 397) |
| **Consecuencia** | El criterio de fallas distintas del avance ("violan límites diferentes o difieren en su perturbación dominante") se aplica ahora solo por la perturbación dominante, ya que hay un único límite. La variedad de fallas proviene de los mecanismos que llevan a $\lambda_k < 1$ |
| **Fecha** | 28 de noviembre de 2026, antes de evaluar el agente |

### 1.3 Sensores del agente

| | |
|---|---|
| **Avance** | Los sensores incluían el indicador de estabilidad de llama y el margen de seguridad |
| **Ahora** | Se elimina el indicador de estabilidad de llama, en coherencia con 1.2. El margen de seguridad no es una medición directa, porque depende de $\lambda$ real, que el agente no observa. El agente lo calcula sobre su modelo interno |
| **Justificación** | Coherencia con 1.1 y 1.2, y con la clasificación del entorno como parcialmente observable |

### 1.4 Escalones de carga

| | |
|---|---|
| **Avance** | Incluía escalones de carga en el menú de perturbaciones |
| **Ahora** | Se reemplazan por rampas con pendiente máxima de 35 % de la capacidad por minuto |
| **Justificación** | El control de una caldera se diseña para cambios de carga de hasta 10 a 35 % por minuto (Lipták, 2006, p. 1574). Especificado en `especificacion_perturbaciones.md` v1.0, sección 3.5 |
| **Fecha** | 29 de noviembre de 2026, antes de evaluar el agente |

### 1.5 Plausibilidad

| | |
|---|---|
| **Avance** | Definía como métrica secundaria la log-probabilidad media de las secuencias que causan cada falla |
| **Ahora** | Se reemplaza por el número de tipos del conjunto 1-mínimo y el tamaño relativo de sus sesgos |
| **Justificación** | No hay datos para asignar probabilidades a las perturbaciones. Por ejemplo, ninguna fuente da frecuencias de atascamiento de dámperes. Especificado en `especificacion_perturbaciones.md` v1.0, sección 7.5 |
| **Fecha** | 29 de noviembre de 2026, antes de evaluar el agente |

---

## 2. Precisiones

### 2.1 Presupuesto de simulaciones

| | |
|---|---|
| **Avance** | "Número de fallas distintas encontradas en un presupuesto total de 1000 simulaciones" |
| **Ahora** | El presupuesto cuenta toda llamada al simulador, incluidas las simulaciones internas de planificación de MCTS y las evaluaciones de la búsqueda voraz |
| **Justificación** | Observación 1 de la profesora. Si las simulaciones internas no contaran, la comparación con el muestreo aleatorio quedaría sesgada a favor del agente |

### 2.2 Estructura del controlador

| | |
|---|---|
| **Avance** | "Controlador PID de la razón aire/combustible con límites cruzados" |
| **Ahora** | Control en cascada con límites cruzados y corrección de $\mathrm{O_2}$ solo integral. La corrección actúa sobre la fracción de $\mathrm{O_2}$ medida por el analizador, $\tilde{M}_k$, y ajusta la razón aire/combustible deseada, con un limitador. Selectores de mínimo y máximo implementan los límites cruzados sobre los caudales medidos. Los lazos de caudal de gas y aire se representan con bloques de primer orden de constantes $\tau_F$ y $\tau_A$ |
| **Justificación** | Es la estructura estándar del control de combustión en calderas (Lipták, 2006, pp. 1577 y 1615–1616). La corrección es solo integral porque, con selectores de límites cruzados, una acción proporcional reaccionaría a las subidas de $\mathrm{O_2}$ de cada cambio de carga y anularía la seguridad que entregan los selectores (Lipták, 2006, pp. 1615–1616). Un integrador puro es un caso particular del PID declarado en el avance. Su ganancia se calcula con la regla SIMC (Skogestad, 2003). Especificado en `especificacion_controlador.md` v1.0, sección 4 |

### 2.3 Modelo de la planta

| | |
|---|---|
| **Avance** | "Simulador de orden reducido de una cámara de combustión" |
| **Ahora** | Especificado en `especificacion_planta.md` v1.2. Combustible metano, $\mathrm{O_2}$ en base húmeda coherente con un analizador de zirconia in situ, $\lambda_{\mathrm{nom}} = 1{,}15$, cuatro bloques de primer orden y un retardo de transporte, todos con fuente y rango. Se excluye el lado de agua y vapor, y la demanda de fuego se trata como señal externa |
| **Justificación** | Observación 3 de la profesora, que pide justificar la plausibilidad física de parámetros y fallas. Cada valor tiene una fuente publicada, y la respuesta del modelo ante un escalón de gas (6,4 s hasta el 63 %) concuerda con la identificada en una caldera real (≈ 6,5 s, Pellegrinetti y Bentsman, 1996) |

### 2.4 Actuadores del agente

| | |
|---|---|
| **Avance** | Mencionaba "retardo o atascamiento del dámper" entre las acciones del agente |
| **Ahora** | El atascamiento del dámper se implementa como perturbación de la planta, $s_k$. La lentitud del dámper se representa variando $\tau_A$ entre escenarios. Se agregan como vías de error los sesgos de los medidores de caudal de gas y aire, $b_{kF}$ y $b_{kA}$, y el sesgo del analizador, $b_{kM}$, junto con el cambio de composición del gas, $c_k$ |
| **Justificación** | Sin sesgos en los medidores de caudal, los selectores compensan completamente un dámper atascado, porque el gas nunca sube por sobre lo que permite el aire medido. Especificado en `especificacion_controlador.md` v1.0, sección 3 |

### 2.5 Medidores de caudal

| | |
|---|---|
| **Avance** | No los mencionaba. Figuraban en la tabla de pendientes de este archivo |
| **Ahora** | La planta entrega los caudales medidos $\tilde{F}_k = (1 + b_{kF})\,F_k$ y $\tilde{A}_k = (1 + b_{kA})\,A_k$, instantáneos y con error multiplicativo, y los selectores de límites cruzados trabajan sobre ellos |
| **Justificación** | Pendiente resuelto con la sección 3 de `especificacion_controlador.md` v1.0. El error multiplicativo es coherente con la calibración relativa de la medición de aire que describe Lipták (2006, p. 1575) |

### 2.6 Sensores

| | |
|---|---|
| **Avance** | Listaba $\mathrm{O_2}$, caudales y carga |
| **Ahora** | Se agregan las señales internas del controlador ($u_k$, $\lambda_{\mathrm{sp},k}$, pedidos y consignas), sin dar acceso a ninguna magnitud real de la planta ni a los parámetros del escenario |
| **Justificación** | Corresponde a una prueba de caja gris (Corso et al., 2021, sección 2). Especificado en `especificacion_perturbaciones.md` v1.0, sección 5.4 |

### 2.7 Falla distinta

| | |
|---|---|
| **Avance** | Hablaba de la perturbación dominante |
| **Ahora** | La falla se caracteriza por su firma, el conjunto 1-mínimo de tipos de perturbación necesarios para la falla, obtenido por eliminación de a un tipo en el orden fijo $c$, $b_F$, $b_A$, $b_M$, $s$, $D^{\mathrm{ag}}$. Dos fallas de un mismo escenario son distintas si sus firmas son distintas. Cuando una falla tiene varias causas suficientes, la firma depende del orden y se declara como limitación |
| **Justificación** | Una falla puede necesitar varias perturbaciones a la vez. Sigue a Zeller y Hildebrandt (2002). Guillermo eligió la eliminación de a un tipo en lugar de la búsqueda exhaustiva de todos los conjuntos mínimos el 29 de noviembre de 2026, antes del congelamiento y sin haber corrido ninguna búsqueda. Especificado en `especificacion_perturbaciones.md` v1.1, sección 7 |

### 2.8 Número de escenarios

| | |
|---|---|
| **Avance** | Al menos 30 escenarios |
| **Ahora** | 50 escenarios, 35 de desarrollo y 15 reservados, sujeto a la medición de costo de la sección 10 de `especificacion_perturbaciones.md` v1.0 |
| **Justificación** | Da más potencia a la prueba pareada. Decidido antes de cualquier resultado |

### 2.9 Ruido y fluctuaciones de carga

| | |
|---|---|
| **Avance** | No fijaba el ruido de medición ni las fluctuaciones de carga |
| **Ahora** | El ruido de medición se fija con la repetibilidad de las fichas de los instrumentos. Las fluctuaciones de carga no controladas por el agente se implementan con el modelo identificado por Pellegrinetti y Bentsman (1996) con datos de planta |
| **Justificación** | Observación 3 de la profesora, que pide plausibilidad física. Especificado en `especificacion_perturbaciones.md` v1.0, secciones 4.2 y 4.3 |

### 2.10 Retardo del dámper

| | |
|---|---|
| **Avance** | Mencionaba el retardo del dámper entre las acciones del agente |
| **Ahora** | La lentitud del dámper se representa con $\tau_A$, oculto y sorteado por escenario, no como acción del agente |
| **Justificación** | Es una propiedad del equipo y no un evento. Especificado en `especificacion_perturbaciones.md` v1.0, sección 4.1 |

### 2.11 Ruido y fluctuación por episodio

| | |
|---|---|
| **Avance** | No distinguía entre escenario y episodio |
| **Ahora** | Un escenario fija los parámetros ocultos de la planta. Las secuencias de ruido de medición y de fluctuación de carga dependen del escenario y del número de episodio, y son las mismas para el episodio $j$ de cualquier método. Un episodio queda identificado por su escenario y su número de episodio, y la clasificación de fallas vuelve a simular con el ruido y la fluctuación de ese episodio |
| **Justificación** | Si el ruido se repitiera en todos los episodios de un escenario, repetir una secuencia de acciones daría datos idénticos, y la estimación de estado, que conserva su creencia entre episodios, contaría varias veces la misma información. Usar las mismas secuencias para el episodio $j$ de todos los métodos mantiene pareada la comparación. Decidido por Guillermo el 29 de noviembre de 2026, antes del congelamiento y sin búsquedas corridas. Especificado en `especificacion_perturbaciones.md` v1.2, sección 6.4 |

### 2.12 Estimación de estado

| | |
|---|---|
| **Avance** | Decía que el estado interno del agente es una estimación del estado de la planta y una copia del simulador, sin indicar el método |
| **Ahora** | La estimación se hace con un filtro de histograma por cadenas (Thrun, Burgard y Fox, 2005, cap. 4) sobre los cinco parámetros ocultos, y el agente planifica con sus medianas (Bar-Shalom y Tse, 1974) |
| **Justificación** | Responde a la observación 2 de la profesora. Se cierra el pendiente "Estimación de estado". Especificado en `especificacion_estimacion.md` v1.0 |

### 2.13 Presupuesto y estimación

| | |
|---|---|
| **Avance** | No trataba el costo de la estimación |
| **Ahora** | Complementa la entrada 2.1. Las simulaciones del estimador no se descuentan del presupuesto, y su tiempo de cómputo se reporta por separado para cada método |
| **Justificación** | Procesan datos observados sin explorar futuros hipotéticos y son iguales para MCTS y la búsqueda voraz. Especificado en `especificacion_estimacion.md` v1.0, sección 6 |

### 2.14 Valor del presupuesto

| | |
|---|---|
| **Avance** | "Número de fallas distintas encontradas en un presupuesto total de 1000 simulaciones" |
| **Ahora** | La unidad es el paso simulado y el valor es $B = 6 \times 10^6$ pasos por método y escenario, equivalente a las 1000 simulaciones de episodios completos del avance. Se descuentan los episodios reales, las simulaciones internas de MCTS, las evaluaciones de la búsqueda voraz y la clasificación propia de fallas |
| **Justificación** | Se cierra el pendiente "Valor del presupuesto". Contar pasos y no episodios hace comparable el costo de un episodio real con el de una simulación interna de 120 s. Especificado en `especificacion_agente.md` v1.2, sección 2 |

### 2.15 Margen de seguridad

| | |
|---|---|
| **Avance** | Nombraba un margen de seguridad como heurística sin definirlo |
| **Ahora** | $m_k = (\lambda_k - 1)/(\lambda_{\mathrm{nom}} - 1)$, calculado en la copia del simulador del agente con los parámetros estimados. La recompensa de una simulación interna es $r = \operatorname{recorte}(1 - \min_k m_k,\ 0,\ 1)$ |
| **Justificación** | Se cierra el pendiente "Margen de seguridad". Vale 1 en operación nominal y 0 en el límite de falla, y MCTS y la búsqueda voraz usan exactamente el mismo margen. Especificado en `especificacion_agente.md` v1.2, sección 3 |

### 2.16 Hipótesis

| | |
|---|---|
| **Avance** | Planteaba una pregunta sin hipótesis cuantitativa |
| **Ahora** | Se fijan las hipótesis de la sección 13 de `especificacion_agente.md` v1.2, registradas aquí el 29 de noviembre de 2026, antes de la etiqueta `entornocongelado` y de cualquier búsqueda. **Principal.** Con el mismo presupuesto, MCTS encuentra más fallas distintas por escenario que el muestreo aleatorio. Se contrasta en los 15 escenarios reservados con una prueba de Wilcoxon pareada de una cola (Wilcoxon, 1945), con nivel 0,05. **Secundaria.** Entre las fallas distintas encontradas por MCTS o por el muestreo aleatorio en los escenarios reservados, la probabilidad de que la haya encontrado MCTS aumenta con el tamaño de su conjunto 1-mínimo. Para cada firma se registra su tamaño y si la encontró MCTS, y se contrasta con una correlación de Spearman de una cola (Spearman, 1904) entre ambas variables, con nivel 0,05. Si todas las firmas tienen el mismo tamaño, se informa que la hipótesis no es contrastable. **Análisis secundarios, sin hipótesis.** La comparación de MCTS con la búsqueda voraz con la misma prueba de Wilcoxon, como ablación del aporte de mirar varios pasos, y el tamaño de efecto de cada comparación. **Detalles de cálculo**, decididos por Guillermo antes del congelamiento. En la prueba de Wilcoxon se descartan las diferencias nulas, como en Wilcoxon (1945), los empates reciben rangos medios y el valor p es exacto, enumerando todas las asignaciones de signos. En la correlación de Spearman los empates reciben rangos medios y el valor p se calcula con $10^5$ permutaciones, con la clave de semilla (3,) reservada para el análisis |
| **Justificación** | Fijar las hipótesis y su forma de contraste antes de ver resultados evita elegirlas según los datos (CLAUDE.md, Validez de la evaluación). Los detalles de cálculo se fijan porque con conteos enteros habrá diferencias nulas y empates |

### 2.17 Congelamiento

| | |
|---|---|
| **Avance** | No describía cómo se congela el diseño del experimento |
| **Ahora** | La etiqueta de git `entornocongelado` congela, antes de la primera búsqueda sobre escenarios, la planta, el controlador, el menú, los rangos, los escenarios, la división, las semillas, la definición de falla distinta, el estimador, los tres métodos con sus valores de $K$ y $J$, las hipótesis y el protocolo. La etiqueta `resultadosfinales` no congela nada y marca el commit con las trazas y la tabla principal que se entregan. Ambas las autoriza Guillermo |
| **Justificación** | Responde a la observación 3 de la profesora. Especificado en `especificacion_agente.md` v1.2, sección 9. La `especificacion_agente.md` v1.0 preveía además `agentecongelado` después de un ajuste, que dejó de ser necesaria al eliminarse el ajuste (precisión 2.19) |

### 2.18 Diversidad de fallas

| | |
|---|---|
| **Avance** | Medía fallas distintas sin describir cómo el agente evita repetir la misma |
| **Ahora** | Regla de novedad. Si una simulación interna llega a la falla y el conjunto de tipos de perturbación usados, contando los del episodio real hasta ese momento y los de la simulación, contiene alguna firma ya encontrada en el escenario, su recompensa es 0. Para conocer las firmas, MCTS y la búsqueda voraz clasifican cada falla con la misma eliminación de a uno del evaluador, y esos pasos se descuentan del presupuesto. La firma vacía, de una falla sin perturbaciones del agente, queda fuera de la regla y el escenario se reporta como defectuoso |
| **Justificación** | Sin la regla, un método que planifica tendería a repetir la falla más fácil. Es una aproximación, porque contener una firma conocida no garantiza repetir esa falla. Especificado en `especificacion_agente.md` v1.2, secciones 3.3 y 4.3 |

### 2.19 Configuración sin ajuste y replicación

| | |
|---|---|
| **Avance** | No describía un ajuste de los métodos |
| **Ahora** | No hay ajuste. $K = 20$ para MCTS y $J = 1$ para la búsqueda voraz se fijan antes de cualquier búsqueda. La comparación entre métodos es justa porque todos tienen el mismo presupuesto total, no porque gasten lo mismo en cada decisión. La corrida final se hace primero en los 15 escenarios reservados, donde se contrastan las hipótesis. Después, con la misma configuración, se corre en los 35 escenarios de desarrollo como replicación, que se reporta como tal y no entra en las pruebas de hipótesis. Si el tiempo no alcanza, la replicación se reporta como parcial |
| **Justificación** | Por el tiempo disponible. La `especificacion_agente.md` v1.0 preveía ajustar $K$ entre 5 y 20 y $J$ entre 1 y 4 en los escenarios de desarrollo. La v1.1 fijó $K = 6$ para igualar el costo por decisión con $J = 1$, pero con hasta seis acciones disponibles MCTS probaba cada acción de la raíz una sola vez y no construía árbol, por lo que la v1.2 lo cambió a $K = 20$. Decidido por Guillermo el 29 de noviembre de 2026, antes de cualquier búsqueda. Especificado en `especificacion_agente.md` v1.2, sección 8 |

### 2.20 Replicación no realizada

| | |
|---|---|
| **Avance** | No preveía una replicación |
| **Ahora** | La replicación en los 35 escenarios de desarrollo prevista en la sección 8.4 de `especificacion_agente.md` v1.2 no se corrió. Los resultados se limitan a la corrida final en los 15 escenarios reservados, donde se contrastan las hipótesis |
| **Justificación** | **Posterior a ver los resultados de la corrida final.** Por el tiempo disponible antes de la entrega, decisión de Guillermo del 30 de noviembre de 2026. La especificación ya permitía informarla como parcial, y no entraba en las pruebas de hipótesis |

### 2.21 Violaciones aparentes del verificador de límites

| | |
|---|---|
| **Avance** | No describía la verificación de los límites de actuación |
| **Ahora** | El verificador de la sección 12 de `especificacion_agente.md` v1.2 reportó 950 violaciones en 926 065 decisiones, todas "bajar carga en $D_{\min}$" (938) o "subir carga en $D_{\max}$" (12). Un script aparte, `scripts/analizar_violaciones.py`, mostró que en todas $D^{\mathrm{ag}}$ estaba a entre $5{,}6 \times 10^{-17}$ y $1{,}4 \times 10^{-14}$ del límite, bajo la tolerancia de $10^{-12}$ del verificador, por residuos de redondeo de la rampa, y que la carga nunca salió de $[D_{\min}, D_{\max}]$. El verificador no se modificó |
| **Justificación** | **Posterior a ver los resultados de la corrida final.** El ambiente ofrece la acción si $D^{\mathrm{ag}} > D_{\min}$ en sentido estricto y el verificador usa una tolerancia, así que discrepan en ese margen. Guillermo decidió analizarlo sin cambiar el verificador ni `src/`, que estaban congelados. Reporte en `resultados/violaciones_limites.md` |

### 2.22 Determinismo de la tabla principal

| | |
|---|---|
| **Avance** | No aplicaba |
| **Ahora** | En `src/caldera/tabla.py` las firmas de la hipótesis secundaria se recorren en un orden determinista, por tamaño y luego por nombre, en vez del orden de un conjunto de Python. No cambian el método, la semilla ni la prueba. El valor p guardado era 0,9272, y al repetir el cálculo variaba entre 0,9262 y 0,9280 según `PYTHONHASHSEED`. Con el orden fijo el valor p es 0,9272 en cualquier ejecución, con $\rho = -0{,}224$ |
| **Justificación** | **Posterior a ver los resultados de la corrida final.** El orden de un conjunto depende de `PYTHONHASHSEED` y alteraba las permutaciones de la prueba de Spearman, de modo que la tabla no se reproducía exactamente desde las trazas (requisito 16.5). Autorizado por Guillermo el 30 de noviembre de 2026, con una prueba que compara ejecuciones con distinto `PYTHONHASHSEED`. Es un cambio en `src/` posterior a `entornocongelado`, así que `scripts/correr.py` ya no corre desde el estado actual. La conclusión de la hipótesis secundaria no cambia |

### 2.23 Vista compacta del modo de demostración

| | |
|---|---|
| **Avance** | No aplicaba |
| **Ahora** | `scripts/demo.py` y `scripts/leer_traza.py` tienen la opción `--compacta`, con líneas de hasta 100 caracteres sin marcas combinadas, nombres legibles para el público y, al final de un episodio con falla, la eliminación de a uno y la firma 1-mínima. Sin la opción la salida no cambia |
| **Justificación** | **Posterior a ver los resultados de la corrida final.** Para proyectar la demostración en la presentación. Solo cambia cómo se muestran las trazas, no los métodos ni los resultados, y no toca `src/` |

### 2.24 Notación de los bloques de primer orden

| | |
|---|---|
| **Avance** | No aplicaba |
| **Ahora** | En `docs/notacion.md`, $z(t)$ se describe como la salida de un bloque de primer orden cualquiera, sin limitarla a la prueba 3, y se agrega $v$, su entrada, con nombre en el código `entrada`, el que usa `src/caldera/planta.py` |
| **Justificación** | **Posterior a ver los resultados de la corrida final.** Para usar la notación en el informe. Guillermo decidió que los usos de `v` como variable local en el código no son un conflicto. No cambia ningún cálculo |

---

## 3. Pendientes

| Tema | Qué falta decidir | Origen |
|---|---|---|
| Ninguno | El pendiente "Congelamiento" se cerró. La etiqueta `entornocongelado` existe desde ada75ec, antes de la primera búsqueda, y `resultadosfinales` marca el commit de la entrega, ambas autorizadas por Guillermo (precisión 2.17) | — |

---

## Referencias

- Bar-Shalom, Y. y Tse, E. (1974). Dual effect, certainty equivalence, and separation in stochastic control. *IEEE Transactions on Automatic Control*, 19(5), 494–500.
- Baukal, C. E. y Schwartz, R. E. (eds.) (2003). *Industrial Burners Handbook*. CRC Press.
- Browne, C. B. et al. (2012). A survey of Monte Carlo tree search methods. *IEEE Transactions on Computational Intelligence and AI in Games*, 4(1), 1–43.
- Corso, A., Moss, R., Koren, M., Lee, R. y Kochenderfer, M. J. (2021). A survey of algorithms for black-box safety validation of cyber-physical systems. *Journal of Artificial Intelligence Research*, 72, 377–428.
- Dukelow, S. G., Lipták, B. G., Cheng, X. y Meeker, R. H. (2006). Boiler control and optimization. En B. G. Lipták (ed.), *Instrument Engineers' Handbook, Vol. 2*, 4.ª ed., sección 8.6. CRC Press.
- Kocsis, L. y Szepesvári, C. (2006). Bandit based Monte-Carlo planning. *Proceedings of ECML*, 282–293.
- Pellegrinetti, G. y Bentsman, J. (1996). Nonlinear control oriented boiler modeling: A benchmark problem for controller design. *IEEE Transactions on Control Systems Technology*, 4(1), 57–64.
- Skogestad, S. (2003). Simple analytic rules for model reduction and PID controller tuning. *Journal of Process Control*, 13(4).
- Spearman, C. (1904). The proof and measurement of association between two things. *The American Journal of Psychology*, 15(1), 72–101.
- Thrun, S., Burgard, W. y Fox, D. (2005). *Probabilistic Robotics*. MIT Press.
- Wilcoxon, F. (1945). Individual comparisons by ranking methods. *Biometrics Bulletin*, 1(6), 80–83.
- Zeller, A. y Hildebrandt, R. (2002). Simplifying and isolating failure-inducing input. *IEEE Transactions on Software Engineering*, 28(2), 183–200.
