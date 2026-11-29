# agente-fallas-quemador

Simulador de la planta de combustión de una caldera industrial a gas, que servirá de entorno para un agente que busca fallas de seguridad en el controlador del quemador (proyecto semestral 2026, Doctorado en Inteligencia Artificial).

**Etapa actual:** solo la planta, en lazo abierto. La referencia única es [`especificacion_planta.md`](especificacion_planta.md) (v1.0). Aquí, "§" se refiere a las secciones de ese documento.

## Instalación y uso

Requiere Python 3.11 o superior (se usa `tomllib`).

```bash
python -m venv .venv
.venv/Scripts/activate          # Windows;  en Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -v             # las 11 pruebas obligatorias de §8 y pruebas adicionales
```

```python
from caldera.parametros import cargar_parametros
from caldera.simulacion import consignas_constantes, simular

p = cargar_parametros()                                   # lee config/planta.toml
tr = simular(consignas_constantes(1.05, p.A_nom, 120, p), p)   # escalón de +5 % en el gas
tr.t, tr.M, tr.lam, tr.falla                              # trayectorias (arreglos numpy)
```

## Figura de verificación

```bash
python scripts/figura_escalon_gas.py      # genera figuras/escalon_gas_5pct.png y .pdf
```

Respuesta en lazo abierto a un escalón de +5 % en la consigna de gas: λ baja de 1,150 a 1,095 en ≈1 s (τ_F); el O₂ del hogar sigue casi de inmediato (τ_H), y la medición M empieza a moverse 6 s después (θ) y se asienta con τ_M.

![Escalón de +5 % en la consigna de gas](figuras/escalon_gas_5pct.png)

## Estructura

| Archivo | Contenido | § |
|---|---|---|
| `config/planta.toml` | Todos los valores numéricos, con su fuente, y los rangos en `[rangos]` | 3 |
| `src/caldera/parametros.py` | Carga del TOML y magnitudes derivadas | 2, 3 |
| `src/caldera/estequiometria.py` | $\mathrm{O}_2^{\mathrm{eq}}(\lambda)$ | 4.2 |
| `src/caldera/planta.py` | Estado, estado inicial, función `paso` | 4.1–4.5, 5 |
| `src/caldera/simulacion.py` | `simular`: secuencia completa → trayectorias | 7.5 |
| `tests/` | Pruebas de pytest | 8 |
| `scripts/figura_escalon_gas.py` | Figura del escalón de gas (usa matplotlib, fuera del modelo) | — |

## Trazabilidad: ecuaciones

| Ecuación | Código | § |
|---|---|---|
| $a = \exp(-\Delta t/\tau)$ | `ParametrosPlanta.__post_init__` → `a_F`, `a_A`, `a_H`, `a_M` | 2, 4.2 |
| $R_{\mathrm{st}} = 2\,(1+3{,}76)$ | `ParametrosPlanta.__post_init__` → `R_st = nu_o2 * (1 + n2_por_o2)`, con `nu_o2 = C + H/4 = 2` | 3.1, 4.2 |
| $A_{\mathrm{nom}} = \lambda_{\mathrm{nom}} R_{\mathrm{st}} F_{\mathrm{nom}}$ | `ParametrosPlanta.__post_init__` → `A_nom` | 3.1 |
| $n = \theta/\Delta t$, con redondeo y advertencia | `pasos_de_retardo`, `AdvertenciaRetardo`, `theta_efectivo` | 3.2.4 |
| $F_{k+1} = a_F F_k + (1-a_F) C_{kF}$ | `planta.paso` → `_primer_orden(estado.F, C_F, p.a_F)` | 4.2 |
| $A_{k+1} = a_A A_k + (1-a_A) C_{kA}$ | `planta.paso` → `_primer_orden(estado.A, C_A, p.a_A)` | 4.2 |
| $\lambda_k = A_k/(R_{\mathrm{st}} F_k)$ | `planta.razon_de_aire` | 4.2 |
| $\mathrm{O}_2^{\mathrm{eq}}(\lambda)$ por tramos | `estequiometria.o2_equilibrio`: `nu_o2 (λ−1) / (R_st λ + delta_gases)`, con `delta_gases = C + H/2 − nu_o2 = 1` | 4.2 |
| $H_{k+1} = a_H H_k + (1-a_H)\,\mathrm{O}_2^{\mathrm{eq}}(\lambda_k)$ | `planta.paso` → `_primer_orden(estado.H, o2_eq, p.a_H)` | 4.2 |
| $M_{k+1} = a_M M_k + (1-a_M) H_{k-n}$ | `planta.paso` → `_primer_orden(estado.M, entrada_analizador, p.a_M)` | 4.2 |
| $\text{falla}_k = (\lambda_k < \lambda_{\mathrm{falla}})$ | `planta.paso` → `falla = lam < p.lambda_falla` | 4.2, 5.1 |
| Orden de cálculo (pasos 1 a 5) | `planta.paso`, comentarios `# 1.` a `# 5.` | 4.3 |
| Condiciones iniciales y cola llena | `planta.estado_inicial` | 4.4 |
| Consignas negativas → error | `planta.paso` (`ValueError`) | 4.5.1 |
| $F_k \le 0$ → error | `planta.razon_de_aire` (`ValueError`) | 4.5.2 |

