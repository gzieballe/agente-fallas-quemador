"""Mediciones de la sección 15 de especificacion_agente.md v1.2, con escenarios sintéticos.

    python scripts/medicion_agente.py

No usa escenarios de la división. Los tres escenarios sintéticos tienen los parámetros nominal,
mínimo y máximo de las pruebas de estimación, con ruido y fluctuación de semillas propias.

1. Tiempo por decisión de MCTS (K = 20) y de la voraz (J = 1), separando la simulación (pasos de la
   copia y de la planta real) de la lógica (árbol, recompensas, estimación). Un episodio completo
   por método y escenario sintético, con el presupuesto completo.
2. Proyección del tiempo de la corrida final (15 escenarios por 3 métodos) y de la replicación
   (35 por 3), con 2 procesos. Cada corrida consume exactamente B pasos, así que su tiempo es B por
   el costo medido por paso de presupuesto. El aleatorio suma la clasificación del evaluador, que
   no se descuenta y depende del número de fallas, desconocido antes de correr; se da para 0, 250 y
   1000 fallas por escenario. La eficiencia con 2 procesos se mide corriendo dos trabajos a la vez.
3. Tiempo de un episodio del modo de demostración con MCTS.

Escribe resultados/medicion_agente.md.
"""

from __future__ import annotations

import dataclasses
import platform
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from caldera.agente import cargar_parametros_agente  # noqa: E402
from caldera.ambiente import cargar_parametros_ambiente  # noqa: E402
from caldera.ciclo import jugar_escenario  # noqa: E402
from caldera.demostracion import jugar_demostracion  # noqa: E402
from caldera.episodio import Accion, Sesgos, jugar_episodio  # noqa: E402
from caldera.escenarios import Escenario, fluctuacion, planta_del_escenario, sortear_ruido  # noqa: E402
from caldera.estimacion import cargar_parametros_estimacion  # noqa: E402
from caldera.evaluador import evaluar  # noqa: E402
from caldera.metodos import MCTS, Aleatorio, Voraz  # noqa: E402

SEMILLA = 20261130
CONJUNTOS = {
    "nominal": dict(tau_F=1.0, tau_A=5.0, tau_H=1.0, theta=6.0, tau_M=4.3),
    "minimo": dict(tau_F=0.3, tau_A=3.0, tau_H=0.6, theta=4.0, tau_M=2.2),
    "maximo": dict(tau_F=2.0, tau_A=10.0, tau_H=1.2, theta=60.0, tau_M=4.3),
}
N_FINAL, N_REPLICACION, PROCESOS = 15, 35, 2


def coma(x: float, f: str = ".3g") -> str:
    return format(x, f).replace(".", ",")


def sintetico(amb, ocultos, semilla):
    rng = np.random.default_rng(semilla)
    N = amb.N_pasos
    eps = sortear_ruido(rng, amb, N)
    w = rng.standard_normal(N - 1)
    return Escenario(-1, -1, ocultos, planta_del_escenario(amb.controlador.planta_nominal, ocultos),
                     eps[0], eps[1], eps[2], fluctuacion(w, amb.a_D, amb.sigma_D))


def medir_episodio(nombre_metodo: str, conjunto: str) -> dict:
    amb = cargar_parametros_ambiente()
    pa, pe = cargar_parametros_agente(amb), cargar_parametros_estimacion(amb)
    metodo = {"mcts": lambda: MCTS(amb, pa), "voraz": lambda: Voraz(amb, pa), "aleatorio": Aleatorio}[nombre_metodo]()
    esc = sintetico(amb, CONJUNTOS[conjunto], SEMILLA + list(CONJUNTOS).index(conjunto))
    t0 = time.perf_counter()
    res = jugar_escenario(metodo, lambda j: esc, amb, pa, pe if metodo.usa_estimacion else None,
                          np.random.SeedSequence(SEMILLA), max_episodios=1, evaluar_fallas=False)
    total = time.perf_counter() - t0
    return {"metodo": nombre_metodo, "conjunto": conjunto, "total": total, "tiempos": res.tiempos,
            "presupuesto": res.presupuesto, "decisiones": len(res.episodios[0].acciones),
            "falla": res.episodios[0].falla}


