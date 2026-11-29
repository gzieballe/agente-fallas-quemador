"""Medición de la sección 8 de especificacion_estimacion.md v1.0.

    python scripts/medicion_estimacion.py

En 5 escenarios de desarrollo, 10 episodios por escenario (números de episodio 0 a 9) con la
misma secuencia de excitación fija: subir la carga 30 s desde t = 60 s y un escalón de gas de
+1 % en t = 300 s. La creencia persiste entre los episodios de un escenario (sección 4.5).
Es una secuencia fija, no una búsqueda, y no usa escenarios reservados.

Escribe resultados/medicion_estimacion.md y figuras/estimacion_theta.png y .pdf.
Un parámetro se considera concentrado cuando el punto más probable de su marginal tiene al menos
0,9 de probabilidad (decisión 3 de Guillermo). No concentrarse individualmente en tau_H y tau_M
no se considera falla.
"""

from __future__ import annotations

import platform
import sys
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from caldera.ambiente import cargar_parametros_ambiente  # noqa: E402
from caldera.episodio import Accion, Sesgos, avanzar, iniciar_episodio  # noqa: E402
from caldera.escenarios import escenarios_de_desarrollo, generar_escenario  # noqa: E402
from caldera.estimacion import (  # noqa: E402
    actualizar, cargar_parametros_estimacion, creencia_inicial, marginales, medianas, nuevo_episodio,
)

A = Accion
NP = A.NO_PERTURBAR
EXCITACION = [NP] * 6 + [A.SUBIR_CARGA] * 3 + [NP] * 21 + [A.GAS_MAS]
N_ESCENARIOS, N_EPISODIOS, UMBRAL = 5, 10, 0.9
PARAMETROS = ("tau_F", "tau_A", "tau_H", "theta", "tau_M")
SIMBOLOS = {"tau_F": r"$\hat\tau_F$", "tau_A": r"$\hat\tau_A$", "tau_H": r"$\hat\tau_H$",
            "theta": r"$\hat\theta$", "tau_M": r"$\hat\tau_M$"}
TINTA, TINTA_2, GRIS, NARANJA = "#0b0b0b", "#52514e", "#9a9893", "#eb6834"


def coma(x: float, f: str = ".3g") -> str:
    return format(x, f).replace(".", ",")


def verdaderos(esc) -> dict[str, float]:
    p = esc.planta
    return {"tau_F": p.tau_F, "tau_A": p.tau_A, "tau_H": p.tau_H, "theta": p.theta_efectivo, "tau_M": p.tau_M}


def correr_escenario(amb, pe, i):
    c = creencia_inicial(pe)
    filas, marg_theta, tiempos = [], [], []
    for j in range(N_EPISODIOS):
        esc = generar_escenario(amb, i, episodio=j)
        c = nuevo_episodio(c, pe)
        e = iniciar_episodio(esc, amb, Sesgos())
        for accion in EXCITACION + [NP] * (amb.N_decisiones - len(EXCITACION)):
            e, obs = avanzar(e, accion, esc, amb)
            t0 = time.perf_counter()
            c = actualizar(c, obs, pe)
            tiempos.append(time.perf_counter() - t0)
            if e.terminado:
                break
        m, med, v = marginales(c, pe), medianas(c, pe), verdaderos(esc)
        filas.append({
            "error": {p: (getattr(med, f"{p}_est") - v[p]) / v[p] for p in PARAMETROS},
            "pmax": {p: float(getattr(m, p).max()) for p in PARAMETROS},
            "suma_HM": (med.tau_H_est + med.tau_M_est - v["tau_H"] - v["tau_M"]) / (v["tau_H"] + v["tau_M"]),
        })
        marg_theta.append(m.theta)
    return verdaderos(esc), filas, np.array(marg_theta), tiempos


def primer_episodio_concentrado(filas, p):
    for j, f in enumerate(filas):
        if f["pmax"][p] >= UMBRAL:
            return j + 1
    return None


