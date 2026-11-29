"""Fracción de O2 de equilibrio en base húmeda (especificación, sección 4.2).

Del balance  C_x H_y + nu_O2 lambda (O2 + 3,76 N2) -> x CO2 + y/2 H2O + nu_O2 (lambda - 1) O2 + 3,76 nu_O2 lambda N2,
con gases húmedos totales R_st lambda + delta, se obtiene

    O2_eq(lambda) = nu_O2 (lambda - 1) / (R_st lambda + delta)   si lambda >= 1
    O2_eq(lambda) = 0                                             si lambda < 1

Para metano (nu_O2 = 2, delta = 1, R_st = 9,52) es exactamente la fórmula de la sección 4.2.

Con cambio de composición c_k (especificación del controlador, sección 3.2), el aire
estequiométrico y el O2 sobrante se escalan con (1 + c_k) y delta se mantiene constante,

    O2_eq(lambda, c) = nu_O2 (1 + c) (lambda - 1) / (R_st (1 + c) lambda + delta)   si lambda >= 1

Con c = 0 el resultado es idéntico, bit a bit, al de la versión 1.1.
"""

from __future__ import annotations

from caldera.parametros import ParametrosPlanta


def o2_equilibrio(lam: float, c: float, p: ParametrosPlanta) -> float:
    """Fracción molar de O2 en base húmeda tras combustión completa con razón de aire `lam`
    y cambio de composición `c` (sin valor por defecto, para que toda llamada lo declare)."""
    if lam < 1:
        # Combustión incompleta: no sobra oxígeno (sección 4.2).
        return 0.0
    return p.nu_o2 * (1 + c) * (lam - 1) / (p.R_st * (1 + c) * lam + p.delta_gases)
