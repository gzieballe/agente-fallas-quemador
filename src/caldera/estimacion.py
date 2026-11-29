"""Estimación de estado del agente (especificacion_estimacion.md v1.0).

Filtro de histograma por cadenas (Thrun, Burgard y Fox, 2005, cap. 4). La planta se separa en
tres cadenas independientes (sección 3): gas (tau_F), aire (tau_A) y oxígeno (tau_H, theta,
tau_M). Para cada cadena se mantiene una creencia sobre una grilla fija de sus parámetros, con
los pesos en logaritmo.

El estimador recibe solo lo que permite la tabla 5.4 de la especificación de perturbaciones,
más las acciones propias del agente (requisito 7.2). Nunca recibe un Escenario ni sus semillas:
la creencia la guarda quien llama, una por escenario, y la reinicia al cambiar de escenario
(sección 4.5). La estructura del modelo (estequiometría, equilibrio nominal, dt) sale de la
planta nominal del TOML, que el agente conoce (supuesto 1).
"""

from __future__ import annotations

import math
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from caldera.ambiente import ParametrosAmbiente
from caldera.parametros import RUTA_CONFIG_POR_DEFECTO


def _solo_lectura(x, dtype=float) -> np.ndarray:
    x = np.array(x, dtype=dtype)
    x.flags.writeable = False
    return x


# ---------------------------------------------------------------- parámetros y grillas
@dataclass(frozen=True)
class ParametrosEstimacion:
    """Tamaños de las grillas (sección 4.1) y grillas derivadas. Los rangos son los del ambiente."""

    puntos_tau_F: int
    puntos_tau_A: int
    puntos_theta: int
    puntos_tau_H: int
    puntos_tau_M: int
    amb: ParametrosAmbiente = field(repr=False)

    # --- Derivados ---
    dt: float = field(init=False)
    tau_F: np.ndarray = field(init=False, repr=False)      # grilla de la cadena del gas
    tau_A: np.ndarray = field(init=False, repr=False)      # grilla de la cadena del aire
    tau_H: np.ndarray = field(init=False, repr=False)      # grillas de la cadena del oxígeno
    n: np.ndarray = field(init=False, repr=False)          # pasos de retardo de la grilla de theta
    theta: np.ndarray = field(init=False, repr=False)      # n dt
    tau_M: np.ndarray = field(init=False, repr=False)
    # Producto de las grillas del oxígeno, aplanado: índice en tau_H, theta y tau_M de cada punto.
    iH: np.ndarray = field(init=False, repr=False)
    iT: np.ndarray = field(init=False, repr=False)
    iM: np.ndarray = field(init=False, repr=False)
    n_max: int = field(init=False)                         # largo de la historia de H

    def __post_init__(self) -> None:
        for nombre in ("puntos_tau_F", "puntos_tau_A", "puntos_theta", "puntos_tau_H", "puntos_tau_M"):
            if not getattr(self, nombre) >= 2:
                raise ValueError(f"{nombre} debe ser al menos 2 (vale {getattr(self, nombre)}).")
        r, dt = self.amb.rangos, self.amb.dt
        lineal = {nombre: np.linspace(*r[nombre], getattr(self, f"puntos_{nombre}"))
                  for nombre in ("tau_F", "tau_A", "tau_H", "tau_M")}
        # theta: espaciado logarítmico, redondeado a pasos enteros de dt y sin repetidos.
        bajo, alto = r["theta"]
        n = np.unique(np.rint(np.geomspace(bajo, alto, self.puntos_theta) / dt).astype(int))
        iH, iT, iM = np.meshgrid(np.arange(self.puntos_tau_H), np.arange(len(n)),
                                 np.arange(self.puntos_tau_M), indexing="ij")
        derivados = {
            "dt": dt,
            **{nombre: _solo_lectura(v) for nombre, v in lineal.items()},
            "n": _solo_lectura(n, int),
            "theta": _solo_lectura(n * dt),
            "iH": _solo_lectura(iH.ravel(), int),
            "iT": _solo_lectura(iT.ravel(), int),
            "iM": _solo_lectura(iM.ravel(), int),
            "n_max": int(round(alto / dt)),
        }
        for nombre, valor in derivados.items():
            object.__setattr__(self, nombre, valor)

    @property
    def puntos_oxigeno(self) -> int:
        return len(self.iH)


