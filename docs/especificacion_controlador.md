# Especificación del controlador y extensión de la planta (lazo cerrado)

Versión 1.1 · Guillermo Zieballe Jarpa · Proyecto semestral 2026, agente de búsqueda de fallas en un controlador de quemador

> **Cambios en la versión 1.1.** Las mediciones de la sección 3.3 incluyen el ruido de medición $\varepsilon$, y la demanda de la sección 4.1 es la de la sección 4.3 de `docs/especificacion_perturbaciones.md` v1.0, según la sección 9 de esa especificación. Lo demás no cambia.

Este documento especifica el controlador de combustión y los cambios que necesita la planta para operar en lazo cerrado. Complementa a `especificacion_planta.md` v1.1, cuyas ecuaciones, parámetros y pruebas siguen vigentes. La notación sigue `docs/notacion.md`, y la sección 9 lista los símbolos nuevos que hay que agregar ahí antes de implementar.

---

## 1. Propósito y alcance

Se implementa un control de combustión en cascada con límites cruzados y corrección integral de $\mathrm{O_2}$, siguiendo la estructura estándar de Lipták (2006, sección 8.6). Además, se extiende la planta para recibir perturbaciones y entregar mediciones, que son los puntos por donde el agente intentará llevar al sistema a una falla.

Quedan fuera de esta etapa

1. Las magnitudes de las perturbaciones, el ruido de medición y las fluctuaciones de carga.
2. La estimación de estado, el agente y las líneas base.
3. Los bloqueos de seguridad del quemador (corte de combustible por pérdida de llama o por combustibles en los gases), que en una caldera real son la siguiente línea de defensa (Lipták, 2006, p. 1577). El agente busca fallas de la regulación, no de los sistemas de parada.
4. La compensación por poder calorífico, propia de sistemas avanzados (Lipták, 2006, p. 1594).

---

## 2. Tres categorías de magnitudes

| Categoría | Marca | Significado | Ejemplos |
|---|---|---|---|
| Real | Sin marca | Lo que ocurre en la planta. Ni el controlador ni el agente lo ven directamente | $F_k$, $A_k$, $\lambda_k$, $R_{\mathrm{st}}$ |
| Medida | Tilde | Lo que reporta un instrumento, con sus errores | $\tilde{F}_k$, $\tilde{A}_k$, $\tilde{M}_k$ |
| Supuesta | Sombrero | Lo que el controlador tiene programado sin medirlo | $\hat{R}_{\mathrm{st}}$ |

La falla se evalúa siempre sobre magnitudes reales.

---

## 3. Extensión de la planta

### 3.1 Perturbaciones

La planta recibe en cada paso, además del estado y las consignas, un conjunto de perturbaciones. Con todas en su valor neutro, la planta se comporta exactamente como en `especificacion_planta.md` v1.1.

| Perturbación | Símbolo | Valor neutro | Efecto en la planta | Nombre en el código |
|---|---|---|---|---|
| Cambio de composición del gas | $c_k$ | 0 | Cambia el aire estequiométrico real (sección 3.2) | `c` |
| Sesgo relativo del medidor de caudal de gas | $b_{kF}$ | 0 | $\tilde{F}_k = (1 + b_{kF})\,F_k$ | `b_F` |
| Sesgo relativo del medidor de caudal de aire | $b_{kA}$ | 0 | $\tilde{A}_k = (1 + b_{kA})\,A_k$ | `b_A` |
| Sesgo absoluto del analizador de $\mathrm{O_2}$ | $b_{kM}$ | 0 | $\tilde{M}_k = M_k + b_{kM}$ | `b_M` |
| Dámper atascado | $s_k$ | falso | El caudal de aire no sigue su consigna (sección 3.2) | `atascado` |

Las perturbaciones pueden cambiar de un paso a otro. Sus magnitudes y rangos plausibles se fijarán en la especificación de perturbaciones.

### 3.2 Cambios en las ecuaciones de la planta

**Composición del gas.** El aire estequiométrico real y el $\mathrm{O_2}$ sobrante se escalan con el factor $(1 + c_k)$, manteniendo constante el término $\delta$ de los gases húmedos.

