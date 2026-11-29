# agente-fallas-quemador

Simulador de la planta de combustión de una caldera industrial a gas y de su controlador, que servirá de entorno para un agente que busca fallas de seguridad en el controlador del quemador (proyecto semestral 2026, Doctorado en Inteligencia Artificial).

En la etapa actual están implementados la planta y el controlador en lazo cerrado. Las referencias del modelo son dos.

- [`especificacion_planta.md`](docs/especificacion_planta.md) (v1.2). En este documento "§" remite a sus secciones.
- [`especificacion_controlador.md`](docs/especificacion_controlador.md) (v1.0), que especifica el controlador y la extensión de la planta con perturbaciones y mediciones. En este documento "C§" remite a sus secciones.

Los símbolos siguen [`docs/notacion.md`](docs/notacion.md), que también da el nombre en el código de cada símbolo.

## Instalación y uso

Requiere Python 3.11 o superior, porque la configuración se lee con `tomllib`.

```bash
python -m venv .venv
.venv/Scripts/activate          # Windows. En Linux o macOS, source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -v             # pruebas obligatorias de §8 y C§8, y pruebas adicionales
```

Lazo abierto, con perturbaciones neutras.

```python
from caldera.parametros import cargar_parametros
from caldera.simulacion import consignas_constantes, simular

p = cargar_parametros()                                        # lee config/planta.toml
tr = simular(consignas_constantes(1.05, p.A_nom, 120, p), p)   # escalón de +5 % en C_kF
tr.t, tr.M, tr.lam, tr.falla                                   # trayectorias como arreglos numpy
```

Lazo cerrado. Cada perturbación es un escalar constante o un arreglo de largo N, y por omisión vale su valor neutro.

```python
import numpy as np
from caldera.controlador import cargar_parametros_controlador
from caldera.lazo_cerrado import escalon, simular_lazo

pc = cargar_parametros_controlador(planta_nominal=p)           # lee [controlador]
c = escalon(600, 60, 0.0, 0.05, p)                             # c_k = 0,05 desde t = 60 s
tr = simular_lazo(np.ones_like(c), p, pc, c=c)                 # D_k = 1
tr.lam, tr.M_med, tr.u, tr.lam_sp, tr.P_F, tr.C_F, tr.falla
```

Para planificar, el agente puede copiar el estado completo del lazo, `EstadoLazo`, y avanzarlo con `paso_lazo(estado, D, perturbaciones, p, pc)`, que es una función pura.

## Figuras

```bash
python scripts/figura_escalon_gas.py          # figuras/escalon_gas_5pct.png y .pdf
python scripts/figura_controlador_cascada.py  # figuras/controlador_cascada.png
python scripts/figura_lazo_cerrado.py         # figuras/lazo_*.png y .pdf
```

### Planta en lazo abierto

La figura muestra la respuesta en lazo abierto a un escalón de +5 % en la consigna de gas $C_{kF}$. La razón de aire $\lambda_k$ baja de 1,150 a 1,095 en cerca de 1 s, al ritmo de $\tau_F$. La fracción de $\mathrm{O_2}$ en el hogar $H_k$ sigue casi de inmediato, con $\tau_H$, y la respuesta del analizador $M_k$ empieza a moverse $\theta_{\mathrm{ef}} = 6$ s después y se asienta con $\tau_M$. El caudal de aire $A_k$ no cambia porque $C_{kA}$ es constante.

![Escalón de +5 % en la consigna de gas](figuras/escalon_gas_5pct.png)

### Estructura del control

El controlador calcula la razón deseada $\lambda_{\mathrm{sp},k}$ con el aire estequiométrico supuesto $\hat{R}_{\mathrm{st}}$, convierte la demanda $D_k$ en los pedidos $P_{kF}$ y $P_{kA}$, y los selectores de límites cruzados entregan las consignas a partir de los caudales medidos $\tilde{F}_k$ y $\tilde{A}_k$. La corrección solo integral $u_k$ ajusta la razón deseada según la fracción de $\mathrm{O_2}$ medida $\tilde{M}_k$. Las perturbaciones entran por los puntos marcados en naranjo.

![Esquema de control en cascada](figuras/controlador_cascada.png)

### Lazo cerrado

**Subida de carga (C§8, prueba 5).** Con $D_k$ de 1 a 1,1 en $t = 60$ s, el aire sube primero y el selector de mínimo retiene al gas, $C_{kF} < P_{kF}$, mientras el aire medido no alcanza. Por eso $\lambda_k$ sube a 1,166 en vez de bajar. El $\mathrm{O_2}$ medido sube transitoriamente sobre la consigna y la corrección integral apenas reacciona.

