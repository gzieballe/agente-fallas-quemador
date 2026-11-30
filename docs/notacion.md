# Notación del proyecto

Esta tabla es la referencia única de notación. Los símbolos de la especificación son los canónicos. En documentos, informe, presentación y figuras se usa la columna "Símbolo" tal cual. En el código se usa la columna "Nombre en el código". Todo símbolo nuevo se agrega primero a esta tabla y después se usa.

## Índices y tiempo

| Símbolo | Significado | Unidad | Nombre en el código |
|---|---|---|---|
| $k$ | Índice de paso | — | `k` |
| $t_k = k\,\Delta t$ | Instante del paso $k$ | s | `t` |
| $\Delta t$ | Paso de tiempo | s | `dt` |

## Estado de la planta

| Símbolo | Significado | Unidad | Nombre en el código |
|---|---|---|---|
| $F_k$ | Caudal real de gas | normalizado ($F_{\mathrm{nom}} = 1$) | `F` |
| $A_k$ | Caudal real de aire | normalizado | `A` |
| $H_k$ | Fracción de $\mathrm{O_2}$ en el hogar | fracción molar, base húmeda | `H` |
| $M_k$ | Respuesta del analizador, magnitud real sin sesgo que sigue a $H_{k-n}$ con constante $\tau_M$ | fracción molar, base húmeda | `M` |
| $H_{k-n}$ | Entrada del analizador (valor de $H$ de hace $n$ pasos) | fracción molar | `entrada_analizador` |

## Entradas de la planta

| Símbolo | Significado | Unidad | Nombre en el código |
|---|---|---|---|
| $C_{kF}$ | Consigna de gas | normalizado | `C_F` |
| $C_{kA}$ | Consigna de aire | normalizado | `C_A` |

## Magnitudes calculadas

| Símbolo | Significado | Unidad | Nombre en el código |
|---|---|---|---|
| $\lambda_k$ | Razón de aire real | — | `lam` |
| $\mathrm{O}_2^{\mathrm{eq}}(\lambda_k, c_k)$ | Fracción de $\mathrm{O_2}$ de equilibrio. Con $c_k = 0$ se escribe $\mathrm{O}_2^{\mathrm{eq}}(\lambda_k)$ | fracción molar, base húmeda | `o2_eq` |
| $\text{falla}_k$ | Indicador de falla, $\lambda_k < \lambda_{\mathrm{falla}}$ | booleano | `falla` |

## Combustible y estequiometría

| Símbolo | Significado | Unidad | Nombre en el código |
|---|---|---|---|
| $x$ | Átomos de carbono del combustible $\mathrm{C}_x\mathrm{H}_y$ | — | `atomos_carbono` |
| $y$ | Átomos de hidrógeno del combustible | — | `atomos_hidrogeno` |
| $r_{\mathrm{N_2/O_2}}$ | Moles de $\mathrm{N_2}$ por mol de $\mathrm{O_2}$ en el aire | — | `n2_por_o2` |
| $\nu_{\mathrm{O_2}} = x + y/4$ | Moles de $\mathrm{O_2}$ por mol de combustible | — | `nu_o2` |
| $R_{\mathrm{st}} = \nu_{\mathrm{O_2}}\,(1 + r_{\mathrm{N_2/O_2}})$ | Aire estequiométrico | mol aire / mol combustible | `R_st` |
| $\delta = x + y/2 - \nu_{\mathrm{O_2}}$ | Término constante de los gases húmedos | — | `delta_gases` |

## Parámetros de operación y dinámica

