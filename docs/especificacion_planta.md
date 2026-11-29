# Especificación del modelo de planta (simulador de caldera)

Versión 1.2 · Guillermo Zieballe Jarpa · Proyecto semestral 2026, agente de búsqueda de fallas en un controlador de quemador

Cambios de la versión 1.2 respecto a la 1.1, autorizados por Guillermo el 29 de noviembre de 2026. La planta recibe perturbaciones y entrega mediciones, según la sección 3 de `especificacion_controlador.md`, que complementa a este documento. $M_k$ se describe como respuesta del analizador, porque es una magnitud real, y lo que el analizador reporta al controlador es $\tilde{M}_k$. Con perturbaciones neutras, las ecuaciones, los parámetros y los criterios de aprobación de este documento no cambian.

Cambios de la versión 1.1 respecto a la 1.0, autorizados por Guillermo el 28 de noviembre de 2026. En la prueba 3 de la sección 8, la variable genérica $x$ pasa a ser $z$, para no confundirla con los átomos de carbono del combustible de `docs/notacion.md`. "Caudal nominal de combustible" pasa a ser "caudal nominal de gas". El modelo, los parámetros y los criterios de aprobación no cambian.

Este documento es la referencia única para implementar el modelo de la planta. Toda ecuación, parámetro y supuesto del código debe poder rastrearse hasta una sección de este archivo. Si algo falta o es ambiguo, se pregunta antes de suponer.

---

## 1. Propósito y alcance

El simulador representa la parte de combustión de una caldera industrial a gas, sin el sistema de agua y vapor, con una válvula de gas, un actuador de aire, un hogar donde se mezclan los gases y un analizador de $\mathrm{O_2}$ in situ. Su función en el proyecto es servir de entorno para un agente que buscará fallas de seguridad en el controlador de combustión.

En esta etapa se implementa **solo la planta, en lazo abierto**. Las consignas de gas y aire son entradas externas.

Quedan fuera de esta etapa, y no deben implementarse todavía

1. El controlador (PID, límites cruzados, corrección por $\mathrm{O_2}$).
2. Las perturbaciones y el ruido de medición.
3. El agente y las líneas base.
4. El lado de vapor de la caldera (presión y nivel del tambor). La demanda de fuego se trata como una señal externa.

---

## 2. Convenciones

| Magnitud | Convención |
|---|---|
| Tiempo | Segundos |
| Caudales $F$ y $A$ | Normalizados por el caudal nominal de gas, en las mismas condiciones de referencia ($\mathrm{m^3}$ normales). $F_{\mathrm{nom}} = 1$ |
| Fracción de $\mathrm{O_2}$ ($H$, $M$, $\mathrm{O}_2^{\mathrm{eq}}$) | Fracción molar en base húmeda, entre 0 y 1. El porcentaje se usa solo en gráficos e informes |
| Índice de paso | $k = 0, 1, 2, \dots$, con $t_k = k\,\Delta t$ |
| Constantes de bloque | Para cada bloque con constante $\tau$, el coeficiente es $a = \exp(-\Delta t / \tau)$ |

---

## 3. Parámetros

### 3.1 Valores de referencia

