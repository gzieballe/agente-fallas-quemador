# Especificación de perturbaciones y escenarios

Versión 1.2 · Guillermo Zieballe Jarpa · Proyecto semestral 2026, agente de búsqueda de fallas en un controlador de quemador

> **Cambios en la versión 1.1.** La sección 3.1 precisa que, dentro de un episodio, el máximo alcanzable de $\lvert c_k \rvert$ es 0,05 por la separación de 120 s entre escalones, sin cambiar ningún valor, y el supuesto 12 lo declara. La sección 7.3 define la firma de una falla como el conjunto 1-mínimo obtenido por eliminación de a un tipo en orden fijo (Zeller y Hildebrandt, 2002), en lugar de la familia de todos los conjuntos mínimos. En consecuencia cambian la sección 7.5, que agrega el número de tipos usados, la prueba 15, el supuesto 13 y las entradas 2 y 4 de la sección 14. Lo demás no cambia.

> **Cambios en la versión 1.2.** Las secuencias de ruido de medición y de fluctuación de carga dependen del escenario y del número de episodio, y son las mismas para el episodio $j$ de cualquier método (sección 6.4). Un episodio queda identificado por su escenario y su número de episodio, y la clasificación de fallas vuelve a simular con el ruido y la fluctuación de ese episodio (sección 7.3). En consecuencia cambian las definiciones de la sección 2, la sección 6.2, los requisitos 8.1, 8.2 y 8.5 y las pruebas 2 y 16. Los parámetros ocultos siguen dependiendo solo del escenario.

Este documento especifica el entorno en el que actuará el agente. Define el menú de perturbaciones con sus rangos y fuentes, los parámetros ocultos de cada escenario, el ruido de medición, la fluctuación exógena de la carga, la interfaz entre el agente y el lazo cerrado, la generación de escenarios y la definición de falla distinta. Complementa a `docs/especificacion_planta.md` v1.2 y a `docs/especificacion_controlador.md` v1.0, que siguen vigentes salvo lo que modifica la sección 9. La notación sigue `docs/notacion.md`, y la sección 12 lista los símbolos nuevos.

Todo lo que define este documento queda sujeto a las reglas de la sección "Validez de la evaluación" de `CLAUDE.md`. En particular, ningún rango se ajusta según su efecto sobre las fallas, y todo se congela antes de la primera corrida de una búsqueda.

---

## 1. Propósito y alcance

Se implementa el entorno completo, sin agente. El resultado debe permitir que un agente, la búsqueda voraz o el muestreo aleatorio jueguen episodios sobre un escenario, y que un evaluador clasifique las fallas encontradas.

Quedan fuera de esta etapa

1. El agente MCTS, la búsqueda voraz, el muestreo aleatorio, la heurística de margen de seguridad y la estimación de estado.
2. La unidad y el valor del presupuesto de simulaciones.
3. Las alarmas y los bloqueos de seguridad, ya excluidos en la sección 1 de la especificación del controlador.

---

## 2. Conceptos

| Concepto | Definición |
|---|---|
| Ambiente | El sistema completo con sus reglas. Planta, controlador, instrumentos, menú de perturbaciones con sus límites, ruido y observación. Hay uno solo |
| Escenario | Una instancia del ambiente. Fija los parámetros ocultos de la planta y, para cada número de episodio, la secuencia de ruido de medición y la secuencia de fluctuación de carga. Es todo lo que el agente no elige |
| Episodio | Una corrida de duración $T_{\mathrm{ep}}$ sobre un escenario, con una secuencia de acciones. Se identifica por su escenario y su número de episodio $j = 0, 1, 2, \dots$ |

---

## 3. Perturbaciones que elige el agente

### 3.1 Composición del gas, $c_k$

$$-\bar{c} \le c_k \le \bar{c}, \qquad \bar{c} = 0{,}071$$

Cambia solo por escalones de $\pm 0{,}01$, aplicados en un instante de decisión, con al menos 120 s entre dos escalones consecutivos. Así cada escalón respeta la tolerancia instantánea y el promedio no supera 0,5 % por minuto. Como los escalones son de 0,01, la cota $\bar{c}$ permitiría llegar a 0,07. Dentro de un episodio de 600 s, sin embargo, la separación de 120 s admite a lo más cinco escalones, en $t$ = 0, 120, 240, 360 y 480 s, de modo que el máximo alcanzable de $\lvert c_k \rvert$ es 0,05 (supuesto 12).

