"""Lazo cerrado de planta y controlador (especificacion_controlador.md v1.1, sección 5).

Orden de cálculo en cada paso k (sección 5.1)
1. La planta entrega las mediciones a partir de su estado actual y de las perturbaciones del paso k.
2. El controlador calcula lambda_sp,k, los pedidos, las consignas y u_{k+1}.
3. La planta avanza un paso con las consignas y las perturbaciones del paso k.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import NamedTuple

import numpy as np

from caldera.controlador import (
    EstadoControlador,
    ParametrosControlador,
    SalidasControlador,
    estado_inicial_controlador,
    paso_controlador,
)
from caldera.parametros import ParametrosPlanta
from caldera.planta import (
    PERTURBACIONES_NEUTRAS,
    Consignas,
    EstadoPlanta,
    Mediciones,
    Perturbaciones,
    SalidasPaso,
    estado_inicial,
    medir,
    paso,
)


@dataclass(frozen=True)
class EstadoLazo:
    """Estado completo del lazo cerrado, inmutable y copiable (requisito 6.3)."""

    planta: EstadoPlanta
    controlador: EstadoControlador


class SalidasLazo(NamedTuple):
    """Todo lo calculado en el paso k."""

    mediciones: Mediciones
    controlador: SalidasControlador
    planta: SalidasPaso


def estado_inicial_lazo(p: ParametrosPlanta, pc: ParametrosControlador) -> EstadoLazo:
    """Planta en su estado nominal y controlador con u_0 = 0 (sección 5.2)."""
    return EstadoLazo(planta=estado_inicial(p), controlador=estado_inicial_controlador(pc))


def paso_lazo(
    estado: EstadoLazo,
    D: float,
    perturbaciones: Perturbaciones,
    p: ParametrosPlanta,
    pc: ParametrosControlador,
) -> tuple[EstadoLazo, SalidasLazo]:
    """Avanza el lazo cerrado un paso, en el orden de la sección 5.1. Función pura."""
    # 1. Mediciones del paso k, que dependen solo del estado y de las perturbaciones.
    mediciones = medir(estado.planta, perturbaciones, p)
    # 2. Controlador.
    controlador, s_ctrl = paso_controlador(estado.controlador, mediciones, D, pc)
    # 3. Planta.
    planta, s_planta = paso(estado.planta, Consignas(s_ctrl.C_F, s_ctrl.C_A), perturbaciones, p)
    return EstadoLazo(planta=planta, controlador=controlador), SalidasLazo(mediciones, s_ctrl, s_planta)


@dataclass(frozen=True)
class TrayectoriasLazo:
    """Resultado de simular N pasos en lazo cerrado (requisito 6.5).

    Los estados tienen N + 1 muestras (k = 0..N). Las entradas y lo calculado en cada paso
    tienen N muestras (k = 0..N-1).
    """

    t: np.ndarray                   # t_k = k dt, k = 0..N
    F: np.ndarray                   # estado de la planta, N + 1
    A: np.ndarray
    H: np.ndarray
    M: np.ndarray
    u: np.ndarray                   # estado del controlador, N + 1
    D: np.ndarray                   # entradas, N
    c: np.ndarray
    b_F: np.ndarray
    b_A: np.ndarray
    b_M: np.ndarray
    atascado: np.ndarray
    eps_F: np.ndarray               # ruido de medición, N
    eps_A: np.ndarray
    eps_M: np.ndarray
    F_med: np.ndarray               # mediciones, N
    A_med: np.ndarray
    M_med: np.ndarray
    lam_sp: np.ndarray              # controlador, N
    P_F: np.ndarray
    P_A: np.ndarray
    C_F: np.ndarray
    C_A: np.ndarray
    lam: np.ndarray                 # planta, N
    falla: np.ndarray
    o2_eq: np.ndarray
    entrada_analizador: np.ndarray
    estado_final: EstadoLazo


def _secuencia(valor, N: int, nombre: str, dtype=float) -> np.ndarray:
    """Convierte un escalar o un arreglo de largo N en un arreglo de largo N."""
    arreglo = np.asarray(valor, dtype=dtype)
    if arreglo.ndim == 0:
        return np.full(N, arreglo, dtype=dtype)
    if arreglo.shape != (N,):
        raise ValueError(f"La secuencia {nombre} debe tener largo {N}; se recibió forma {arreglo.shape}.")
    return arreglo.copy()


def simular_lazo(
    D,
    p: ParametrosPlanta,
    pc: ParametrosControlador,
    *,
    c=PERTURBACIONES_NEUTRAS.c,
    b_F=PERTURBACIONES_NEUTRAS.b_F,
    b_A=PERTURBACIONES_NEUTRAS.b_A,
    b_M=PERTURBACIONES_NEUTRAS.b_M,
    atascado=PERTURBACIONES_NEUTRAS.atascado,
    eps_F=PERTURBACIONES_NEUTRAS.eps_F,
    eps_A=PERTURBACIONES_NEUTRAS.eps_A,
    eps_M=PERTURBACIONES_NEUTRAS.eps_M,
    estado: EstadoLazo | None = None,
) -> TrayectoriasLazo:
    """Simula el lazo cerrado con la secuencia de demanda `D` de largo N.

    Cada perturbación y cada ruido de medición puede ser un escalar, constante en todo el
    episodio, o un arreglo de largo N. Por omisión vale su valor neutro. Si no se da `estado`, parte del estado inicial
    de la sección 5.2.
    """
    D = np.asarray(D, dtype=float)
    if D.ndim != 1:
        raise ValueError(f"La demanda D debe ser una secuencia de una dimensión; se recibió forma {D.shape}.")
    N = D.shape[0]
    pert = {
        "c": _secuencia(c, N, "c"),
        "b_F": _secuencia(b_F, N, "b_F"),
        "b_A": _secuencia(b_A, N, "b_A"),
        "b_M": _secuencia(b_M, N, "b_M"),
        "atascado": _secuencia(atascado, N, "atascado", dtype=bool),
        "eps_F": _secuencia(eps_F, N, "eps_F"),
        "eps_A": _secuencia(eps_A, N, "eps_A"),
        "eps_M": _secuencia(eps_M, N, "eps_M"),
    }
    estado = estado_inicial_lazo(p, pc) if estado is None else estado

    x = np.empty((N + 1, 5))
    y = np.empty((N, 11))
    falla = np.empty(N, dtype=bool)
    x[0] = (estado.planta.F, estado.planta.A, estado.planta.H, estado.planta.M, estado.controlador.u)
    for k in range(N):
        perturbaciones = Perturbaciones(
            c=float(pert["c"][k]), b_F=float(pert["b_F"][k]), b_A=float(pert["b_A"][k]),
            b_M=float(pert["b_M"][k]), atascado=bool(pert["atascado"][k]),
            eps_F=float(pert["eps_F"][k]), eps_A=float(pert["eps_A"][k]), eps_M=float(pert["eps_M"][k]),
        )
        estado, s = paso_lazo(estado, float(D[k]), perturbaciones, p, pc)
        x[k + 1] = (estado.planta.F, estado.planta.A, estado.planta.H, estado.planta.M, estado.controlador.u)
        m, sc, sp = s
        y[k] = (m.F_med, m.A_med, m.M_med, sc.lam_sp, sc.P_F, sc.P_A, sc.C_F, sc.C_A,
                sp.lam, sp.o2_eq, sp.entrada_analizador)
        falla[k] = sp.falla

    return TrayectoriasLazo(
        t=np.arange(N + 1) * p.dt,
        F=x[:, 0], A=x[:, 1], H=x[:, 2], M=x[:, 3], u=x[:, 4],
        D=D.copy(), **pert,
        F_med=y[:, 0], A_med=y[:, 1], M_med=y[:, 2],
        lam_sp=y[:, 3], P_F=y[:, 4], P_A=y[:, 5], C_F=y[:, 6], C_A=y[:, 7],
        lam=y[:, 8], falla=falla, o2_eq=y[:, 9], entrada_analizador=y[:, 10],
        estado_final=estado,
    )


def escalon(duracion: float, t_escalon: float, antes: float, despues: float, p: ParametrosPlanta) -> np.ndarray:
    """Secuencia de largo N = duracion/dt que vale `antes` hasta t_escalon y `despues` desde ese paso."""
    N = int(round(duracion / p.dt))
    k0 = int(round(t_escalon / p.dt))
    serie = np.full(N, antes, dtype=float)
    serie[k0:] = despues
    return serie


__all__ = [
    "EstadoLazo", "SalidasLazo", "TrayectoriasLazo", "estado_inicial_lazo", "paso_lazo",
    "simular_lazo", "escalon",
]
