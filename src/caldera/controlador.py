"""Controlador de combustión en cascada con límites cruzados (especificacion_controlador.md v1.0, sección 4).

Los parámetros se leen de la sección [controlador] de config/planta.toml. Las magnitudes
derivadas (R_st supuesto, O2_sp, D_min, D_max, k_O2, theta_ef_O2 y K_I) se calculan una
sola vez a partir de la planta nominal del TOML (sección 4.5): si en etapas posteriores la
planta de un escenario cambia, el controlador no se vuelve a sintonizar.
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import NamedTuple

from caldera.estequiometria import balance, fraccion_o2
from caldera.parametros import RUTA_CONFIG_POR_DEFECTO, ParametrosPlanta, cargar_parametros
from caldera.planta import Mediciones


@dataclass(frozen=True)
class ParametrosControlador:
    """Parámetros del controlador. Los campos leídos se dan al construirlo; los derivados se
    calculan en __post_init__, de modo que dataclasses.replace() los recalcula."""

    # --- Leídos de [controlador] ---
    atomos_carbono_sup: float       # x supuesto
    atomos_hidrogeno_sup: float     # y supuesto
    L: float                        # limitador de la corrección
    tau_c: float                    # constante de diseño de la corrección [s]
    fraccion_carga_nominal: float   # fracción de la capacidad máxima en D = 1
    fraccion_carga_minima: float    # fracción de la capacidad máxima en D_min
    # --- Planta nominal con la que se sintoniza (lambda_nom, N2/O2, dt y dinámica) ---
    planta_nominal: ParametrosPlanta = field(repr=False)

    # --- Derivados ---
    lambda_nom: float = field(init=False)   # de [operacion], sección 4.5
    dt: float = field(init=False)           # mismo paso que la planta, sección 5.1
    nu_o2_sup: float = field(init=False)
    delta_gases_sup: float = field(init=False)
    R_st_sup: float = field(init=False)     # aire estequiométrico supuesto, sección 4.2
    o2_sp: float = field(init=False)        # consigna de O2, O2_eq(lambda_nom) con la composición supuesta
    D_min: float = field(init=False)        # sección 4.1
    D_max: float = field(init=False)
    k_o2: float = field(init=False)         # sección 4.5
    theta_ef_o2: float = field(init=False)
    K_I: float = field(init=False)

    def __post_init__(self) -> None:
        pn = self.planta_nominal
        for nombre in ("L", "tau_c"):
            if not getattr(self, nombre) > 0:
                raise ValueError(f"El parámetro {nombre} debe ser positivo (vale {getattr(self, nombre)}).")
        if not 0 < self.fraccion_carga_minima < self.fraccion_carga_nominal <= 1:
            raise ValueError(
                "Se exige 0 < fraccion_carga_minima < fraccion_carga_nominal <= 1 "
                f"(valen {self.fraccion_carga_minima} y {self.fraccion_carga_nominal})."
            )
        # Piso de la protección (sección 4.4): la razón deseada nunca baja de lambda_nom (1 - L).
        if not pn.lambda_nom * (1 - self.L) > 1:
            raise ValueError(
                f"lambda_nom (1 - L) = {pn.lambda_nom * (1 - self.L)} no es mayor que uno: "
                "el limitador permitiría pedir una mezcla rica (sección 4.4)."
            )

        b = balance(self.atomos_carbono_sup, self.atomos_hidrogeno_sup, pn.n2_por_o2)
        # Sección 4.5. k_O2 es la derivada de O2_eq respecto de u en el punto nominal de la planta.
        k_o2 = pn.lambda_nom * pn.nu_o2 * (pn.R_st + pn.delta_gases) / (pn.R_st * pn.lambda_nom + pn.delta_gases) ** 2
        theta_ef_o2 = pn.tau_A + pn.tau_H + pn.theta_efectivo + pn.tau_M
        derivados = {
            "lambda_nom": pn.lambda_nom,
            "dt": pn.dt,
            "nu_o2_sup": b.nu_o2,
            "delta_gases_sup": b.delta_gases,
            "R_st_sup": b.R_st,
            "o2_sp": fraccion_o2(pn.lambda_nom, 0.0, b.nu_o2, b.R_st, b.delta_gases),
            "D_min": self.fraccion_carga_minima / self.fraccion_carga_nominal,
            "D_max": 1 / self.fraccion_carga_nominal,
            "k_o2": k_o2,
            "theta_ef_o2": theta_ef_o2,
            "K_I": 1 / (k_o2 * (self.tau_c + theta_ef_o2)),
        }
        for nombre, valor in derivados.items():
            object.__setattr__(self, nombre, valor)


CLAVES_CONTROLADOR = (
    "atomos_carbono_sup", "atomos_hidrogeno_sup", "L", "tau_c",
    "fraccion_carga_nominal", "fraccion_carga_minima",
)


def cargar_parametros_controlador(
    ruta: str | Path | None = None,
    planta_nominal: ParametrosPlanta | None = None,
    **cambios: float,
) -> ParametrosControlador:
    """Lee [controlador] del TOML. Si no se da `planta_nominal`, se carga del mismo TOML.

    `cambios` sobrescribe valores de [controlador], igual que en cargar_parametros.
    """
    ruta = Path(ruta) if ruta is not None else RUTA_CONFIG_POR_DEFECTO
    with open(ruta, "rb") as archivo:
        datos = tomllib.load(archivo)["controlador"]
    valores = {clave: datos[clave] for clave in CLAVES_CONTROLADOR}
    desconocidos = set(cambios) - set(valores)
    if desconocidos:
        raise KeyError(f"Parámetros del controlador desconocidos: {sorted(desconocidos)}")
    valores.update(cambios)
    valores = {clave: float(valor) for clave, valor in valores.items()}
    if planta_nominal is None:
        planta_nominal = cargar_parametros(ruta)
    return ParametrosControlador(**valores, planta_nominal=planta_nominal)


@dataclass(frozen=True)
class EstadoControlador:
    """Estado del controlador: el factor de corrección u_k (sección 4.4)."""

    u: float


class SalidasControlador(NamedTuple):
    """Magnitudes que calcula el controlador en el paso k (secciones 4.2 y 4.3)."""

    lam_sp: float  # razón de aire deseada, lambda_sp,k
    P_F: float     # pedido de gas antes de los selectores
    P_A: float     # pedido de aire antes de los selectores
    C_F: float     # consigna de gas, salida del selector de mínimo
    C_A: float     # consigna de aire, salida del selector de máximo


def estado_inicial_controlador(pc: ParametrosControlador) -> EstadoControlador:
    """u_0 = 0, planta en el punto nominal (sección 5.2). `pc` se recibe por simetría con la planta."""
    return EstadoControlador(u=0.0)


def paso_controlador(
    estado: EstadoControlador,
    mediciones: Mediciones,
    D: float,
    pc: ParametrosControlador,
) -> tuple[EstadoControlador, SalidasControlador]:
    """Avanza el controlador un paso: razón deseada, pedidos, selectores y corrección integral.

    Función pura (requisito 6.1). Con D_k fuera de [D_min, D_max] lanza un error (sección 4.1).
    """
    if not pc.D_min <= D <= pc.D_max:
        raise ValueError(f"Demanda de fuego D = {D} fuera del rango [{pc.D_min}, {pc.D_max}] (sección 4.1).")

    # Sección 4.2. Razón deseada y pedidos.
    lam_sp = pc.lambda_nom * (1 + estado.u)
    P_F = D
    P_A = D * pc.R_st_sup * lam_sp

    # Sección 4.3. Selectores de límites cruzados sobre los caudales medidos.
    C_F = min(P_F, mediciones.A_med / (pc.R_st_sup * lam_sp))
    C_A = max(P_A, mediciones.F_med * pc.R_st_sup * lam_sp)

    # Sección 4.4. Corrección solo integral, recortada a [-L, L] en la misma operación (antienrollamiento).
    u_sig = estado.u - pc.K_I * pc.dt * (mediciones.M_med - pc.o2_sp)
    u_sig = min(max(u_sig, -pc.L), pc.L)

    return EstadoControlador(u=u_sig), SalidasControlador(lam_sp=lam_sp, P_F=P_F, P_A=P_A, C_F=C_F, C_A=C_A)