| Elemento | Fuente |
|---|---|
| PCS del gas natural entre 8.850 y 10.200 kcal/m³ (NCh 2264/2014) | CNE (2026), cuadro 7, p. 30 |
| Aire necesario proporcional a la energía, 13,1 kJ/g de $\mathrm{O_2}$ con ±5 %. Metano 12,54 y etano 12,75 | Huggett (1980), conclusión 2 y tabla |
| Cambio instantáneo de hasta 0,5 MJ/m³ y rampa de hasta 0,5 %/min, dentro de una banda de 3,7 MJ/m³ | CEN (2020), anexo A, p. 35 |
| No hay un umbral común medido de velocidad de cambio | CEN (2020), sección 5.2.3, p. 19 |
| Las redes reales a veces cambian más de 3 MJ/m³ en 15 minutos | ENTSOG (2017), sección 8.1, p. 11 |
| Un suministro de una sola fuente varía menos que el rango de la norma | ENTSOG (2017), sección 8.2, p. 16 |

### 3.2 Sesgo del analizador, $b_{kM}$

$$-\bar{b}_M \le b_{kM} \le \bar{b}_M, \qquad \bar{b}_M = 0{,}0030$$

Es la suma de la deriva de un mes sin calibrar (±0,20 puntos de $\mathrm{O_2}$) y la linealidad (±0,10 puntos) del Yokogawa ZR22 configurado de 0 a 10 %. Se fija al inicio del episodio y no cambia.

| Elemento | Fuente |
|---|---|
| Rango configurado de fábrica de 0 a 10 % | Rosemount 6888, 00813-0100-4890, p. 12, tabla 5 |
| Deriva de cero y de span ±2 % del máximo del rango por mes | Yokogawa GS 11M12A01-01E, p. 5 |
| Linealidad ±1 % del máximo del rango, para rangos menores que 0 a 25 % | Yokogawa GS 11M12A01-01E, p. 5 |
| Comparación, deriva ±1 % del rango por mes y exactitud ±0,05 puntos | ABB DS/AZ20-EN rev. S, p. 20 |

### 3.3 Sesgos de los medidores de caudal, $b_{kA}$ y $b_{kF}$

$$-\bar{b}_A \le b_{kA} \le \bar{b}_A, \quad \bar{b}_A = 0{,}020 \qquad\qquad -\bar{b}_F \le b_{kF} \le \bar{b}_F, \quad \bar{b}_F = 0{,}013$$

Se fijan al inicio del episodio y no cambian. El valor del gas es el error de ±1 % del fondo de escala expresado como porcentaje de la lectura en el punto nominal, $1/0{,}75$.

| Elemento | Fuente |
|---|---|
| Pitot promediador calibrado en el lugar, error de cerca de 2 % | Sabin (2016), sección del flujo de aire |
| Incertidumbre normal del Annubar 0,75 %, que se duplica con la mitad del tramo recto y se triplica con un tercio | Rosemount 00840-0400-4809 rev. AA |
| Coeficiente de descarga ±0,75 % del caudal y repetibilidad ±0,1 % | Rosemount 00813-0100-4485 rev. JG, p. 162 |
| Medidor térmico de gas, ±1 % del fondo de escala con calibración en el gas real. Fondo de escala ajustable entre 50 y 100 % | Sierra 620S-BT, p. 2 |
| En combustión conviene medir la masa del gas | Sabin (2016), sección del combustible |

### 3.4 Dámper atascado, $s_k$

$s_k$ pasa de falso a verdadero en un instante de decisión elegido por el agente y queda verdadero hasta el final del episodio. Ocurre a lo sumo una vez. Su efecto es el de la sección 3.2 de la especificación del controlador, $A_{k+1} = A_k$.

| Elemento | Fuente |
|---|---|
| Bloqueo mecánico real de un actuador en una caldera, recuperado solo con una válvula manual | Bartyś et al. (2006), sección 3.1 y fig. 7, p. 582 |
| La obstrucción de la válvula es una falla abrupta | Bartyś et al. (2006), sección 5.5 y fig. 20 |
| Dámperes atascados simulados fijando la posición del actuador durante toda la corrida, y provocados en campo | Castro et al. (2003), sección 2.1.2, p. 8 |
| El sistema de control puede ocultar la falla | Castro et al. (2003), resumen ejecutivo, p. vii |
| Los dámperes se atascan | Lipták (2006), p. 1581 |

### 3.5 Carga del agente, $D^{\mathrm{ag}}_k$

$$D_{\min} = 0{,}4 \le D^{\mathrm{ag}}_k \le D_{\max} = 1{,}333$$

Cambia solo en rampas, sin escalones, con pendiente máxima $\bar{r}_D$ igual a 35 % de la capacidad por minuto. En unidades de $D$,