| Símbolo | Significado | Unidad | Nombre en el código |
|---|---|---|---|
| $\lambda_{\mathrm{nom}}$ | Razón de aire nominal | — | `lambda_nom` |
| $\lambda_{\mathrm{falla}}$ | Umbral de falla | — | `lambda_falla` |
| $F_{\mathrm{nom}}$ | Caudal nominal de gas | normalizado | `F_nom` |
| $A_{\mathrm{nom}}$ | Caudal nominal de aire | normalizado | `A_nom` |
| $\tau_F$ | Constante de tiempo de la válvula de gas | s | `tau_F` |
| $\tau_A$ | Constante de tiempo del actuador de aire | s | `tau_A` |
| $\tau_H$ | Constante de tiempo de la mezcla en el hogar | s | `tau_H` |
| $\tau_M$ | Constante de tiempo del analizador | s | `tau_M` |
| $a_F, a_A, a_H, a_M$ | Coeficientes de bloque, $a = e^{-\Delta t/\tau}$ | — | `a_F`, `a_A`, `a_H`, `a_M` |
| $\theta$ | Retardo de transporte pedido | s | `theta` |
| $n$ | Pasos de retardo, $\theta/\Delta t$ redondeado al entero más cercano, con los empates hacia arriba | — | `n` |
| $\theta_{\mathrm{ef}} = n\,\Delta t$ | Retardo efectivo tras el redondeo | s | `theta_efectivo` |

## Perturbaciones de la planta

Entradas de la planta en cada paso, además de las consignas. Su valor neutro deja la planta igual que en `especificacion_planta.md` v1.1.

| Símbolo | Significado | Unidad | Nombre en el código |
|---|---|---|---|
| $c_k$ | Cambio relativo del aire estequiométrico por composición del gas | — | `c` |
| $b_{kF}$, $b_{kA}$ | Sesgos relativos de los medidores de caudal de gas y aire | — | `b_F`, `b_A` |
| $b_{kM}$ | Sesgo absoluto del analizador de $\mathrm{O_2}$ | fracción molar | `b_M` |
| $s_k$ | Indicador de dámper atascado | booleano | `atascado` |

## Mediciones

| Símbolo | Significado | Unidad | Nombre en el código |
|---|---|---|---|
| $\tilde{F}_k$ | Caudal de gas medido | normalizado | `F_med` |
| $\tilde{A}_k$ | Caudal de aire medido | normalizado | `A_med` |
| $\tilde{M}_k$ | Fracción de $\mathrm{O_2}$ medida por el analizador | fracción molar | `M_med` |

Con ruido, $\tilde{F}_k = (1 + b_{kF} + \varepsilon_{kF})\,F_k$, $\tilde{A}_k = (1 + b_{kA} + \varepsilon_{kA})\,A_k$ y $\tilde{M}_k = M_k + b_{kM} + \varepsilon_{kM}$, con $\varepsilon = 0$ como valor neutro (especificación del controlador v1.1, sección 3.3).

## Controlador

| Símbolo | Significado | Unidad | Nombre en el código |
|---|---|---|---|
| $D_k$ | Demanda de fuego que recibe el controlador, $D^{\mathrm{ag}}_k + \eta_k$ recortada a $[D_{\min}, D_{\max}]$ (especificación de perturbaciones, sección 4.3) | normalizado | `D` |
| $D_{\min}$, $D_{\max}$ | Rango de la demanda | normalizado | `D_min`, `D_max` |
| — | Fracción de la capacidad máxima que corresponde al punto nominal, 0,75 | — | `fraccion_carga_nominal` |
| — | Fracción de la capacidad máxima que corresponde a $D_{\min}$, 0,30 | — | `fraccion_carga_minima` |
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

## Ambiente y escenarios

Símbolos de `docs/especificacion_perturbaciones.md` v1.2, sección 12.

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

## Estimación de estado

Símbolos de `docs/especificacion_estimacion.md` v1.1, sección 10.

