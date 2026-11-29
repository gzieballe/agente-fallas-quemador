"""Escenarios y semillas (especificacion_perturbaciones.md v1.2, secciones 4 y 6).

Es el único módulo con aleatoriedad (requisitos 8.1 y 8.2). Un escenario fija los parámetros
ocultos de la planta. Las secuencias de ruido de medición y de fluctuación de carga dependen del
escenario y del número de episodio j, y son las mismas para el episodio j de cualquier método
(sección 6.4). Todo se genera a partir de la semilla maestra del TOML con
numpy.random.SeedSequence.

Claves de las semillas (spawn_key de SeedSequence, con entropía igual a la semilla maestra)
    (0, i, 0)      parámetros ocultos del escenario i
    (0, i, 1, j)   ruido de medición del episodio j del escenario i
    (0, i, 2, j)   fluctuación de carga del episodio j del escenario i
    (1, ...)       métodos de búsqueda, que nunca tocan las claves (0, ...)
    (2,)           división en desarrollo y reservados

Un objeto Escenario es el escenario i con las secuencias de su episodio j. Así, quien recibe un
Escenario (el episodio y el evaluador) usa siempre el ruido y la fluctuación de ese episodio.

Los escenarios reservados se usan una sola vez, en la evaluación final (CLAUDE.md, Validez de
la evaluación, regla 2). Por eso generar_escenario rechaza un índice reservado salvo que se
pida explícitamente con reservado_autorizado=True.
"""

from __future__ import annotations

import dataclasses
import math
import warnings
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from caldera.ambiente import ParametrosAmbiente
from caldera.parametros import AdvertenciaRetardo, ParametrosPlanta

RUTA_DIVISION = Path(__file__).resolve().parents[2] / "config" / "division_escenarios.txt"

# Orden fijo del sorteo de los parámetros ocultos (sección 4.1).
PARAMETROS_OCULTOS = ("tau_F", "tau_A", "tau_H", "theta", "tau_M")

DESARROLLO, RESERVADO = "desarrollo", "reservado"


# ---------------------------------------------------------------- semillas
def _semilla(amb: ParametrosAmbiente, *clave: int) -> np.random.SeedSequence:
    return np.random.SeedSequence(amb.semilla_maestra, spawn_key=tuple(int(x) for x in clave))


def semilla_parametros(amb: ParametrosAmbiente, i: int) -> np.random.SeedSequence:
    """Semilla del flujo de parámetros ocultos del escenario i."""
    return _semilla(amb, 0, i, 0)


def semillas_episodio(amb: ParametrosAmbiente, i: int, j: int) -> tuple[np.random.SeedSequence, ...]:
    """Semillas de los flujos de ruido y de fluctuación del episodio j del escenario i."""
    if not (isinstance(j, (int, np.integer)) and j >= 0):
        raise ValueError(f"El número de episodio debe ser un entero no negativo (vale {j}).")
    return _semilla(amb, 0, i, 1, j), _semilla(amb, 0, i, 2, j)


def semilla_metodo(amb: ParametrosAmbiente, *clave: int) -> np.random.SeedSequence:
    """Semilla de un método de búsqueda, por ejemplo semilla_metodo(amb, metodo, escenario,
    repeticion). Vive en las claves (1, ...), separadas de las de los escenarios (sección 6.2)."""
    return _semilla(amb, 1, *clave)


# ---------------------------------------------------------------- sorteos
def sortear_parametros(rng: np.random.Generator, amb: ParametrosAmbiente) -> dict[str, float]:
    """Un sorteo de los parámetros ocultos, en el orden PARAMETROS_OCULTOS (sección 4.1)."""
    valores = {}
    for nombre in PARAMETROS_OCULTOS:
        bajo, alto = amb.rangos[nombre]
        if nombre in amb.log_uniformes:
            valores[nombre] = float(math.exp(rng.uniform(math.log(bajo), math.log(alto))))
        else:
            valores[nombre] = float(rng.uniform(bajo, alto))
    return valores


def sortear_ruido(rng: np.random.Generator, amb: ParametrosAmbiente, N: int) -> tuple[np.ndarray, ...]:
    """Secuencias eps_F, eps_A y eps_M de largo N, normales independientes (sección 4.2)."""
    z = rng.standard_normal((3, N))
    return amb.sigma_F * z[0], amb.sigma_A * z[1], amb.sigma_M * z[2]


def fluctuacion(w: np.ndarray, a_D: float, sigma_D: float) -> np.ndarray:
    """eta_0 = 0 y eta_{k+1} = a_D eta_k + sigma_D sqrt(1 - a_D^2) w_k (sección 4.3).

    Recibe w de largo N - 1 y devuelve eta de largo N. Función pura, sin aleatoriedad."""
    g = sigma_D * math.sqrt(1 - a_D * a_D)
    eta = [0.0] * (len(w) + 1)
    x = 0.0
    for k, wk in enumerate(w.tolist()):
        x = a_D * x + g * wk
        eta[k + 1] = x
    return np.array(eta)