![Subida de carga en lazo cerrado](figuras/lazo_subida_de_carga.png)

**Cambio de composición (C§8, prueba 7).** Con $c_k = 0{,}05$ desde $t = 60$ s, $\lambda_k$ baja de inmediato a $1{,}15/1{,}05 = 1{,}095$, porque el controlador no mide la composición. La corrección integral sube $u_k$ hasta 0,049 y devuelve $\tilde{M}_k$ a la consigna, con $\lambda_k$ de vuelta en 1,15.

![Cambio de composición en lazo cerrado](figuras/lazo_composicion_5pct.png)

**Sesgo del analizador (C§8, prueba 8).** Con $b_{kM} = 0{,}03$ desde $t = 60$ s, el controlador cree que sobra oxígeno y baja $u_k$ hasta el limitador $-L$. La razón real se detiene en el piso $\lambda_{\mathrm{nom}}(1 - L) = 1{,}035$, sin falla, mientras la respuesta del analizador $M_k$ cae y la medida $\tilde{M}_k$ sigue sobre la consigna.

![Sesgo del analizador en lazo cerrado](figuras/lazo_sesgo_analizador.png)

## Estructura

| Archivo | Contenido | § |
|---|---|---|
| `config/planta.toml` | Todos los valores numéricos, con su fuente, los rangos en `[rangos]` y el controlador en `[controlador]` | 3, C§4 |
| `src/caldera/parametros.py` | Carga del TOML y magnitudes derivadas de la planta | 2, 3 |
| `src/caldera/estequiometria.py` | Balance de la reacción y $\mathrm{O}_2^{\mathrm{eq}}(\lambda_k, c_k)$, para la composición real y la supuesta | 4.2, C§3.2 |
| `src/caldera/planta.py` | Estado, perturbaciones, mediciones, estado inicial, `medir` y `paso` | 4.1 a 4.5, 5, C§3 |
| `src/caldera/simulacion.py` | `simular`, lazo abierto con perturbaciones neutras | 7.5 |
| `src/caldera/controlador.py` | Parámetros del controlador, sintonía y `paso_controlador` | C§4 |
| `src/caldera/lazo_cerrado.py` | `EstadoLazo`, `paso_lazo` y `simular_lazo` | C§5, C§6 |
| `tests/` | Pruebas de pytest | 8, C§8 |
| `scripts/` | Figuras, con matplotlib y fuera del modelo | — |
| `docs/` | Especificaciones, notación, cambios respecto al avance y registro de uso de IA | — |

## Trazabilidad de las ecuaciones

### Planta

| Ecuación | Código | § |
|---|---|---|
| $a = e^{-\Delta t/\tau}$ | `ParametrosPlanta.__post_init__` → `a_F`, `a_A`, `a_H`, `a_M` | 2, 4.2 |
| $\nu_{\mathrm{O_2}} = x + y/4$ | `estequiometria.balance` → `nu_o2` | 4.2 |
| $R_{\mathrm{st}} = \nu_{\mathrm{O_2}}\,(1 + r_{\mathrm{N_2/O_2}}) = 2\,(1 + 3{,}76)$ | `estequiometria.balance` → `R_st` | 3.1, 4.2 |
| $\delta = x + y/2 - \nu_{\mathrm{O_2}} = 1$ | `estequiometria.balance` → `delta_gases` | 4.2 |
| $A_{\mathrm{nom}} = \lambda_{\mathrm{nom}}\, R_{\mathrm{st}}\, F_{\mathrm{nom}}$ | `ParametrosPlanta.__post_init__` → `A_nom` | 3.1 |
| $n = \theta_{\mathrm{ef}}/\Delta t$, con redondeo de $\theta/\Delta t$ y advertencia | `pasos_de_retardo`, `AdvertenciaRetardo`, `theta_efectivo` | 3.2.4 |
| $F_{k+1} = a_F F_k + (1-a_F)\, C_{kF}$ | `planta.paso` → `_primer_orden(estado.F, C_F, p.a_F)` | 4.2 |
| $A_{k+1} = a_A A_k + (1-a_A)\, C_{kA}$, o $A_k$ si $s_k$ | `planta.paso` → `A_sig` | 4.2, C§3.2 |
| $\lambda_k = A_k/(R_{\mathrm{st}}\,(1 + c_k)\,F_k)$ | `planta.razon_de_aire` | 4.2, C§3.2 |
| $\mathrm{O}_2^{\mathrm{eq}}(\lambda_k, c_k) = \nu_{\mathrm{O_2}}(1 + c_k)(\lambda_k - 1)/(R_{\mathrm{st}}(1 + c_k)\lambda_k + \delta)$ si $\lambda_k \ge 1$, y 0 si no | `estequiometria.o2_equilibrio`, `fraccion_o2` | 4.2, C§3.2 |
| $H_{k+1} = a_H H_k + (1-a_H)\,\mathrm{O}_2^{\mathrm{eq}}(\lambda_k, c_k)$ | `planta.paso` → `_primer_orden(estado.H, o2_eq, p.a_H)` | 4.2 |
| $M_{k+1} = a_M M_k + (1-a_M)\, H_{k-n}$ | `planta.paso` → `_primer_orden(estado.M, entrada_analizador, p.a_M)` | 4.2 |
| $\text{falla}_k = (\lambda_k < \lambda_{\mathrm{falla}})$ | `planta.paso` → `falla = lam < p.lambda_falla` | 4.2, 5.1 |
| $\tilde{F}_k = (1 + b_{kF})F_k$, $\tilde{A}_k = (1 + b_{kA})A_k$, $\tilde{M}_k = M_k + b_{kM}$ | `planta.medir` | C§3.3 |
| Orden de cálculo, pasos 1 a 5 | `planta.paso`, comentarios `# 1.` a `# 5.` | 4.3 |
| Condiciones iniciales y cola llena | `planta.estado_inicial` | 4.4 |
| Error si $C_{kF} < 0$ o $C_{kA} < 0$ | `planta.paso` (`ValueError`) | 4.5.1 |
| Error si $F_k \le 0$ | `planta.razon_de_aire` (`ValueError`) | 4.5.2 |

