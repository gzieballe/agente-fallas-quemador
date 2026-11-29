# Especificación de la estimación de estado

Versión 1.1 · Guillermo Zieballe Jarpa · Proyecto semestral 2026, agente de búsqueda de fallas en un controlador de quemador

> **Cambios en la versión 1.1.** Con la v1.0, la cadena del oxígeno usaba como entrada $\hat{\lambda}_k$ calculada con los caudales medidos, cuyo ruido se ignoraba en la verosimilitud. Sin excitación del agente ese ruido sesgaba la estimación de $\theta$, que se concentraba lejos del valor verdadero, y la prueba 3 fallaba. Desde la v1.1, $\hat{\lambda}_k$ se calcula con los caudales predichos por las cadenas de gas y aire con las medianas actuales de $\tau_F$ y $\tau_A$, y en cada bloque se actualizan primero las cadenas de caudal y después la del oxígeno (secciones 3 y 4.4). La prueba 3 se reemplaza por una prueba de calibración, el supuesto 2 se reemplaza y el supuesto 1 se amplía. Se actualiza la referencia a la especificación de perturbaciones v1.2.

Este documento especifica cómo estima el agente los parámetros ocultos de la planta y su estado, para inicializar la copia del simulador con la que planifica. Responde a la observación 2 de la profesora, que pidió indicar el método de estimación. Complementa a `docs/especificacion_planta.md` v1.2, `docs/especificacion_controlador.md` v1.1 y `docs/especificacion_perturbaciones.md` v1.2, que siguen vigentes. La notación sigue `docs/notacion.md`, y la sección 10 lista los símbolos nuevos.

---

## 1. Propósito y alcance

Se implementa un estimador que recibe solo lo que el agente puede observar (tabla 5.4 de la especificación de perturbaciones) y entrega los parámetros y el estado con que el agente inicializa su copia del simulador.

Quedan fuera de esta etapa el agente MCTS, la búsqueda voraz, el muestreo aleatorio, la heurística de margen de seguridad y el presupuesto, que corresponden a la etapa siguiente.

---

## 2. Qué se estima

| Variable | Tratamiento | Razón |
|---|---|---|
| $b_{kF}$, $b_{kA}$, $b_{kM}$, $c_k$, $s_k$, $D^{\mathrm{ag}}_k$ | Conocidas | Las eligió el agente |
| $u_k$, $\lambda_{\mathrm{sp},k}$, $P_{kF}$, $P_{kA}$, $C_{kF}$, $C_{kA}$ | Conocidas | Se observan (caja gris) |
| $\eta_k$ actual | $\hat{\eta}_k = D_k - D^{\mathrm{ag}}_k$ | Se observa $D_k$ y se conoce $D^{\mathrm{ag}}_k$. Cuando $D_k$ está recortado, la estimación es aproximada |
| $\eta_k$ futuro y ruido futuro | No se estiman | Son aleatorios. Al planificar se muestrean de sus modelos conocidos |
| $\tau_F$, $\tau_A$, $\tau_H$, $\theta$, $\tau_M$ | **Se estiman** | Están ocultos y definen cómo responde la planta |
| $F_k$, $A_k$, $H_k$, $M_k$ y la cola del retardo | Se reconstruyen | Se obtienen simulando las cadenas con los parámetros estimados y las entradas observadas |

El problema central es de identificación de los cinco parámetros. Mientras la planta está en equilibrio no son identificables, y se vuelven identificables cuando el agente perturba.

---

## 3. Separación en tres cadenas

Como el agente observa las consignas del controlador y conoce $c_k$, los sesgos y $s_k$, la planta puede tratarse en lazo abierto y se separa en tres cadenas independientes.

| Cadena | Entrada conocida | Salida observada | Parámetros |
|---|---|---|---|
| Gas | $C_{kF}$ | $\tilde{F}_k$ | $\tau_F$ |
| Aire | $C_{kA}$ y $s_k$ | $\tilde{A}_k$ | $\tau_A$ |
| Oxígeno | $\mathrm{O}_2^{\mathrm{eq}}(\hat{\lambda}_k, c_k)$, con $\hat{\lambda}_k$ calculado con los caudales $F_k^{\mathrm{pred}}$ y $A_k^{\mathrm{pred}}$ que predicen las cadenas de gas y aire a partir de $C_{kF}$ y $C_{kA}$, con las medianas actuales de $\tau_F$ y $\tau_A$ | $\tilde{M}_k$ | $\tau_H$, $\theta$, $\tau_M$ |

