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

---

## 3. Pendientes

| Tema | Qué falta decidir | Origen |
|---|---|---|
| Estimación de estado | Cómo estima el agente el estado de la planta para inicializar su copia del simulador | Observación 2 de la profesora |
| Menú de perturbaciones | Magnitudes y fuentes, incluida la variación del poder calorífico del gas, que exige que la composición del combustible pueda cambiar durante el episodio | Avance, sección Actuadores |
| Valor del presupuesto | Si 1000 sigue siendo adecuado al contar las simulaciones internas, y en qué unidad (episodios o pasos simulados) | Precisión 2.1 |
| Margen de seguridad | Definición y normalización de la heurística, que el avance nombró sin definir | Avance, sección Técnica |
| Congelamiento | Etiqueta en git del sistema completo antes de evaluar el agente | Observación 3 de la profesora |

---

## Referencias

- Baukal, C. E. y Schwartz, R. E. (eds.) (2003). *Industrial Burners Handbook*. CRC Press.
- Dukelow, S. G., Lipták, B. G., Cheng, X. y Meeker, R. H. (2006). Boiler control and optimization. En B. G. Lipták (ed.), *Instrument Engineers' Handbook, Vol. 2*, 4.ª ed., sección 8.6. CRC Press.
- Pellegrinetti, G. y Bentsman, J. (1996). Nonlinear control oriented boiler modeling: A benchmark problem for controller design. *IEEE Transactions on Control Systems Technology*, 4(1), 57–64.
- Skogestad, S. (2003). Simple analytic rules for model reduction and PID controller tuning. *Journal of Process Control*, 13(4).