| Símbolo | Significado | Unidad | Nombre en el código |
|---|---|---|---|
| $\hat{\tau}_F$, $\hat{\tau}_A$, $\hat{\tau}_H$, $\hat{\tau}_M$ | Constantes de tiempo estimadas, medianas de la creencia | s | `tau_F_est`, `tau_A_est`, `tau_H_est`, `tau_M_est` |
| $\hat{\theta}$ | Retardo estimado | s | `theta_est` |
| $\hat{\lambda}_k$ | Razón de aire calculada con los caudales predichos por las cadenas de gas y aire con las medianas actuales de $\tau_F$ y $\tau_A$ | — | `lam_est` |
| $\hat{\eta}_k$ | Fluctuación de carga estimada, $D_k - D^{\mathrm{ag}}_k$ | normalizado | `eta_est` |
| $w$ | Peso de un punto de la grilla | — | `pesos` |

## Agente y protocolo

Símbolos de `docs/especificacion_agente.md` v1.2, sección 14. $J$, $T_{\mathrm{hor}}$ y $C_{\mathrm{p}}$ se eligieron para no chocar con $M_k$, $H_k$ y $c_k$ de la planta.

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

## Símbolos generales

Símbolos de la especificación que no son variables del modelo. Aparecen en las pruebas y en la justificación de los parámetros.

| Símbolo | Significado | Unidad | Nombre en el código |
|---|---|---|---|
| $t$ | Tiempo continuo | s | `t` |
| $k_0$ | Paso en que ocurre un cambio, usado como referencia en la prueba 4 | — | `k0` |
| $\tau$ | Constante de tiempo de un bloque de primer orden cualquiera | s | `tau` |
| $a$ | Coeficiente de un bloque de primer orden cualquiera, $a = e^{-\Delta t/\tau}$ | — | `a` |
| $T_{90}$ | Tiempo en que el analizador completa el 90 % de su respuesta a un escalón, con $\tau_M = T_{90}/\ln 10$ | s | — |
| $V$ | Volumen del hogar | $\mathrm{m^3}$ | — |
| $Q$ | Caudal volumétrico de gases a través del hogar, con $\tau_H = V/Q$ | $\mathrm{m^3/s}$ | — |
| $z(t)$ | Salida de un bloque de primer orden cualquiera | según el bloque | `z` |
| $v$ | Entrada de un bloque de primer orden cualquiera | según el bloque | `entrada` |
| $z_{\mathrm{inicial}}$ | Valor de $z$ antes del escalón | según el bloque | `z_inicial` |
| $z_{\mathrm{final}}$ | Valor al que tiende $z$ después del escalón | según el bloque | `z_final` |

## Reglas

1. En figuras, ejes y leyendas usan los símbolos de esta tabla, por ejemplo $C_{kF}$ y no $C_F$.
2. En el código se usan los nombres de la última columna. Los comentarios que remiten a una ecuación pueden usar el nombre del código.
3. Los símbolos de las perturbaciones y los escenarios están en la sección Ambiente y escenarios, los de la estimación de estado en la sección Estimación de estado y los del agente y el protocolo experimental en la sección Agente y protocolo.
4. Un símbolo sin subíndice $k$ designa la señal completa, y con subíndice $k$ designa su valor en el paso $k$. Por ejemplo, $F$ es la trayectoria del caudal real de gas y $F_k$ es su valor en el paso $k$.
5. Las magnitudes sin marca son reales, la tilde marca magnitudes medidas y el sombrero magnitudes supuestas por el controlador o estimadas por el agente. Por ejemplo, $F_k$ es el caudal real de gas, $\tilde{F}_k$ el que reporta el medidor, $\hat{R}_{\mathrm{st}}$ el aire estequiométrico que supone el controlador y $\hat{\theta}$ el retardo que estima el agente. La falla se evalúa siempre sobre magnitudes reales.
6. $M_k$ es una magnitud real, el estado físico de la celda del analizador, que responde con retardo y sin sesgo. Lo que el analizador reporta es $\tilde{M}_k$. Se describe como "respuesta del analizador" y no como "fracción de $\mathrm{O_2}$ medida". El nombre `M` del código no cambia.