def trabajo_paralelo(semilla: int) -> float:
    amb = cargar_parametros_ambiente()
    esc = sintetico(amb, CONJUNTOS["nominal"], semilla)
    t0 = time.perf_counter()
    for _ in range(40):
        jugar_episodio(esc, amb, Sesgos(), [])
    return time.perf_counter() - t0


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    amb = cargar_parametros_ambiente()
    pa, pe = cargar_parametros_agente(amb), cargar_parametros_estimacion(amb)
    B = pa.presupuesto
    t_inicio = time.perf_counter()

    # --- 1. Un episodio por método y escenario sintético
    filas = []
    for metodo in ("mcts", "voraz", "aleatorio"):
        for conjunto in CONJUNTOS:
            f = medir_episodio(metodo, conjunto)
            filas.append(f)
            print(f"{metodo:<9} {conjunto:<8} {f['total']:7.1f} s  {f['presupuesto']['usado']} pasos", flush=True)

    # --- eficiencia con 2 procesos
    serie = sum(trabajo_paralelo(s) for s in (1, 2))
    with Pool(PROCESOS) as pool:
        pool.map(abs, range(PROCESOS))           # arranque de los procesos, fuera de la medición
        t0 = time.perf_counter()
        pool.map(trabajo_paralelo, (1, 2), chunksize=1)
        paralelo = time.perf_counter() - t0
    aceleracion = serie / paralelo

    # --- costo del evaluador por falla (aleatorio)
    amb_f = dataclasses.replace(amb, paso_c=0.20, c_max=0.30)
    esc_f = sintetico(amb_f, CONJUNTOS["nominal"], SEMILLA)
    acciones = [Accion.SUBIR_CARGA, Accion.ATASCAR, Accion.GAS_MAS]
    t0 = time.perf_counter()
    ev = evaluar(esc_f, amb_f, Sesgos(1, -1, 2), acciones)
    t_eval = time.perf_counter() - t0

    # --- 3. Modo de demostración con MCTS
    esc_d = sintetico(amb, CONJUNTOS["nominal"], SEMILLA)
    t0 = time.perf_counter()
    jugar_demostracion(MCTS(amb, pa), esc_d, amb, pa, pe, np.random.SeedSequence(1), imprimir=lambda s: None)
    t_demo = time.perf_counter() - t0

    # --- tablas
    L = ["# Mediciones de la sección 15 (especificacion_agente.md v1.2)\n",
         f"Generado por `scripts/medicion_agente.py`. Equipo {platform.processor() or platform.machine()}, "
         f"Python {platform.python_version()}. Escenarios sintéticos con los parámetros nominal, mínimo y máximo de las "
         f"pruebas de estimación. No se usó ningún escenario de la división. $K = {pa.K}$, $J = {pa.J}$, "
         f"$B = {B // 10**6} \\times 10^6$ pasos.\n",
         "## 1. Tiempo por decisión\n",
         "Un episodio completo por método y escenario sintético. *Simulación* son los pasos de la copia y de la planta "
         "real. *Lógica* es el resto, árbol o comparación de acciones, recompensas, estimación y reconstrucción del estado. "
         "La decisión en t = 0 incluye la elección de los sesgos (tres árboles más en MCTS, 15 niveles en la voraz).\n",
         "| Método | Escenario | Decisiones | Pasos por decisión | Simulación por decisión (s) | Lógica por decisión (s) | Episodio (s) | µs por paso de presupuesto |",
         "|---|---|---|---|---|---|---|---|"]
    costo = {}
    for f in filas:
        t = f["tiempos"]
        sim = t.get("simulacion_interna", 0.0) + t.get("simulacion_real", 0.0)
        logica = f["total"] - sim
        d = f["decisiones"]
        usado = f["presupuesto"]["usado"]
        us = 1e6 * f["total"] / usado
        costo.setdefault(f["metodo"], []).append(us)
        L.append(f"| {f['metodo']} | {f['conjunto']} | {d} | {coma(usado / d, '.0f')} | {coma(sim / d, '.3f')} | "
                 f"{coma(logica / d, '.3f')} | {coma(f['total'], '.1f')} | {coma(us, '.1f')} |")
    L.append("")
    L.append(f"Eficiencia con {PROCESOS} procesos, aceleración medida {coma(aceleracion, '.2f')} (dos trabajos iguales de 40 episodios, "
             f"{coma(serie, '.1f')} s en serie y {coma(paralelo, '.1f')} s en paralelo).\n")
    L.append(f"Clasificación del evaluador de una falla sintética con {ev.n_tipos_usados} tipos usados, "
             f"{ev.simulaciones} simulaciones, {coma(t_eval, '.2f')} s.\n")

    L.append("## 2. Proyección con 2 núcleos\n")
    L.append("Cada corrida de un método en un escenario consume exactamente $B$ pasos, así que su tiempo es $B$ por el "
             "costo medio por paso de presupuesto medido arriba (promedio de los tres escenarios sintéticos). El aleatorio "
             "suma la clasificación del evaluador, que no se descuenta y depende del número de fallas. El tiempo de pared es "
             f"el tiempo de CPU dividido por la aceleración medida, {coma(aceleracion, '.2f')}.\n")
    horas = {m: B * np.mean(v) * 1e-6 / 3600 for m, v in costo.items()}
    L.append("| Método | µs por paso | Minutos por escenario |")
    L.append("|---|---|---|")
    for m in ("mcts", "voraz", "aleatorio"):
        L.append(f"| {m} | {coma(np.mean(costo[m]), '.1f')} | {coma(60 * horas[m], ".1f")} |")
    L.append("")
    L.append("| Fallas del aleatorio por escenario | Corrida final, 15 escenarios (h) | Replicación, 35 escenarios (h) | Total (h) |")
    L.append("|---|---|---|---|")
    for nf in (0, 250, 1000):
        por_esc = sum(horas.values()) + nf * t_eval / 3600
        final = N_FINAL * por_esc / aceleracion
        rep = N_REPLICACION * por_esc / aceleracion
        L.append(f"| {nf} | {coma(final, '.1f')} | {coma(rep, '.1f')} | {coma(final + rep, '.1f')} |")
    L.append("")
    L.append("## 3. Modo de demostración\n")
    L.append(f"Un episodio de MCTS en el escenario sintético nominal, con su clasificación propia si hay falla, "
             f"{coma(t_demo, '.1f')} s.\n")
    L.append(f"Tiempo total de esta medición, {coma((time.perf_counter() - t_inicio) / 60, '.1f')} min.")
    destino = RAIZ / "resultados" / "medicion_agente.md"
    destino.write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
