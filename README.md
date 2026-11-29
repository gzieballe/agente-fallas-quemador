# agente-fallas-quemador

Simulador de la planta de combustión de una caldera industrial a gas, que servirá de entorno para un agente que busca fallas de seguridad en el controlador del quemador (proyecto semestral 2026, Doctorado en Inteligencia Artificial).

En la etapa actual está implementada solo la planta, en lazo abierto. La referencia única del modelo es [`especificacion_planta.md`](INSTRUCCIONES%20INICIALES/especificacion_planta.md) (v1.1), y en este documento "§" remite a sus secciones. Los símbolos siguen [`docs/notacion.md`](docs/notacion.md), que también da el nombre en el código de cada símbolo.

## Instalación y uso

Requiere Python 3.11 o superior, porque la configuración se lee con `tomllib`.

```bash
python -m venv .venv
.venv/Scripts/activate          # Windows. En Linux o macOS, source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -v             # las 11 pruebas obligatorias de §8 y pruebas adicionales
```

```python
from caldera.parametros import cargar_parametros
from caldera.simulacion import consignas_constantes, simular

p = cargar_parametros()                                        # lee config/planta.toml
tr = simular(consignas_constantes(1.05, p.A_nom, 120, p), p)   # escalón de +5 % en C_kF
tr.t, tr.M, tr.lam, tr.falla                                   # trayectorias como arreglos numpy
```

## Figura de verificación

```bash
python scripts/figura_escalon_gas.py      # genera figuras/escalon_gas_5pct.png y .pdf
```

La figura muestra la respuesta en lazo abierto a un escalón de +5 % en la consigna de gas $C_{kF}$. La razón de aire $\lambda_k$ baja de 1,150 a 1,095 en cerca de 1 s, al ritmo de $\tau_F$. La fracción de $\mathrm{O_2}$ en el hogar $H_k$ sigue casi de inmediato, con $\tau_H$, y la respuesta del analizador $M_k$ empieza a moverse $\theta_{\mathrm{ef}} = 6$ s después y se asienta con $\tau_M$. El caudal de aire $A_k$ no cambia porque $C_{kA}$ es constante.

![Escalón de +5 % en la consigna de gas](figuras/escalon_gas_5pct.png)

## Estructura

| Archivo | Contenido | § |
|---|---|---|
| `config/planta.toml` | Todos los valores numéricos, con su fuente, y los rangos en `[rangos]` | 3 |
| `src/caldera/parametros.py` | Carga del TOML y magnitudes derivadas | 2, 3 |
| `src/caldera/estequiometria.py` | $\mathrm{O}_2^{\mathrm{eq}}(\lambda_k)$ | 4.2 |
| `src/caldera/planta.py` | Estado, estado inicial y función `paso` | 4.1 a 4.5, 5 |
| `src/caldera/simulacion.py` | `simular`, que recibe una secuencia completa de consignas y entrega las trayectorias | 7.5 |
| `tests/` | Pruebas de pytest | 8 |
| `scripts/figura_escalon_gas.py` | Figura del escalón de gas, con matplotlib y fuera del modelo | — |
| `docs/notacion.md` | Referencia única de notación | — |

## Trazabilidad de las ecuaciones