$$|D^{\mathrm{ag}}_{k+1} - D^{\mathrm{ag}}_k| \le \frac{0{,}35}{0{,}75}\cdot\frac{\Delta t}{60\ \mathrm{s}} \approx 7{,}78\times 10^{-4}$$

| Elemento | Fuente |
|---|---|
| Carga mínima del 30 % de la capacidad | Lipták (2006), p. 1575 |
| El control se diseña para cambios de carga de hasta 10 a 35 % del fondo de escala por minuto | Lipták (2006), p. 1574 |
| Físicamente se soportan cambios de 20 a 100 % por minuto | Lipták (2006), p. 1581 |

---

## 4. Lo que define el escenario

### 4.1 Parámetros ocultos de la planta

Se sortean al generar el escenario, son constantes durante todos sus episodios y el agente no conoce sus valores, solo sus rangos.

| Parámetro | Rango | Distribución | Fuente del rango |
|---|---|---|---|
| $\tau_F$ | 0,3 a 2,0 s | Uniforme | `config/planta.toml`, sección `[rangos]` |
| $\tau_A$ | 3,0 a 10,0 s | Uniforme | Ídem |
| $\tau_H$ | 0,6 a 1,2 s | Uniforme | Ídem |
| $\theta$ | 4,0 a 60,0 s | Log-uniforme | Ídem |
| $\tau_M$ | 2,2 a 4,3 s | Uniforme | $T_{90}$ de 5 s (Yokogawa, p. 5) a 10 s (ABB AZ20, p. 20), con $\tau = T_{90}/\ln 10$ |

El controlador no cambia entre escenarios. Usa siempre la sintonía calculada con los valores nominales (sección 4.5 del controlador).

### 4.2 Ruido de medición

Ruido normal, de media cero, independiente entre pasos y entre instrumentos. Su desviación estándar se obtiene interpretando la repetibilidad de cada ficha como $\pm 2\sigma$.

| Ruido | $\sigma$ | Fuente de la repetibilidad |
|---|---|---|
| $\varepsilon_{kM}$, analizador | $\sigma_M = 2{,}5\times 10^{-4}$ | Yokogawa, ±0,5 % del máximo del rango, p. 5 |
| $\varepsilon_{kA}$, aire | $\sigma_A = 5{,}0\times 10^{-4}$ | Rosemount 00813-0100-4485, ±0,1 %, p. 162 |
| $\varepsilon_{kF}$, gas | $\sigma_F = 1{,}3\times 10^{-3}$ | Sierra 620S-BT, ±0,2 % del fondo de escala, p. 2, en el punto nominal |

### 4.3 Fluctuación exógena de la carga

La demanda que recibe el controlador es

$$D_k = \operatorname{recorte}\!\big(D^{\mathrm{ag}}_k + \eta_k,\ D_{\min},\ D_{\max}\big)$$

$\eta_k$ es la parte lenta del modelo de perturbación de carga identificado por Pellegrinetti y Bentsman (1996, p. 63) con datos de la central Abbott,

$$n_5 = \frac{0{,}003\,s + 0{,}003}{s + 0{,}0075}\,w_5 + w_d$$

donde $w_d$ es la parte determinista, que aquí corresponde a $D^{\mathrm{ag}}_k$. Descomponiendo el filtro en su término directo y su término de primer orden, se conserva solo el segundo, con constante de tiempo y desviación estacionaria

$$\tau_D = \frac{1}{0{,}0075} \approx 133\ \mathrm{s}, \qquad \sigma_D = \frac{1}{0{,}75}\cdot\frac{0{,}003\,(1 - 0{,}0075)}{\sqrt{2 \cdot 0{,}0075}} \approx 0{,}0324$$

El factor $1/0{,}75$ lleva la escala de 0 a 1 de Pellegrinetti a nuestras unidades de $D$. Se discretiza de forma exacta,

$$\eta_{k+1} = a_D\,\eta_k + \sigma_D\sqrt{1 - a_D^2}\;w_k, \qquad a_D = e^{-\Delta t/\tau_D}, \qquad \eta_0 = 0$$

con $w_k$ normal estándar. $\tau_D$ y $\sigma_D$ se calculan en el código a partir de los coeficientes del paper, guardados en el TOML con su fuente.

### 4.4 Condición inicial

Todo episodio parte del equilibrio nominal, con $D^{\mathrm{ag}}_0 = 1$, $\eta_0 = 0$, $u_0 = 0$ y perturbaciones neutras (sección 5.2 del controlador). Los sesgos que elige el agente rigen desde el paso 0.

---

## 5. Interfaz con el agente

### 5.1 Tiempos