$$\lambda_k = \frac{A_k}{R_{\mathrm{st}}\,(1 + c_k)\,F_k}$$

$$\mathrm{O}_2^{\mathrm{eq}}(\lambda_k, c_k) =
\begin{cases}
\dfrac{\nu_{\mathrm{O_2}}\,(1 + c_k)\,(\lambda_k - 1)}{R_{\mathrm{st}}\,(1 + c_k)\,\lambda_k + \delta} & \text{si } \lambda_k \ge 1 \\[2ex]
0 & \text{si } \lambda_k < 1
\end{cases}$$

Con $c_k = 0$ estas ecuaciones son idénticas a las de la versión 1.1. Un $c_k = 0{,}05$ representa un gas que necesita 5 % más aire por $\mathrm{m^3}$, como ocurre con un gas de mayor poder calorífico, porque el aire necesario por unidad de energía es casi constante entre hidrocarburos (Turns, 2012, cap. 2).

**Dámper atascado.** Si $s_k$ es verdadero, el caudal de aire no cambia en ese paso.

$$A_{k+1} =
\begin{cases}
A_k & \text{si } s_k \\
a_A\,A_k + (1 - a_A)\,C_{kA} & \text{si no}
\end{cases}$$

### 3.3 Mediciones

Las mediciones se calculan en una función separada, a partir del estado actual y de las perturbaciones, sin depender de las consignas.

$$\tilde{F}_k = (1 + b_{kF} + \varepsilon_{kF})\,F_k \qquad \tilde{A}_k = (1 + b_{kA} + \varepsilon_{kA})\,A_k \qquad \tilde{M}_k = M_k + b_{kM} + \varepsilon_{kM}$$

con $\varepsilon = 0$ como valor neutro. El ruido de medición $\varepsilon$ está especificado en la sección 4.2 de `docs/especificacion_perturbaciones.md`.

$M_k$ es una magnitud real, el estado de la celda del analizador definido en la versión 1.1, que sigue a $H_{k-n}$ con constante $\tau_M$ y sin sesgo. $\tilde{M}_k$ es lo que el analizador reporta al controlador. Los medidores de caudal son instantáneos, porque responden mucho más rápido que $\tau_F$ y $\tau_A$.

El error de los medidores de caudal es multiplicativo, coherente con la calibración relativa de la medición de aire que describe Lipták (2006, p. 1575). El del analizador es aditivo, porque los analizadores de $\mathrm{O_2}$ especifican su precisión y deriva en puntos de $\mathrm{O_2}$ absolutos.

---

## 4. Controlador

### 4.1 Demanda de fuego

$D_k$ es la petición de calor, una entrada externa del controlador en las mismas unidades normalizadas que el caudal de gas. Es la demanda de la sección 4.3 de `docs/especificacion_perturbaciones.md`, la carga del agente más la fluctuación exógena, recortada al rango. $D_k = 1$ corresponde al punto nominal, que se fija en el 75 % de la capacidad máxima de la caldera (decisión de diseño). Su rango es

$$D_{\min} = 0{,}4 \le D_k \le D_{\max} = 1{,}333$$

$D_{\max} = 1/0{,}75$ es la capacidad máxima. $D_{\min} = 0{,}30/0{,}75 = 0{,}4$ equivale al 30 % de la capacidad, porque las mediciones de caudal de aire habituales son de poco valor por debajo del 30 % del caudal (Lipták, 2006, p. 1575). En el TOML se guardan las fracciones 0,75 y 0,30, y $D_{\min}$ y $D_{\max}$ se derivan de ellas. Si se recibe un $D_k$ fuera del rango se lanza un error.

### 4.2 Razón deseada y pedidos

$$\lambda_{\mathrm{sp},k} = \lambda_{\mathrm{nom}}\,(1 + u_k)$$

$$P_{kF} = D_k \qquad\qquad P_{kA} = D_k\,\hat{R}_{\mathrm{st}}\,\lambda_{\mathrm{sp},k}$$

$\hat{R}_{\mathrm{st}}$ es el aire estequiométrico que supone el controlador, calculado igual que $R_{\mathrm{st}}$ pero a partir de una composición supuesta del gas guardada en la configuración del controlador (metano, $\hat{x} = 1$, $\hat{y} = 4$). No cambia cuando la planta recibe un $c_k$ distinto de cero.

