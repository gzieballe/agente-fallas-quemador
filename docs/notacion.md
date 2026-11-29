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
| $M_k$ | Fracción de $\mathrm{O_2}$ medida | fracción molar, base húmeda | `M` |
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
| $\mathrm{O}_2^{\mathrm{eq}}(\lambda_k)$ | Fracción de $\mathrm{O_2}$ de equilibrio | fracción molar, base húmeda | `o2_eq` |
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
| $z(t)$ | Salida de un bloque de primer orden cualquiera, en la prueba 3 | según el bloque | `z` |
| $z_{\mathrm{inicial}}$ | Valor de $z$ antes del escalón | según el bloque | `z_inicial` |
| $z_{\mathrm{final}}$ | Valor al que tiende $z$ después del escalón | según el bloque | `z_final` |

## Reglas

1. En figuras, ejes y leyendas usan los símbolos de esta tabla, por ejemplo $C_{kF}$ y no $C_F$.
2. En el código se usan los nombres de la última columna. Los comentarios que remiten a una ecuación pueden usar el nombre del código.
3. Los símbolos del controlador, las perturbaciones y el agente se agregarán a esta tabla cuando se aprueben sus especificaciones.
4. Un símbolo sin subíndice $k$ designa la señal completa, y con subíndice $k$ designa su valor en el paso $k$. Por ejemplo, $F$ es la trayectoria del caudal real de gas y $F_k$ es su valor en el paso $k$.
