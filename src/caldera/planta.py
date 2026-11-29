"""Modelo de la planta (especificación de la planta v1.2, sección 4, y del controlador, sección 3).

La planta es una función pura  paso(estado, consignas, perturbaciones, parametros) -> (nuevo_estado, salidas)
(requisito 7.2 y requisito 6.2 del controlador): no hay estado global, no se modifica el estado
recibido y no hay aleatoriedad (requisito 7.4). El estado es inmutable e incluye la cola del
retardo, por lo que copiarlo es trivial (requisito 7.3). Con PERTURBACIONES_NEUTRAS la planta
es exactamente la de la versión 1.1.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import NamedTuple

from caldera.estequiometria import o2_equilibrio
from caldera.parametros import ParametrosPlanta


@dataclass(frozen=True)
class EstadoPlanta:
    """Estado de la planta en el paso k (sección 4.1)."""

    F: float                  # caudal real de gas, F_k
    A: float                  # caudal real de aire, A_k
    H: float                  # fracción de O2 en el hogar, H_k
    M: float                  # respuesta del analizador, M_k (real, sin sesgo)
    cola: tuple[float, ...]   # últimos n valores de H: (H_{k-n}, ..., H_{k-1}), el más antiguo primero


class Consignas(NamedTuple):
    """Entradas externas del paso k (sección 4.1)."""

    C_F: float  # consigna de gas
    C_A: float  # consigna de aire


class Perturbaciones(NamedTuple):
    """Perturbaciones del paso k (especificación del controlador, sección 3.1)."""

    c: float = 0.0          # c_k, cambio relativo del aire estequiométrico por composición del gas
    b_F: float = 0.0        # b_kF, sesgo relativo del medidor de caudal de gas
    b_A: float = 0.0        # b_kA, sesgo relativo del medidor de caudal de aire
    b_M: float = 0.0        # b_kM, sesgo absoluto del analizador de O2
    atascado: bool = False  # s_k, dámper atascado
    # Ruido de medición (especificación de perturbaciones, sección 4.2). Solo lo usa medir.
    eps_F: float = 0.0      # epsilon_kF, ruido relativo del medidor de caudal de gas
    eps_A: float = 0.0      # epsilon_kA, ruido relativo del medidor de caudal de aire
    eps_M: float = 0.0      # epsilon_kM, ruido absoluto del analizador


PERTURBACIONES_NEUTRAS = Perturbaciones()


class SalidasPaso(NamedTuple):
    """Salidas del paso k (sección 4.1), más dos señales internas para diagnóstico y pruebas."""

    M: float                    # M_k, respuesta del analizador (el controlador recibe M_med)
    lam: float                  # lambda_k, razón de aire real
    falla: bool                 # falla_k = lambda_k < lambda_falla (sección 5.1)
    o2_eq: float                # O2_eq(lambda_k), entrada del bloque del hogar (agregado)
    entrada_analizador: float   # H_{k-n}, entrada del analizador (agregado; pruebas 4 y 5)


class Mediciones(NamedTuple):
    """Lo que los instrumentos reportan al controlador en el paso k (sección 3.3 del controlador)."""

    F_med: float  # caudal de gas medido, (1 + b_kF + eps_kF) F_k
    A_med: float  # caudal de aire medido, (1 + b_kA + eps_kA) A_k
    M_med: float  # fracción de O2 medida por el analizador, M_k + b_kM + eps_kM


def medir(estado: EstadoPlanta, perturbaciones: Perturbaciones, p: ParametrosPlanta) -> Mediciones:
    """Mediciones del paso k a partir del estado actual y de las perturbaciones, sin depender
    de las consignas (sección 3.3 del controlador). Los medidores de caudal son instantáneos.
    `p` no se usa todavía, y se recibe por la firma del requisito 6.2."""
    return Mediciones(
        F_med=(1 + perturbaciones.b_F + perturbaciones.eps_F) * estado.F,
        A_med=(1 + perturbaciones.b_A + perturbaciones.eps_A) * estado.A,
        M_med=estado.M + perturbaciones.b_M + perturbaciones.eps_M,
    )


def estado_inicial(p: ParametrosPlanta) -> EstadoPlanta:
    """Estado estacionario nominal (sección 4.4).

    F_0 = F_nom, A_0 = A_nom, H_0 = M_0 = O2_eq(lambda_nom), y la cola llena con n copias
    de O2_eq(lambda_nom): la caldera venía operando estable desde antes del inicio.
    """
    o2_nom = o2_equilibrio(p.lambda_nom, 0.0, p)
    return EstadoPlanta(F=p.F_nom, A=p.A_nom, H=o2_nom, M=o2_nom, cola=(o2_nom,) * p.n)


def razon_de_aire(F: float, A: float, c: float, p: ParametrosPlanta) -> float:
    """lambda_k = A_k / (R_st (1 + c_k) F_k) (sección 4.2 y sección 3.2 del controlador).

    F_k <= 0 es un error (caso límite 4.5.2). Con c = 0 coincide bit a bit con A_k / (R_st F_k).
    """
    if not F > 0:
        raise ValueError(f"El caudal de gas F = {F} no es positivo: lambda queda indefinida (sección 4.5).")
    return A / (p.R_st * (1 + c) * F)


def _primer_orden(z: float, entrada: float, a: float) -> float:
    """Bloque de primer orden discretizado con retención de orden cero, z_{k+1} = a z_k + (1 - a) entrada_k."""
    return a * z + (1 - a) * entrada


def paso(
    estado: EstadoPlanta,
    consignas: Consignas,
    perturbaciones: Perturbaciones,
    p: ParametrosPlanta,
) -> tuple[EstadoPlanta, SalidasPaso]:
    """Avanza la planta un paso de dt, siguiendo el orden exacto de la sección 4.3."""
    C_F, C_A = consignas
    # Caso límite 4.5.1 (la comparación negada también rechaza NaN).
    if not C_F >= 0:
        raise ValueError(f"Consigna de gas negativa o inválida: C_F = {C_F} (sección 4.5).")
    if not C_A >= 0:
        raise ValueError(f"Consigna de aire negativa o inválida: C_A = {C_A} (sección 4.5).")
    if len(estado.cola) != p.n:
        raise ValueError(f"La cola tiene {len(estado.cola)} valores y el retardo exige n = {p.n}.")
    c = perturbaciones.c
    # Con 1 + c_k <= 0 el aire estequiométrico real no sería positivo y lambda quedaría indefinida.
    if not (math.isfinite(c) and 1 + c > 0):
        raise ValueError(f"Cambio de composición inválido: c = {c}, se exige 1 + c > 0 y finito.")

    # 1. lambda_k, O2_eq(lambda_k, c_k) y falla_k con el estado actual.
    lam = razon_de_aire(estado.F, estado.A, c, p)
    o2_eq = o2_equilibrio(lam, c, p)
    falla = lam < p.lambda_falla

    # 2. Valor más antiguo de la cola: H_{k-n}. Con n = 0 no hay retardo y es H_k.
    entrada_analizador = estado.cola[0] if p.n > 0 else estado.H

    # 3. Ecuaciones de la sección 4.2.
    F_sig = _primer_orden(estado.F, C_F, p.a_F)
    # Con el dámper atascado, s_k, el caudal de aire no cambia en este paso (sección 3.2 del controlador).
    A_sig = estado.A if perturbaciones.atascado else _primer_orden(estado.A, C_A, p.a_A)
    H_sig = _primer_orden(estado.H, o2_eq, p.a_H)
    M_sig = _primer_orden(estado.M, entrada_analizador, p.a_M)

    # 4. Agregar H_k a la cola y descartar el más antiguo (la cola conserva n valores).
    cola_sig = estado.cola[1:] + (estado.H,) if p.n > 0 else ()

    # 5. Nuevo estado y salidas del paso k.
    nuevo = EstadoPlanta(F=F_sig, A=A_sig, H=H_sig, M=M_sig, cola=cola_sig)
    salidas = SalidasPaso(M=estado.M, lam=lam, falla=falla, o2_eq=o2_eq, entrada_analizador=entrada_analizador)
    return nuevo, salidas


__all__ = [
    "EstadoPlanta", "Consignas", "Perturbaciones", "PERTURBACIONES_NEUTRAS", "SalidasPaso",
    "Mediciones", "medir", "estado_inicial", "razon_de_aire", "paso",
]