| Parámetro | Símbolo | Valor | Rango para escenarios | Fuente |
|---|---|---|---|---|
| Combustible | — | Metano puro | — | Simplificación declarada (sección 6) |
| $\mathrm{N_2}$ por $\mathrm{O_2}$ en el aire | — | $3{,}76$ | — | Turns (2012), p. 21, aire con 21 % de $\mathrm{O_2}$ y 79 % de $\mathrm{N_2}$ |
| Aire estequiométrico | $R_{\mathrm{st}}$ | $9{,}52$ | — | Turns (2012), cap. 2, $2\,(1 + 3{,}76)$ |
| Razón de aire nominal | $\lambda_{\mathrm{nom}}$ | $1{,}15$ | — | Dukelow (1991); Pellegrinetti y Bentsman (1996), $\mathrm{O_2} = 2{,}5\,\%$ en Abbott; Baukal y Schwartz (2003), p. 562 |
| Umbral de falla | $\lambda_{\mathrm{falla}}$ | $1{,}0$ | — | Turns (2012), cap. 2; Lipták (2006), p. 1577 |
| Constante de la válvula de gas | $\tau_F$ | $1\ \mathrm{s}$ | $0{,}3$ – $2\ \mathrm{s}$ | Emerson (2019), *Control Valve Handbook*, Fig. 2.4; EnTech (1998) |
| Constante del actuador de aire | $\tau_A$ | $5\ \mathrm{s}$ | $3$ – $10\ \mathrm{s}$ | Lipták (2006), pp. 1581–1582; Rotork (2013); Siemens SQM45/48 |
| Constante de mezcla en el hogar | $\tau_H$ | $1\ \mathrm{s}$ | $0{,}6$ – $1{,}2\ \mathrm{s}$ | Baukal y Schwartz (2003), Fig. 18.8, con $\tau = V/Q$; Turns (2012), p. 574 |
| Constante del analizador | $\tau_M$ | $4{,}3\ \mathrm{s}$ | — | Fichas ABB ZFG2 y Fuji ZSB, $T_{90} \le 10\ \mathrm{s}$, con $\tau = T_{90} / \ln 10$ |
| Retardo de transporte | $\theta$ | $6\ \mathrm{s}$ | $4$ – $60\ \mathrm{s}$ | Pellegrinetti y Bentsman (1996); Lipták (2006), pp. 1581 y 1616 |
| Paso de tiempo | $\Delta t$ | $0{,}1\ \mathrm{s}$ | — | Åström y Wittenmark (1997), cap. 2 |
| Caudal nominal de gas | $F_{\mathrm{nom}}$ | $1$ | — | Normalización |
| Caudal nominal de aire | $A_{\mathrm{nom}}$ | $\lambda_{\mathrm{nom}}\, R_{\mathrm{st}}\, F_{\mathrm{nom}} = 10{,}948$ | — | Derivado |

### 3.2 Reglas para los parámetros

1. Todos los parámetros viven en un único archivo `config/planta.toml`. Ningún valor numérico de la tabla puede quedar escrito directamente en el código.
2. Cada parámetro del TOML lleva un comentario con su fuente, copiada de la columna "Fuente" de la tabla anterior.
3. Los rangos se guardan en el mismo archivo, en una sección separada, porque se usarán después para generar escenarios. En esta etapa solo se usan los valores de referencia.
4. El número de pasos del retardo es $n = \theta / \Delta t$. Si $\theta$ no es múltiplo de $\Delta t$, se redondea al entero más cercano, se emite una advertencia y se guarda el $\theta$ efectivo usado.

---

## 4. Modelo

### 4.1 Estado, entradas y salidas

| Tipo | Variables |
|---|---|
| Estado | $F_k$ (caudal real de gas), $A_k$ (caudal real de aire), $H_k$ (fracción de $\mathrm{O_2}$ en el hogar), $M_k$ (respuesta del analizador), cola con los últimos $n$ valores de $H$ |
| Entradas | $C_{kF}$ (consigna de gas), $C_{kA}$ (consigna de aire) |
| Salidas | $M_k$ (respuesta del analizador, que en lazo cerrado el controlador recibe como $\tilde{M}_k$), $\lambda_k$ (razón de aire real), $\text{falla}_k$ (booleano) |

### 4.2 Ecuaciones

Los cuatro bloques dinámicos son de primer orden, discretizados de forma exacta suponiendo que su entrada se mantiene constante durante el paso (retención de orden cero).

**Válvula de gas**

$$F_{k+1} = a_F\, F_k + (1 - a_F)\, C_{kF}$$

**Actuador de aire**

$$A_{k+1} = a_A\, A_k + (1 - a_A)\, C_{kA}$$

**Razón de aire**

$$\lambda_k = \frac{A_k}{R_{\mathrm{st}}\, F_k}$$

**Fracción de $\mathrm{O_2}$ de equilibrio (base húmeda)**

