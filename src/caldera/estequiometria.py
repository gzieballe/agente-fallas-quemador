"""Fracción de O2 de equilibrio en base húmeda (especificación, sección 4.2).

Del balance  C_x H_y + nu_O2 lambda (O2 + 3,76 N2) -> x CO2 + y/2 H2O + nu_O2 (lambda - 1) O2 + 3,76 nu_O2 lambda N2,
con gases húmedos totales R_st lambda + delta, se obtiene

    O2_eq(lambda) = nu_O2 (lambda - 1) / (R_st lambda + delta)   si lambda >= 1
    O2_eq(lambda) = 0                                             si lambda < 1

Para metano (nu_O2 = 2, delta = 1, R_st = 9,52) es exactamente la fórmula de la sección 4.2.
"""

from __future__ import annotations

from caldera.parametros import ParametrosPlanta


def o2_equilibrio(lam: float, p: ParametrosPlanta) -> float:
    """Fracción molar de O2 en base húmeda tras combustión completa con razón de aire `lam`."""
    if lam < 1:
        # Combustión incompleta: no sobra oxígeno (sección 4.2).
        return 0.0
    return p.nu_o2 * (lam - 1) / (p.R_st * lam + p.delta_gases)