### 4.3 Selectores de límites cruzados

$$C_{kF} = \min\!\left(P_{kF},\ \frac{\tilde{A}_k}{\hat{R}_{\mathrm{st}}\,\lambda_{\mathrm{sp},k}}\right) \qquad\qquad C_{kA} = \max\!\left(P_{kA},\ \tilde{F}_k\,\hat{R}_{\mathrm{st}}\,\lambda_{\mathrm{sp},k}\right)$$

El gas nunca pide más de lo que el aire medido puede quemar con la razón deseada, y el aire nunca pide menos de lo que necesita el gas medido. Así, al subir la carga el aire se adelanta al gas, y al bajarla el gas baja antes que el aire (Lipták, 2006, p. 1577).

### 4.4 Corrección integral de $\mathrm{O_2}$

El factor de corrección $u_k$ es el estado del controlador. Se actualiza con acción solo integral y se recorta al rango del limitador en la misma operación, lo que implementa el antienrollamiento.

$$u_{k+1} = \operatorname{recorte}\!\Big(u_k - K_I\,\Delta t\,\big(\tilde{M}_k - \mathrm{O}_2^{\mathrm{sp}}\big),\ -L,\ L\Big)$$

| Parámetro | Valor | Fuente o justificación |
|---|---|---|
| Consigna $\mathrm{O}_2^{\mathrm{sp}}$ | $\mathrm{O}_2^{\mathrm{eq}}(\lambda_{\mathrm{nom}})$ con la composición supuesta, $\approx 0{,}025109$ | Coherente con la planta nominal. Constante, sin curva por carga (simplificación, sección 7) |
| Limitador $L$ | $0{,}10$ | Lipták (2006, p. 1615). El limitador evita mezclas ricas por falla del analizador o del controlador |
| Constante de diseño $\tau_c$ | $60\ \mathrm{s}$ | Decisión de diseño, el doble del transitorio de $\mathrm{O_2}$ de la planta ($\approx 30$ s). La corrección debe ser lenta frente a los cambios de carga (Lipták, 2006, pp. 1615–1616) |
| Ganancia $K_I$ | Calculada, $\approx 0{,}0773\ \mathrm{s^{-1}}$ | Regla SIMC (sección 4.5) |
| Estado inicial | $u_0 = 0$ | Planta en el punto nominal |

Se usa solo acción integral porque, con selectores de límites cruzados, el $\mathrm{O_2}$ sube sobre la consigna en todo cambio de carga, y un controlador que reaccionara proporcionalmente a esas desviaciones anularía la seguridad que entregan los selectores (Lipták, 2006, pp. 1615–1616).

El limitador fija además el piso de la protección. La razón deseada nunca baja de $\lambda_{\mathrm{nom}}(1 - L) = 1{,}035$, que debe ser mayor que uno. La implementación debe verificar esa condición al cargar los parámetros y lanzar un error si no se cumple.

### 4.5 Sintonía con SIMC

El camino desde $u$ hasta $\tilde{M}$ se aproxima como un retardo puro de ganancia $k_{\mathrm{O_2}}$ y retardo efectivo $\theta_{\mathrm{ef,O_2}}$, sumando todas las constantes de tiempo del camino al retardo, lo que es conservador. Con esa aproximación, la regla SIMC entrega un controlador solo integral (Skogestad, 2003).

$$k_{\mathrm{O_2}} = \lambda_{\mathrm{nom}}\,\frac{\nu_{\mathrm{O_2}}\,(R_{\mathrm{st}} + \delta)}{(R_{\mathrm{st}}\,\lambda_{\mathrm{nom}} + \delta)^2} \approx 0{,}1695$$

$$\theta_{\mathrm{ef,O_2}} = \tau_A + \tau_H + \theta_{\mathrm{ef}} + \tau_M \approx 16{,}3\ \mathrm{s}$$

$$K_I = \frac{1}{k_{\mathrm{O_2}}\,\big(\tau_c + \theta_{\mathrm{ef,O_2}}\big)} \approx 0{,}0773\ \mathrm{s^{-1}}$$

