"""Figura de modos de falla por escenario en la corrida final, a partir de las trazas.

    python scripts/figura_resultados_por_escenario.py

Para cada uno de los 15 escenarios reservados, los modos de falla (firmas 1-mínimas distintas,
del evaluador) de MCTS, la búsqueda voraz y el muestreo aleatorio, como puntos de distinto color y
forma, con una línea vertical que une MCTS y el aleatorio en cada escenario. Genera
figuras/resultados_por_escenario.png y .pdf.
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from caldera.tabla import resumir_carpeta  # noqa: E402

# Paleta del proyecto (figura_lazo_cerrado.py), en orden fijo.
COLOR = {"mcts": "#2a78d6", "voraz": "#eb6834", "aleatorio": "#52514e"}
MARCA = {"mcts": "o", "voraz": "s", "aleatorio": "^"}
NOMBRE = {"mcts": "MCTS ($K = 20$)", "voraz": "Búsqueda voraz ($J = 1$)", "aleatorio": "Muestreo aleatorio"}
DESPLAZAMIENTO = {"mcts": -0.1, "voraz": 0.15, "aleatorio": -0.1}   # MCTS y aleatorio en la misma vertical
TINTA, TINTA_2, GRIS = "#0b0b0b", "#52514e", "#9a9893"


def main() -> None:
    res = resumir_carpeta(RAIZ / "resultados" / "trazas" / "final")
    escenarios = sorted({i for _, i in res})
    x = {i: k for k, i in enumerate(escenarios)}
    plt.rcParams.update({
        "font.size": 9, "axes.edgecolor": GRIS, "axes.labelcolor": TINTA_2, "xtick.color": TINTA_2,
        "ytick.color": TINTA_2, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
        "grid.color": "#e6e5e1", "grid.linewidth": 0.6, "legend.frameon": False,
    })
    fig, ax = plt.subplots(figsize=(7.0, 3.4), constrained_layout=True)
    ax.grid(axis="x", visible=False)
    for i in escenarios:
        a, b = res[("mcts", i)].fallas_distintas, res[("aleatorio", i)].fallas_distintas
        ax.plot([x[i] + DESPLAZAMIENTO["mcts"], x[i] + DESPLAZAMIENTO["aleatorio"]], [a, b], color=GRIS, lw=1.0, zorder=1)
    for m, tam in (("aleatorio", 60), ("voraz", 34), ("mcts", 30)):      # el círculo de MCTS queda encima
        ax.scatter([x[i] + DESPLAZAMIENTO[m] for i in escenarios], [res[(m, i)].fallas_distintas for i in escenarios],
                   marker=MARCA[m], s=tam, color=COLOR[m], edgecolor="white", linewidth=0.8, zorder=3, label=NOMBRE[m])
    ax.set_xticks(range(len(escenarios)), [str(i) for i in escenarios])
    ax.set_xlabel("Escenario reservado")
    ax.set_ylabel("Modos de falla distintos")
    alto = max(r.fallas_distintas for r in res.values())
    ax.set_yticks(range(alto + 1))
    ax.set_ylim(-0.4, alto + 0.6)
    manijas, etiquetas = ax.get_legend_handles_labels()
    orden = [etiquetas.index(NOMBRE[m]) for m in ("mcts", "voraz", "aleatorio")]
    ax.legend([manijas[k] for k in orden], [etiquetas[k] for k in orden], loc="upper left", ncols=3, fontsize=8,
              bbox_to_anchor=(0, 1.02))
    ax.set_title("Modos de falla por escenario en la corrida final (15 escenarios reservados, mismo presupuesto)\n"
                 "La línea gris une MCTS con el muestreo aleatorio en cada escenario", fontsize=9.5, color=TINTA)
    salida = RAIZ / "figuras"
    salida.mkdir(exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(salida / f"resultados_por_escenario.{ext}", dpi=200)
    plt.close(fig)
    print(f"Figura guardada en {salida / 'resultados_por_escenario.png'} y en su versión .pdf")


if __name__ == "__main__":
    main()
