"""Carga de parámetros desde config/planta.toml y cálculo de las magnitudes derivadas.

Referencias de la especificación:
- Sección 2: coeficientes de bloque a = exp(-dt / tau).
- Sección 3.1: valores de referencia y magnitudes derivadas (R_st, A_nom).
- Sección 3.2: reglas (todo valor en el TOML; rangos separados; redondeo del retardo).
- Sección 4.2: balance de la reacción, del que salen nu_O2 y el término constante de los gases húmedos.
"""

from __future__ import annotations

import math
import tomllib
import warnings
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any

RUTA_CONFIG_POR_DEFECTO = Path(__file__).resolve().parents[2] / "config" / "planta.toml"


class AdvertenciaRetardo(UserWarning):
    """Se emite cuando theta no es múltiplo de dt y se redondea (regla 3.2.4)."""


def pasos_de_retardo(theta: float, dt: float) -> tuple[int, float, bool]:
    """Número de pasos del retardo, n = theta / dt (regla 3.2.4).

    El cociente se calcula con aritmética decimal exacta sobre la representación
    decimal de los valores del TOML, para no depender de errores de punto flotante
    (en binario, 6.05 / 0.1 = 60.4999...). Los empates se redondean hacia arriba
    (decisión aprobada antes de implementar).

    Devuelve (n, theta_efectivo, se_redondeo).
    """
    cociente = Decimal(repr(float(theta))) / Decimal(repr(float(dt)))
    n = int(cociente.to_integral_value(rounding=ROUND_HALF_UP))
    se_redondeo = Decimal(n) != cociente
    theta_efectivo = float(Decimal(n) * Decimal(repr(float(dt))))
    return n, theta_efectivo, se_redondeo


@dataclass(frozen=True)
class ParametrosPlanta:
    """Parámetros de la planta. Los campos leídos del TOML se dan al construirla;
    los derivados se calculan en __post_init__, de modo que dataclasses.replace()
    los vuelve a calcular de forma coherente."""

    # --- Leídos del TOML (tabla 3.1) ---
    atomos_carbono: float
    atomos_hidrogeno: float
    n2_por_o2: float
    lambda_nom: float
    lambda_falla: float
    F_nom: float
    tau_F: float
    tau_A: float
    tau_H: float
    tau_M: float
    theta: float
    dt: float
    rangos: dict[str, tuple[float, float]] = field(default_factory=dict, compare=False, repr=False)

    # --- Derivados ---
    nu_o2: float = field(init=False)          # mol O2 por mol de combustible (sección 4.2): x + y/4
    delta_gases: float = field(init=False)    # término constante de los gases húmedos: x + y/2 - nu_o2
    R_st: float = field(init=False)           # aire estequiométrico (tabla 3.1): nu_o2 (1 + N2/O2)
    A_nom: float = field(init=False)          # caudal nominal de aire (tabla 3.1): lambda_nom R_st F_nom
    a_F: float = field(init=False)            # sección 2: exp(-dt / tau)
    a_A: float = field(init=False)
    a_H: float = field(init=False)
    a_M: float = field(init=False)
    n: int = field(init=False)                # pasos de retardo (regla 3.2.4)
    theta_efectivo: float = field(init=False)  # theta usado tras el redondeo (regla 3.2.4)

    def __post_init__(self) -> None:
        for nombre in ("tau_F", "tau_A", "tau_H", "tau_M", "dt", "F_nom", "lambda_nom", "n2_por_o2"):
            if not getattr(self, nombre) > 0:
                raise ValueError(f"El parámetro {nombre} debe ser positivo (vale {getattr(self, nombre)}).")
        if self.theta < 0:
            raise ValueError(f"El retardo theta no puede ser negativo (vale {self.theta}).")
        if self.atomos_carbono < 0 or self.atomos_hidrogeno < 0 or self.atomos_carbono + self.atomos_hidrogeno <= 0:
            raise ValueError("La composición del combustible no es válida.")

        x, y = self.atomos_carbono, self.atomos_hidrogeno
        # C_x H_y + nu_O2 lambda (O2 + 3,76 N2) -> x CO2 + y/2 H2O + nu_O2 (lambda - 1) O2 + 3,76 nu_O2 lambda N2
        nu_o2 = x + y / 4
        R_st = nu_o2 * (1 + self.n2_por_o2)
        derivados: dict[str, Any] = {
            "nu_o2": nu_o2,
            # gases húmedos = x + y/2 + nu_O2 (lambda - 1) + 3,76 nu_O2 lambda = R_st lambda + (x + y/2 - nu_O2)
            "delta_gases": x + y / 2 - nu_o2,
            "R_st": R_st,
            "A_nom": self.lambda_nom * R_st * self.F_nom,
            "a_F": math.exp(-self.dt / self.tau_F),
            "a_A": math.exp(-self.dt / self.tau_A),
            "a_H": math.exp(-self.dt / self.tau_H),
            "a_M": math.exp(-self.dt / self.tau_M),
        }
        n, theta_efectivo, se_redondeo = pasos_de_retardo(self.theta, self.dt)
        if se_redondeo:
            warnings.warn(
                f"theta = {self.theta} s no es múltiplo de dt = {self.dt} s; se usan n = {n} pasos "
                f"(theta efectivo = {theta_efectivo} s).",
                AdvertenciaRetardo,
                stacklevel=3,
            )
        derivados["n"] = n
        derivados["theta_efectivo"] = theta_efectivo
        for nombre, valor in derivados.items():
            object.__setattr__(self, nombre, valor)


def cargar_parametros(ruta: str | Path | None = None, **cambios: float) -> ParametrosPlanta:
    """Lee el TOML y construye los parámetros.

    `cambios` permite sobrescribir valores leídos (por ejemplo dt=0.01 en la prueba 6)
    sin escribir números en el código del modelo.
    """
    ruta = Path(ruta) if ruta is not None else RUTA_CONFIG_POR_DEFECTO
    with open(ruta, "rb") as archivo:
        datos = tomllib.load(archivo)

    valores = {
        "atomos_carbono": datos["combustible"]["atomos_carbono"],
        "atomos_hidrogeno": datos["combustible"]["atomos_hidrogeno"],
        "n2_por_o2": datos["aire"]["n2_por_o2"],
        "lambda_nom": datos["operacion"]["lambda_nom"],
        "lambda_falla": datos["operacion"]["lambda_falla"],
        "F_nom": datos["operacion"]["F_nom"],
        "tau_F": datos["dinamica"]["tau_F"],
        "tau_A": datos["dinamica"]["tau_A"],
        "tau_H": datos["dinamica"]["tau_H"],
        "tau_M": datos["dinamica"]["tau_M"],
        "theta": datos["dinamica"]["theta"],
        "dt": datos["simulacion"]["dt"],
    }
    desconocidos = set(cambios) - set(valores)
    if desconocidos:
        raise KeyError(f"Parámetros desconocidos: {sorted(desconocidos)}")
    valores.update(cambios)
    valores = {clave: float(valor) for clave, valor in valores.items()}
    rangos = {clave: (float(lim[0]), float(lim[1])) for clave, lim in datos.get("rangos", {}).items()}
    return ParametrosPlanta(**valores, rangos=rangos)