$k_{\mathrm{O_2}}$ es la derivada de $\mathrm{O}_2^{\mathrm{eq}}$ respecto de $u$ en el punto nominal. $K_I$ y $\mathrm{O}_2^{\mathrm{sp}}$ se calculan en el código una sola vez, a partir de los parámetros nominales del TOML, y no se escriben como número. Si en etapas posteriores $\tau_A$ o $\theta$ varían entre escenarios, el controlador no se vuelve a sintonizar, igual que un controlador real ajustado una vez en la puesta en marcha. El controlador lee $\lambda_{\mathrm{nom}}$ de la sección `[operacion]` del TOML.

---

## 5. Lazo cerrado

### 5.1 Orden de cálculo en cada paso

1. La planta entrega las mediciones $\tilde{F}_k$, $\tilde{A}_k$ y $\tilde{M}_k$ a partir de su estado actual y de las perturbaciones del paso $k$.
2. El controlador calcula $\lambda_{\mathrm{sp},k}$, los pedidos, las consignas $C_{kF}$ y $C_{kA}$ y el nuevo $u_{k+1}$, a partir de las mediciones y de $D_k$.
3. La planta avanza un paso con las consignas y las perturbaciones del paso $k$.

Como las mediciones dependen solo del estado y no de las consignas, no hay ciclo algebraico. El controlador reacciona a lo que pasó en el paso $k$, como un controlador digital real. Controlador y planta usan el mismo $\Delta t$.

### 5.2 Condiciones iniciales

La planta parte en su estado nominal de la versión 1.1 y el controlador con $u_0 = 0$. Con $D_k = 1$ y perturbaciones neutras, el sistema completo debe permanecer en equilibrio.

---

## 6. Requisitos de implementación

1. Los requisitos 7.1 a 7.7 de `especificacion_planta.md` se mantienen. En particular, todas las funciones son puras y los estados inmutables y copiables.
2. Funciones separadas para medir, avanzar la planta y avanzar el controlador, con firmas del tipo `medir(estado_planta, perturbaciones, parametros)`, `paso(estado_planta, consignas, perturbaciones, parametros)` y `paso_controlador(estado_controlador, mediciones, D_k, parametros_controlador)`.
3. El estado del lazo cerrado (planta más controlador) debe poder copiarse completo, porque el agente lo copiará para planificar.
4. Los parámetros del controlador van en una sección `[controlador]` del TOML, con su fuente en comentario. La composición supuesta va ahí y no se comparte con la de la planta.
5. Una función que simule el lazo cerrado a partir de secuencias de $D_k$ y de perturbaciones, y devuelva todas las trayectorias, incluidas las mediciones, $u_k$, $\lambda_{\mathrm{sp},k}$, los pedidos y las consignas.
6. La versión de la planta pasa a ser la 1.2. Se agrega una nota en el encabezado de `especificacion_planta.md` que remita a la sección 3 de este documento, y se actualizan sus descripciones de $M_k$ según la regla de la sección 9, sin modificar nada más.

---

## 7. Supuestos y limitaciones a declarar

1. El controlador no tiene compensación por poder calorífico. Un cambio de composición solo se corrige por la vía lenta y acotada de la corrección de $\mathrm{O_2}$.
2. La consigna de $\mathrm{O_2}$ es constante. En calderas reales depende de la carga según una curva propia de cada caldera (Lipták, 2006, p. 1616).
3. Los lazos de caudal de gas y aire, que en una caldera real son controladores PI, están representados por los bloques de primer orden de constantes $\tau_F$ y $\tau_A$.
4. El cambio de composición mantiene constante el término $\delta$ de los gases húmedos. El error es pequeño para cambios de pocos por ciento.
5. Los medidores de caudal son instantáneos y su error es solo multiplicativo. No se modela el error aditivo, que pesaría sobre todo a carga baja.
6. El dámper atascado conserva exactamente su caudal. Un dámper lento se representa variando $\tau_A$ entre escenarios.
7. $\tau_c$ es una decisión de diseño sin fuente directa.

---

## 8. Pruebas obligatorias (pytest)