def planta_del_escenario(pn: ParametrosPlanta, ocultos: dict[str, float]) -> ParametrosPlanta:
    """Planta nominal con los parámetros ocultos del escenario. theta se redondea a un múltiplo
    de dt según la regla 3.2.4 de la planta; esa advertencia es esperada y se silencia aquí."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", AdvertenciaRetardo)
        return dataclasses.replace(pn, **ocultos)


# ---------------------------------------------------------------- escenario
def _solo_lectura(x: np.ndarray) -> np.ndarray:
    x = np.array(x, dtype=float)
    x.flags.writeable = False
    return x


@dataclass(frozen=True, eq=False)
class Escenario:
    """Todo lo que el agente no elige (sección 2). Inmutable; los arreglos son de solo lectura."""

    indice: int                      # -1 para escenarios construidos a mano
    episodio: int                    # número de episodio j de las secuencias; -1 si son a mano
    ocultos: dict[str, float]        # valores sorteados, theta sin redondear
    planta: ParametrosPlanta         # planta con los ocultos, theta redondeado
    eps_F: np.ndarray                # N_pasos
    eps_A: np.ndarray
    eps_M: np.ndarray
    eta: np.ndarray                  # N_pasos, eta_0 = 0

    @property
    def theta_ef(self) -> float:
        """Retardo efectivo tras el redondeo, n dt."""
        return self.planta.theta_efectivo

    def __post_init__(self) -> None:
        for nombre in ("eps_F", "eps_A", "eps_M", "eta"):
            object.__setattr__(self, nombre, _solo_lectura(getattr(self, nombre)))
        object.__setattr__(self, "ocultos", dict(self.ocultos))


def construir_escenario(amb: ParametrosAmbiente, i: int, episodio: int) -> Escenario:
    """Escenario i con las secuencias de su episodio j, sin comprobar a qué conjunto pertenece."""
    s_ruido, s_fluct = semillas_episodio(amb, i, episodio)
    ocultos = sortear_parametros(np.random.default_rng(semilla_parametros(amb, i)), amb)
    eps_F, eps_A, eps_M = sortear_ruido(np.random.default_rng(s_ruido), amb, amb.N_pasos)
    w = np.random.default_rng(s_fluct).standard_normal(amb.N_pasos - 1)
    return Escenario(
        indice=i, episodio=int(episodio), ocultos=ocultos,
        planta=planta_del_escenario(amb.controlador.planta_nominal, ocultos),
        eps_F=eps_F, eps_A=eps_A, eps_M=eps_M, eta=fluctuacion(w, amb.a_D, amb.sigma_D),
    )


def escenario_nulo(amb: ParametrosAmbiente, ruido: bool = False, eta: bool = False,
                   planta: ParametrosPlanta | None = None) -> Escenario:
    """Escenario construido a mano, con la planta nominal (o la dada), ruido nulo y fluctuación
    nula. Con ruido=True o eta=True usa las secuencias del episodio 0 del escenario de desarrollo
    más bajo."""
    N = amb.N_pasos
    base = generar_escenario(amb, escenarios_de_desarrollo(amb)[0], episodio=0) if (ruido or eta) else None
    ceros = np.zeros(N)
    return Escenario(
        indice=-1, episodio=-1, ocultos={},
        planta=planta if planta is not None else amb.controlador.planta_nominal,
        eps_F=base.eps_F if ruido else ceros, eps_A=base.eps_A if ruido else ceros,
        eps_M=base.eps_M if ruido else ceros, eta=base.eta if eta else ceros,
    )


# ---------------------------------------------------------------- división
def division(amb: ParametrosAmbiente) -> dict[int, str]:
    """Sorteo de la división con la semilla maestra (sección 6.3). Índice -> conjunto."""
    orden = np.random.default_rng(_semilla(amb, 2)).permutation(amb.N_esc)
    desarrollo = set(int(i) for i in orden[: amb.N_desarrollo])
    return {i: DESARROLLO if i in desarrollo else RESERVADO for i in range(amb.N_esc)}


def texto_division(amb: ParametrosAmbiente) -> str:
    d = division(amb)
    lineas = [
        "# División de los escenarios en desarrollo y reservados (especificacion_perturbaciones.md,",
        "# sección 6.3). Generado por scripts/generar_division.py con la semilla maestra",
        f"# {amb.semilla_maestra}, N_esc = {amb.N_esc} y {amb.N_desarrollo} de desarrollo. No editar a mano.",
        "# indice conjunto",
    ]
    lineas += [f"{i} {d[i]}" for i in range(amb.N_esc)]
    return "\n".join(lineas) + "\n"


def leer_division(ruta: str | Path | None = None) -> dict[int, str]:
    ruta = Path(ruta) if ruta is not None else RUTA_DIVISION
    d = {}
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        if linea.strip() and not linea.startswith("#"):
            i, conjunto = linea.split()
            d[int(i)] = conjunto
    return d


def escenarios_de_desarrollo(amb: ParametrosAmbiente) -> list[int]:
    return [i for i, c in sorted(leer_division().items()) if c == DESARROLLO]


def generar_escenario(amb: ParametrosAmbiente, i: int, *, episodio: int,
                      reservado_autorizado: bool = False) -> Escenario:
    """Escenario i de la división versionada, con las secuencias de su episodio `episodio`.
    Un índice reservado exige reservado_autorizado=True, que solo se usa en la evaluación final y
    en pruebas que comparan sin inspeccionar valores."""
    d = leer_division()
    if i not in d:
        raise ValueError(f"El escenario {i} no existe (N_esc = {len(d)}).")
    if d[i] == RESERVADO and not reservado_autorizado:
        raise PermissionError(f"El escenario {i} es reservado y no se usa antes de la evaluación final.")
    return construir_escenario(amb, i, episodio)


__all__ = [
    "PARAMETROS_OCULTOS", "DESARROLLO", "RESERVADO", "Escenario",
    "semilla_parametros", "semillas_episodio", "semilla_metodo", "sortear_parametros", "sortear_ruido", "fluctuacion",
    "planta_del_escenario", "construir_escenario", "escenario_nulo", "division", "texto_division",
    "leer_division", "escenarios_de_desarrollo", "generar_escenario",
]
