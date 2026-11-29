"""Parámetros del ambiente (especificacion_perturbaciones.md v1.0).

El ambiente es uno solo (sección 2): menú de perturbaciones con sus límites, ruido de medición,
fluctuación exógena de la carga, tiempos del episodio y reglas de los escenarios. Todos los
valores se leen del TOML (requisito 8.4); aquí solo se calculan los derivados. Este módulo no
genera números aleatorios (requisito 8.1); eso lo hace caldera.escenarios.
"""

from __future__ import annotations

import math
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from caldera.controlador import ParametrosControlador, cargar_parametros_controlador
from caldera.parametros import RUTA_CONFIG_POR_DEFECTO, ParametrosPlanta, cargar_parametros


def _pasos_enteros(duracion: float, paso: float, nombre: str) -> int:
    """duracion / paso, exigiendo que sea entero (con tolerancia de punto flotante)."""
    cociente = duracion / paso
    n = int(round(cociente))
    if n <= 0 or abs(cociente - n) > 1e-9:
        raise ValueError(f"{nombre}: {duracion} no es un múltiplo positivo de {paso}.")
    return n


@dataclass(frozen=True)
class ParametrosAmbiente:
    """Parámetros del ambiente. Los derivados se calculan en __post_init__."""

    # --- [menu], secciones 3 y 5.2 ---
    c_max: float
    paso_c: float
    separacion_escalones_c: float       # s
    b_F_max: float
    b_A_max: float
    b_M_max: float
    niveles_sesgo: tuple[float, ...]    # fracciones del máximo
    pendiente_carga: float              # fracción de la capacidad por minuto
    # --- [ruido], sección 4.2 ---
    sigma_F: float
    sigma_A: float
    sigma_M: float
    # --- [fluctuacion], sección 4.3 ---
    coef_s: float
    coef_0: float
    polo: float
    # --- [episodio], sección 5.1 ---
    T_ep: float
    dt_decision: float
    # --- [escenarios], sección 6 ---
    semilla_maestra: int
    N_esc: int
    fraccion_desarrollo: float
    rangos: dict[str, tuple[float, float]] = field(compare=False)   # parámetros ocultos, sección 4.1
    log_uniformes: tuple[str, ...] = ()
    # --- [clasificacion], sección 7.3 ---
    metodo_clasificacion: str = "eliminacion"
    # --- Planta nominal y controlador (dt, fracción de carga nominal, D_min y D_max) ---
    controlador: ParametrosControlador = field(default=None, repr=False)

    # --- Derivados ---
    dt: float = field(init=False)
    D_min: float = field(init=False)
    D_max: float = field(init=False)
    r_D_max: float = field(init=False)              # 1/s, sección 3.5
    paso_D: float = field(init=False)               # r_D_max dt, cambio máximo de D_ag por paso
    residuo: float = field(init=False)              # numerador del término de primer orden
    tau_D: float = field(init=False)                # s, sección 4.3
    sigma_D_pellegrinetti: float = field(init=False)  # en la escala de 0 a 1 de Pellegrinetti
    sigma_D: float = field(init=False)              # en unidades de D
    a_D: float = field(init=False)
    N_pasos: int = field(init=False)                # pasos del episodio
    pasos_por_decision: int = field(init=False)
    N_decisiones: int = field(init=False)
    decisiones_entre_escalones_c: int = field(init=False)
    niveles_c_max: int = field(init=False)          # máximo número de escalones de c en un sentido
    N_desarrollo: int = field(init=False)

    def __post_init__(self) -> None:
        pc = self.controlador
        if pc is None:
            raise ValueError("ParametrosAmbiente necesita los parámetros del controlador.")
        for nombre in ("c_max", "paso_c", "b_F_max", "b_A_max", "b_M_max", "pendiente_carga",
                       "sigma_F", "sigma_A", "sigma_M", "coef_s", "coef_0", "polo"):
            if not getattr(self, nombre) > 0:
                raise ValueError(f"El parámetro {nombre} debe ser positivo (vale {getattr(self, nombre)}).")
        if not 0 < self.fraccion_desarrollo < 1:
            raise ValueError(f"fraccion_desarrollo debe estar entre 0 y 1 (vale {self.fraccion_desarrollo}).")
        for nombre, (bajo, alto) in self.rangos.items():
            if not 0 < bajo <= alto:
                raise ValueError(f"Rango inválido para {nombre}: [{bajo}, {alto}].")
        if self.metodo_clasificacion != "eliminacion":
            raise ValueError(f"Método de clasificación no válido: {self.metodo_clasificacion}; "
                             "la sección 7.3 usa solo la eliminación de a un tipo.")
        for nombre in self.log_uniformes:
            if nombre not in self.rangos:
                raise ValueError(f"{nombre} figura como log-uniforme pero no tiene rango.")

        dt = pc.dt
        N_pasos = _pasos_enteros(self.T_ep, dt, "T_ep")
        pasos_por_decision = _pasos_enteros(self.dt_decision, dt, "dt_decision")
        N_decisiones = _pasos_enteros(self.T_ep, self.dt_decision, "T_ep / dt_decision")
        # Sección 4.3. (b1 s + b0)/(s + p) = b1 + (b0 - b1 p)/(s + p). Se conserva el segundo
        # término; con ruido blanco de intensidad unitaria su desviación estacionaria es
        # residuo / sqrt(2 p).
        residuo = self.coef_0 - self.coef_s * self.polo
        tau_D = 1 / self.polo
        sigma_D_pell = residuo / math.sqrt(2 * self.polo)
        r_D_max = self.pendiente_carga / pc.fraccion_carga_nominal / 60.0
        derivados = {
            "dt": dt,
            "D_min": pc.D_min,
            "D_max": pc.D_max,
            "r_D_max": r_D_max,
            "paso_D": r_D_max * dt,
            "residuo": residuo,
            "tau_D": tau_D,
            "sigma_D_pellegrinetti": sigma_D_pell,
            "sigma_D": sigma_D_pell / pc.fraccion_carga_nominal,
            "a_D": math.exp(-dt / tau_D),
            "N_pasos": N_pasos,
            "pasos_por_decision": pasos_por_decision,
            "N_decisiones": N_decisiones,
            "decisiones_entre_escalones_c": _pasos_enteros(
                self.separacion_escalones_c, self.dt_decision, "separacion_escalones_c"),
            # Escalones de 0,01 con |c| <= 0,071: a lo más 7 en un sentido (sección 3.1).
            "niveles_c_max": int(math.floor(self.c_max / self.paso_c + 1e-9)),
            "N_desarrollo": int(round(self.fraccion_desarrollo * self.N_esc)),
        }
        for nombre, valor in derivados.items():
            object.__setattr__(self, nombre, valor)

    def sesgo(self, tipo: str, nivel: int) -> float:
        """Valor del sesgo `tipo` ('b_F', 'b_A' o 'b_M') en el nivel `nivel`, un índice de
        niveles_sesgo contado desde el centro (de -2 a 2 con cinco niveles)."""
        centro = len(self.niveles_sesgo) // 2
        indice = nivel + centro
        if not (isinstance(nivel, int) and 0 <= indice < len(self.niveles_sesgo)):
            raise ValueError(f"Nivel de sesgo inválido: {nivel}.")
        return self.niveles_sesgo[indice] * getattr(self, f"{tipo}_max")

    @property
    def niveles_validos(self) -> tuple[int, ...]:
        centro = len(self.niveles_sesgo) // 2
        return tuple(range(-centro, len(self.niveles_sesgo) - centro))


