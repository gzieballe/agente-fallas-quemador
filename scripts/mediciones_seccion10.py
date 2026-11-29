"""Mediciones de la sección 10 de especificacion_perturbaciones.md v1.0, puntos 1 a 3.

    python scripts/mediciones_seccion10.py

Escribe resultados/mediciones_seccion10.md. Los resultados guardados se obtuvieron con la v1.0,
en que el ruido dependía solo del escenario; desde la v1.2 el script usa el episodio 0, así que
volver a correrlo da cifras de la misma magnitud pero no idénticas. Usa solo escenarios de desarrollo (sección 10) y no
corre ninguna búsqueda: todas las secuencias de acciones están fijadas en este archivo. En el
punto 2 no se registra si las secuencias producen falla, solo el costo de peor caso.
"""

from __future__ import annotations

import dataclasses
import platform
import statistics
import sys
import time
from itertools import combinations
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from caldera.ambiente import cargar_parametros_ambiente  # noqa: E402
from caldera.episodio import Accion, Sesgos, jugar_episodio  # noqa: E402
from caldera.escenarios import escenarios_de_desarrollo, generar_escenario  # noqa: E402
from caldera.evaluador import neutralizar, tipos_usados  # noqa: E402

A = Accion
NP = A.NO_PERTURBAR

# Parámetros de las mediciones (no son parámetros del modelo).
N_ESCENARIOS_TIEMPO = 5          # escenarios de desarrollo para el punto 1
REPETICIONES = 3
METODOS, SIMULACIONES = 3, 1000  # sección 10, punto 1


def coma(x: float, f: str = ".3g") -> str:
    return format(x, f).replace(".", ",")