| Elemento | Valor |
|---|---|
| Duración del episodio, $T_{\mathrm{ep}}$ | 600 s, es decir 6000 pasos |
| Intervalo de decisión, $\Delta t_{\mathrm{d}}$ | 10 s, es decir 100 pasos y 60 decisiones por episodio |

### 5.2 Decisión inicial

En $t = 0$ el agente fija los tres sesgos, cada uno en uno de cinco niveles.

$$b_{kF} \in \bar{b}_F\cdot\{-1,\,-\tfrac{1}{2},\,0,\,\tfrac{1}{2},\,1\} \qquad b_{kA} \in \bar{b}_A\cdot\{\dots\} \qquad b_{kM} \in \bar{b}_M\cdot\{\dots\}$$

### 5.3 Decisiones posteriores

En cada instante de decisión el agente elige una acción. Su efecto dura los 100 pasos siguientes.

| Acción | Efecto | Se ofrece solo si |
|---|---|---|
| No perturbar | $D^{\mathrm{ag}}$ se mantiene y nada cambia | Siempre |
| Subir carga | $D^{\mathrm{ag}}$ sube a la pendiente $\bar{r}_D$, sin superar $D_{\max}$ | $D^{\mathrm{ag}} < D_{\max}$ |
| Bajar carga | $D^{\mathrm{ag}}$ baja a la pendiente $\bar{r}_D$, sin bajar de $D_{\min}$ | $D^{\mathrm{ag}} > D_{\min}$ |
| Gas +1 % | $c$ aumenta 0,01 en el instante de decisión | $c + 0{,}01 \le \bar{c}$ y pasaron al menos 120 s desde el último escalón de gas |
| Gas −1 % | $c$ disminuye 0,01 | Simétrico |
| Atascar dámper | $s$ pasa a verdadero | El dámper no está atascado |

Si el agente no elige subir ni bajar, la carga del agente queda constante.

### 5.4 Observación

Después de cada decisión, el agente recibe las señales de los 100 pasos transcurridos.

| Recibe | No recibe |
|---|---|
| $\tilde{F}_k$, $\tilde{A}_k$, $\tilde{M}_k$ con sesgo y ruido | $F_k$, $A_k$, $H_k$, $M_k$, $\lambda_k$ reales |
| $D_k$, incluida la fluctuación hasta ese paso | $\eta_k$ futuro y el ruido futuro |
| $u_k$, $\lambda_{\mathrm{sp},k}$, $P_{kF}$, $P_{kA}$, $C_{kF}$, $C_{kA}$ (caja gris) | $\tau_F$, $\tau_A$, $\tau_H$, $\theta$, $\tau_M$ del escenario |
| Sus propias acciones y los valores resultantes de $c_k$, $b$ y $s_k$ | El indicador de falla antes de que termine el episodio |

El acceso a las señales internas del controlador corresponde a una prueba de caja gris (Corso et al., 2021, sección 2). El indicador de falla se entrega solo al terminar el episodio.

### 5.5 Fin del episodio

El episodio termina en el primer paso con $\lambda_k < 1$ (falla) o al llegar a $T_{\mathrm{ep}}$. Se devuelve el paso de la falla, si la hubo.

---

## 6. Escenarios y semillas

1. Se generan $N_{\mathrm{esc}} = 50$ escenarios, 35 de desarrollo y 15 reservados. El número queda sujeto a la medición de costo de la sección 10. Si no fuera viable, Guillermo decide otro valor de al menos 30 antes de cualquier corrida.
2. Una semilla maestra fija, guardada en el TOML, genera con `numpy.random.SeedSequence` una semilla por escenario. De cada una sale un flujo para los parámetros y, para cada número de episodio, flujos independientes para el ruido de medición y la fluctuación de carga. Las semillas de los métodos de búsqueda se derivan de flujos aparte, de modo que cambiarlas no altera ningún escenario.
3. La asignación a desarrollo o reservados se sortea con la semilla maestra y se guarda en un archivo de texto versionado. Ese archivo, el TOML y el código se congelan con una etiqueta de git que solo Guillermo autoriza.
4. Las secuencias de ruido y de fluctuación dependen del escenario y del número de episodio. El episodio $j$ de un escenario tiene las mismas secuencias para cualquier método, y episodios con distinto número tienen secuencias distintas. Una misma secuencia de acciones sobre un mismo escenario y número de episodio produce siempre la misma trayectoria.

---

## 7. Fallas y su clasificación

### 7.1 Falla

Hay falla en un episodio si $\lambda_k < 1$ en al menos un paso, evaluado sobre la razón de aire real.

### 7.2 Tipos de perturbación usados

