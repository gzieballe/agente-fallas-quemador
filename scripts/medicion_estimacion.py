"""Medición de la sección 8 de especificacion_estimacion.md v1.1.

    python scripts/medicion_estimacion.py

En 5 escenarios de desarrollo, 10 episodios por escenario (números de episodio 0 a 9) con la
misma secuencia de excitación fija: subir la carga 30 s desde t = 60 s y un escalón de gas de
+1 % en t = 300 s. La creencia persiste entre los episodios de un escenario (sección 4.5).
Es una secuencia fija, no una búsqueda, y no usa escenarios reservados.

Escribe resultados/medicion_estimacion.md y figuras/estimacion_theta.png y .pdf.

Incluye un diagnóstico pedido por Guillermo, el efecto de que tau_F aprenda poco sobre la
estimación de theta. En el episodio 0 de cada escenario, con y sin excitación (sin acciones y con
eta = 0), compara la creencia de la cadena del oxígeno cuando su entrada usa los caudales de las
medianas de tau_F y tau_A (el estimador) con la que se obtiene usando los caudales simulados con
los tau_F y tau_A verdaderos (una referencia que el agente no tiene).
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
    actualizar, bloque_de, cadenas_de_un_punto, cargar_parametros_estimacion, creencia_inicial,
    entrada_oxigeno, estado_nominal, intervalo_central, marginales, medianas, nuevo_episodio,
    simular_caudales,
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


def diagnostico_tau_F(amb, pe, i, excitacion: bool):
    """Episodio 0 del escenario i, con la entrada del oxígeno de las medianas y con la de los
    caudales verdaderos. Devuelve, para cada variante, la probabilidad máxima de tau_F, el error
    relativo de la mediana de theta, su probabilidad máxima y si theta_ef cae en el intervalo de 90 %."""
    import dataclasses

    esc = generar_escenario(amb, i, episodio=0)
    if not excitacion:
        esc = dataclasses.replace(esc, eta=np.zeros_like(esc.eta))
    acciones = EXCITACION if excitacion else []
    p = esc.planta
    referencia = cadenas_de_un_punto(pe, p.tau_F, p.tau_A, p.tau_H, p.n, p.tau_M)
    salida = {}
    for variante in ("medianas", "verdaderos"):
        c = creencia_inicial(pe)
        estado_ref = estado_nominal(pe, referencia)
        e = iniciar_episodio(esc, amb, Sesgos())
        for accion in acciones + [NP] * (amb.N_decisiones - len(acciones)):
            e, obs = avanzar(e, accion, esc, amb)
            entrada = None
            if variante == "verdaderos":
                b = bloque_de(obs)
                F, A = simular_caudales(referencia, estado_ref, b, pe)
                L = len(b.C_F)
                entrada = entrada_oxigeno(F[:L, 0], A[:L, 0], b.c, pe)
                estado_ref = dataclasses.replace(estado_ref, F=F[L], A=A[L])
            c = actualizar(c, obs, pe, entrada_O2=entrada)
            if e.terminado:
                break
        m, med = marginales(c, pe), medianas(c, pe)
        bajo, alto = intervalo_central(m.theta, pe.theta, geometrico=True)
        salida[variante] = {
            "pmax_tau_F": float(m.tau_F.max()),
            "error_theta": (med.theta_est - p.theta_efectivo) / p.theta_efectivo,
            "pmax_theta": float(m.theta.max()),
            "dentro": bajo <= p.theta_efectivo <= alto,
            "error_tau_F": (med.tau_F_est - p.tau_F) / p.tau_F,
        }
    return salida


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

    diagnostico = {(i, x): diagnostico_tau_F(amb, pe, i, x) for i in indices for x in (True, False)}

    L = ["# Medición de la sección 8 (especificacion_estimacion.md v1.1)\n",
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
    L.append("## Efecto de que tau_F aprenda poco sobre la estimación de theta\n")
    L.append("Episodio 0 de cada escenario. La entrada de la cadena del oxígeno se calcula con los caudales de las medianas "
             "de $\\tau_F$ y $\\tau_A$ (el estimador) o con los caudales simulados con sus valores verdaderos (referencia que "
             "el agente no tiene). Sin excitación significa sin acciones del agente y con $\\eta = 0$, con ruido. "
             "Entre paréntesis, la probabilidad del punto más probable; *dentro* indica si $\\theta_{\\mathrm{ef}}$ cae en el "
             "intervalo central de 90 %.\n")
    L.append("| Escenario | Condición | $\\hat\\tau_F$, error | $\\hat\\theta$ con medianas | $\\hat\\theta$ con verdaderos |")
    L.append("|---|---|---|---|---|")
    for (i, x), d in diagnostico.items():
        m, v = d["medianas"], d["verdaderos"]
        L.append(f"| {i} | {'con' if x else 'sin'} excitación | {coma(100 * m['error_tau_F'], '+.0f')} % ({coma(m['pmax_tau_F'], '.2f')}) | "
                 f"{coma(100 * m['error_theta'], '+.0f')} % ({coma(m['pmax_theta'], '.2f')}), {'dentro' if m['dentro'] else 'fuera'} | "
                 f"{coma(100 * v['error_theta'], '+.0f')} % ({coma(v['pmax_theta'], '.2f')}), {'dentro' if v['dentro'] else 'fuera'} |")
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