| Ecuación | Código | § |
|---|---|---|
| $a = e^{-\Delta t/\tau}$ | `ParametrosPlanta.__post_init__` → `a_F`, `a_A`, `a_H`, `a_M` | 2, 4.2 |
| $\nu_{\mathrm{O_2}} = x + y/4$ | `ParametrosPlanta.__post_init__` → `nu_o2` | 4.2 |
| $R_{\mathrm{st}} = \nu_{\mathrm{O_2}}\,(1 + r_{\mathrm{N_2/O_2}}) = 2\,(1 + 3{,}76)$ | `ParametrosPlanta.__post_init__` → `R_st` | 3.1, 4.2 |
| $\delta = x + y/2 - \nu_{\mathrm{O_2}} = 1$ | `ParametrosPlanta.__post_init__` → `delta_gases` | 4.2 |
| $A_{\mathrm{nom}} = \lambda_{\mathrm{nom}}\, R_{\mathrm{st}}\, F_{\mathrm{nom}}$ | `ParametrosPlanta.__post_init__` → `A_nom` | 3.1 |
| $n = \theta_{\mathrm{ef}}/\Delta t$, con redondeo de $\theta/\Delta t$ y advertencia | `pasos_de_retardo`, `AdvertenciaRetardo`, `theta_efectivo` | 3.2.4 |
| $F_{k+1} = a_F F_k + (1-a_F)\, C_{kF}$ | `planta.paso` → `_primer_orden(estado.F, C_F, p.a_F)` | 4.2 |
| $A_{k+1} = a_A A_k + (1-a_A)\, C_{kA}$ | `planta.paso` → `_primer_orden(estado.A, C_A, p.a_A)` | 4.2 |
| $\lambda_k = A_k/(R_{\mathrm{st}} F_k)$ | `planta.razon_de_aire` | 4.2 |
| $\mathrm{O}_2^{\mathrm{eq}}(\lambda_k) = \nu_{\mathrm{O_2}}(\lambda_k - 1)/(R_{\mathrm{st}}\lambda_k + \delta)$ si $\lambda_k \ge 1$, y 0 si no | `estequiometria.o2_equilibrio` | 4.2 |
| $H_{k+1} = a_H H_k + (1-a_H)\,\mathrm{O}_2^{\mathrm{eq}}(\lambda_k)$ | `planta.paso` → `_primer_orden(estado.H, o2_eq, p.a_H)` | 4.2 |
| $M_{k+1} = a_M M_k + (1-a_M)\, H_{k-n}$ | `planta.paso` → `_primer_orden(estado.M, entrada_analizador, p.a_M)` | 4.2 |
| $\text{falla}_k = (\lambda_k < \lambda_{\mathrm{falla}})$ | `planta.paso` → `falla = lam < p.lambda_falla` | 4.2, 5.1 |
| Orden de cálculo, pasos 1 a 5 | `planta.paso`, comentarios `# 1.` a `# 5.` | 4.3 |
| Condiciones iniciales y cola llena | `planta.estado_inicial` | 4.4 |
| Error si $C_{kF} < 0$ o $C_{kA} < 0$ | `planta.paso` (`ValueError`) | 4.5.1 |
| Error si $F_k \le 0$ | `planta.razon_de_aire` (`ValueError`) | 4.5.2 |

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

## Pruebas obligatorias (§8)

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

## Decisiones de implementación aprobadas antes de escribir código

1. **Redondeo del retardo (§3.2.4).** El cociente $\theta/\Delta t$ se calcula con aritmética decimal exacta y los empates se redondean hacia arriba. En punto flotante binario 6,05/0,1 da 60,4999… y llevaría a $n = 60$.
2. **Estequiometría derivada (§3.1).** El TOML guarda $x$, $y$ y $r_{\mathrm{N_2/O_2}}$. De ellos se derivan $\nu_{\mathrm{O_2}}$, $R_{\mathrm{st}}$ y $\delta$ con el balance de §4.2, de modo que no pueden quedar inconsistentes.
3. **Salidas adicionales de `paso`.** Además de $M_k$, $\lambda_k$ y $\text{falla}_k$, se entregan $\mathrm{O}_2^{\mathrm{eq}}(\lambda_k)$ y la entrada del analizador $H_{k-n}$, para diagnóstico y para las pruebas 4 y 5. No cambian el modelo.
4. **Inicio del cambio de $M_k$ en la prueba 7.** Es el primer paso con $|M_k - M_0| > 10^{-12}$.
5. **Retardo nulo.** Si $n = 0$, la entrada del analizador es $H_k$ y la cola queda vacía. Está fuera del rango de escenarios ($\theta \ge 4$ s) y se maneja solo por robustez.