## Trazabilidad: parámetros

| Símbolo | Clave en `config/planta.toml` | Valor | § |
|---|---|---|---|
| Combustible (metano) | `[combustible] atomos_carbono`, `atomos_hidrogeno` | 1, 4 | 3.1, 6.1 |
| $\mathrm{N_2}/\mathrm{O_2}$ | `[aire] n2_por_o2` | 3,76 | 3.1 |
| $R_{\mathrm{st}}$ | derivado (`ParametrosPlanta.R_st`) | 9,52 | 3.1 |
| $\lambda_{\mathrm{nom}}$ | `[operacion] lambda_nom` | 1,15 | 3.1 |
| $\lambda_{\mathrm{falla}}$ | `[operacion] lambda_falla` | 1,0 | 3.1 |
| $F_{\mathrm{nom}}$ | `[operacion] F_nom` | 1 | 3.1 |
| $A_{\mathrm{nom}}$ | derivado (`ParametrosPlanta.A_nom`) | 10,948 | 3.1 |
| $\tau_F$, $\tau_A$, $\tau_H$, $\tau_M$ | `[dinamica] tau_F`, `tau_A`, `tau_H`, `tau_M` | 1, 5, 1, 4,3 s | 3.1 |
| $\theta$ | `[dinamica] theta` | 6 s | 3.1 |
| $\Delta t$ | `[simulacion] dt` | 0,1 s | 3.1 |
| Rangos de $\tau_F$, $\tau_A$, $\tau_H$, $\theta$ | `[rangos]` (no se usan en esta etapa) | — | 3.1, 3.2.3 |

## Pruebas obligatorias (§8)

| N.º | Prueba | Función(es) | Resultado |
|---|---|---|---|
| 1 | Estequiometría | `test_estequiometria.py::test_01_estequiometria` | Aprobada |
| 2 | Estado estacionario | `test_planta.py::test_02_estado_estacionario` | Aprobada |
| 3 | Respuesta de cada bloque | `test_planta.py::test_03_*` (4 bloques) | Aprobada |
| 4 | Retardo exacto | `test_planta.py::test_04_*` | Aprobada |
| 5 | Inicialización de la cola | `test_planta.py::test_05_inicializacion_de_la_cola` | Aprobada |
| 6 | Convergencia con el paso | `test_simulacion.py::test_06_convergencia_con_el_paso` | Aprobada: diferencia de 1,21 % (límite 2 %) |
| 7 | Consistencia con Abbott | `test_simulacion.py::test_07_consistencia_con_abbott` | Aprobada: 6,4 s (rango 3–13 s; Abbott ≈ 6,5 s) |
| 8 | Falla sobre el estado real | `test_planta.py::test_08_falla_sobre_el_estado_real` | Aprobada |
| 9 | Retardo no múltiplo de Δt | `test_parametros.py::test_09_retardo_no_multiplo_de_dt` | Aprobada: n = 61, θ efectivo = 6,1 s |
| 10 | Sin valores fijos en el código | `test_parametros.py::test_10_*`, `test_simulacion.py::test_10_*` | Aprobada |
| 11 | Casos límite | `test_planta.py::test_11_*` | Aprobada |

## Decisiones de implementación (aprobadas antes de escribir código)

1. **Redondeo del retardo (§3.2.4).** El cociente θ/Δt se calcula con aritmética decimal exacta y los empates se redondean hacia arriba. En punto flotante binario, 6,05/0,1 = 60,4999… y daría n = 60.
2. **Estequiometría derivada (§3.1).** El TOML guarda los átomos del combustible y N₂/O₂. $R_{\mathrm{st}}$, el "2" (O₂ estequiométrico) y el "+1" de los gases húmedos se derivan del balance de §4.2, así que no pueden quedar inconsistentes.
3. **Salidas adicionales de `paso`.** Además de $M_k$, $\lambda_k$ y $\text{falla}_k$, se entregan `o2_eq` y `entrada_analizador` ($H_{k-n}$) para diagnóstico y para las pruebas 4 y 5. No cambian el modelo.
4. **Inicio del cambio de M en la prueba 7:** primer paso con $|M_k - M_0| > 10^{-12}$.
5. **Retardo nulo:** si $n = 0$, la entrada del analizador es $H_k$ y la cola queda vacía. Está fuera del rango de escenarios (θ ≥ 4 s) y se maneja solo por robustez.