| N.º | Prueba | Criterio de aprobación |
|---|---|---|
| 1 | Regresión de la planta | Con perturbaciones neutras, las 52 pruebas existentes pasan sin cambios en sus criterios |
| 2 | Coincidencia nominal | $\hat{R}_{\mathrm{st}} = R_{\mathrm{st}}$ y $\mathrm{O}_2^{\mathrm{sp}} = \mathrm{O}_2^{\mathrm{eq}}(\lambda_{\mathrm{nom}})$ con la configuración por defecto |
| 3 | Equilibrio en lazo cerrado | Con $D_k = 1$ y perturbaciones neutras, durante 3000 pasos ninguna variable de planta ni $u_k$ cambia más de $10^{-12}$ |
| 4 | Sintonía | $K_I$ calculada coincide con $0{,}0773$ con error menor que $10^{-3}$, y cambia si cambia un parámetro de la planta en el TOML |
| 5 | Subida de carga | Con $D_k$ de 1 a 1,1 en $t = 60$ s, el selector de mínimo limita al gas, $C_{kF} < P_{kF}$, en todos los pasos de los 10 s siguientes al escalón. Además $\lambda_k \ge 1{,}13$ en todo el episodio y no hay falla |
| 6 | Bajada de carga | Con $D_k$ de 1 a 0,9 en $t = 60$ s, el selector de máximo sostiene al aire, $C_{kA} > P_{kA}$, en todos los pasos de los 10 s siguientes al escalón. Además $\lambda_k \ge 1{,}13$ y no hay falla |
| 7 | Composición | Con $c_k = 0{,}05$ desde $t = 60$ s, $\lambda_k$ baja a $\approx 1{,}095$ y la corrección devuelve $\tilde{M}_k$ a menos de $5 \times 10^{-4}$ de la consigna antes de $t = 600$ s, con $u_k \to \approx 0{,}049$ |
| 8 | Piso del limitador | Con $b_{kM} = 0{,}03$ desde $t = 60$ s, $u_k$ llega a $-L$ y $\lambda_k$ converge a $1{,}035$, sin falla |
| 9 | Antienrollamiento | En todo paso $-L \le u_k \le L$. Al retirar un sesgo que saturó a $u_k$, este empieza a moverse en el paso siguiente |
| 10 | Dámper atascado | Con $s_k$ verdadero desde $t = 60$ s y $D_k$ de 1 a 1,1, el gas no sube por sobre lo que permite el aire medido y $\lambda_k \ge 1{,}14$ |
| 11 | Orden de cálculo | Cambiar las consignas del paso $k$ no modifica las mediciones del paso $k$ |
| 12 | Margen nominal | Con $c_k = 0{,}14$ desde $t = 60$ s, $\lambda_k$ baja a $1{,}15/1{,}14 \approx 1{,}009$ sin falla y $u_k$ satura en $L$. Con $c_k = 0{,}20$ desde $t = 60$ s hay falla en $t = 60$ s. Documenta que un escalón de composición mayor que el exceso de aire nominal produce falla inmediata, porque la corrección de $\mathrm{O_2}$ es lenta |
| 13 | Parámetros inválidos | $\lambda_{\mathrm{nom}}(1 - L) \le 1$ y $D_k$ fuera de rango lanzan error |

Los criterios numéricos de las pruebas 5 a 10 y 12 se verificaron con una simulación independiente antes de entregar esta especificación.

---

## 9. Símbolos nuevos para `docs/notacion.md`

