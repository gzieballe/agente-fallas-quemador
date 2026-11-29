"""Simulación en lazo abierto de una secuencia completa de consignas (requisito 7.5), con perturbaciones neutras."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from caldera.parametros import ParametrosPlanta
from caldera.planta import PERTURBACIONES_NEUTRAS, Consignas, EstadoPlanta, estado_inicial, paso


@dataclass(frozen=True)
class Trayectorias:
    """Resultado de simular N pasos.

    Las variables de estado tienen N + 1 muestras (k = 0..N); las salidas del paso
    tienen N muestras (k = 0..N-1), igual que las consignas.
    """

    t: np.ndarray                   # t_k = k dt, k = 0..N
    F: np.ndarray                   # estado, N + 1
    A: np.ndarray
    H: np.ndarray
    M: np.ndarray
    C_F: np.ndarray                 # consignas aplicadas, N
    C_A: np.ndarray
    lam: np.ndarray                 # salidas del paso, N
    falla: np.ndarray
    o2_eq: np.ndarray
    entrada_analizador: np.ndarray
    estado_final: EstadoPlanta


def simular(
    consignas: np.ndarray,
    p: ParametrosPlanta,
    estado: EstadoPlanta | None = None,
) -> Trayectorias:
    """Simula la planta con la secuencia `consignas` de forma (N, 2): columnas C_F y C_A.

    Si no se da `estado`, parte del estado estacionario nominal (sección 4.4).
    """
    consignas = np.asarray(consignas, dtype=float)
    if consignas.ndim != 2 or consignas.shape[1] != 2:
        raise ValueError(f"Las consignas deben tener forma (N, 2); se recibió {consignas.shape}.")
    estado = estado_inicial(p) if estado is None else estado
    N = consignas.shape[0]

    x = np.empty((N + 1, 4))
    y = np.empty((N, 3))
    falla = np.empty(N, dtype=bool)
    x[0] = (estado.F, estado.A, estado.H, estado.M)
    for k in range(N):
        estado, s = paso(estado, Consignas(consignas[k, 0], consignas[k, 1]), PERTURBACIONES_NEUTRAS, p)
        x[k + 1] = (estado.F, estado.A, estado.H, estado.M)
        y[k] = (s.lam, s.o2_eq, s.entrada_analizador)
        falla[k] = s.falla

    return Trayectorias(
        t=np.arange(N + 1) * p.dt,
        F=x[:, 0], A=x[:, 1], H=x[:, 2], M=x[:, 3],
        C_F=consignas[:, 0].copy(), C_A=consignas[:, 1].copy(),
        lam=y[:, 0], falla=falla, o2_eq=y[:, 1], entrada_analizador=y[:, 2],
        estado_final=estado,
    )


def consignas_constantes(C_F: float, C_A: float, duracion: float, p: ParametrosPlanta) -> np.ndarray:
    """Secuencia (N, 2) de consignas constantes durante `duracion` segundos."""
    N = int(round(duracion / p.dt))
    return np.tile([C_F, C_A], (N, 1)).astype(float)