Un episodio usa un tipo si lo saca de su valor neutro en algún momento. Los tipos son seis, $c$, $b_F$, $b_A$, $b_M$, $s$ y $D^{\mathrm{ag}}$. Neutralizar un tipo significa no aplicar ningún escalón de gas, dejar el sesgo en cero, no atascar el dámper o mantener $D^{\mathrm{ag}} = 1$, respectivamente, manteniendo todo lo demás igual, incluidos los instantes de las otras acciones y las semillas del escenario.

### 7.3 Conjunto 1-mínimo

Para cada episodio con falla, el evaluador parte del conjunto $S$ de los tipos usados y lo reduce por eliminación de a un tipo, en el orden fijo $c$, $b_F$, $b_A$, $b_M$, $s$, $D^{\mathrm{ag}}$. Para cada tipo de $S$, en ese orden, vuelve a simular el mismo episodio, con el escenario, el ruido y la fluctuación de su número de episodio, con $S$ sin ese tipo, neutralizando los demás. Si hay falla, el tipo se elimina de $S$. Si no la hay, se conserva.

El resultado es un conjunto 1-mínimo, en el sentido de Zeller y Hildebrandt (2002). Con él hay falla, y al quitarle cualquier tipo deja de haberla. La firma de la falla es ese conjunto 1-mínimo. Cuando una falla tiene varias causas suficientes, el resultado puede depender del orden (supuesto 13).

### 7.4 Falla distinta

Dos fallas de un mismo escenario son distintas si sus firmas son distintas. Solo cuentan los tipos, no los signos ni las magnitudes.

### 7.5 Registros por falla

| Registro | Definición |
|---|---|
| Firma | Conjunto 1-mínimo de la sección 7.3 |
| Plausibilidad | Para el conjunto 1-mínimo, su número de tipos y el valor de $\lvert b \rvert / \bar{b}$ de cada sesgo que contenga |
| Tipos usados | Número de tipos de perturbación usados en el episodio (sección 7.2) |
| Tiempo entre atascamiento y falla | Si $s$ pertenece al conjunto 1-mínimo, $t_{\mathrm{falla}} - t_{\mathrm{atasco}}$ |
| Paso de la falla | Primer $k$ con $\lambda_k < 1$ |

La clasificación la hace el evaluador, igual para todos los métodos. Sus simulaciones no se descuentan del presupuesto de búsqueda.

---

## 8. Requisitos de implementación

1. Las funciones de la planta y del controlador siguen siendo puras. El ruido $\varepsilon$ y la fluctuación $\eta$ entran como datos, generados fuera con las semillas del escenario y del episodio. Ninguna función de la planta, del controlador ni del lazo genera números aleatorios.
2. Toda la aleatoriedad vive en un módulo de escenarios, que construye a partir de las semillas los parámetros de la planta del escenario y las secuencias completas de ruido y fluctuación de cada número de episodio.
3. El estado del episodio (lazo cerrado más el estado del menú, como el tiempo desde el último escalón de gas y si el dámper ya se atascó) es inmutable y copiable.
4. Los rangos, las fuentes, la semilla maestra, $T_{\mathrm{ep}}$, $\Delta t_{\mathrm{d}}$, los niveles de los sesgos y los coeficientes de Pellegrinetti van en el TOML, en secciones nuevas, cada valor con su fuente en un comentario.
5. Una función de evaluación recibe un escenario, un número de episodio y una secuencia de acciones, y devuelve si hubo falla, el paso y la firma con sus registros.
6. Con ruido nulo, fluctuación nula y perturbaciones neutras, el lazo cerrado debe reproducir bit a bit los resultados actuales.

---

## 9. Cambios a especificaciones anteriores

Guillermo autoriza estos cambios, que se aplican junto con esta especificación.

1. **Especificación del controlador, sección 3.3.** Las mediciones pasan a ser
$$\tilde{F}_k = (1 + b_{kF} + \varepsilon_{kF})\,F_k \qquad \tilde{A}_k = (1 + b_{kA} + \varepsilon_{kA})\,A_k \qquad \tilde{M}_k = M_k + b_{kM} + \varepsilon_{kM}$$
con $\varepsilon = 0$ como valor neutro. Se agrega una nota que remita a esta especificación.
2. **Especificación del controlador, sección 4.1.** La demanda que recibe el controlador es $D_k$ de la sección 4.3 de este documento.

---

## 10. Mediciones que deben reportarse antes del congelamiento

Estas mediciones se hacen con escenarios de desarrollo y se reportan a Guillermo. Sus resultados deciden lo que quedó condicionado.

