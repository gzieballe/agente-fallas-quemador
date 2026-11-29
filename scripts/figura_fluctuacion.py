"""Figura de la medición 4 de la sección 10 de especificacion_perturbaciones.md v1.0.

    python scripts/figura_fluctuacion.py

Tres realizaciones de eta_k durante 600 s, del episodio 0 de los tres primeros escenarios de desarrollo, en la
escala de 0 a 1 de Pellegrinetti y Bentsman (1996), es decir 0,75 eta_k. La comparación con su
fig. 6 no es informativa, porque esa figura muestra las entradas PRBS de la identificación; la
implementación se verifica con las pruebas 6 y 7. Genera figuras/fluctuacion_carga.png y .pdf.
Los textos siguen docs/notacion.md.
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
from caldera.escenarios import escenarios_de_desarrollo, generar_escenario  # noqa: E402

# Paleta del proyecto (figura_lazo_cerrado.py), tres series en orden fijo.
SERIES = ("#2a78d6", "#eb6834", "#52514e")
TINTA, TINTA_2, GRIS = "#0b0b0b", "#52514e", "#9a9893"


def coma(valor: float, formato: str = "g") -> str:
    return format(valor, formato).replace(".", ",")


def main() -> None:
    amb = cargar_parametros_ambiente()
    escala = amb.controlador.fraccion_carga_nominal       # unidades de D a la escala de 0 a 1
    indices = escenarios_de_desarrollo(amb)[:3]
    t = np.arange(amb.N_pasos) * amb.dt
    sigma = escala * amb.sigma_D

    plt.rcParams.update({
        "font.size": 9, "axes.edgecolor": GRIS, "axes.labelcolor": TINTA_2, "xtick.color": TINTA_2,
        "ytick.color": TINTA_2, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
        "grid.color": "#e6e5e1", "grid.linewidth": 0.6, "legend.frameon": False, "lines.linewidth": 1.6,
    })
    fig, ax = plt.subplots(figsize=(7.0, 3.6), constrained_layout=True)
    for s in (-1, 1):
        ax.axhline(s * sigma, color=GRIS, ls=":", lw=1.1)
    ax.text(6.0, -sigma - 0.002, r"$\pm\,0{,}75\,\sigma_D$", ha="left", va="top", color=TINTA_2)
    for color, i in zip(SERIES, indices):
        eta = generar_escenario(amb, i, episodio=0).eta
        ax.plot(t, escala * eta, color=color, label=f"Escenario {i}")
    ax.set_xlim(0, amb.T_ep)
    ax.set_xlabel(r"Tiempo $t_k$ (s)")
    ax.set_ylabel(r"$0{,}75\,\eta_k$" + "\n(escala de 0 a 1 de Pellegrinetti)")
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: coma(round(v, 3))))
    ax.legend(loc="upper left", ncols=3, fontsize=8)
    ax.set_title(
        "Fluctuación exógena de la carga, tres escenarios de desarrollo\n"
        rf"$\tau_D$ = {coma(amb.tau_D, '.1f')} s, $\sigma_D$ = {coma(amb.sigma_D, '.4f')} en unidades de $D$, "
        rf"$\Delta t$ = {coma(amb.dt)} s, $\eta_0 = 0$",
        fontsize=9.5, color=TINTA,
    )
    salida = RAIZ / "figuras"
    salida.mkdir(exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(salida / f"fluctuacion_carga.{ext}", dpi=200)
    plt.close(fig)
    print(f"Figura guardada en {salida / 'fluctuacion_carga.png'} y en su versión .pdf")


if __name__ == "__main__":
    main()