$$\mathrm{O}_2^{\mathrm{eq}}(\lambda_k) =
\begin{cases}
\dfrac{2\,(\lambda_k - 1)}{R_{\mathrm{st}}\, \lambda_k + 1} & \text{si } \lambda_k \ge 1 \\[2ex]
0 & \text{si } \lambda_k < 1
\end{cases}$$

**Mezcla en el hogar**

$$H_{k+1} = a_H\, H_k + (1 - a_H)\, \mathrm{O}_2^{\mathrm{eq}}(\lambda_k)$$

**Analizador**

$$M_{k+1} = a_M\, M_k + (1 - a_M)\, H_{k-n}$$

**Falla**

$$\text{falla}_k = \left(\lambda_k < \lambda_{\mathrm{falla}}\right)$$

donde $a_F = e^{-\Delta t/\tau_F}$, $a_A = e^{-\Delta t/\tau_A}$, $a_H = e^{-\Delta t/\tau_H}$ y $a_M = e^{-\Delta t/\tau_M}$.

La fórmula del $\mathrm{O_2}$ de equilibrio sale del balance de la reacción con exceso de aire,

$$\mathrm{CH_4} + 2\lambda\,(\mathrm{O_2} + 3{,}76\,\mathrm{N_2}) \rightarrow \mathrm{CO_2} + 2\,\mathrm{H_2O} + 2(\lambda - 1)\,\mathrm{O_2} + 7{,}52\,\lambda\,\mathrm{N_2}$$

con gases húmedos totales $1 + 2 + 2(\lambda - 1) + 7{,}52\,\lambda = R_{\mathrm{st}}\,\lambda + 1$. Para $\lambda < 1$ la combustión es incompleta, no sobra oxígeno y la fórmula no aplica, por eso $\mathrm{O}_2^{\mathrm{eq}}$ se fija en cero.

### 4.3 Orden de cálculo dentro de un paso

Para evitar errores de un paso en el retardo, cada llamada a la función de paso sigue este orden exacto.

1. Con $F_k$ y $A_k$ del estado actual, calcular $\lambda_k$, $\mathrm{O}_2^{\mathrm{eq}}(\lambda_k)$ y $\text{falla}_k$.
2. Leer de la cola el valor más antiguo, que es $H_{k-n}$.
3. Calcular $F_{k+1}$, $A_{k+1}$, $H_{k+1}$ y $M_{k+1}$ con las ecuaciones de 4.2.
4. Agregar $H_k$ a la cola y descartar el más antiguo, de modo que la cola conserve exactamente $n$ valores.
5. Entregar el nuevo estado y las salidas $M_k$, $\lambda_k$ y $\text{falla}_k$ del paso $k$.

### 4.4 Condiciones iniciales

El episodio parte en estado estacionario nominal.

$$F_0 = F_{\mathrm{nom}}, \qquad A_0 = A_{\mathrm{nom}}$$

$$H_0 = M_0 = \mathrm{O}_2^{\mathrm{eq}}(\lambda_{\mathrm{nom}}) = \frac{0{,}3}{11{,}948} \approx 0{,}025109$$

La cola del retardo se llena con $n$ copias de $\mathrm{O}_2^{\mathrm{eq}}(\lambda_{\mathrm{nom}})$. Esto representa una caldera que venía operando estable desde antes del inicio. Sin esto, el analizador leería valores sin sentido en los primeros $n$ pasos.

### 4.5 Casos límite

1. Las consignas negativas no tienen sentido físico. Si $C_{kF} < 0$ o $C_{kA} < 0$ se lanza un error.
2. Si $F_k \le 0$, $\lambda_k$ queda indefinida. Se lanza un error en vez de devolver infinito, porque en esta etapa no debe ocurrir.
3. No se agregan saturaciones ni límites de caudal máximo en esta etapa. Si se necesitan más adelante, se agregarán a esta especificación primero.

---

## 5. Decisiones de diseño cerradas