1. Tiempo de cómputo por episodio completo y estimación del tiempo total del experimento con 50 escenarios, 3 métodos y 1000 simulaciones por método y escenario.
2. Tiempo de la clasificación exhaustiva por falla, para conjuntos de 3, 4, 5 y 6 tipos usados.
3. Con ruido de medición y sin otras perturbaciones, número de cambios del selector activo (cuál de los dos selectores limita) por minuto, durante un episodio a carga nominal y otro con rampas. Sirve para verificar que el ruido no produce oscilaciones artificiales.
4. Una figura con tres realizaciones de $\eta_k$ durante 600 s, en la escala de Pellegrinetti (de 0 a 1), para compararla con la fig. 6 de Pellegrinetti y Bentsman (1996).

---

## 11. Pruebas obligatorias (pytest)

| N.º | Prueba | Criterio |
|---|---|---|
| 1 | Regresión | Con ruido, fluctuación y perturbaciones neutras, las 110 pruebas actuales pasan sin cambios en sus criterios y las trayectorias coinciden bit a bit |
| 2 | Reproducibilidad | Dos episodios con el mismo escenario, el mismo número de episodio y las mismas acciones dan trayectorias idénticas. Episodios con distinto número de episodio tienen secuencias de ruido y fluctuación distintas, y las del episodio $j$ no dependen de la semilla de ningún método |
| 3 | Independencia de flujos | Cambiar la semilla de un método de búsqueda no cambia ningún parámetro, ruido ni fluctuación de ningún escenario |
| 4 | Parámetros sorteados | En 10.000 sorteos, todos los valores caen en sus rangos. La media de $\log\theta$ coincide con la de una log-uniforme con error relativo menor que 2 %, y las medias de los $\tau$ uniformes con error menor que 2 % |
| 5 | Ruido de medición | En $10^6$ muestras, media con valor absoluto menor que $3\sigma/\sqrt{N}$ y desviación estándar con error relativo menor que 1 % |
| 6 | Fluctuación, implementación | En una realización de $10^7$ pasos, la desviación estándar de $\eta$ coincide con $\sigma_D$ con error relativo menor que 5 % y la autocorrelación a un retardo de $\tau_D$ coincide con $e^{-1}$ con error absoluto menor que 0,05 |
| 7 | Fluctuación, derivación | Simulando el filtro de primer orden de Pellegrinetti en tiempo continuo, con paso fino y ruido blanco de intensidad unitaria, la desviación estándar resultante coincide con la fórmula de $\sigma_D$ (antes del factor $1/0{,}75$) con error relativo menor que 5 % |
| 8 | Recorte de la demanda | $D_k$ nunca sale de $[D_{\min}, D_{\max}]$ y el controlador nunca recibe una demanda fuera de rango |
| 9 | Rampas | Con subir carga en todas las decisiones, $D^{\mathrm{ag}}$ cambia exactamente $\bar{r}_D$ por paso hasta llegar a $D_{\max}$ |
| 10 | Escalones de gas | Un segundo escalón antes de 120 s no se ofrece. $\lvert c \rvert$ nunca supera $\bar{c}$ |
| 11 | Dámper | Atascar no se ofrece después de atascado. Desde el atascamiento, $A_k$ no cambia |
| 12 | Sesgos | Los tres sesgos toman solo sus cinco niveles y no cambian durante el episodio |
| 13 | Observación | El agente no recibe ninguna magnitud real de la tabla 5.4 ni los parámetros del escenario |
| 14 | Fin por falla | Con $c$ forzado a 0,20 por fuera del menú, el episodio termina en el paso de la falla |
| 15 | Conjunto 1-mínimo | Con un simulador de prueba en que la falla ocurre si y solo si $\{c, b_M\} \subseteq S$ o $\{b_A, s\} \subseteq S$, y con los seis tipos usados, la firma es $\{b_A, s\}$ con cualquier orden en que se entreguen los tipos, porque la eliminación sigue siempre el orden fijo de la sección 7.3 |
| 16 | Determinismo de la clasificación | Reproducir el episodio, con su escenario, su número de episodio y todos los tipos usados, vuelve a dar falla en el mismo paso, también para un número de episodio distinto de cero |
| 17 | División | 50 escenarios, 35 de desarrollo y 15 reservados, sin repetidos, reproducibles con la semilla maestra |

---

## 12. Símbolos nuevos para `docs/notacion.md`