def cargar_parametros_ambiente(
    ruta: str | Path | None = None,
    planta_nominal: ParametrosPlanta | None = None,
    controlador: ParametrosControlador | None = None,
) -> ParametrosAmbiente:
    """Lee las secciones del ambiente del TOML."""
    ruta = Path(ruta) if ruta is not None else RUTA_CONFIG_POR_DEFECTO
    with open(ruta, "rb") as archivo:
        datos = tomllib.load(archivo)
    if controlador is None:
        planta_nominal = planta_nominal if planta_nominal is not None else cargar_parametros(ruta)
        controlador = cargar_parametros_controlador(ruta, planta_nominal=planta_nominal)
    pn = controlador.planta_nominal
    m, r, f, e, s = (datos[x] for x in ("menu", "ruido", "fluctuacion", "episodio", "escenarios"))
    rangos = dict(pn.rangos)
    rangos["tau_M"] = (float(s["rango_tau_M"][0]), float(s["rango_tau_M"][1]))
    return ParametrosAmbiente(
        c_max=float(m["c_max"]), paso_c=float(m["paso_c"]),
        separacion_escalones_c=float(m["separacion_escalones_c"]),
        b_F_max=float(m["b_F_max"]), b_A_max=float(m["b_A_max"]), b_M_max=float(m["b_M_max"]),
        niveles_sesgo=tuple(float(x) for x in m["niveles_sesgo"]),
        pendiente_carga=float(m["pendiente_carga"]),
        sigma_F=float(r["sigma_F"]), sigma_A=float(r["sigma_A"]), sigma_M=float(r["sigma_M"]),
        coef_s=float(f["coef_s"]), coef_0=float(f["coef_0"]), polo=float(f["polo"]),
        T_ep=float(e["T_ep"]), dt_decision=float(e["dt_decision"]),
        semilla_maestra=int(s["semilla_maestra"]), N_esc=int(s["N_esc"]),
        fraccion_desarrollo=float(s["fraccion_desarrollo"]),
        rangos=rangos, log_uniformes=tuple(s["log_uniformes"]),
        metodo_clasificacion=str(datos["clasificacion"]["metodo"]),
        controlador=controlador,
    )


__all__ = ["ParametrosAmbiente", "cargar_parametros_ambiente"]
