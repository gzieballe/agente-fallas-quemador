"""Respuesta de la planta en lazo abierto a un escalón de +5 % en la consigna de gas C_kF.

Se ejecuta con  python scripts/figura_escalon_gas.py
y genera figuras/escalon_gas_5pct.png y figuras/escalon_gas_5pct.pdf.

Usa solo la API pública del simulador. matplotlib no es dependencia del modelo (§7.1).
Los textos de la figura siguen docs/notacion.md.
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

from caldera.parametros import cargar_parametros  # noqa: E402
from caldera.simulacion import simular  # noqa: E402

# Parámetros del experimento, que no son parámetros de la planta.
T_ESCALON = 5.0     # s de operación nominal antes del escalón
DURACION = 60.0     # s totales
FACTOR = 1.05       # +5 % en la consigna de gas

# Paleta con dos tonos categóricos fijos y tintas neutras.
AZUL, NARANJA = "#2a78d6", "#eb6834"
TINTA, TINTA_2, GRIS = "#0b0b0b", "#52514e", "#9a9893"


def coma(valor: float) -> str:
    """Número con coma decimal, como en el resto de los textos del proyecto."""
    return f"{valor:g}".replace(".", ",")


def main() -> None:
    p = cargar_parametros()
    N = int(round(DURACION / p.dt))
    k_esc = int(round(T_ESCALON / p.dt))
    consignas = np.tile([p.F_nom, p.A_nom], (N, 1))
    consignas[k_esc:, 0] = FACTOR * p.F_nom
    tr = simular(consignas, p)

    t = tr.t
    t_sal = t[:-1]                             # salidas del paso k = 0..N-1
    C_F = np.append(tr.C_F, tr.C_F[-1])        # consigna extendida a N + 1 muestras para dibujar el escalón
    C_A = np.append(tr.C_A, tr.C_A[-1])

    plt.rcParams.update({
        "font.size": 9, "axes.edgecolor": GRIS, "axes.labelcolor": TINTA_2,
        "xtick.color": TINTA_2, "ytick.color": TINTA_2, "axes.spines.top": False,
        "axes.spines.right": False, "axes.grid": True, "grid.color": "#e6e5e1", "grid.linewidth": 0.6,
        "legend.frameon": False, "lines.linewidth": 1.8, "axes.formatter.use_locale": False,
    })
    fig, ax = plt.subplots(4, 1, figsize=(7.0, 8.2), sharex=True, constrained_layout=True)
    for a in ax:
        a.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:.2f}".replace(".", ",")))

    # (a) Gas
    ax[0].step(t, C_F, where="post", color=GRIS, ls="--", lw=1.2, label=r"Consigna $C_{kF}$")
    ax[0].plot(t, tr.F, color=AZUL, label=r"Caudal real $F_k$")
    ax[0].set_ylabel("Caudal de gas (normalizado)")
    ax[0].legend(loc="lower right")
    ax[0].set_title("(a) Válvula de gas", loc="left", fontsize=9, color=TINTA)

    # (b) Aire
    ax[1].step(t, C_A, where="post", color=GRIS, ls="--", lw=1.2, label=r"Consigna $C_{kA}$", zorder=3)
    ax[1].plot(t, tr.A, color=AZUL, label=r"Caudal real $A_k$")
    ax[1].set_ylabel("Caudal de aire (normalizado)")
    ax[1].set_ylim(p.A_nom * 0.98, p.A_nom * 1.02)
    ax[1].legend(loc="lower right")
    ax[1].set_title(r"(b) Actuador de aire, con $C_{kA}$ constante", loc="left", fontsize=9, color=TINTA)

    # (c) Razón de aire
    ax[2].plot(t_sal, tr.lam, color=AZUL, label=r"$\lambda_k$")
    ax[2].axhline(p.lambda_falla, color=TINTA_2, ls=":", lw=1.2)
    ax[2].text(DURACION - 0.5, p.lambda_falla + 0.004, r"umbral de falla $\lambda_{\mathrm{falla}}$",
               va="bottom", ha="right", color=TINTA_2)
    lam_final = p.A_nom / (p.R_st * FACTOR * p.F_nom)
    ax[2].set_ylim(p.lambda_falla - 0.02, p.lambda_nom + 0.03)
    ax[2].set_ylabel(r"Razón de aire real $\lambda_k$")
    ax[2].annotate(f"{p.lambda_nom:.3f} → {lam_final:.3f}".replace(".", ","), xy=(T_ESCALON + 4, lam_final),
                   xytext=(T_ESCALON + 10, lam_final - 0.05), color=TINTA_2,
                   arrowprops=dict(arrowstyle="-", color=GRIS, lw=0.8))
    ax[2].set_title("(c) Razón de aire", loc="left", fontsize=9, color=TINTA)

    # (d) O2 en el hogar y respuesta del analizador
    ax[3].plot(t, 100 * tr.H, color=AZUL, label=r"En el hogar $H_k$")
    ax[3].plot(t, 100 * tr.M, color=NARANJA, label=r"Respuesta del analizador $M_k$")
    ax[3].set_ylabel(r"Fracción de O$_2$, base húmeda (%)")
    ax[3].set_xlabel(r"Tiempo $t_k$ (s)")
    ax[3].legend(loc="upper right")
    # Retardo de transporte entre el hogar y el analizador.
    k_H = int(np.argmax(tr.H != tr.H[0]))
    k_M = int(np.argmax(np.abs(tr.M - tr.M[0]) > 1e-12))
    y_flecha = 100 * tr.H[0] + 0.05
    ax[3].annotate("", xy=(t[k_M], y_flecha), xytext=(t[k_H], y_flecha),
                   arrowprops=dict(arrowstyle="<->", color=TINTA_2, lw=0.9))
    ax[3].text((t[k_H] + t[k_M]) / 2, y_flecha + 0.03, rf"$\theta_{{\mathrm{{ef}}}}$ = {coma(p.theta_efectivo)} s",
               ha="center", va="bottom", color=TINTA_2)
    ax[3].set_ylim(None, 100 * tr.H[0] + 0.25)
    ax[3].set_title(r"(d) Fracción de O$_2$", loc="left", fontsize=9, color=TINTA)

    for a in ax:
        a.axvline(T_ESCALON, color=GRIS, lw=0.8, alpha=0.6)
    ax[3].set_xlim(0, DURACION)
    ax[3].xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}"))

    fig.suptitle(
        rf"Respuesta en lazo abierto a un escalón de +5 % en $C_{{kF}}$ en $t_k$ = {coma(T_ESCALON)} s" "\n"
        rf"$\tau_F$ = {coma(p.tau_F)} s, $\tau_A$ = {coma(p.tau_A)} s, $\tau_H$ = {coma(p.tau_H)} s, "
        rf"$\tau_M$ = {coma(p.tau_M)} s, $\theta_{{\mathrm{{ef}}}}$ = {coma(p.theta_efectivo)} s, "
        rf"$\Delta t$ = {coma(p.dt)} s",
        fontsize=9.5, color=TINTA,
    )

    salida = RAIZ / "figuras"
    salida.mkdir(exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(salida / f"escalon_gas_5pct.{ext}", dpi=200)
    print(f"Figura guardada en {salida / 'escalon_gas_5pct.png'} y en su versión .pdf")


if __name__ == "__main__":
    main()