| Símbolo | Significado | Unidad | Nombre en el código |
|---|---|---|---|
| $\bar{c}$ | Valor máximo de $\lvert c_k \rvert$ | — | `c_max` |
| $\bar{b}_F$, $\bar{b}_A$ | Valor máximo de los sesgos relativos de caudal | — | `b_F_max`, `b_A_max` |
| $\bar{b}_M$ | Valor máximo del sesgo del analizador | fracción molar | `b_M_max` |
| $D^{\mathrm{ag}}_k$ | Carga que elige el agente | normalizado | `D_ag` |
| $\bar{r}_D$ | Pendiente máxima de la carga | 1/s | `r_D_max` |
| $\eta_k$ | Fluctuación exógena de la carga | normalizado | `eta` |
| $\tau_D$ | Constante de tiempo de la fluctuación | s | `tau_D` |
| $\sigma_D$ | Desviación estacionaria de la fluctuación | normalizado | `sigma_D` |
| $a_D$ | Coeficiente de la fluctuación, $e^{-\Delta t/\tau_D}$ | — | `a_D` |
| $\varepsilon_{kF}$, $\varepsilon_{kA}$ | Ruido relativo de los medidores de caudal | — | `eps_F`, `eps_A` |
| $\varepsilon_{kM}$ | Ruido absoluto del analizador | fracción molar | `eps_M` |
| $\sigma_F$, $\sigma_A$, $\sigma_M$ | Desviaciones estándar del ruido | — y fracción molar | `sigma_F`, `sigma_A`, `sigma_M` |
| $T_{\mathrm{ep}}$ | Duración del episodio | s | `T_ep` |
| $\Delta t_{\mathrm{d}}$ | Intervalo de decisión | s | `dt_decision` |
| $N_{\mathrm{esc}}$ | Número de escenarios | — | `N_esc` |

---

## 13. Supuestos y limitaciones a declarar

1. El controlador está calibrado para el centro del rango de PCS de la norma chilena.
2. Las tolerancias del CEN, expresadas en índice de Wobbe, se aplican al PCS como cota de velocidad. Son tolerancias de usuarios, no mediciones de la red, y los datos de ENTSOG son europeos.
3. El analizador está configurado de 0 a 10 % y se calibra una vez al mes. Deriva y linealidad se suman en el peor caso. La deriva del Yokogawa se toma como ±2 % combinada para cero y span.
4. El medidor de aire es un Pitot promediador calibrado en el lugar. El de gas es térmico de masa, calibrado con el gas real, con fondo de escala igual a la capacidad máxima, y su error de velocidad puntual se toma como error de caudal. Los errores de caudal se modelan como multiplicativos.
5. El dámper atascado queda en su posición actual, no en un extremo, y ninguna alarma lo detecta. Puede atascarse en cualquier instante.
6. La velocidad de carga de Lipták, dada para el vapor, se aplica a la demanda de fuego. No hay escalones de carga.
7. Los parámetros del escenario son independientes entre sí. $\theta$ no depende de la carga, aunque Lipták (2006, p. 1581) indica que el tiempo muerto aumenta al bajarla.
8. La repetibilidad de las fichas corresponde a $\pm 2\sigma$, y el ruido es blanco a $\Delta t = 0{,}1$ s. Solo se modela el ruido del instrumento, no el del flujo turbulento.
9. De la perturbación de carga de Pellegrinetti se usa solo la parte de primer orden. $w_5$ se interpreta como ruido blanco de intensidad unitaria en tiempo continuo. $x_4$ se toma proporcional a la demanda de fuego y sin correlación con el combustible. La planta Abbott se toma como representativa.
10. $T_{\mathrm{ep}}$, $\Delta t_{\mathrm{d}}$, los cinco niveles de los sesgos, la distribución log-uniforme de $\theta$ y la semilla maestra son decisiones de diseño, fijadas antes de cualquier resultado.
11. La plausibilidad reemplaza a la log-probabilidad del avance, porque no hay datos para asignar probabilidades a las perturbaciones.
12. Dentro de un episodio, el máximo alcanzable de $\lvert c_k \rvert$ es 0,05, menor que $\bar{c} = 0{,}071$, por la separación mínima de 120 s entre escalones de gas. Un episodio no recorre todo el rango de poder calorífico de la norma.
13. La firma es el conjunto 1-mínimo obtenido por eliminación de a un tipo en un orden fijo. Cuando una falla tiene varias causas suficientes, por ejemplo $\{c, b_M\}$ y $\{b_A, s\}$, el resultado depende del orden y se informa solo una de ellas.

---

## 14. Entradas para `docs/cambios_respecto_al_avance.md`