def secuencia_rampas(n: int) -> list[Accion]:
    """Rampas repetidas: sube 3 decisiones, espera 2, baja 3, espera 2."""
    patron = [A.SUBIR_CARGA] * 3 + [NP] * 2 + [A.BAJAR_CARGA] * 3 + [NP] * 2
    return (patron * (n // len(patron) + 1))[:n]


# Secuencias del punto 2, con 3, 4, 5 y 6 tipos usados.
SECUENCIAS_TIPOS = {
    3: (Sesgos(0, 0, 2), [A.SUBIR_CARGA, NP, A.GAS_MAS]),
    4: (Sesgos(0, 2, 2), [A.SUBIR_CARGA, NP, A.GAS_MAS]),
    5: (Sesgos(-2, 2, 2), [A.SUBIR_CARGA, NP, A.GAS_MAS]),
    6: (Sesgos(-2, 2, 2), [A.SUBIR_CARGA, A.ATASCAR, A.GAS_MAS]),
}


def cronometrar(f) -> float:
    t0 = time.perf_counter()
    f()
    return time.perf_counter() - t0


# ---------------------------------------------------------------- punto 1
def punto_1(amb, desarrollo):
    tiempos = []
    for i in desarrollo[:N_ESCENARIOS_TIEMPO]:
        esc = generar_escenario(amb, i, episodio=0)
        for _ in range(REPETICIONES):
            tiempos.append(cronometrar(lambda: jugar_episodio(esc, amb, Sesgos(1, -1, 1), secuencia_rampas(60))))
    t = statistics.median(tiempos)
    episodios = amb.N_esc * METODOS * SIMULACIONES
    return t, min(tiempos), max(tiempos), episodios, episodios * t


# ---------------------------------------------------------------- punto 2
def punto_2(amb, esc):
    filas = []
    for n, (sesgos, acciones) in SECUENCIAS_TIPOS.items():
        usados = tipos_usados(sesgos, acciones)
        assert len(usados) == n, (n, usados)
        subconjuntos = [frozenset(S) for r in range(0, n + 1) for S in combinations(usados, r)]

        def todas():
            for S in subconjuntos:
                # Peor caso: episodio completo, sin terminar por falla. Se cuenta el tiempo de
                # simular cada subconjunto sin mirar su resultado.
                s, a = neutralizar(sesgos, acciones, S)
                jugar_episodio(esc, amb, s, a)

        t = cronometrar(todas)
        # Original + vacío + 2^n - 1 subconjuntos (el completo repite al original).
        n_sim = 1 + 1 + (2**n - 1)
        filas.append((n, n_sim, t / len(subconjuntos) * n_sim, n + 2))
    return filas


# ---------------------------------------------------------------- punto 3
ESTADOS = ("ninguno", "mínimo", "máximo", "ambos")


def selector_activo(C_F, P_F, C_A, P_A) -> np.ndarray:
    """0 ninguno, 1 el selector de mínimo limita al gas, 2 el de máximo sostiene al aire, 3 ambos.
    Desigualdad estricta (decisión 5 de Guillermo)."""
    return (C_F < P_F).astype(int) + 2 * (C_A > P_A).astype(int)


def punto_3(amb, esc, acciones):
    r = jugar_episodio(esc, amb, Sesgos(), acciones, registrar=True)
    o = {c: np.concatenate([getattr(x, c) for x in r.observaciones]) for c in ("C_F", "P_F", "C_A", "P_A")}
    estado = selector_activo(o["C_F"], o["P_F"], o["C_A"], o["P_A"])
    minutos = len(estado) * amb.dt / 60
    fracciones = {ESTADOS[j]: float(np.mean(estado == j)) for j in range(4)}
    lam = r.traza["lam"]
    return {
        "cambios_por_minuto": int(np.count_nonzero(np.diff(estado))) / minutos,
        "fracciones": fracciones,
        "media_CF_PF": float(np.mean(o["C_F"] - o["P_F"])),
        "media_CA_PA": float(np.mean(o["C_A"] - o["P_A"])),
        "media_lam": float(np.mean(lam - amb.controlador.lambda_nom)),
        "de_CF_PF": float(np.std(o["C_F"] - o["P_F"])),
        "de_CA_PA": float(np.std(o["C_A"] - o["P_A"])),
        "de_lam": float(np.std(lam)),
        "lam_min": float(lam.min()),
        "falla": r.falla,
    }


def main() -> None:
    amb = cargar_parametros_ambiente()
    desarrollo = escenarios_de_desarrollo(amb)
    i0 = desarrollo[0]
    esc0 = generar_escenario(amb, i0, episodio=0)

    t_ep, t_min, t_max, episodios, total = punto_1(amb, desarrollo)
    filas2 = punto_2(amb, esc0)

    # Punto 3: ruido de medición del escenario y sus parámetros ocultos, sin fluctuación ni sesgos.
    con_ruido = dataclasses.replace(esc0, eta=np.zeros_like(esc0.eta))
    sin_ruido = dataclasses.replace(con_ruido, eps_F=np.zeros_like(esc0.eps_F),
                                    eps_A=np.zeros_like(esc0.eps_A), eps_M=np.zeros_like(esc0.eps_M))
    casos3 = {}
    for nombre, acciones in (("Carga nominal", []), ("Con rampas", secuencia_rampas(60))):
        casos3[nombre] = (punto_3(amb, con_ruido, acciones), punto_3(amb, sin_ruido, acciones))

    L = []
    L.append("# Mediciones de la sección 10 (especificacion_perturbaciones.md v1.0)\n")
    L.append(f"Generado por `scripts/mediciones_seccion10.py`. Python {platform.python_version()}, "
             f"numpy {np.__version__}, {platform.processor() or platform.machine()}. "
             f"Solo escenarios de desarrollo; el escenario de los puntos 2 y 3 es el {i0}.\n")
    L.append("## 1. Tiempo por episodio\n")
    L.append(f"Episodio completo de {amb.N_pasos} pasos, con rampas, sesgos y ruido, en "
             f"{N_ESCENARIOS_TIEMPO} escenarios de desarrollo y {REPETICIONES} repeticiones.\n")
    L.append("| Medida | Valor |\n|---|---|")
    L.append(f"| Mediana por episodio | {coma(t_ep)} s |")
    L.append(f"| Mínimo y máximo | {coma(t_min)} s y {coma(t_max)} s |")
    L.append(f"| Pasos por segundo | {coma(amb.N_pasos / t_ep, '.0f')} |")
    L.append(f"| Episodios del experimento ({amb.N_esc} × {METODOS} × {SIMULACIONES}) | {episodios} |")
    L.append(f"| Tiempo estimado de las búsquedas, en un núcleo | {coma(total / 3600, '.1f')} h |")
    L.append("\nLa estimación no incluye la clasificación de las fallas ni el costo propio de cada método, "
             "y supone que cada simulación es un episodio completo.\n")
    L.append("## 2. Clasificación por falla, peor caso\n")
    L.append("Todas las simulaciones de largo completo. Exhaustiva, el original, el conjunto vacío y los "
             "$2^n - 1$ subconjuntos. Eliminación de a un tipo, a lo más el original, el vacío y $n$ más.\n")
    L.append("| Tipos usados | Simulaciones, exhaustiva | Tiempo, exhaustiva | Simulaciones, eliminación | "
             "Tiempo, eliminación |\n|---|---|---|---|---|")
    for n, n_sim, t, n_elim in filas2:
        L.append(f"| {n} | {n_sim} | {coma(t)} s | {n_elim} | {coma(t / n_sim * n_elim)} s |")
    L.append("")
    L.append("## 3. Selector activo con ruido de medición\n")
    L.append(f"Escenario {i0} con su ruido y sus parámetros ocultos, sin fluctuación de carga ni sesgos. "
             "Selector de mínimo activo si $C_{kF} < P_{kF}$, de máximo si $C_{kA} > P_{kA}$. "
             "La rampa sube 3 decisiones, espera 2, baja 3 y espera 2. Se agrega el mismo caso sin ruido "
             "como referencia.\n")
    L.append("| Medida | Nominal, con ruido | Nominal, sin ruido | Rampas, con ruido | Rampas, sin ruido |")
    L.append("|---|---|---|---|---|")
    r = [casos3["Carga nominal"][0], casos3["Carga nominal"][1], casos3["Con rampas"][0], casos3["Con rampas"][1]]
    L.append("| Cambios del selector activo por minuto | " + " | ".join(coma(x["cambios_por_minuto"], ".4g") for x in r) + " |")
    for e in ESTADOS:
        L.append(f"| Fracción de pasos, {e} | " + " | ".join(coma(x["fracciones"][e], ".3f") for x in r) + " |")
    L.append("| Media de $C_{kF} - P_{kF}$ | " + " | ".join(coma(x["media_CF_PF"], ".3e") for x in r) + " |")
    L.append("| Media de $C_{kA} - P_{kA}$ | " + " | ".join(coma(x["media_CA_PA"], ".3e") for x in r) + " |")
    L.append("| Media de $\\lambda_k - \\lambda_{\\mathrm{nom}}$ | " + " | ".join(coma(x["media_lam"], ".3e") for x in r) + " |")
    L.append("| Desviación de $C_{kF} - P_{kF}$ | " + " | ".join(coma(x["de_CF_PF"], ".3e") for x in r) + " |")
    L.append("| Desviación de $C_{kA} - P_{kA}$ | " + " | ".join(coma(x["de_CA_PA"], ".3e") for x in r) + " |")
    L.append("| Desviación de $\\lambda_k$ | " + " | ".join(coma(x["de_lam"], ".3e") for x in r) + " |")
    L.append("| Mínimo de $\\lambda_k$ | " + " | ".join(coma(x["lam_min"], ".4f") for x in r) + " |")
    L.append("")
    salida = RAIZ / "resultados" / "mediciones_seccion10.md"
    salida.parent.mkdir(exist_ok=True)
    salida.write_text("\n".join(L), encoding="utf-8", newline="\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