Las ecuaciones de cada cadena son las de la planta (sección 4 de `especificacion_planta.md` y sección 3.2 de la especificación del controlador), con la discretización exacta de los bloques de primer orden y el retardo de $n = \operatorname{round}(\theta/\Delta t)$ pasos.

---

## 4. Método, filtro de histograma por cadenas

Para cada cadena se mantiene una creencia, es decir, una distribución de probabilidad sobre una grilla fija de valores de sus parámetros (Thrun, Burgard y Fox, 2005, cap. 4).

### 4.1 Grillas

| Cadena | Parámetro | Puntos | Disposición |
|---|---|---|---|
| Gas | $\tau_F$ | 30 | Equiespaciados en 0,3 a 2,0 s |
| Aire | $\tau_A$ | 30 | Equiespaciados en 3,0 a 10,0 s |
| Oxígeno | $\theta$ | 25 | Espaciados logarítmicamente en 4 a 60 s y redondeados a pasos enteros de $\Delta t$, sin repetidos |
| Oxígeno | $\tau_H$ | 5 | Equiespaciados en 0,6 a 1,2 s |
| Oxígeno | $\tau_M$ | 8 | Equiespaciados en 2,2 a 4,3 s |

La grilla de la cadena del oxígeno es el producto de sus tres grillas, unas 1000 combinaciones. Los tamaños son valores iniciales. Si la medición de la sección 8 muestra que no alcanzan, Claude Code lo reporta y Guillermo decide.

### 4.2 Creencia inicial

Cada punto parte con la probabilidad que le asigna la distribución con que se sortean los escenarios (sección 4.1 de la especificación de perturbaciones). Con grillas equiespaciadas para los parámetros uniformes y espaciado logarítmico para $\theta$, que es log-uniforme, todos los puntos parten con el mismo peso.

### 4.3 Estado inicial de cada punto

Todo episodio parte del equilibrio nominal (sección 4.4 de la especificación de perturbaciones). Ese estado no depende de los parámetros, así que todos los puntos de la grilla parten del mismo estado conocido, con la cola del retardo llena con el valor de equilibrio.

### 4.4 Actualización

Después de cada bloque de 100 pasos entre dos decisiones se actualizan primero las cadenas de gas y aire y después la del oxígeno. La entrada de la cadena del oxígeno usa las medianas de $\tau_F$ y $\tau_A$ que resultan de esa actualización, y los caudales que predicen para el bloque los puntos de esas medianas, que se simulan desde el inicio del episodio. Para cada punto de la grilla se simula su cadena con las entradas del bloque, partiendo del estado que ese punto tenía al final del bloque anterior. Su peso se multiplica por la verosimilitud de las salidas observadas, suponiendo ruido normal independiente con las desviaciones conocidas.

| Cadena | Residuo | Desviación |
|---|---|---|
| Gas | $\tilde{F}_k - (1 + b_{kF})\,F_k^{\mathrm{pred}}$ | $\sigma_F\,F_k^{\mathrm{pred}}$ |
| Aire | $\tilde{A}_k - (1 + b_{kA})\,A_k^{\mathrm{pred}}$ | $\sigma_A\,A_k^{\mathrm{pred}}$ |
| Oxígeno | $\tilde{M}_k - (M_k^{\mathrm{pred}} + b_{kM})$ | $\sigma_M$ |

Los pesos se llevan en logaritmo y se normalizan después de cada actualización, para evitar desbordes numéricos.

### 4.5 Persistencia

Dentro de un escenario, **los pesos se conservan** entre episodios. La creencia al final de un episodio es la creencia inicial del siguiente. El estado simulado de cada punto, en cambio, vuelve al equilibrio nominal al iniciar cada episodio, porque así parte la planta (sección 4.3). Al pasar a otro escenario, los pesos vuelven a la creencia inicial. Nada aprendido en un escenario se usa en otro.

---

## 5. Uso de la estimación al planificar

Se usa el principio de equivalencia cierta (Bar-Shalom y Tse, 1974). El agente planifica con un solo conjunto de parámetros, la **mediana** de la distribución marginal de cada parámetro.