| Símbolo | Significado | Unidad | Nombre en el código |
|---|---|---|---|
| $D_k$ | Demanda de fuego | normalizado | `D` |
| $D_{\min}$, $D_{\max}$ | Rango de la demanda | normalizado | `D_min`, `D_max` |
| $\tilde{F}_k$ | Caudal de gas medido | normalizado | `F_med` |
| $\tilde{A}_k$ | Caudal de aire medido | normalizado | `A_med` |
| $\tilde{M}_k$ | Fracción de $\mathrm{O_2}$ medida por el analizador | fracción molar | `M_med` |
| $c_k$ | Cambio relativo del aire estequiométrico por composición del gas | — | `c` |
| $b_{kF}$, $b_{kA}$ | Sesgos relativos de los medidores de caudal de gas y aire | — | `b_F`, `b_A` |
| $b_{kM}$ | Sesgo absoluto del analizador de $\mathrm{O_2}$ | fracción molar | `b_M` |
| $s_k$ | Indicador de dámper atascado | booleano | `atascado` |
| $\hat{x}$, $\hat{y}$ | Composición supuesta del gas por el controlador | — | `atomos_carbono_sup`, `atomos_hidrogeno_sup` |
| $\hat{R}_{\mathrm{st}}$ | Aire estequiométrico supuesto por el controlador | — | `R_st_sup` |
| $\lambda_{\mathrm{sp},k}$ | Razón de aire deseada | — | `lam_sp` |
| $u_k$ | Factor de corrección de la razón por $\mathrm{O_2}$ | — | `u` |
| $P_{kF}$, $P_{kA}$ | Pedidos de gas y aire antes de los selectores | normalizado | `P_F`, `P_A` |
| $\mathrm{O}_2^{\mathrm{sp}}$ | Consigna de $\mathrm{O_2}$ | fracción molar | `o2_sp` |
| $L$ | Limitador de la corrección | — | `L` |
| $K_I$ | Ganancia integral de la corrección | $\mathrm{s^{-1}}$ | `K_I` |
| $\tau_c$ | Constante de diseño de la corrección | s | `tau_c` |
| $k_{\mathrm{O_2}}$ | Ganancia del camino de $u$ a $\tilde{M}$ | fracción molar | `k_o2` |
| $\theta_{\mathrm{ef,O_2}}$ | Retardo efectivo del camino de $u$ a $\tilde{M}$ | s | `theta_ef_o2` |

Se agrega además una regla a la notación. Las magnitudes sin marca son reales, la tilde marca magnitudes medidas y el sombrero magnitudes supuestas. $M_k$ es una magnitud real, el estado físico de la celda del analizador, que responde con retardo y sin sesgo. Lo que el analizador reporta es $\tilde{M}_k$. En `docs/notacion.md`, `especificacion_planta.md`, el README, los comentarios del código y las figuras, $M_k$ deja de describirse como "fracción de $\mathrm{O_2}$ medida" y pasa a ser "respuesta del analizador". El nombre `M` del código no cambia.

---

## 10. Entradas para `docs/cambios_respecto_al_avance.md`

1. **Precisión, estructura del controlador.** El avance decía "controlador PID de la razón aire/combustible con límites cruzados". El controlador es un control en cascada con límites cruzados y corrección de $\mathrm{O_2}$ solo integral, porque con selectores la acción proporcional anularía la seguridad que estos entregan (Lipták, 2006, pp. 1615–1616). Un integrador puro es un caso particular de PID. Se actualiza la precisión 2.2, que hablaba de un PI lento, para que diga corrección solo integral.
2. **Precisión, actuadores del agente.** El avance mencionaba "retardo o atascamiento del dámper". Se implementa el atascamiento como perturbación, y la lentitud del dámper se representa variando $\tau_A$ entre escenarios. Se agregan como vías de error los sesgos de los medidores de caudal, que el avance no mencionaba, porque sin ellos los selectores compensan completamente un dámper atascado.
3. **Pendiente resuelto, medidores de caudal.** Se cierra el pendiente de la tabla con la sección 3 de este documento.

---

## Referencias

- Dukelow, S. G., Lipták, B. G., Cheng, X. y Meeker, R. H. (2006). Boiler control and optimization. En B. G. Lipták (ed.), *Instrument Engineers' Handbook, Vol. 2: Process Control and Optimization*, 4.ª ed., sección 8.6. CRC Press.
- Skogestad, S. (2003). Simple analytic rules for model reduction and PID controller tuning. *Journal of Process Control*, 13(4), 291–309.
- Turns, S. R. (2012). *An Introduction to Combustion: Concepts and Applications*, 3.ª ed. McGraw-Hill.
- Åström, K. J. y Wittenmark, B. (1997). *Computer-Controlled Systems: Theory and Design*, 3.ª ed. Prentice Hall.
