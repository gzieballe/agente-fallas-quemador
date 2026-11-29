"""Estequiometría y fracción de O2 de equilibrio en base húmeda (especificación, sección 4.2).

Del balance  C_x H_y + nu_O2 lambda (O2 + 3,76 N2) -> x CO2 + y/2 H2O + nu_O2 (lambda - 1) O2 + 3,76 nu_O2 lambda N2,
con gases húmedos totales R_st lambda + delta, se obtiene

    O2_eq(lambda) = nu_O2 (lambda - 1) / (R_st lambda + delta)   si lambda >= 1
    O2_eq(lambda) = 0                                             si lambda < 1

Para metano (nu_O2 = 2, delta = 1, R_st = 9,52) es exactamente la fórmula de la sección 4.2.

Con cambio de composición c_k (especificación del controlador, sección 3.2), el aire
estequiométrico y el O2 sobrante se escalan con (1 + c_k) y delta se mantiene constante,

    O2_eq(lambda, c) = nu_O2 (1 + c) (lambda - 1) / (R_st (1 + c) lambda + delta)   si lambda >= 1

Con c = 0 el resultado es idéntico, bit a bit, al de la versión 1.1.

El balance y la fórmula se usan tanto para la planta (composición real) como para el
controlador (composición supuesta, sección 4.2 del controlador).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from caldera.parametros import ParametrosPlanta


class Balance(NamedTuple):
    """Magnitudes estequiométricas de un combustible C_x H_y quemado con aire."""

    nu_o2: float        # mol de O2 por mol de combustible, x + y/4
    R_st: float         # aire estequiométrico, nu_o2 (1 + N2/O2)
    delta_gases: float  # término constante de los gases húmedos, x + y/2 - nu_o2


def balance(atomos_carbono: float, atomos_hidrogeno: float, n2_por_o2: float) -> Balance:
    """Balance de la reacción de la sección 4.2 para C_x H_y con aire de N2/O2 = n2_por_o2."""
    x, y = atomos_carbono, atomos_hidrogeno
    nu_o2 = x + y / 4
    # gases húmedos = x + y/2 + nu_O2 (lambda - 1) + 3,76 nu_O2 lambda = R_st lambda + (x + y/2 - nu_O2)
    return Balance(nu_o2=nu_o2, R_st=nu_o2 * (1 + n2_por_o2), delta_gases=x + y / 2 - nu_o2)


def fraccion_o2(lam: float, c: float, nu_o2: float, R_st: float, delta_gases: float) -> float:
    """O2_eq(lambda, c) para un balance dado."""
    if lam < 1:
        # Combustión incompleta: no sobra oxígeno (sección 4.2).
        return 0.0
    return nu_o2 * (1 + c) * (lam - 1) / (R_st * (1 + c) * lam + delta_gases)


def o2_equilibrio(lam: float, c: float, p: ParametrosPlanta) -> float:
    """Fracción molar de O2 en base húmeda tras combustión completa con razón de aire `lam`
    y cambio de composición `c` (sin valor por defecto, para que toda llamada lo declare)."""
    return fraccion_o2(lam, c, p.nu_o2, p.R_st, p.delta_gases)
