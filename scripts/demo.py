"""Modo de demostración (especificacion_agente.md v1.2, sección 11).

Juega un episodio con el método indicado y muestra en vivo una línea legible por decisión. Al
terminar guarda una figura con el lambda_k real, el margen predicho por el método y la evolución de
su creencia sobre theta. No usa escenarios reservados.

Uso
    python scripts/demo.py mcts --escenario 3 [--episodio 0]
    python scripts/demo.py voraz --a-mano --theta 30 --tau_A 8 --sesgos 0 2 -1
Con --a-mano los parámetros no dados toman su valor nominal, y el ruido y la fluctuación son los
del episodio 0 del primer escenario de desarrollo. Los sesgos dados reemplazan la elección inicial
del método.

La figura se guarda en figuras/demo_<metodo>_<escenario>.png y .pdf.

Con --compacta la salida en vivo usa la vista de scripts/vista_compacta.py, pensada para proyectar,
con líneas de unos 100 caracteres sin marcas combinadas, y al final resume la falla si la hay. Sin
esa opción la salida es la de siempre.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from caldera.agente import cargar_parametros_agente, margen  # noqa: E402
from caldera.ambiente import cargar_parametros_ambiente  # noqa: E402
from caldera.demostracion import jugar_demostracion  # noqa: E402
from caldera.episodio import Sesgos  # noqa: E402
from caldera.escenarios import (  # noqa: E402
    PARAMETROS_OCULTOS, escenario_nulo, generar_escenario, planta_del_escenario, semilla_metodo,
)
from caldera.estimacion import cargar_parametros_estimacion  # noqa: E402
from caldera.metodos import METODOS, crear_metodo  # noqa: E402
from caldera.trazas import RegistroMemoria  # noqa: E402

sys.path.insert(0, str(RAIZ / "scripts"))
from vista_compacta import encabezado, linea, resumen_falla, sesgos_iniciales  # noqa: E402

SERIES = ("#2a78d6", "#eb6834", "#52514e")
TINTA, TINTA_2, GRIS = "#0b0b0b", "#52514e", "#9a9893"
# Índice de escenario de la clave de semillas (1, m, i) para un escenario hecho a mano.
INDICE_A_MANO = 1_000_000


def coma(valor: float, formato: str = "g") -> str:
    return format(valor, formato).replace(".", ",")


def figura(d, amb, theta_ef, titulo, ruta: Path) -> None:
    plt.rcParams.update({
        "font.size": 9, "axes.edgecolor": GRIS, "axes.labelcolor": TINTA_2, "xtick.color": TINTA_2,
        "ytick.color": TINTA_2, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
        "grid.color": "#e6e5e1", "grid.linewidth": 0.6, "legend.frameon": False, "lines.linewidth": 1.6,
    })
    estima = len(d.margen_predicho) > 0
    filas = 3 if estima else 1
    fig, ejes = plt.subplots(filas, 1, figsize=(7.0, 2.2 * filas + 0.6), sharex=True, constrained_layout=True)
    ejes = np.atleast_1d(ejes)
    ax = ejes[0]
    ax.axhline(1.0, color=GRIS, ls=":", lw=1.1)
    ax.plot(d.t, d.lam, color=SERIES[0], label=r"$\lambda_k$ real")
    if d.falla:
        ax.axvline(d.paso_falla * amb.dt, color=SERIES[1], lw=1.0, ls="--", label="falla")
    ax.set_ylabel(r"$\lambda_k$")
    ax.legend(loc="lower left", ncols=2, fontsize=8)
    if estima:
        ax = ejes[1]
        lam_nom = amb.controlador.planta_nominal.lambda_nom
        ax.axhline(0.0, color=GRIS, ls=":", lw=1.1)
        ax.plot(d.t, margen(d.lam, lam_nom), color=GRIS, lw=1.0, label=r"$m_k$ con $\lambda_k$ real")
        ax.plot(d.t_decision, d.margen_predicho, color=SERIES[1], marker="o", ms=3, lw=1.2,
                label="margen predicho en cada decisión")
        ax.set_ylabel(r"$m_k$")
        ax.legend(loc="lower left", ncols=2, fontsize=8)
        ax = ejes[2]
        td = d.t_decision[:len(d.theta_mediana)]
        ax.fill_between(td, d.theta_intervalo[:, 0], d.theta_intervalo[:, 1], color=SERIES[0], alpha=0.18,
                        lw=0, label="intervalo central de 90 %")
        ax.plot(td, d.theta_mediana, color=SERIES[0], marker="o", ms=3, lw=1.2, label=r"$\hat\theta$")
        ax.axhline(theta_ef, color=TINTA_2, ls="--", lw=1.0, label=r"$\theta_{\mathrm{ef}}$ real")
        ax.set_yscale("log")
        ax.set_ylabel(r"$\theta$ (s)")
        ax.legend(loc="upper right", ncols=3, fontsize=8)
    ejes[-1].set_xlabel(r"Tiempo $t_k$ (s)")
    ejes[-1].set_xlim(0, amb.T_ep)
    ejes[0].set_title(titulo, fontsize=9.5, color=TINTA)
    ruta.parent.mkdir(exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(ruta.with_suffix(f".{ext}"), dpi=200)
    plt.close(fig)


class _EnVivoCompacta(RegistroMemoria):
    """Registro que imprime cada decisión con la vista compacta."""

    def escribir(self, tipo: str, datos: dict) -> None:
        super().escribir(tipo, datos)
        if tipo == "decision":
            r = self.registros()[-1]
            s = sesgos_iniciales(r)
            if s:
                print(s)
                for x in encabezado(False):
                    print(x)
            print(linea(r), flush=True)


def jugar_demostracion_compacta(metodo, esc, amb, pa, pe, semilla, sesgos):
    """Lo mismo que caldera.demostracion.jugar_demostracion, con la salida en vivo compacta. Se
    arma aquí para no modificar src/."""
    from caldera.ciclo import jugar_escenario
    from caldera.demostracion import Demostracion, _Observado
    from caldera.episodio import jugar_episodio
    from caldera.trazas import texto_legible

    obs = _Observado(metodo, sesgos, amb)
    reg = _EnVivoCompacta()
    res = jugar_escenario(obs, lambda j: esc, amb, pa, pe if metodo.usa_estimacion else None, semilla,
                          registro=reg, max_episodios=1, evaluar_fallas=False)
    ep = res.episodios[0]
    real = jugar_episodio(esc, amb, ep.sesgos, ep.acciones, registrar=True)
    lam = real.traza["lam"]
    regs = reg.registros()
    eventos = [r for r in regs if r["tipo"] in ("falla", "resimulacion", "firma_propia")]
    if real.falla:
        if not any(r["tipo"] == "falla" for r in eventos):
            eventos.insert(0, {"tipo": "falla", "paso_falla": real.paso_falla})
        for x in resumen_falla(eventos, amb.dt):
            print(x)
    theta = [r["interno"]["creencia"]["theta"] for r in regs if r["tipo"] == "decision" and "creencia" in r["interno"]]
    return Demostracion(
        metodo=metodo.nombre, lineas=texto_legible(regs), t=np.arange(len(lam)) * amb.dt, lam=np.asarray(lam),
        t_decision=np.array([t for t, _ in obs.predichos]), margen_predicho=np.array([m for _, m in obs.predichos]),
        theta_mediana=np.array([x["mediana"] for x in theta]),
        theta_intervalo=np.array([x["intervalo_90"] for x in theta]).reshape(-1, 2),
        falla=real.falla, paso_falla=real.paso_falla, registros=regs,
    )


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("metodo", choices=METODOS)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--escenario", type=int, help="escenario de desarrollo")
    g.add_argument("--a-mano", action="store_true", help="escenario definido por línea de comandos")
    ap.add_argument("--episodio", type=int, default=0)
    for p in PARAMETROS_OCULTOS:
        ap.add_argument(f"--{p}", type=float)
    ap.add_argument("--sesgos", type=int, nargs=3, metavar=("F", "A", "M"))
    ap.add_argument("--sin-figura", action="store_true")
    ap.add_argument("--compacta", action="store_true", help="vista compacta para proyectar")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    amb = cargar_parametros_ambiente()
    pa, pe = cargar_parametros_agente(amb), cargar_parametros_estimacion(amb)
    metodo = crear_metodo(a.metodo, amb, pa)
    if a.a_mano:
        pn = amb.controlador.planta_nominal
        ocultos = {p: (getattr(a, p) if getattr(a, p) is not None else getattr(pn, p)) for p in PARAMETROS_OCULTOS}
        esc = escenario_nulo(amb, ruido=True, eta=True, planta=planta_del_escenario(pn, ocultos))
        indice, etiqueta = INDICE_A_MANO, "a_mano"
        sesgos = Sesgos(*a.sesgos) if a.sesgos else None
    else:
        if a.sesgos or any(getattr(a, p) is not None for p in PARAMETROS_OCULTOS):
            sys.exit("Los parámetros y los sesgos solo se dan con --a-mano.")
        try:
            esc = generar_escenario(amb, a.escenario, episodio=a.episodio)
        except PermissionError as e:
            sys.exit(str(e))
        indice, etiqueta, sesgos = a.escenario, f"{a.escenario:02d}", None
    t0 = time.perf_counter()
    semilla = semilla_metodo(amb, metodo.indice, indice)
    if a.compacta:
        d = jugar_demostracion_compacta(metodo, esc, amb, pa, pe, semilla, sesgos)
    else:
        d = jugar_demostracion(metodo, esc, amb, pa, pe, semilla, sesgos)
    duracion = time.perf_counter() - t0
    print(f"Episodio terminado en {duracion:.1f} s, {'con falla en t = ' + coma(d.paso_falla * amb.dt) + ' s' if d.falla else 'sin falla'}.")
    if not a.sin_figura:
        ruta = RAIZ / "figuras" / f"demo_{a.metodo}_{etiqueta}"
        titulo = (f"Demostración, {a.metodo}, escenario {'hecho a mano' if a.a_mano else a.escenario}, "
                  rf"$\theta_{{\mathrm{{ef}}}}$ = {coma(esc.theta_ef, '.1f')} s")
        figura(d, amb, esc.theta_ef, titulo, ruta)
        print(f"Figura guardada en {ruta.with_suffix('.png')}")


if __name__ == "__main__":
    main()