def cargar_parametros_estimacion(amb: ParametrosAmbiente, ruta: str | Path | None = None) -> ParametrosEstimacion:
    """Lee [estimacion] del TOML (requisito 7.4)."""
    ruta = Path(ruta) if ruta is not None else RUTA_CONFIG_POR_DEFECTO
    with open(ruta, "rb") as archivo:
        e = tomllib.load(archivo)["estimacion"]
    return ParametrosEstimacion(
        puntos_tau_F=int(e["puntos_tau_F"]), puntos_tau_A=int(e["puntos_tau_A"]),
        puntos_theta=int(e["puntos_theta"]), puntos_tau_H=int(e["puntos_tau_H"]),
        puntos_tau_M=int(e["puntos_tau_M"]), amb=amb,
    )


# ---------------------------------------------------------------- creencia
@dataclass(frozen=True, eq=False)
class Creencia:
    """Creencia de las tres cadenas: log-pesos normalizados y estado simulado de cada punto en el
    paso k del episodio. Inmutable y copiable (requisito 7.3); sus arreglos son de solo lectura.

    Los pesos persisten entre episodios de un mismo escenario; el estado vuelve al equilibrio
    nominal al iniciar cada episodio (sección 4.5)."""

    logw_F: np.ndarray        # puntos_tau_F
    logw_A: np.ndarray        # puntos_tau_A
    logw_O: np.ndarray        # puntos del producto del oxígeno
    F: np.ndarray             # F_k de cada punto de la grilla del gas
    A: np.ndarray             # A_k de cada punto de la grilla del aire
    H: np.ndarray             # H_k de cada valor de tau_H
    historia_H: np.ndarray    # (puntos_tau_H, n_max): H_{k-n_max}, ..., H_{k-1}, el más antiguo primero
    M: np.ndarray             # M_k de cada punto del producto del oxígeno
    k: int = 0                # paso del episodio al que corresponde el estado

    def __post_init__(self) -> None:
        for nombre in ("logw_F", "logw_A", "logw_O", "F", "A", "H", "historia_H", "M"):
            object.__setattr__(self, nombre, _solo_lectura(getattr(self, nombre)))

    @property
    def pesos(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Pesos w de cada cadena, que suman uno."""
        return np.exp(self.logw_F), np.exp(self.logw_A), np.exp(self.logw_O)


def _estado_nominal(pe: ParametrosEstimacion) -> dict[str, np.ndarray]:
    """Equilibrio nominal (sección 4.3): no depende de los parámetros, y la cola está llena."""
    from caldera.planta import estado_inicial

    e0 = estado_inicial(pe.amb.controlador.planta_nominal)
    return {
        "F": np.full(pe.puntos_tau_F, e0.F),
        "A": np.full(pe.puntos_tau_A, e0.A),
        "H": np.full(pe.puntos_tau_H, e0.H),
        "historia_H": np.full((pe.puntos_tau_H, pe.n_max), e0.H),
        "M": np.full(pe.puntos_oxigeno, e0.M),
    }


def creencia_inicial(pe: ParametrosEstimacion) -> Creencia:
    """Pesos iguales en cada cadena (sección 4.2) y estado de equilibrio nominal (sección 4.3)."""
    uniforme = {
        "logw_F": np.full(pe.puntos_tau_F, -math.log(pe.puntos_tau_F)),
        "logw_A": np.full(pe.puntos_tau_A, -math.log(pe.puntos_tau_A)),
        "logw_O": np.full(pe.puntos_oxigeno, -math.log(pe.puntos_oxigeno)),
    }
    return Creencia(**uniforme, **_estado_nominal(pe), k=0)


def nuevo_episodio(creencia: Creencia, pe: ParametrosEstimacion) -> Creencia:
    """Conserva los pesos y devuelve el estado de cada punto al equilibrio nominal (sección 4.5)."""
    return Creencia(logw_F=creencia.logw_F, logw_A=creencia.logw_A, logw_O=creencia.logw_O,
                    **_estado_nominal(pe), k=0)