def figura(pe, resultados, salida):
    plt.rcParams.update({"font.size": 8.5, "axes.edgecolor": GRIS, "axes.labelcolor": TINTA_2,
                         "xtick.color": TINTA_2, "ytick.color": TINTA_2})
    fig, ejes = plt.subplots(1, len(resultados), figsize=(11, 3.4), sharey=True, constrained_layout=True)
    bordes = np.concatenate([[pe.theta[0] / np.sqrt(pe.theta[1] / pe.theta[0])],
                             np.sqrt(pe.theta[1:] * pe.theta[:-1]),
                             [pe.theta[-1] * np.sqrt(pe.theta[-1] / pe.theta[-2])]])
    for ax, (i, (v, _, mt, _)) in zip(ejes, resultados.items()):
        malla = ax.pcolormesh(bordes, np.arange(N_EPISODIOS + 1) + 0.5, mt, cmap="Blues", vmin=0, vmax=1)
        ax.axvline(v["theta"], color=NARANJA, lw=1.4)
        ax.set_xscale("log")
        ax.set_xticks([4, 10, 20, 60])
        ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, _: f"{x:g}"))
        ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
        ax.set_title(f"Escenario {i}, " + r"$\theta_{\mathrm{ef}}$" + f" = {coma(v['theta'], '.3g')} s",
                     fontsize=8.5, color=TINTA)
        ax.set_xlabel(r"$\theta$ (s)")
    ejes[0].set_ylabel("Episodio")
    ejes[0].set_yticks(range(1, N_EPISODIOS + 1))
    barra = fig.colorbar(malla, ax=ejes, shrink=0.9)
    barra.set_label("Probabilidad marginal de " + r"$\theta$")
    fig.suptitle("Marginal de " + r"$\theta$" + " al final de cada episodio, con la excitación fija de la sección 8. "
                 "La línea naranja marca el valor verdadero", fontsize=9.5, color=TINTA)
    for ext in ("png", "pdf"):
        fig.savefig(salida.with_suffix(f".{ext}"), dpi=200)
    plt.close(fig)


def main() -> None:
    amb = cargar_parametros_ambiente()
    pe = cargar_parametros_estimacion(amb)
    indices = escenarios_de_desarrollo(amb)[:N_ESCENARIOS]
    resultados = {i: correr_escenario(amb, pe, i) for i in indices}
    tiempos = np.concatenate([r[3] for r in resultados.values()])

    L = ["# Medición de la sección 8 (especificacion_estimacion.md v1.0)\n",
         f"Generado por `scripts/medicion_estimacion.py`. Python {platform.python_version()}, numpy {np.__version__}. "
         f"Escenarios de desarrollo {', '.join(map(str, indices))}, episodios 0 a {N_EPISODIOS - 1} de cada uno, "
         "con la excitación fija de la sección 8 y la creencia conservada entre episodios. "
         f"Un parámetro está concentrado cuando el punto más probable de su marginal tiene al menos {coma(UMBRAL)} de probabilidad.\n",
         "## Tiempo de cómputo por actualización\n",
         f"Mediana {coma(1000 * np.median(tiempos), '.3g')} ms, percentil 95 {coma(1000 * np.percentile(tiempos, 95), '.3g')} ms, "
         f"en {len(tiempos)} actualizaciones de 100 pasos (30 + 30 + 1000 puntos de grilla).\n",
         "## Episodios hasta concentrarse\n",
         "| Escenario | " + " | ".join(SIMBOLOS[p] for p in PARAMETROS) + " |",
         "|---|" + "---|" * len(PARAMETROS)]
    for i, (v, filas, _, _) in resultados.items():
        celdas = []
        for p in PARAMETROS:
            j = primer_episodio_concentrado(filas, p)
            celdas.append(str(j) if j is not None else f"no en {N_EPISODIOS}")
        L.append(f"| {i} | " + " | ".join(celdas) + " |")
    L.append(r"\nNo concentrarse individualmente en $\hat\tau_H$ y $\hat\tau_M$ no se considera falla (decisión 3).".replace(r"\n", "\n"))
    L.append("")
    L.append("## Error relativo de cada mediana por episodio\n")
    L.append("Error relativo (mediana − verdadero)/verdadero, con $\\theta_{\\mathrm{ef}}$ como verdadero de $\\theta$. "
             "Entre paréntesis, la probabilidad del punto más probable de la marginal.\n")
    for i, (v, filas, _, _) in resultados.items():
        L.append(f"### Escenario {i}\n")
        L.append("Valores verdaderos: " + ", ".join(f"{SIMBOLOS[p].replace(chr(92) + 'hat', '')} = {coma(v[p], '.3g')} s" for p in PARAMETROS) + ".\n")
        L.append("| Episodio | " + " | ".join(SIMBOLOS[p] for p in PARAMETROS) + " | $\\hat\\tau_H + \\hat\\tau_M$ |")
        L.append("|---|" + "---|" * (len(PARAMETROS) + 1))
        for j, f in enumerate(filas):
            L.append(f"| {j + 1} | " + " | ".join(f"{coma(100 * f['error'][p], '+.0f')} % ({coma(f['pmax'][p], '.2f')})"
                                                  for p in PARAMETROS) + f" | {coma(100 * f['suma_HM'], '+.0f')} % |")
        L.append("")
    L.append("## Figura\n")
    L.append("`figuras/estimacion_theta.png` muestra la marginal de $\\theta$ al final de cada episodio en los cinco escenarios.\n")

    (RAIZ / "resultados").mkdir(exist_ok=True)
    (RAIZ / "resultados" / "medicion_estimacion.md").write_text("\n".join(L), encoding="utf-8", newline="\n")
    (RAIZ / "figuras").mkdir(exist_ok=True)
    figura(pe, resultados, RAIZ / "figuras" / "estimacion_theta.png")
    print("\n".join(L))


if __name__ == "__main__":
    main()