$$\hat{\tau}_F,\ \hat{\tau}_A,\ \hat{\tau}_H,\ \hat{\theta},\ \hat{\tau}_M = \text{medianas marginales de la creencia}$$

$\hat{\theta}$ se redondea a un número entero de pasos. El estado con que se inicializa la copia del simulador se obtiene simulando las tres cadenas con esas medianas y las entradas observadas desde el inicio del episodio. $u_k$ se toma de la observación, y $\eta_k$ de la sección 2. El ruido y la fluctuación futuros se muestrean de sus modelos en cada simulación interna.

---

## 6. Costo y presupuesto

Las simulaciones del filtro no se descuentan del presupuesto de búsqueda. Son modelos reducidos de cada cadena, sin controlador ni perturbaciones, y procesan solo datos ya observados, sin explorar ningún futuro hipotético. MCTS y la búsqueda voraz usan el mismo estimador. El tiempo de cómputo de la estimación se registra por separado para cada método y se reporta en los resultados.

---

## 7. Requisitos de implementación

1. Un módulo de estimación con funciones puras para crear la creencia inicial, actualizarla con un bloque de observaciones y obtener la estimación puntual con su estado reconstruido.
2. El estimador solo recibe lo que permite la tabla 5.4 de la especificación de perturbaciones, más las acciones propias del agente. No tiene acceso al escenario ni a sus semillas.
3. La creencia es inmutable y copiable.
4. Los tamaños de las grillas van en el TOML, en una sección `[estimacion]`, con referencia a esta especificación.
5. La traza de cada decisión debe poder registrar las medianas y las marginales de la creencia.
6. Las cadenas se simulan de forma vectorizada sobre todos los puntos de la grilla.

---

## 8. Medición que debe reportarse

En 5 escenarios de desarrollo, aplicando en cada episodio una misma secuencia de excitación fija (por ejemplo, subir la carga durante 30 s desde $t = 60$ s y un escalón de gas de +1 % en $t = 300$ s), reportar el número de episodios hasta que la creencia se concentra, el error de cada mediana respecto del valor verdadero por episodio, el tiempo de cómputo por actualización y una figura de la marginal de $\theta$ episodio a episodio. Es una secuencia fija, no una búsqueda, y no usa escenarios reservados.

---

## 9. Pruebas obligatorias (pytest)

| N.º | Prueba | Criterio |
|---|---|---|
| 1 | Identificación con excitación | Con datos generados con parámetros conocidos y la secuencia de excitación de la sección 8 durante un episodio, la mediana de $\theta$ queda a menos de 10 % del valor verdadero, y las de $\tau_F$ y $\tau_A$ a menos de 20 % |
| 2 | Suma de los bloques en serie | La suma de las medianas de $\tau_H$ y $\tau_M$ queda a menos de 20 % de la suma verdadera |
| 3 | Calibración | Con los tres conjuntos de parámetros de la prueba 1 y tres semillas de ruido y fluctuación cada uno, nueve corridas de un episodio, en dos condiciones: con la excitación de la sección 8, y sin excitación (planta en equilibrio, sin acciones del agente, $\eta = 0$ y con ruido). En cada condición, el valor verdadero de $\theta$, $\tau_F$ y $\tau_A$ queda dentro del intervalo central de 90 % de su marginal en al menos 7 de las 9 corridas. El intervalo es la unión de las celdas de los puntos de la grilla entre los cuantiles 5 % y 95 %, con bordes en el punto medio entre puntos vecinos (geométrico para $\theta$) |
| 4 | Persistencia | Los pesos al final de un episodio son los iniciales del siguiente en el mismo escenario. Al cambiar de escenario vuelven a la creencia inicial |
| 5 | Determinismo | Los mismos datos producen la misma creencia, bit a bit |
| 6 | Estado reconstruido | Con los parámetros verdaderos, $H_k$, $M_k$ y la cola reconstruidos coinciden con los reales con error absoluto menor que $5\sigma_M$ |
| 7 | Información permitida | El estimador no recibe ninguna magnitud real ni los parámetros del escenario |
| 8 | Creencia inicial | Todos los pesos iniciales son iguales y suman uno |
| 9 | Estabilidad numérica | Después de 60 actualizaciones con datos de un episodio completo, ningún peso es NaN y la suma es uno con error menor que $10^{-12}$ |

