"""Verificaciones previas al congelamiento en los 35 escenarios de desarrollo (pedidas por
Guillermo el 29 de noviembre de 2026). No son búsquedas: usan una secuencia de acciones fija o
ninguna acción, y no usan escenarios reservados.

    python scripts/verificacion_desarrollo.py [--procesos 2]

1. Calibración de la estimación. La medición de la sección 8 de especificacion_estimacion.md v1.1
   en los 35 escenarios, con la misma excitación fija (subir la carga 30 s desde t = 60 s y gas
   +1 % en t = 300 s) y 10 episodios por escenario (números 0 a 9), con la creencia persistente.
   Se cuenta en cuántos escenarios el valor verdadero de theta (theta_ef), tau_F y tau_A queda en el
   intervalo central de 90 % de su marginal, después del episodio 1 y después del episodio 10.
2. Fallas por sí solos. En cada escenario, el episodio 0 sin ninguna perturbación del agente
   (sesgos en cero y No perturbar en las 60 decisiones), con el ruido y la fluctuación del
   escenario. Se verifica que ninguno falla y se informa el mínimo de lambda_k.

Escribe resultados/verificacion_desarrollo.md.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

N_EPISODIOS = 10
PARAMS = ("theta", "tau_F", "tau_A")


def coma(x: float, f: str = ".3g") -> str:
    return format(x, f).replace(".", ",")


def un_escenario(i: int) -> dict:
    from caldera.ambiente import cargar_parametros_ambiente
    from caldera.episodio import Accion, Sesgos, avanzar, iniciar_episodio, jugar_episodio
    from caldera.escenarios import generar_escenario
    from caldera.estimacion import (
        actualizar, cargar_parametros_estimacion, creencia_inicial, intervalo_central, marginales, medianas,
        nuevo_episodio,
    )

    A, NP = Accion, Accion.NO_PERTURBAR
    excitacion = [NP] * 6 + [A.SUBIR_CARGA] * 3 + [NP] * 21 + [A.GAS_MAS]
    amb = cargar_parametros_ambiente()
    pe = cargar_parametros_estimacion(amb)
    t0 = time.perf_counter()

    # 1. Calibración
    c = creencia_inicial(pe)
    por_episodio, fallas_excitacion = [], 0
    for j in range(N_EPISODIOS):
        esc = generar_escenario(amb, i, episodio=j)
        c = nuevo_episodio(c, pe)
        e = iniciar_episodio(esc, amb, Sesgos())
        for accion in excitacion + [NP] * (amb.N_decisiones - len(excitacion)):
            e, obs = avanzar(e, accion, esc, amb)
            c = actualizar(c, obs, pe)
            if e.terminado:
                break
        fallas_excitacion += e.paso_falla is not None
        m, med = marginales(c, pe), medianas(c, pe)
        p = esc.planta
        verdad = {"theta": p.theta_efectivo, "tau_F": p.tau_F, "tau_A": p.tau_A}
        intervalos = {"theta": intervalo_central(m.theta, pe.theta, geometrico=True),
                      "tau_F": intervalo_central(m.tau_F, pe.tau_F),
                      "tau_A": intervalo_central(m.tau_A, pe.tau_A)}
        estimado = {"theta": med.theta_est, "tau_F": med.tau_F_est, "tau_A": med.tau_A_est}
        por_episodio.append({q: {"dentro": intervalos[q][0] <= verdad[q] <= intervalos[q][1],
                                 "intervalo": intervalos[q], "error": (estimado[q] - verdad[q]) / verdad[q]}
                             for q in PARAMS})

    # 2. Episodio sin perturbaciones del agente
    esc0 = generar_escenario(amb, i, episodio=0)
    r = jugar_episodio(esc0, amb, Sesgos(), [], registrar=True)
    return {"i": i, "verdad": verdad, "por_episodio": por_episodio, "fallas_excitacion": fallas_excitacion,
            "falla_sola": r.falla, "paso_falla_sola": r.paso_falla, "lam_min_sola": float(min(r.traza["lam"])),
            "segundos": time.perf_counter() - t0}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--procesos", type=int, default=2)
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    from multiprocessing import Pool

    from caldera.ambiente import cargar_parametros_ambiente
    from caldera.escenarios import escenarios_de_desarrollo

    amb = cargar_parametros_ambiente()
    indices = escenarios_de_desarrollo(amb)
    assert len(indices) == amb.N_desarrollo == 35
    t0 = time.perf_counter()
    with Pool(a.procesos) as pool:
        res = sorted(pool.map(un_escenario, indices), key=lambda r: r["i"])
    total = time.perf_counter() - t0
    n = len(res)

    L = ["# Verificaciones en los 35 escenarios de desarrollo\n",
         "Generado por `scripts/verificacion_desarrollo.py`. No son búsquedas, porque usan una secuencia de acciones fija "
         "o ninguna acción, y no usan escenarios reservados. Pedidas por Guillermo el 29 de noviembre de 2026, antes del "
         f"congelamiento. Tiempo total {coma(total / 60, '.1f')} min con {a.procesos} procesos.\n",
         "## 1. Calibración de la estimación\n",
         "Medición de la sección 8 de `especificacion_estimacion.md` v1.1 en los 35 escenarios. Excitación fija (subir la "
         "carga 30 s desde t = 60 s y gas +1 % en t = 300 s), 10 episodios por escenario (números 0 a 9) y creencia "
         "persistente. Se cuenta en cuántos escenarios el valor verdadero queda dentro del intervalo central de 90 % de su "
         "marginal (unión de celdas de la grilla, como en la prueba 3). Para $\\theta$ el valor verdadero es "
         "$\\theta_{\\mathrm{ef}}$.\n",
         "| Parámetro | Dentro después del episodio 1 | Dentro después del episodio 10 | Error relativo de la mediana después del episodio 10, mediana [mín, máx] |",
         "|---|---|---|---|"]
    simbolo = {"theta": "$\\theta$", "tau_F": "$\\tau_F$", "tau_A": "$\\tau_A$"}
    for q in PARAMS:
        d1 = sum(r["por_episodio"][0][q]["dentro"] for r in res)
        d10 = sum(r["por_episodio"][-1][q]["dentro"] for r in res)
        err = [100 * r["por_episodio"][-1][q]["error"] for r in res]
        L.append(f"| {simbolo[q]} | {d1} de {n} ({coma(100 * d1 / n, '.0f')} %) | {d10} de {n} ({coma(100 * d10 / n, '.0f')} %) "
                 f"| {coma(sorted(err)[n // 2], '+.0f')} % [{coma(min(err), '+.0f')} %, {coma(max(err), '+.0f')} %] |")
    fe = sum(r["fallas_excitacion"] for r in res)
    L.append(f"\nEpisodios de excitación que terminaron en falla, {fe} de {n * N_EPISODIOS}.\n")
    L.append("### Detalle por escenario después del episodio 10\n")
    L.append("| Escenario | $\\theta_{\\mathrm{ef}}$ (s) | Intervalo de $\\theta$ | $\\tau_F$ (s) | Intervalo de $\\tau_F$ | $\\tau_A$ (s) | Intervalo de $\\tau_A$ |")
    L.append("|---|---|---|---|---|---|---|")
    for r in res:
        f = r["por_episodio"][-1]
        celdas = []
        for q in PARAMS:
            b, al = f[q]["intervalo"]
            marca = "" if f[q]["dentro"] else " **fuera**"
            celdas += [coma(r["verdad"][q], ".3g"), f"[{coma(b, '.3g')}, {coma(al, '.3g')}]{marca}"]
        L.append(f"| {r['i']} | " + " | ".join(celdas) + " |")
    L.append("")
    solos = [r for r in res if r["falla_sola"]]
    L.append("## 2. Fallas sin perturbaciones del agente\n")
    L.append("Episodio 0 de cada escenario con los sesgos en cero y No perturbar en las 60 decisiones, con el ruido y la "
             "fluctuación del escenario.\n")
    L.append(f"**Escenarios que fallan por sí solos, {len(solos)} de {n}.**"
             + (f" Escenarios {', '.join(str(r['i']) for r in solos)}." if solos else "") + "\n")
    lam = [r["lam_min_sola"] for r in res]
    L.append(f"Mínimo de $\\lambda_k$ en el episodio, mediana {coma(sorted(lam)[n // 2], '.4f')}, "
             f"menor valor {coma(min(lam), '.4f')} (escenario {res[lam.index(min(lam))]['i']}).\n")
    L.append("| Escenario | Falla | Mínimo de $\\lambda_k$ |")
    L.append("|---|---|---|")
    for r in res:
        L.append(f"| {r['i']} | {'sí, paso ' + str(r['paso_falla_sola']) if r['falla_sola'] else 'no'} | {coma(r['lam_min_sola'], '.4f')} |")
    destino = RAIZ / "resultados" / "verificacion_desarrollo.md"
    destino.write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(L[:20]))
    print(f"... escrito en {destino}")


if __name__ == "__main__":
    main()
