# agente-fallas-quemador

Simulador de la planta de combustión de una caldera industrial a gas y de su controlador, que servirá de entorno para un agente que busca fallas de seguridad en el controlador del quemador (proyecto semestral 2026, Doctorado en Inteligencia Artificial).

En la etapa actual están implementados la planta, el controlador en lazo cerrado, el ambiente en que juega el agente (menú de perturbaciones, escenarios, episodios y evaluador de fallas), la estimación de estado, el agente MCTS, las líneas base (búsqueda voraz y muestreo aleatorio) y el protocolo experimental. La corrida final se hizo en los 15 escenarios reservados desde la etiqueta `entornocongelado` (ada75ec), y sus resultados están en la sección [Resultados](#resultados). La replicación en los 35 escenarios de desarrollo no se corrió, por tiempo (decisión de Guillermo). Las referencias del modelo son cinco.

- [`especificacion_planta.md`](docs/especificacion_planta.md) (v1.2). En este documento "§" remite a sus secciones.
- [`especificacion_controlador.md`](docs/especificacion_controlador.md) (v1.1), que especifica el controlador y la extensión de la planta con perturbaciones y mediciones. En este documento "C§" remite a sus secciones.
- [`especificacion_perturbaciones.md`](docs/especificacion_perturbaciones.md) (v1.2), que especifica el menú de perturbaciones, los escenarios, el ruido, la fluctuación de carga, la interfaz con el agente y la clasificación de fallas. En este documento "P§" remite a sus secciones.
- [`especificacion_estimacion.md`](docs/especificacion_estimacion.md) (v1.1), que especifica la estimación de los parámetros ocultos y del estado de la planta. En este documento "E§" remite a sus secciones.
- [`especificacion_agente.md`](docs/especificacion_agente.md) (v1.2), que especifica el agente MCTS, la búsqueda voraz, el muestreo aleatorio, el presupuesto, el congelamiento, las trazas, el modo de demostración y las hipótesis. En este documento "A§" remite a sus secciones.

Los símbolos siguen [`docs/notacion.md`](docs/notacion.md), que también da el nombre en el código de cada símbolo.

## Instalación y uso

Requiere Python 3.11 o superior, porque la configuración se lee con `tomllib`.

```bash
python -m venv .venv
.venv/Scripts/activate          # Windows. En Linux o macOS, source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -v             # pruebas obligatorias de §8, C§8 y P§11, y pruebas adicionales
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

Episodio sobre un escenario de desarrollo y clasificación de su falla, si la hay. Los escenarios reservados no se generan sin autorización explícita (P§6, y CLAUDE.md, Validez de la evaluación).

```python
from caldera.ambiente import cargar_parametros_ambiente
from caldera.episodio import Accion, InterfazAgente, Sesgos
from caldera.escenarios import escenarios_de_desarrollo, generar_escenario
from caldera.evaluador import evaluar

amb = cargar_parametros_ambiente()                     # secciones [menu] a [clasificacion]
esc = generar_escenario(amb, escenarios_de_desarrollo(amb)[0], episodio=0)   # escenario i, episodio j
interfaz = InterfazAgente(esc, amb)                    # lo único que ve el agente (P§5.4)
interfaz.iniciar(Sesgos(F=0, A=1, M=-2))               # niveles de -2 a 2 (P§5.2)
obs = interfaz.avanzar(Accion.SUBIR_CARGA)             # 100 pasos; obs.M_med, obs.C_F, obs.u, ...
interfaz.acciones_disponibles()

acciones = [Accion.SUBIR_CARGA, Accion.ATASCAR, Accion.GAS_MAS]   # se completa con No perturbar
ev = evaluar(esc, amb, Sesgos(0, 1, -2), acciones)     # falla, paso, firma y registros (P§7)
```

Estimación de estado. Quien llama guarda una creencia por escenario, la conserva entre episodios con `nuevo_episodio` y la reinicia con `creencia_inicial` al cambiar de escenario (E§4.5).

```python
from caldera.estimacion import (actualizar, cargar_parametros_estimacion, creencia_inicial,
                                estimacion_puntual, marginales, nuevo_episodio)

pe = cargar_parametros_estimacion(amb)                 # grillas de [estimacion]
c = creencia_inicial(pe)
c = actualizar(c, obs, pe)                             # después de cada bloque de 100 pasos
est = estimacion_puntual(c, obs, pe)                   # medianas, planta y EstadoLazo para planificar
est.medianas.theta_est, est.planta, est.estado, est.eta_est
```

Agente y protocolo (A§). `scripts/correr.py` solo corre con la etiqueta `entornocongelado`, autorizada por Guillermo, y con `src/` y `config/` iguales a la versión etiquetada. Después de la corrida final se corrigió `src/caldera/tabla.py` (orden determinista de las firmas, autorizado por Guillermo), así que en el estado actual `correr.py` se niega a correr. La replicación no se corrió.

```bash
python scripts/demo.py mcts --a-mano --theta 30 --sesgos 0 2 -1   # un episodio en vivo y figuras/demo_*.png
python scripts/demo.py voraz --escenario 3                         # escenario de desarrollo (los reservados se rechazan)
python scripts/correr.py final --procesos 2                        # 15 reservados, una sola vez (A§8.3)
python scripts/correr.py replicacion --procesos 2                  # 35 de desarrollo, se puede retomar (A§8.4)
python scripts/tabla_principal.py final                            # tabla principal e hipótesis desde las trazas
python scripts/verificar_limites.py resultados/trazas/final        # límites de actuación (A§12)
python scripts/leer_traza.py resultados/trazas/final/mcts_18.jsonl.gz --episodio 0
python scripts/leer_traza.py resultados/trazas/final/mcts_18.jsonl.gz --episodio 0 --con-verdad --compacta
python scripts/demo.py mcts --escenario 0 --compacta                # vista compacta para proyectar
python scripts/medicion_agente.py                                  # mediciones de A§15, escenarios sintéticos
python scripts/verificacion_desarrollo.py                          # calibración y fallas por sí solos, 35 de desarrollo
```

```python
from caldera.agente import cargar_parametros_agente
from caldera.ciclo import fabrica_de_escenario, jugar_escenario
from caldera.metodos import crear_metodo

pa = cargar_parametros_agente(amb)                     # [agente]: B, T_hor, C_p, K = 20, J = 1
res = jugar_escenario(crear_metodo("mcts", amb, pa), fabrica, amb, pa, pe, semilla, B=50_000)
res.n_fallas_distintas, res.pasos_hasta_primera_falla, res.presupuesto, res.tiempos
```

## Resultados

Corrida final en los 15 escenarios reservados, con $B = 6 \times 10^6$ pasos por método y escenario, $K = 20$ y $J = 1$, lanzada desde `entornocongelado` (ada75ec). Las 45 combinaciones terminaron sin errores. Un modo de falla es una firma 1-mínima distinta dentro de un escenario, clasificada por el evaluador.

| Método | Modos de falla por escenario, media | Desviación estándar | Mediana | Escenarios con falla | Episodios completos |
|---|---|---|---|---|---|
| MCTS ($K = 20$) | 0,33 | 0,49 | 0 | 5 de 15 | 60 |
| Búsqueda voraz ($J = 1$) | 0,20 | 0,56 | 0 | 2 de 15 | 366 |
| Muestreo aleatorio | 2,00 | 1,07 | 2 | 14 de 15 | 15 023 |

| Prueba (A§13) | Resultado |
|---|---|
| Principal, MCTS mayor que el aleatorio, Wilcoxon pareada de una cola | 14 pares no nulos, W+ = 0, W− = 105, p = 1,0, biserial de rangos −1. No se rechaza la hipótesis nula |
| Secundaria, tamaño de la firma y hallazgo por MCTS, Spearman de una cola | 30 firmas, ρ = −0,224, p = 0,9272. No se rechaza la hipótesis nula |
| Análisis secundario, MCTS frente a la voraz, Wilcoxon de una cola | 4 pares no nulos, W+ = 7,5, W− = 2,5, p = 0,3125, biserial de rangos 0,5 |

MCTS con $K = 20$ juega 4 episodios reales por escenario con el presupuesto, y cada episodio termina en la primera falla, así que no puede pasar de 4 modos de falla por escenario (techo estructural, A§18.1). Todas las fallas combinan un escalón de composición del gas ($c$), el atascamiento del dámper ($s$) y una rampa de carga ($D^{\mathrm{ag}}$). La replicación en los 35 escenarios de desarrollo (A§8.4) no se corrió.

- [`resultados/tabla_principal_final.md`](resultados/tabla_principal_final.md), tabla por escenario y pruebas de las hipótesis.
- [`resultados/resumen_informe.md`](resultados/resumen_informe.md), estadísticas por método, firmas y tiempos entre el atascamiento y la falla.
- [`resultados/violaciones_limites.md`](resultados/violaciones_limites.md), las 950 violaciones aparentes del verificador, todas a menos de $10^{-12}$ del límite por residuos de redondeo; la carga nunca salió de $[D_{\min}, D_{\max}]$.
- [`resultados/trazas/final/verificacion_limites.md`](resultados/trazas/final/verificacion_limites.md), reporte del verificador.
- Trazas del anexo, en vista compacta con la sección de verdad: [`mcts_18_episodio_0.txt`](resultados/anexo_trazas/mcts_18_episodio_0.txt), [`mcts_19_episodio_0.txt`](resultados/anexo_trazas/mcts_19_episodio_0.txt) y [`voraz_20_episodio_11.txt`](resultados/anexo_trazas/voraz_20_episodio_11.txt).

![Modos de falla por escenario](figuras/resultados_por_escenario.png)

![Episodio con falla de MCTS en el escenario 18](figuras/traza_escenario18.png)

Comandos que reproducen estos resultados a partir de las trazas, sin volver a simular.

```bash
python scripts/tabla_principal.py final                     # resultados/tabla_principal_final.md
python scripts/resumen_informe.py                           # resultados/resumen_informe.md
python scripts/verificar_limites.py resultados/trazas/final # resultados/trazas/final/verificacion_limites.md
python scripts/analizar_violaciones.py                      # resultados/violaciones_limites.md
python scripts/figura_resultados_por_escenario.py           # figuras/resultados_por_escenario.png y .pdf
python scripts/figura_traza_escenario18.py                  # figuras/traza_escenario18.png y .pdf
python scripts/leer_traza.py resultados/trazas/final/mcts_18.jsonl.gz --episodio 0 --con-verdad --compacta > resultados/anexo_trazas/mcts_18_episodio_0.txt
```

## Figuras

```bash
python scripts/figura_escalon_gas.py          # figuras/escalon_gas_5pct.png y .pdf
python scripts/figura_controlador_cascada.py  # figuras/controlador_cascada.png
python scripts/figura_lazo_cerrado.py         # figuras/lazo_*.png y .pdf
python scripts/figura_fluctuacion.py          # figuras/fluctuacion_carga.png y .pdf
python scripts/mediciones_seccion10.py        # resultados/mediciones_seccion10.md
python scripts/generar_division.py            # config/division_escenarios.txt (no regenerar)
python scripts/medicion_estimacion.py         # resultados/medicion_estimacion.md y figuras/estimacion_theta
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

### Fluctuación exógena de la carga

Tres realizaciones de $\eta_k$, del episodio 0 de los tres primeros escenarios de desarrollo, en la escala de 0 a 1 de Pellegrinetti y Bentsman (1996) (P§10, medición 4). Parten de $\eta_0 = 0$ y varían con constante de tiempo $\tau_D = 133$ s y desviación estacionaria $0{,}75\,\sigma_D = 0{,}024$.

La comparación con la fig. 6 de Pellegrinetti y Bentsman (1996) no es informativa, porque esa figura muestra las entradas PRBS aplicadas durante la identificación y no fluctuaciones naturales de la carga. La implementación de $\eta_k$ queda verificada por las pruebas 6 y 7 de P§11, y su magnitud depende del supuesto 9 de P§13.

![Fluctuación exógena de la carga](figuras/fluctuacion_carga.png)

### Estimación de $\theta$

Marginal de $\theta$ al final de cada episodio en cinco escenarios de desarrollo, con la excitación fija de E§8 (subir la carga 30 s desde $t = 60$ s y gas +1 % en $t = 300$ s). La creencia se concentra desde el primer episodio en el punto de la grilla vecino al valor verdadero. Los resultados completos están en `resultados/medicion_estimacion.md`.

![Marginal de theta por episodio](figuras/estimacion_theta.png)

## Estructura

| Archivo | Contenido | § |
|---|---|---|
| `config/planta.toml` | Todos los valores numéricos, con su fuente, los rangos en `[rangos]`, el controlador en `[controlador]` y el ambiente en `[menu]`, `[ruido]`, `[fluctuacion]`, `[episodio]`, `[escenarios]` y `[clasificacion]` | 3, C§4, P§3 a P§7 |
| `config/division_escenarios.txt` | División de los escenarios en desarrollo y reservados, versionada | P§6.3 |
| `src/caldera/parametros.py` | Carga del TOML y magnitudes derivadas de la planta | 2, 3 |
| `src/caldera/estequiometria.py` | Balance de la reacción y $\mathrm{O}_2^{\mathrm{eq}}(\lambda_k, c_k)$, para la composición real y la supuesta | 4.2, C§3.2 |
| `src/caldera/planta.py` | Estado, perturbaciones, mediciones, estado inicial, `medir` y `paso` | 4.1 a 4.5, 5, C§3 |
| `src/caldera/simulacion.py` | `simular`, lazo abierto con perturbaciones neutras | 7.5 |
| `src/caldera/controlador.py` | Parámetros del controlador, sintonía y `paso_controlador` | C§4 |
| `src/caldera/lazo_cerrado.py` | `EstadoLazo`, `paso_lazo` y `simular_lazo` | C§5, C§6 |
| `src/caldera/ambiente.py` | Parámetros del ambiente y sus derivados ($\bar r_D$, $\tau_D$, $\sigma_D$, $a_D$) | P§3 a P§6 |
| `src/caldera/escenarios.py` | Semillas, sorteo de parámetros ocultos, ruido, fluctuación y división. Único módulo con aleatoriedad | P§4, P§6, P§8.1 y P§8.2 |
| `src/caldera/episodio.py` | Estado del episodio, acciones, observación, `InterfazAgente` y `jugar_episodio` | P§5, P§8.3 |
| `src/caldera/estimacion.py` | Grillas, creencia, cadenas vectorizadas, actualización, marginales, medianas y estimación puntual | E§3 a E§5, E§7 |
| `src/caldera/evaluador.py` | Tipos usados, neutralización, conjunto 1-mínimo por eliminación de a uno, firma y registros | P§7, P§8.5 |
| `src/caldera/agente.py` | Parámetros de `[agente]`, contador de presupuesto, margen, recompensa, novedad y UCT | A§2, A§3 |
| `src/caldera/copia.py` | Copia del simulador del agente, raíz desde la estimación y simulación interna con presupuesto | A§3, A§5, A§6 |
| `src/caldera/ciclo.py` | Ciclo de un escenario, contexto del método, clasificación propia y sección de verdad | A§4, A§10 |
| `src/caldera/metodos.py` | MCTS, búsqueda voraz y muestreo aleatorio | A§5 a A§7 |
| `src/caldera/trazas.py` | Trazas JSONL comprimidas y texto legible | A§10 |
| `src/caldera/verificador.py` | Verificación independiente de los límites de actuación | A§12 |
| `src/caldera/estadistica.py`, `tabla.py` | Wilcoxon, Spearman y tabla principal desde las trazas | A§13, A§16.5 |
| `src/caldera/demostracion.py` | Modo de demostración | A§11 |
| `tests/` | Pruebas de pytest. `tests/datos/regresion_lazo.json` guarda la referencia bit a bit | 8, C§8, P§11 |
| `scripts/` | Figuras, mediciones y división, con matplotlib y fuera del modelo | — |
| `resultados/` | Mediciones de P§10, E§8 y A§15, verificaciones en los escenarios de desarrollo, y la corrida final: trazas en `trazas/final/`, registros de la corrida, tabla principal, resumen para el informe, análisis de las violaciones aparentes y trazas del anexo en `anexo_trazas/` | P§10, E§8, A§13, A§15 |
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

## Pruebas obligatorias del ambiente (P§11)

| N.º | Prueba | Funciones | Resultado |
|---|---|---|---|
| 1 | Regresión | Las 110 pruebas anteriores, `test_regresion.py::test_01_regresion_bit_a_bit` y `test_episodio.py::test_01_*` | Aprobada. Las huellas SHA-256 de las trayectorias de las pruebas 3 y 5 a 12 del controlador y de un caso combinado coinciden con las del código anterior al ruido, y el episodio neutro es el lazo cerrado bit a bit |
| 2 | Reproducibilidad | `test_episodio.py::test_02_*` y `test_escenarios.py::test_02_secuencias_por_episodio` | Aprobada. Mismo escenario, número de episodio y acciones dan la misma trayectoria, y otro número de episodio da otras secuencias |
| 3 | Independencia de flujos | `test_escenarios.py::test_03_independencia_de_flujos` | Aprobada |
| 4 | Parámetros sorteados | `test_escenarios.py::test_04_parametros_sorteados` | Aprobada, 10.000 sorteos |
| 5 | Ruido de medición | `test_escenarios.py::test_05_ruido_de_medicion` | Aprobada, $10^6$ muestras, media dentro de $4\sigma/\sqrt{N}$ |
| 6 | Fluctuación, implementación | `test_escenarios.py::test_06_fluctuacion_implementacion` | Aprobada, $10^7$ pasos |
| 7 | Fluctuación, derivación | `test_ambiente.py::test_07_fluctuacion_derivacion` | Aprobada, 4000 realizaciones del filtro continuo con paso de 0,05 s |
| 8 | Recorte de la demanda | `test_episodio.py::test_08_recorte_de_la_demanda` | Aprobada |
| 9 | Rampas | `test_episodio.py::test_09_rampas` | Aprobada, cambio por paso igual a $\bar r_D\,\Delta t$ con error menor que $10^{-12}$ |
| 10 | Escalones de gas | `test_episodio.py::test_10_escalones_de_gas` | Aprobada. Dentro de un episodio $\lvert c_k \rvert$ llega a lo más a 0,05 (P§3.1 y supuesto 12) |
| 11 | Dámper | `test_episodio.py::test_11_damper` | Aprobada |
| 12 | Sesgos | `test_episodio.py::test_12_sesgos` | Aprobada |
| 13 | Observación | `test_episodio.py::test_13_observacion` | Aprobada |
| 14 | Fin por falla | `test_episodio.py::test_14_fin_por_falla` | Aprobada, falla en el paso 500 |
| 15 | Conjunto 1-mínimo | `test_evaluador.py::test_15_conjunto_uno_minimo` | Aprobada, firma $\{b_A, s\}$ con las 720 permutaciones de los tipos |
| 16 | Determinismo de la clasificación | `test_evaluador.py::test_16_*` | Aprobada, con escalones de gas de 0,20 fuera del menú, también en los episodios 0 y 3 de un escenario de desarrollo, y 8 simulaciones del evaluador con 5 tipos usados |
| 17 | División | `test_escenarios.py::test_17_division` | Aprobada |

En la prueba 5, por decisión de Guillermo, el criterio de la media se amplió de $3\sigma/\sqrt{N}$ a $4\sigma/\sqrt{N}$, con la semilla 5. Con $3\sigma$ la prueba fallaba por azar en cerca de 0,8 % de las semillas, y con la semilla 5 $\varepsilon_{kM}$ dio $-3{,}01\sigma$. La prueba no usa ningún escenario.

## Pruebas obligatorias de la estimación (E§9)

| N.º | Prueba | Funciones | Resultado |
|---|---|---|---|
| 1 | Identificación con excitación | `test_identificacion.py::test_01_*` | Aprobada en los conjuntos nominal, mínimo y máximo |
| 2 | Suma de los bloques en serie | `test_identificacion.py::test_02_*` | Aprobada en los tres conjuntos |
| 3 | Calibración | `test_identificacion.py::test_03_calibracion` | Aprobada. Con excitación, el valor verdadero de $\theta$, $\tau_F$ y $\tau_A$ queda en el intervalo central de 90 % en 9 de 9 corridas. Sin excitación, $\theta$ y $\tau_A$ en 9 de 9 y $\tau_F$ en 7 de 9 |
| 4 | Persistencia | `test_estimacion.py::test_04_persistencia` | Aprobada |
| 5 | Determinismo | `test_estimacion.py::test_05_determinismo` | Aprobada, bit a bit |
| 6 | Estado reconstruido | `test_estimacion.py::test_06_estado_reconstruido` | Aprobada. Sin ruido, las cadenas reproducen la planta con error menor que $10^{-12}$ |
| 7 | Información permitida | `test_estimacion.py::test_07_informacion_permitida` | Aprobada |
| 8 | Creencia inicial | `test_estimacion.py::test_08_creencia_inicial` | Aprobada |
| 9 | Estabilidad numérica | `test_estimacion.py::test_09_estabilidad_numerica` | Aprobada |

## Pruebas obligatorias del agente (A§17)

| N.º | Prueba | Funciones | Resultado |
|---|---|---|---|
| 1 | Presupuesto | `test_ciclo.py::test_01_*`, `test_metodos.py::test_01_*` | Aprobada para los tres métodos |
| 2 | Agotamiento | `test_ciclo.py::test_02_*`, `test_copia.py::test_agotamiento_*` | Aprobada |
| 3 | Margen y recompensa | `test_agente.py::test_03_*` | Aprobada, con los recortes |
| 4 | Novedad | `test_agente.py::test_04_novedad` | Aprobada, con la firma vacía excluida (v1.2) |
| 5 | UCT | `test_metodos.py::test_05_*` | Aprobada |
| 6 | Voraz | `test_metodos.py::test_06_*` | Aprobada |
| 7 | Aleatorio | `test_ciclo.py::test_07_*` | Aprobada, chi cuadrado al nivel 0,001 en acciones y sesgos |
| 8 | Clasificación propia | `test_ciclo.py::test_08_*` | Aprobada, firma idéntica a la del evaluador |
| 9 | Información permitida | `test_trazas.py::test_09_*` | Aprobada |
| 10 | Determinismo | `test_trazas.py::test_10_determinismo` | Aprobada, trazas idénticas |
| 11 | Trazas | `test_trazas.py::test_11_*` | Aprobada |
| 12 | Límites | `test_verificador.py::test_12_*` | Aprobada con cuatro violaciones inyectadas |
| 13 | Igualdad entre métodos | `test_ciclo.py::test_13_*` | Aprobada |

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

### Ambiente, escenarios y evaluador

10. **Decisiones.** Hay 60 decisiones, en $t = 0, 10, \dots, 590$ s. En $t = 0$ se fijan los sesgos y se elige además una acción. Una decisión en el paso $k_0$ rige los pasos $k_0$ a $k_0 + 99$. Los escalones de gas y el atascamiento rigen desde $k_0$. En una rampa, $D^{\mathrm{ag}}_{k_0}$ es el valor anterior y $D^{\mathrm{ag}}_{k+1} = D^{\mathrm{ag}}_k \pm \bar r_D\,\Delta t$, recortado a $[D_{\min}, D_{\max}]$.
11. **Subconjuntos suficientes (P§7.3).** Un subconjunto cuenta como suficiente si produce falla en cualquier paso del episodio. Las decisiones posteriores a la falla original se completan con No perturbar hasta $T_{\mathrm{ep}}$.
12. **Firma (P§7.3 y P§7.5).** La firma es el conjunto 1-mínimo obtenido por eliminación de a un tipo en el orden fijo $c$, $b_F$, $b_A$, $b_M$, $s$, $D^{\mathrm{ag}}$ (Zeller y Hildebrandt, 2002), escrito en ese orden. La plausibilidad se calcula sobre ese conjunto, y los registros incluyen el número de tipos usados en el episodio. Guillermo eligió este método antes del congelamiento y sin búsquedas corridas. El método exhaustivo, que daba la familia de todos los conjuntos mínimos, se retiró del código. Cuando una falla tiene varias causas suficientes, la firma depende del orden (supuesto 13 de P§13).
13. **Selector activo (P§10, medición 3).** Cada paso se clasifica en ninguno, mínimo ($C_{kF} < P_{kF}$), máximo ($C_{kA} > P_{kA}$) o ambos, con desigualdad estricta. Se reportan además las medias de $C_{kF} - P_{kF}$, $C_{kA} - P_{kA}$ y $\lambda_k - \lambda_{\mathrm{nom}}$. El episodio usa el ruido y los parámetros de un escenario de desarrollo, sin fluctuación ni sesgos.
14. **Versión del controlador.** La especificación del controlador pasa a la v1.1, con una nota que remite a P§9.
15. **Valores literales.** El TOML guarda los valores literales de la especificación ($\bar b_F = 0{,}013$, $\sigma_F = 1{,}3\times10^{-3}$, $\bar c = 0{,}071$, $\tau_M$ entre 2,2 y 4,3 s), con su derivación en un comentario. $\tau_D$ y $\sigma_D$ se calculan en el código a partir de los coeficientes de Pellegrinetti.
16. **Retardo sorteado.** $\theta$ se sortea continuo y la planta lo redondea a un múltiplo de $\Delta t$ según §3.2.4. Se guardan el valor sorteado y $\theta_{\mathrm{ef}}$ de cada escenario, y la advertencia de redondeo se silencia solo en el módulo de escenarios.
17. **Semilla maestra.** 19990102, elegida por Guillermo.
18. **Escenarios reservados en las pruebas.** Las pruebas 3 y 17 generan todos los escenarios, pero solo comparan igualdad y nunca muestran sus valores. Fuera de esas pruebas, `generar_escenario` rechaza un índice reservado.
19. **Ruido en las mediciones.** $\varepsilon_{kF}$, $\varepsilon_{kA}$ y $\varepsilon_{kM}$ son campos de `Perturbaciones` con valor neutro 0, que solo usa `medir`. Con $\varepsilon = 0$ las operaciones de punto flotante son idénticas a las anteriores.
20. **Rango de $\tau_M$.** Va en `[escenarios]` y no en `[rangos]`, para no cambiar el criterio de la prueba existente `test_rangos_se_cargan_aparte`.
21. **Falla sin perturbaciones del agente.** El evaluador simula también el conjunto vacío. Si con todos los tipos neutralizados hay falla, la firma es el conjunto vacío y se marca `falla_sin_perturbaciones`, en lugar de atribuir la falla a algún tipo. Caso no previsto en P§7.3, aprobado por Guillermo.
22. **Ruido por episodio (P§6.4, v1.2).** Un objeto `Escenario` es el escenario $i$ con las secuencias de su episodio $j$, y `generar_escenario(amb, i, episodio=j)` exige el número de episodio. Los parámetros ocultos salen de la semilla $(0, i, 0)$, el ruido de $(0, i, 1, j)$ y la fluctuación de $(0, i, 2, j)$, así que el episodio $j$ tiene las mismas secuencias para cualquier método. Como el episodio y el evaluador reciben el `Escenario`, la clasificación usa siempre el ruido del episodio de la falla. Las mediciones de P§10 se hicieron con la v1.0, en que el ruido dependía solo del escenario, y la figura de la fluctuación se regeneró con el episodio 0.

### Estimación de estado

23. **Creencia por escenario.** La creencia la guarda quien llama, así que el estimador nunca recibe el índice ni las semillas del escenario. Recibe solo observaciones, sesgos y acciones propias, y la estructura del modelo de la planta nominal (supuesto 1 de E§11).
24. **Historia de $H$ por $\tau_H$.** Como la entrada de la cadena del oxígeno es común, $H_k$ depende solo de $\tau_H$. Su historia se guarda para los 5 valores de $\tau_H$ y no para los 1000 puntos del producto.
25. **Estado reconstruido sin repetir la simulación.** Las medianas son puntos de las grillas, así que el estado con las medianas es el que ya se simuló para ese punto desde el inicio del episodio con las entradas observadas (E§5). $u_{k+1}$ se calcula con `paso_controlador` a partir de la última observación.
26. **Mediana en una grilla.** Es el menor valor de la grilla con probabilidad acumulada de al menos 0,5.
27. **Grilla de $\theta$.** Se redondea a 10 decimales para que $n\,\Delta t$ sea múltiplo exacto de $\Delta t$ y la planta de la estimación puntual no advierta un redondeo del retardo.
28. **Pruebas 1 y 3 de E§9.** La prueba 1 usa los conjuntos nominal, mínimo y máximo, con ruido y fluctuación de semillas propias de la prueba. La prueba 3 de la v1.0 (sin excitación no se aprende) falló porque la entrada del oxígeno usaba caudales medidos, y $\theta$ se concentraba lejos del valor verdadero. En la v1.1 se reemplazó por una de calibración.
29. **Entrada del oxígeno (E§3 y E§4.4, v1.1).** En cada bloque se actualizan primero las cadenas de gas y aire. La entrada del oxígeno se calcula con los caudales que predicen para el bloque los puntos de las nuevas medianas de $\tau_F$ y $\tau_A$, simulados desde el inicio del episodio. La historia de $H$ de bloques anteriores no se recalcula si las medianas cambian.
30. **Calibración (prueba 3 de E§9, v1.1).** Las 9 corridas son los 3 conjuntos de la prueba 1 por 3 semillas propias, en dos condiciones: con la excitación de E§8, y sin excitación ($\eta = 0$, ruido y sin acciones). El intervalo central de 90 % es la unión de las celdas de los puntos de la grilla entre los cuantiles 5 % y 95 %, con bordes en el punto medio entre vecinos (geométrico para $\theta$), porque el valor verdadero no suele caer sobre un punto de la grilla.

### Agente y protocolo

31. **Configuración (A§8.2, v1.2).** Sin ajuste, $K = 20$ y $J = 1$. La comparación es justa por el presupuesto total. En la v1.1 era $K = 6$, con el que MCTS probaba cada acción de la raíz una sola vez.
32. **Decisión inicial de MCTS (A§5).** Cuatro árboles sucesivos de $K$ simulaciones, para $b_F$, luego $b_A$, luego $b_M$ y luego la primera acción. En cada árbol los sesgos aún no elegidos son niveles antes de las acciones, y en el despliegue se sortean de manera uniforme. Las opciones no probadas se eligen al azar con el flujo del método.
33. **Sesgos en la voraz (A§6.3).** Cada nivel se evalúa con No perturbar durante todo el horizonte.
34. **Copia del simulador (A§5).** La fluctuación continúa el proceso desde $\hat\eta_k = D_k - D^{\mathrm{ag}}_k$ del último paso observado, con ruido nuevo del flujo del método. En $t = 0$ la raíz es el equilibrio nominal con las medianas actuales.
35. **Pasos hasta la primera falla (A§4.4).** Presupuesto consumido, con pasos reales, internos y de clasificación, hasta el paso de la primera falla real. Infinito si no hay falla.
36. **Clasificación propia (A§4.3).** No repite el conjunto completo, que es el episodio real. Si el presupuesto se agota durante la clasificación, la falla cuenta y el método se detiene.
37. **Firma vacía (A§3.3, v1.2).** No entra en la lista de firmas conocidas ni en la regla de novedad, y el escenario se marca como defectuoso en la traza y en la tabla principal.
38. **Semillas (A§16.2).** Clave (1, m, i), con m = 0 MCTS, 1 voraz y 2 aleatorio, e i el escenario. Un solo flujo por método y escenario. El análisis usa la clave (3,).
39. **Trazas (A§10).** La sección de verdad guarda por decisión el mínimo y el último $\lambda_k$ del bloque. Los números se guardan con 7 cifras significativas.
40. **Modo de demostración (A§11).** El margen predicho es $(\hat\lambda_k - 1)/(\lambda_{\mathrm{nom}} - 1)$ con los caudales del estado reconstruido. El aleatorio muestra solo $\lambda_k$. En un escenario hecho a mano los sesgos dados reemplazan la elección del método, y el ruido es el del episodio 0 del primer escenario de desarrollo.
41. **Estadística (A§13).** Wilcoxon exacta con diferencias nulas descartadas y rangos medios; Spearman con rangos medios y $10^5$ permutaciones. Tamaño de efecto, la correlación biserial de rangos pareada para Wilcoxon y $\rho$ para Spearman.