1. **La falla se define solo como $\lambda$ real $< 1$**, evaluada sobre el estado verdadero de la planta y nunca sobre la medición del analizador. Una perturbación del analizador no puede causar una falla por sí misma.
2. **Se excluye la pérdida de llama.** Su mecanismo depende de la velocidad de los reactantes y del diseño del quemador (Baukal y Schwartz, 2003, sección 4.10), variables que este modelo no representa.
3. **El retardo $\theta$ es constante dentro de cada episodio** y puede variar entre escenarios.
4. **El actuador de aire es de primer orden**, igual que la válvula de gas, con su propia constante $\tau_A$.
5. **La fracción de $\mathrm{O_2}$ se expresa en base húmeda**, coherente con un analizador de zirconia in situ, que mide con el vapor de agua presente.

---

## 6. Supuestos y limitaciones a declarar

1. El combustible es metano puro. El gas natural real tiene otros componentes, y su variación se tratará como perturbación en una etapa posterior.
2. La combustión es instantánea frente a la dinámica de los equipos, por separación de escalas de tiempo (Turns, 2012, cap. 4 y 6).
3. La mezcla en el hogar se modela como un reactor perfectamente mezclado de primer orden, con $\tau_H$ igual al tiempo de residencia.
4. Los actuadores se modelan como primer orden. Los actuadores reales de dámperes tienen velocidad limitada (Rotork, 2013; Siemens), lo que haría más lentos los cambios grandes.
5. La entrada al hogar y al analizador se mantiene constante durante cada paso. Para la consigna de los actuadores es exacto; para $\mathrm{O}_2^{\mathrm{eq}}$ y $H$ es una aproximación, equivalente a un atraso de medio paso, despreciable mientras $\Delta t \ll \tau$.
6. El retardo $\theta$ es constante dentro de cada episodio, aunque en una caldera real crece cuando baja la carga (Lipták, 2006, p. 1616).
7. No se modela aire de infiltración al hogar ni a los ductos, que en una caldera real eleva el $\mathrm{O_2}$ medido sin participar en la combustión (Dukelow, 1991).
8. No se modela el lado de vapor ni la dinámica del tambor.
9. Los valores de referencia provienen de fuentes distintas (fichas técnicas, manuales y una caldera de referencia) y no de una sola planta. Por eso se usan rangos.

---

## 7. Requisitos de implementación

1. Python con numpy únicamente para el modelo. pytest para las pruebas. La configuración se lee con el módulo `tomllib` de la biblioteca estándar, por lo que se requiere Python 3.11 o superior. Sin librerías de aprendizaje automático.
2. La planta es una función pura de la forma `paso(estado, consignas, parametros) → (nuevo_estado, salidas)`, sin estado global ni efectos secundarios, para que el agente pueda copiar y simular estados en etapas posteriores.
3. El estado debe poder copiarse completo, incluida la cola del retardo.
4. No hay aleatoriedad en esta etapa. Las mismas entradas producen siempre las mismas salidas.
5. Incluir una función que simule una secuencia completa de consignas y devuelva todas las trayectorias, útil para pruebas y gráficos.
6. Un README que relacione cada ecuación y cada parámetro del código con su sección en este documento.
7. No modificar este archivo. Si durante la implementación aparece algo que contradice o falta en la especificación, se reporta y se espera una decisión.

---

## 8. Pruebas obligatorias (pytest)

