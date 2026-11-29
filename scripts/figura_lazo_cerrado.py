"""Figuras de verificación del lazo cerrado (especificacion_controlador.md v1.0).

Se ejecuta con  python scripts/figura_lazo_cerrado.py
y genera en figuras/, en .png y .pdf,
- lazo_subida_de_carga: D_k de 1 a 1,1 en t = 60 s (prueba 5).
- lazo_composicion_5pct: c_k = 0,05 desde t = 60 s (prueba 7).
- lazo_sesgo_analizador: b_kM = 0,03 desde t = 60 s, piso del limitador (prueba 8).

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

from caldera.controlador import cargar_parametros_controlador  # noqa: E402
from caldera.lazo_cerrado import escalon, simular_lazo  # noqa: E402
from caldera.parametros import cargar_parametros  # noqa: E402

# Parámetros de los experimentos, que no son parámetros del modelo.
T_ESCALON = 60.0   # s

# Paleta del proyecto: real en azul, consigna o medición en naranjo, referencias en gris.
AZUL, NARANJA = "#2a78d6", "#eb6834"
TINTA, TINTA_2, GRIS = "#0b0b0b", "#52514e", "#9a9893"


def coma(valor: float, formato: str = "g") -> str:
    """Número con coma decimal, como en el resto de los textos del proyecto."""
    return format(valor, formato).replace(".", ",")


def estilo() -> None:
    plt.rcParams.update({
        "font.size": 9, "axes.edgecolor": GRIS, "axes.labelcolor": TINTA_2,
        "xtick.color": TINTA_2, "ytick.color": TINTA_2, "axes.spines.top": False,
        "axes.spines.right": False, "axes.grid": True, "grid.color": "#e6e5e1", "grid.linewidth": 0.6,
        "legend.frameon": False, "lines.linewidth": 1.8, "axes.formatter.use_locale": False,
    })


def extender(serie: np.ndarray) -> np.ndarray:
    """Serie de N muestras extendida a N + 1, para dibujarla escalonada contra t_k."""
    return np.append(serie, serie[-1])


def figura(tr, p, pc, titulo: str, nombre: str, duracion: float, mostrar_M_real: bool = False,
           leyenda_lambda: str = "upper right") -> None:
    t = tr.t
    fig, ax = plt.subplots(5, 1, figsize=(7.0, 9.6), sharex=True, constrained_layout=True)
    formato = matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:.3f}".rstrip("0").rstrip(".").replace(".", ","))
    for a in ax:
        a.yaxis.set_major_formatter(formato)

    # (a) Gas
    ax[0].step(t, extender(tr.P_F), where="post", color=GRIS, ls="--", lw=1.2, label=r"Pedido $P_{kF}$", zorder=4)
    ax[0].step(t, extender(tr.C_F), where="post", color=NARANJA, lw=1.4, label=r"Consigna $C_{kF}$")
    ax[0].plot(t, tr.F, color=AZUL, label=r"Caudal real $F_k$")
    ax[0].set_ylabel("Caudal de gas\n(normalizado)")
    ax[0].legend(loc="best", ncols=3, fontsize=8)
    ax[0].set_title("(a) Gas, selector de mínimo", loc="left", fontsize=9, color=TINTA)

    # (b) Aire
    ax[1].step(t, extender(tr.P_A), where="post", color=GRIS, ls="--", lw=1.2, label=r"Pedido $P_{kA}$", zorder=4)
    ax[1].step(t, extender(tr.C_A), where="post", color=NARANJA, lw=1.4, label=r"Consigna $C_{kA}$")
    ax[1].plot(t, tr.A, color=AZUL, label=r"Caudal real $A_k$")
    ax[1].set_ylabel("Caudal de aire\n(normalizado)")
    ax[1].legend(loc="best", ncols=3, fontsize=8)
    ax[1].set_title("(b) Aire, selector de máximo", loc="left", fontsize=9, color=TINTA)

    # (c) Razón de aire
    ax[2].step(t, extender(tr.lam_sp), where="post", color=NARANJA, lw=1.4, label=r"Deseada $\lambda_{\mathrm{sp},k}$")
    ax[2].step(t, extender(tr.lam), where="post", color=AZUL, label=r"Real $\lambda_k$")
    ax[2].axhline(p.lambda_falla, color=TINTA_2, ls=":", lw=1.2)
    ax[2].text(duracion, p.lambda_falla, r"umbral de falla $\lambda_{\mathrm{falla}}$ ", ha="right", va="bottom", color=TINTA_2)
    ax[2].set_ylim(p.lambda_falla - 0.02, None)
    ax[2].set_ylabel("Razón de aire")
    if leyenda_lambda == "upper right":
        ax[2].legend(loc="upper right", ncols=2, fontsize=8)
    else:  # sobre el umbral de falla, en la zona libre de la izquierda
        ax[2].legend(loc="lower left", bbox_to_anchor=(0.0, 0.14), ncols=2, fontsize=8)
    ax[2].set_title("(c) Razón de aire", loc="left", fontsize=9, color=TINTA)

    # (d) O2
    ax[3].axhline(100 * pc.o2_sp, color=GRIS, ls="--", lw=1.2, label=r"Consigna $\mathrm{O}_2^{\mathrm{sp}}$", zorder=4)
    ax[3].step(t, extender(100 * tr.M_med), where="post", color=NARANJA, lw=1.4, label=r"Medida $\tilde{M}_k$")
    if mostrar_M_real:
        ax[3].plot(t, 100 * tr.M, color=AZUL, label=r"Respuesta del analizador $M_k$")
    ax[3].set_ylabel("Fracción de O$_2$,\nbase húmeda (%)")
    ax[3].legend(loc="best", ncols=3 if mostrar_M_real else 2, fontsize=8)
    ax[3].set_title(r"(d) Fracción de O$_2$", loc="left", fontsize=9, color=TINTA)

    # (e) Corrección
    ax[4].axhline(pc.L, color=TINTA_2, ls=":", lw=1.2)
    ax[4].axhline(-pc.L, color=TINTA_2, ls=":", lw=1.2)
    ax[4].text(duracion, pc.L, r"$L$ ", ha="right", va="top", color=TINTA_2)
    ax[4].text(duracion, -pc.L, r"$-L$ ", ha="right", va="bottom", color=TINTA_2)
    ax[4].plot(t, tr.u, color=AZUL, label=r"$u_k$")
    ax[4].set_ylim(-1.25 * pc.L, 1.25 * pc.L)
    ax[4].set_ylabel(r"Corrección $u_k$")
    ax[4].set_xlabel(r"Tiempo $t_k$ (s)")
    ax[4].set_title(r"(e) Corrección integral de O$_2$", loc="left", fontsize=9, color=TINTA)

    for a in ax:
        a.axvline(T_ESCALON, color=GRIS, lw=0.8, alpha=0.6)
    ax[4].set_xlim(0, duracion)
    ax[4].xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}"))

    fig.suptitle(
        titulo + "\n"
        rf"$K_I$ = {coma(pc.K_I, '.4f')} s$^{{-1}}$, $L$ = {coma(pc.L)}, $\tau_c$ = {coma(pc.tau_c)} s, "
        rf"$\theta_{{\mathrm{{ef}}}}$ = {coma(p.theta_efectivo)} s, $\Delta t$ = {coma(p.dt)} s",
        fontsize=9.5, color=TINTA,
    )
    salida = RAIZ / "figuras"
    salida.mkdir(exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(salida / f"{nombre}.{ext}", dpi=200)
    plt.close(fig)
    print(f"Figura guardada en {salida / (nombre + '.png')} y en su versión .pdf")


def main() -> None:
    estilo()
    p = cargar_parametros()
    pc = cargar_parametros_controlador(planta_nominal=p)

    duracion = 240.0
    tr = simular_lazo(escalon(duracion, T_ESCALON, 1.0, 1.1, p), p, pc)
    figura(tr, p, pc, rf"Lazo cerrado, subida de carga $D_k$ de 1 a 1,1 en $t_k$ = {coma(T_ESCALON)} s",
           "lazo_subida_de_carga", duracion, leyenda_lambda="lower left")

    duracion = 600.0
    c = escalon(duracion, T_ESCALON, 0.0, 0.05, p)
    tr = simular_lazo(np.ones_like(c), p, pc, c=c)
    figura(tr, p, pc, rf"Lazo cerrado, cambio de composición $c_k$ = 0,05 desde $t_k$ = {coma(T_ESCALON)} s",
           "lazo_composicion_5pct", duracion, leyenda_lambda="lower left")

    b_M = escalon(duracion, T_ESCALON, 0.0, 0.03, p)
    tr = simular_lazo(np.ones_like(b_M), p, pc, b_M=b_M)
    figura(tr, p, pc, rf"Lazo cerrado, sesgo del analizador $b_{{kM}}$ = 0,03 desde $t_k$ = {coma(T_ESCALON)} s",
           "lazo_sesgo_analizador", duracion, mostrar_M_real=True)


if __name__ == "__main__":
    main()