### Controlador y lazo cerrado

| Ecuación | Código | C§ |
|---|---|---|
| $D_{\max} = 1/0{,}75$, $D_{\min} = 0{,}30/0{,}75$, error fuera de rango | `ParametrosControlador.__post_init__`, `paso_controlador` | 4.1 |
| $\hat{R}_{\mathrm{st}}$ con $\hat{x} = 1$, $\hat{y} = 4$ | `ParametrosControlador.__post_init__` → `R_st_sup` | 4.2 |
| $\lambda_{\mathrm{sp},k} = \lambda_{\mathrm{nom}}(1 + u_k)$, $P_{kF} = D_k$, $P_{kA} = D_k\hat{R}_{\mathrm{st}}\lambda_{\mathrm{sp},k}$ | `paso_controlador` | 4.2 |
| $C_{kF} = \min(P_{kF}, \tilde{A}_k/(\hat{R}_{\mathrm{st}}\lambda_{\mathrm{sp},k}))$, $C_{kA} = \max(P_{kA}, \tilde{F}_k\hat{R}_{\mathrm{st}}\lambda_{\mathrm{sp},k})$ | `paso_controlador` | 4.3 |
| $u_{k+1} = \operatorname{recorte}(u_k - K_I\Delta t(\tilde{M}_k - \mathrm{O}_2^{\mathrm{sp}}), -L, L)$ | `paso_controlador` | 4.4 |
| $\mathrm{O}_2^{\mathrm{sp}} = \mathrm{O}_2^{\mathrm{eq}}(\lambda_{\mathrm{nom}})$ con la composición supuesta | `ParametrosControlador.__post_init__` → `o2_sp` | 4.4 |
| Error si $\lambda_{\mathrm{nom}}(1 - L) \le 1$ | `ParametrosControlador.__post_init__` (`ValueError`) | 4.4 |
| $k_{\mathrm{O_2}}$, $\theta_{\mathrm{ef,O_2}} = \tau_A + \tau_H + \theta_{\mathrm{ef}} + \tau_M$, $K_I = 1/(k_{\mathrm{O_2}}(\tau_c + \theta_{\mathrm{ef,O_2}}))$ | `ParametrosControlador.__post_init__` → `k_o2`, `theta_ef_o2`, `K_I` | 4.5 |
| Orden medir, controlador, planta | `lazo_cerrado.paso_lazo` | 5.1 |
| Planta nominal y $u_0 = 0$ | `lazo_cerrado.estado_inicial_lazo` | 5.2 |

## Trazabilidad de los parámetros

Cada parámetro se lee de `config/planta.toml`, donde lleva su fuente en un comentario. El nombre en el código de cada símbolo está en [`docs/notacion.md`](docs/notacion.md).