| N.º | Prueba | Criterio de aprobación |
|---|---|---|
| 1 | Estequiometría | $\mathrm{O}_2^{\mathrm{eq}}(1{,}0) = 0$; $\mathrm{O}_2^{\mathrm{eq}}(1{,}15) = 0{,}025109$ con error menor que $10^{-6}$; $\mathrm{O}_2^{\mathrm{eq}}(0{,}9) = 0$ |
| 2 | Estado estacionario | Partiendo del estado nominal con consignas nominales, durante 1000 pasos ninguna variable cambia más de $10^{-12}$ y no hay falla |
| 3 | Respuesta de cada bloque | Ante un escalón en la entrada de cada bloque, su salida coincide con la solución exacta $z(t) = z_{\mathrm{final}} + (z_{\mathrm{inicial}} - z_{\mathrm{final}})\, e^{-t/\tau}$ en cada instante $t_k$, con error menor que $10^{-10}$ |
| 4 | Retardo exacto | Tras un cambio en $H$ en el paso $k_0$, la entrada que recibe el analizador no cambia antes del paso $k_0 + n$ y sí cambia en ese paso |
| 5 | Inicialización de la cola | En los primeros $n$ pasos desde el estado nominal, la entrada del analizador es exactamente $\mathrm{O}_2^{\mathrm{eq}}(\lambda_{\mathrm{nom}})$ |
| 6 | Convergencia con el paso | Un escalón de $+5\,\%$ en la consigna de gas simulado con $\Delta t = 0{,}1\ \mathrm{s}$ y con $\Delta t = 0{,}01\ \mathrm{s}$ produce trayectorias de $M$ cuya diferencia máxima es menor que el $2\,\%$ del cambio total de $M$. La diferencia esperada es cercana al $1\,\%$ y proviene del supuesto 5 de la sección 6 |
| 7 | Consistencia con Abbott | Ante un escalón de $+5\,\%$ en la consigna de gas, el tiempo desde que $M$ empieza a cambiar hasta que completa el $63\,\%$ de su cambio total está entre $3$ y $13\ \mathrm{s}$ (Pellegrinetti y Bentsman, 1996, identificaron $\approx 6{,}5\ \mathrm{s}$) |
| 8 | Falla sobre el estado real | Una caída de la consigna de aire que lleva $\lambda$ bajo 1 activa la falla en el primer paso con $\lambda < 1$, mientras $M$ todavía no refleja el cambio |
| 9 | Retardo no múltiplo de $\Delta t$ | Con $\theta = 6{,}05\ \mathrm{s}$ y $\Delta t = 0{,}1\ \mathrm{s}$ se emite una advertencia y se usa el $\theta$ efectivo redondeado |
| 10 | Sin valores fijos en el código | Cambiar un parámetro en el TOML cambia el resultado de la simulación |
| 11 | Casos límite | Consignas negativas y $F_k \le 0$ lanzan error |

---

## 9. Forma de trabajo

1. Antes de escribir código, presentar un plan con la estructura de archivos y esperar aprobación.
2. Implementar en pasos pequeños, con un commit por paso, y correr las pruebas en cada uno.
3. Al terminar, entregar un resumen con el resultado de cada prueba y cualquier desviación respecto a esta especificación.
4. Una vez aprobada la planta, el archivo `config/planta.toml` se congelará con una etiqueta en git antes de cualquier evaluación del agente.

---

## 10. Referencias

- Åström, K. J. y Wittenmark, B. (1997). *Computer-Controlled Systems: Theory and Design*, 3.ª ed. Prentice Hall.
- Baukal, C. E. y Schwartz, R. E. (eds.) (2003). *Industrial Burners Handbook*. CRC Press.
- Dukelow, S. G. (1991). *The Control of Boilers*, 2.ª ed. ISA.
- Dukelow, S. G., Lipták, B. G., Cheng, X. y Meeker, R. H. (2006). Boiler control and optimization. En B. G. Lipták (ed.), *Instrument Engineers' Handbook, Vol. 2: Process Control and Optimization*, 4.ª ed., sección 8.6. CRC Press.
- Emerson Automation Solutions (2019). *Control Valve Handbook*, 6.ª ed. Fisher Controls International.
- EnTech Control Engineering (1998). *Control Valve Dynamic Specification*, versión 3.0.
- Pellegrinetti, G. y Bentsman, J. (1996). Nonlinear control oriented boiler modeling: A benchmark problem for controller design. *IEEE Transactions on Control Systems Technology*, 4(1), 57–64.
- Rotork (2013). *Combustion Air + Flue Gas Applications: Rotary + Linear Damper Drives*, PUB000-062-00.
- Turns, S. R. (2012). *An Introduction to Combustion: Concepts and Applications*, 3.ª ed. McGraw-Hill.
- ABB. Ficha técnica de la sonda de oxígeno de zirconia ZFG2.
- Fuji Electric. Ficha técnica del analizador de oxígeno de zirconia in situ ZSB.
- Siemens. Ficha técnica de los actuadores SQM45/SQM48 (CC1N7814en).