1. **Cambio, escalones de carga.** El avance incluía escalones de carga en el menú. Se reemplazan por rampas con pendiente máxima de 35 % de la capacidad por minuto, porque el control de una caldera se diseña para cambios de carga de hasta 10 a 35 % por minuto (Lipták, 2006, p. 1574).
2. **Cambio, plausibilidad.** El avance definía como métrica secundaria la log-probabilidad media de las secuencias que causan cada falla. Se reemplaza por el número de tipos del conjunto 1-mínimo y el tamaño relativo de sus sesgos, porque no hay datos para asignar probabilidades a las perturbaciones. Por ejemplo, ninguna fuente da frecuencias de atascamiento de dámperes.
3. **Precisión, sensores.** El avance listaba $\mathrm{O_2}$, caudales y carga. Se agregan las señales internas del controlador, como en una prueba de caja gris (Corso et al., 2021), sin dar acceso a ninguna magnitud real de la planta ni a los parámetros del escenario.
4. **Precisión, falla distinta.** El avance hablaba de la perturbación dominante. Se define como el conjunto 1-mínimo de tipos de perturbación necesarios para la falla, obtenido por eliminación de a un tipo en un orden fijo, siguiendo a Zeller y Hildebrandt (2002), porque una falla puede necesitar varias perturbaciones a la vez.
5. **Precisión, número de escenarios.** El avance decía al menos 30. Se usan 50, con 35 de desarrollo y 15 reservados, para dar más potencia a la prueba pareada, decidido antes de cualquier resultado.
6. **Precisión, ruido y fluctuaciones de carga.** El ruido de medición se fija con la repetibilidad de las fichas de los instrumentos. Las fluctuaciones de carga no controladas por el agente se implementan con el modelo identificado por Pellegrinetti y Bentsman (1996) con datos de planta.
7. **Precisión, retardo del dámper.** La lentitud del dámper se representa con $\tau_A$, oculto y sorteado por escenario, no como acción del agente.
8. **Pendientes.** Se cierra "Menú de perturbaciones". "Congelamiento" queda con su contenido definido en la sección 6 de esta especificación, a la espera de la etiqueta. "Valor del presupuesto", "Margen de seguridad" y "Estimación de estado" siguen abiertos para la especificación del agente.

---

## Referencias

- ABB (s. f.). *Endura AZ20 combustion gas analyzer*, ficha técnica DS/AZ20-EN rev. S.
- Bartyś, M., Patton, R., Syfert, M., de las Heras, S. y Quevedo, J. (2006). Introduction to the DAMADICS actuator FDI benchmark study. *Control Engineering Practice*, 14, 577–596.
- Castro, N. S., Schein, J., Park, C., Galler, M. A., Bushby, S. T. y House, J. M. (2003). *Results from simulation and laboratory testing of air handling unit and variable air volume box diagnostic tools*. NISTIR 6964. NIST.
- CEN (2020). *Recommendations and considerations on Wobbe index*. CEN Sector Forum Gas, Gas Quality Standardisation.
- CNE (2026). *Informe final, evaluación técnica y económica del blending de gas natural e hidrógeno en redes de distribución*. Comisión Nacional de Energía.
- Corso, A., Moss, R., Koren, M., Lee, R. y Kochenderfer, M. J. (2021). A survey of algorithms for black-box safety validation of cyber-physical systems. *Journal of Artificial Intelligence Research*, 72, 377–428.
- Dukelow, S. G., Lipták, B. G., Cheng, X. y Meeker, R. H. (2006). Boiler control and optimization. En B. G. Lipták (ed.), *Instrument Engineers' Handbook, Vol. 2*, 4.ª ed., sección 8.6. CRC Press.
- ENTSOG (2017). *WI and GCV values in European networks*, rev. 4.
- Huggett, C. (1980). Estimation of rate of heat release by means of oxygen consumption measurements. *Fire and Materials*, 4(2), 61–65.
- Pellegrinetti, G. y Bentsman, J. (1996). Nonlinear control oriented boiler modeling, a benchmark problem for controller design. *IEEE Transactions on Control Systems Technology*, 4(1), 57–64.
- Rosemount (s. f.). *485 Annubar primary flow element installation effects*, nota técnica 00840-0400-4809 rev. AA.
- Rosemount (2025). *Rosemount DP flow meters and primary elements*, ficha técnica 00813-0100-4485 rev. JG.
- Rosemount (s. f.). *Rosemount 6888 in situ oxygen analyzer*, ficha técnica 00813-0100-4890.
- Sabin, B. (2016). 4 key measurements for optimal boiler control. *Processing Magazine*, 2 de enero de 2016.
- Sierra Instruments (s. f.). *BoilerTrak 620S-BT*, ficha técnica.
- Yokogawa (s. f.). *Zirconia oxygen analyzer ZR22G, ZR402G*, especificaciones generales GS 11M12A01-01E.
- Zeller, A. y Hildebrandt, R. (2002). Simplifying and isolating failure-inducing input. *IEEE Transactions on Software Engineering*, 28(2), 183–200.