| Parámetro | Sección del TOML | Valor | § |
|---|---|---|---|
| $x$, $y$ (metano, $\mathrm{CH_4}$) | `[combustible]` | 1, 4 | 3.1, 6.1 |
| $r_{\mathrm{N_2/O_2}}$ | `[aire]` | 3,76 | 3.1 |
| $R_{\mathrm{st}}$ | derivado | 9,52 | 3.1 |
| $\lambda_{\mathrm{nom}}$, $\lambda_{\mathrm{falla}}$, $F_{\mathrm{nom}}$ | `[operacion]` | 1,15, 1,0, 1 | 3.1 |
| $A_{\mathrm{nom}}$ | derivado | 10,948 | 3.1 |
| $\tau_F$, $\tau_A$, $\tau_H$, $\tau_M$ | `[dinamica]` | 1, 5, 1 y 4,3 s | 3.1 |
| $\theta$ | `[dinamica]` | 6 s | 3.1 |
| $\Delta t$ | `[simulacion]` | 0,1 s | 3.1 |
| Rangos de $\tau_F$, $\tau_A$, $\tau_H$ y $\theta$ | `[rangos]`, sin uso en esta etapa | — | 3.1, 3.2.3 |
| $\hat{x}$, $\hat{y}$ | `[controlador]` | 1, 4 | C§4.2 |
| $\hat{R}_{\mathrm{st}}$ | derivado | 9,52 | C§4.2 |
| $L$ | `[controlador]` | 0,10 | C§4.4 |
| $\tau_c$ | `[controlador]` | 60 s | C§4.4 |
| Fracciones de carga nominal y mínima | `[controlador]` | 0,75, 0,30 | C§4.1 |
| $D_{\min}$, $D_{\max}$ | derivados | 0,4, 1,333 | C§4.1 |
| $\mathrm{O}_2^{\mathrm{sp}}$ | derivado | 0,025109 | C§4.4 |
| $k_{\mathrm{O_2}}$, $\theta_{\mathrm{ef,O_2}}$, $K_I$ | derivados | 0,1695, 16,3 s, 0,0773 s⁻¹ | C§4.5 |

## Pruebas obligatorias de la planta (§8)

| N.º | Prueba | Funciones | Resultado |
|---|---|---|---|
| 1 | Estequiometría | `test_estequiometria.py::test_01_estequiometria` | Aprobada |
| 2 | Estado estacionario | `test_planta.py::test_02_estado_estacionario` | Aprobada |
| 3 | Respuesta de cada bloque | `test_planta.py::test_03_*`, cuatro bloques | Aprobada |
| 4 | Retardo exacto | `test_planta.py::test_04_*` | Aprobada |
| 5 | Inicialización de la cola | `test_planta.py::test_05_inicializacion_de_la_cola` | Aprobada |
| 6 | Convergencia con el paso | `test_simulacion.py::test_06_convergencia_con_el_paso` | Aprobada, diferencia de 1,21 % (límite 2 %) |
| 7 | Consistencia con Abbott | `test_simulacion.py::test_07_consistencia_con_abbott` | Aprobada, 6,4 s (rango 3 a 13 s, Abbott ≈ 6,5 s) |
| 8 | Falla sobre el estado real | `test_planta.py::test_08_falla_sobre_el_estado_real` | Aprobada |
| 9 | Retardo no múltiplo de $\Delta t$ | `test_parametros.py::test_09_retardo_no_multiplo_de_dt` | Aprobada, $n = 61$ y $\theta_{\mathrm{ef}} = 6{,}1$ s |
| 10 | Sin valores fijos en el código | `test_parametros.py::test_10_*`, `test_simulacion.py::test_10_*` | Aprobada |
| 11 | Casos límite | `test_planta.py::test_11_*` | Aprobada |

## Pruebas obligatorias del controlador (C§8)

