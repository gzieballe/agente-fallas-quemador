"""Figura de un episodio con falla de la corrida final: MCTS, escenario 18, episodio 0, a partir de
la traza resultados/trazas/final/mcts_18.jsonl.gz.

    python scripts/figura_traza_escenario18.py

Arriba, el mínimo de lambda_k real en cada bloque de decisión de 10 s (sección de verdad), con la
línea lambda_k = 1 y marcas en el atascamiento del dámper, la saturación de u_k en -L y la falla.
Abajo, D_k y u_k en función del tiempo, en paneles separados porque tienen escalas distintas. D_k y
u_k son los del último paso de cada bloque, que es lo que la traza guarda en lo percibido. Los
instantes se leen de la traza; no hay valores escritos a mano. Genera
figuras/traza_escenario18.png y .pdf. Los textos siguen docs/notacion.md.
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from caldera.ambiente import cargar_parametros_ambiente  # noqa: E402
from caldera.trazas import leer_traza  # noqa: E402

METODO, ESCENARIO, EPISODIO = "mcts", 18, 0
AZUL, NARANJA, ROJO = "#2a78d6", "#eb6834", "#c0392b"
TINTA, TINTA_2, GRIS = "#0b0b0b", "#52514e", "#9a9893"


def coma(v, f="g"):
    return format(v, f).replace(".", ",")


def formato_coma(decimales=None):
    def f(v, _):
        v = 0.0 if abs(v) < 1e-12 else v
        texto = f"{v:.{decimales}f}" if decimales is not None else f"{v:g}"
        return texto.replace(".", ",").replace("-", "−")
    return matplotlib.ticker.FuncFormatter(f)


def main() -> None:
    amb = cargar_parametros_ambiente()
    L_lim = amb.controlador.L
    regs = leer_traza(RAIZ / "resultados" / "trazas" / "final" / f"{METODO}_{ESCENARIO:02d}.jsonl.gz")
    decisiones = [r for r in regs if r["tipo"] == "decision" and r["episodio"] == EPISODIO]
    lam = {r["decision"]: r["lam_min"] for r in regs
           if r.get("seccion") == "verdad" and r.get("episodio") == EPISODIO and "lam_min" in r}
    falla = next(r for r in regs if r["tipo"] == "falla" and r["episodio"] == EPISODIO)
    t_falla = falla["paso_falla"] * amb.dt
    t_atasco = next(r["percibido"]["t"] for r in decisiones if r["decision_tomada"]["accion"] == "atascar dámper")
    t_dec = np.array([r["percibido"]["t"] for r in decisiones])
    lam_min = np.array([lam[r["decision"]] for r in decisiones])
    # D_k y u_k del último paso del bloque anterior a cada decisión, en el instante t - dt.
    pares = [(r["percibido"]["t"] - amb.dt, r["percibido"]["ultimo_paso"]) for r in decisiones if r["percibido"]["ultimo_paso"]]
    t_obs = np.array([t for t, _ in pares])
    D = np.array([u["D"] for _, u in pares])
    u = np.array([u["u"] for _, u in pares])
    sat = t_obs[np.flatnonzero(u <= -L_lim + 1e-9)]
    t_sat = float(sat[0]) if len(sat) else None

    plt.rcParams.update({
        "font.size": 9, "axes.edgecolor": GRIS, "axes.labelcolor": TINTA_2, "xtick.color": TINTA_2,
        "ytick.color": TINTA_2, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
        "grid.color": "#e6e5e1", "grid.linewidth": 0.6, "legend.frameon": False, "lines.linewidth": 1.6,
    })
    fig, (a1, a2, a3) = plt.subplots(3, 1, figsize=(7.0, 6.2), sharex=True, constrained_layout=True,
                                     gridspec_kw={"height_ratios": [1.5, 1, 1]})
    # Mínimo de lambda_k por bloque, como escalones de 10 s (el último bloque termina en la falla).
    bordes = np.append(t_dec, t_falla)
    a1.stairs(lam_min, bordes, baseline=None, color=AZUL, lw=1.6, label=r"mínimo de $\lambda_k$ real en el bloque")
    a1.axhline(1.0, color=ROJO, ls="--", lw=1.1, label=r"$\lambda_k = 1$, límite de falla")
    marcas = [(t_atasco, "atascamiento\ndel dámper"), (t_falla, "falla")]
    if t_sat is not None:
        marcas.insert(1, (t_sat, r"$u_k = -L$"))
    for ax in (a1, a2, a3):
        for t, _ in marcas:
            ax.axvline(t, color=GRIS, lw=0.9, ls=":")
    tope = max(lam_min.max(), 1.0)
    for t, texto in marcas:
        a1.text(t + 2, tope + 0.01, f"{texto}\n{coma(t, '.0f')} s", fontsize=7.5, color=TINTA_2, va="bottom")
    a1.set_ylim(min(lam_min.min(), 1.0) - 0.03, tope + 0.12)
    a1.set_ylabel(r"$\lambda_k$")
    a1.yaxis.set_major_formatter(formato_coma(2))
    a1.legend(loc="lower left", fontsize=8)

    a2.plot(t_obs, D, color=NARANJA, marker="o", ms=2.5, lw=1.2)
    a2.set_ylabel(r"$D_k$")
    a2.yaxis.set_major_formatter(formato_coma(1))
    a3.axhline(-L_lim, color=ROJO, ls="--", lw=1.0)
    a3.text(2, -L_lim + 0.004, rf"$-L = -{coma(L_lim).replace(',', '{,}')}$", fontsize=7.5, color=TINTA_2, va="bottom")
    a3.plot(t_obs, u, color=TINTA_2, marker="o", ms=2.5, lw=1.2)
    a3.set_ylabel(r"$u_k$")
    a3.yaxis.set_major_locator(matplotlib.ticker.MultipleLocator(0.02))
    a3.yaxis.set_major_formatter(formato_coma(2))
    a3.set_xlabel(r"Tiempo $t_k$ (s)")
    a3.xaxis.set_major_formatter(formato_coma())
    a3.set_xlim(0, t_falla + 10)
    a1.set_title(f"MCTS, escenario reservado {ESCENARIO}, episodio {EPISODIO}: falla en t = {coma(t_falla, '.0f')} s\n"
                 r"$D_k$ y $u_k$ en el último paso de cada bloque de 10 s", fontsize=9.5, color=TINTA, pad=26)
    salida = RAIZ / "figuras"
    salida.mkdir(exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(salida / f"traza_escenario18.{ext}", dpi=200)
    plt.close(fig)
    print(f"Atascamiento {t_atasco} s, saturación de u en -L {t_sat} s, falla {t_falla} s")
    print(f"Figura guardada en {salida / 'traza_escenario18.png'} y en su versión .pdf")


if __name__ == "__main__":
    main()