Los criterios se fijan antes de implementar. Si alguno no se cumple, se reporta a Guillermo y no se ajusta el umbral.

---

## 10. Símbolos nuevos para `docs/notacion.md`

| Símbolo | Significado | Unidad | Nombre en el código |
|---|---|---|---|
| $\hat{\tau}_F$, $\hat{\tau}_A$, $\hat{\tau}_H$, $\hat{\tau}_M$ | Constantes de tiempo estimadas, medianas de la creencia | s | `tau_F_est`, `tau_A_est`, `tau_H_est`, `tau_M_est` |
| $\hat{\theta}$ | Retardo estimado | s | `theta_est` |
| $\hat{\lambda}_k$ | Razón de aire calculada con los caudales predichos por las cadenas de gas y aire con las medianas actuales de $\tau_F$ y $\tau_A$ | — | `lam_est` |
| $\hat{\eta}_k$ | Fluctuación de carga estimada, $D_k - D^{\mathrm{ag}}_k$ | normalizado | `eta_est` |
| $w$ | Peso de un punto de la grilla | — | `pesos` |

Se amplía además la regla 5 de `docs/notacion.md`. El sombrero marca las magnitudes supuestas por el controlador y también las estimadas por el agente, por ejemplo $\hat{R}_{\mathrm{st}}$ y $\hat{\theta}$. La regla 3 se actualiza para indicar que los símbolos de la estimación ya están incorporados.

---

## 11. Supuestos y limitaciones a declarar

1. El agente conoce el modelo de la planta, las desviaciones del ruido y el modelo de la fluctuación de carga. Solo desconoce los valores de los parámetros. La estimación de la cadena del oxígeno se apoya en el modelo de las cadenas de caudal y no en sus mediciones, lo que en una caldera real sería una debilidad si ese modelo no fuera exacto. Las mediciones de caudal se siguen usando para estimar $\tau_F$ y $\tau_A$.
2. La entrada de la cadena del oxígeno se calcula con las medianas de $\tau_F$ y $\tau_A$, no con sus valores verdaderos ni con toda su distribución. Si esas medianas están lejos del valor verdadero, el error se traslada a la estimación de $\tau_H$, $\theta$ y $\tau_M$.
3. $\tau_H$ y $\tau_M$ son bloques en serie y pueden no distinguirse por separado. Se espera identificar bien su suma y $\theta$. La medición de la sección 8 muestra además que la creencia puede concentrarse, con probabilidad cercana a uno, en valores errados de $\tau_H$ y $\tau_M$ (errores de hasta 48 % en $\tau_H$ y 19 % en $\tau_M$, y de hasta 23 % en su suma). Es sobreconfianza del filtro, que no se prueba.
4. La precisión está limitada por la resolución de la grilla.
5. Las tres cadenas se tratan como independientes y la creencia conjunta es el producto de las tres.
6. Se planifica con las medianas (equivalencia cierta). En los primeros episodios de cada escenario, cuando la creencia es amplia, el agente planifica con un modelo que puede estar lejos del real.
7. La estimación no se descuenta del presupuesto. Su tiempo de cómputo se reporta.

---

## 12. Entradas para `docs/cambios_respecto_al_avance.md`

1. **Precisión, estimación de estado.** El avance decía que el estado interno del agente es una estimación del estado de la planta y una copia del simulador, sin indicar el método. La estimación se hace con un filtro de histograma por cadenas (Thrun, Burgard y Fox, 2005, cap. 4) sobre los cinco parámetros ocultos, y el agente planifica con sus medianas (Bar-Shalom y Tse, 1974). Responde a la observación 2 de la profesora. Se cierra el pendiente "Estimación de estado".
2. **Precisión, presupuesto.** Complementa la entrada 2.1. Las simulaciones del estimador no se descuentan del presupuesto, porque procesan datos observados sin explorar futuros hipotéticos y son iguales para MCTS y la búsqueda voraz. Su tiempo de cómputo se reporta por separado.

---

## Referencias

- Bar-Shalom, Y. y Tse, E. (1974). Dual effect, certainty equivalence, and separation in stochastic control. *IEEE Transactions on Automatic Control*, 19(5), 494–500.
- Thrun, S., Burgard, W. y Fox, D. (2005). *Probabilistic Robotics*. MIT Press.