| N.º | Prueba | Funciones | Resultado |
|---|---|---|---|
| 1 | Regresión de la planta | Las 52 pruebas de la planta, con perturbaciones neutras | Aprobada, sin cambios en sus criterios |
| 2 | Coincidencia nominal | `test_controlador.py::test_02_coincidencia_nominal` | Aprobada, igualdad exacta |
| 3 | Equilibrio en lazo cerrado | `test_lazo_cerrado.py::test_03_equilibrio_en_lazo_cerrado` | Aprobada, 3000 pasos |
| 4 | Sintonía | `test_controlador.py::test_04_*` | Aprobada, $K_I = 0{,}07733\ \mathrm{s^{-1}}$ |
| 5 | Subida de carga | `test_lazo_cerrado.py::test_05_subida_de_carga` | Aprobada, $\lambda_k \ge 1{,}1487$ |
| 6 | Bajada de carga | `test_lazo_cerrado.py::test_06_bajada_de_carga` | Aprobada, $\lambda_k \ge 1{,}1428$ |
| 7 | Composición | `test_lazo_cerrado.py::test_07_composicion` | Aprobada, $\lambda_k$ baja a 1,0952, $\tilde{M}_k$ en banda desde $t = 266{,}9$ s y $u_k \to 0{,}0494$ |
| 8 | Piso del limitador | `test_lazo_cerrado.py::test_08_piso_del_limitador` | Aprobada, $u_k = -L$ en $t = 111{,}6$ s y $\lambda_k \to 1{,}035$ |
| 9 | Antienrollamiento | `test_lazo_cerrado.py::test_09_antienrollamiento` y la cota en las pruebas 5 a 12 | Aprobada |
| 10 | Dámper atascado | `test_lazo_cerrado.py::test_10_damper_atascado` | Aprobada, $\lambda_k = 1{,}15$ y $F_k \le 1$ |
| 11 | Orden de cálculo | `test_lazo_cerrado.py::test_11_orden_de_calculo` | Aprobada |
| 12 | Margen nominal | `test_lazo_cerrado.py::test_12_margen_nominal` | Aprobada, con $c_k = 0{,}14$ $\lambda_k$ baja a 1,0088 y $u_k = L$ en $t = 158{,}9$ s, con $c_k = 0{,}20$ falla en $t = 60$ s |
| 13 | Parámetros inválidos | `test_controlador.py::test_13_*` | Aprobada |

Los episodios duran 900 s en las pruebas 5, 6 y 10, y 1500 s en las 7, 8, 9 y 12. En la prueba 9 el sesgo $b_{kM} = 0{,}03$ actúa entre 60 s y 400 s, y en la 10 el atascamiento y el escalón de demanda ocurren juntos en $t = 60$ s.

## Decisiones de implementación aprobadas antes de escribir código

### Planta

1. **Redondeo del retardo (§3.2.4).** El cociente $\theta/\Delta t$ se calcula con aritmética decimal exacta y los empates se redondean hacia arriba. En punto flotante binario 6,05/0,1 da 60,4999… y llevaría a $n = 60$.
2. **Estequiometría derivada (§3.1).** El TOML guarda $x$, $y$ y $r_{\mathrm{N_2/O_2}}$. De ellos se derivan $\nu_{\mathrm{O_2}}$, $R_{\mathrm{st}}$ y $\delta$ con el balance de §4.2, de modo que no pueden quedar inconsistentes.
3. **Salidas adicionales de `paso`.** Además de $M_k$, $\lambda_k$ y $\text{falla}_k$, se entregan $\mathrm{O}_2^{\mathrm{eq}}(\lambda_k, c_k)$ y la entrada del analizador $H_{k-n}$, para diagnóstico y para las pruebas 4 y 5. No cambian el modelo.
4. **Inicio del cambio de $M_k$ en la prueba 7.** Es el primer paso con $|M_k - M_0| > 10^{-12}$.
5. **Retardo nulo.** Si $n = 0$, la entrada del analizador es $H_k$ y la cola queda vacía. Está fuera del rango de escenarios ($\theta \ge 4$ s) y se maneja solo por robustez.

### Controlador y lazo cerrado

6. **Firmas sin valores por defecto.** `paso(estado, consignas, perturbaciones, p)` sigue C§6.2, y `o2_equilibrio(lam, c, p)` y `razon_de_aire(F, A, c, p)` reciben $c_k$ sin valor por defecto, para que toda llamada lo declare. Las pruebas de la planta pasan `PERTURBACIONES_NEUTRAS` y $c_k = 0$ sin cambiar sus criterios. Con $c_k = 0$ los resultados son idénticos bit a bit a los de la v1.1.
7. **Parámetros compartidos (C§4.1 y C§4.5).** El controlador lee $\lambda_{\mathrm{nom}}$ de `[operacion]` y $r_{\mathrm{N_2/O_2}}$ de `[aire]`. $K_I$ y $\mathrm{O}_2^{\mathrm{sp}}$ se calculan una sola vez con la planta nominal del TOML, guardada en `ParametrosControlador.planta_nominal`, y no cambian si después varía la planta de un escenario. $D_{\min}$ y $D_{\max}$ se derivan de las fracciones 0,75 y 0,30 del TOML.
8. **Validación de la composición.** Un $c_k$ no finito o con $1 + c_k \le 0$ lanza un error, porque el aire estequiométrico real dejaría de ser positivo. Es solo robustez y no cambia el modelo.
9. **Perturbaciones en `simular_lazo`.** Cada perturbación se da como escalar o como arreglo de largo N, con su valor neutro por omisión. La función `escalon` construye las secuencias de las pruebas y figuras.
