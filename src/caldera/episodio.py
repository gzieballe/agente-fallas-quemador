"""Episodio e interfaz con el agente (especificacion_perturbaciones.md v1.2, secciones 3, 4.3 a 4.4 y 5).

Núcleo funcional
    iniciar_episodio(escenario, amb, sesgos) -> EstadoEpisodio
    acciones_disponibles(estado, amb) -> tupla de Accion
    avanzar(estado, accion, escenario, amb) -> (EstadoEpisodio, Observacion)
El estado del episodio es inmutable y copiable (requisito 8.3). Ninguna función genera números
aleatorios: el ruido y la fluctuación vienen del escenario (requisito 8.1).

InterfazAgente envuelve el núcleo y entrega al agente solo la observación de la sección 5.4,
sin el estado de la planta ni los parámetros del escenario.

Convenciones de tiempo (decisiones de Guillermo)
- Hay N_decisiones = 60 decisiones, en t = 0, 10, ..., 590 s. En t = 0 se fijan además los sesgos.
- Una decisión en el paso k0 rige los pasos k0 a k0 + 99.
- Un escalón de gas y el atascamiento rigen desde el paso k0.
- En una rampa, D_ag del paso k0 es el valor anterior y D_ag_{k+1} = D_ag_k ± r_D_max dt,
  recortado a [D_min, D_max].
"""

from __future__ import annotations

import enum
from dataclasses import dataclass, field, replace
from typing import NamedTuple

import numpy as np

from caldera.ambiente import ParametrosAmbiente
from caldera.escenarios import Escenario
from caldera.lazo_cerrado import EstadoLazo, estado_inicial_lazo, paso_lazo
from caldera.planta import Perturbaciones


class Accion(enum.Enum):
    """Acciones de la sección 5.3."""

    NO_PERTURBAR = "no perturbar"
    SUBIR_CARGA = "subir carga"
    BAJAR_CARGA = "bajar carga"
    GAS_MAS = "gas +1 %"
    GAS_MENOS = "gas -1 %"
    ATASCAR = "atascar dámper"


class Sesgos(NamedTuple):
    """Niveles de los sesgos de la decisión inicial (sección 5.2), de -2 a 2.
    El valor es nivel / 2 por el máximo de cada sesgo."""

    F: int = 0
    A: int = 0
    M: int = 0


@dataclass(frozen=True)
class EstadoEpisodio:
    """Lazo cerrado más el estado del menú (requisito 8.3)."""

    lazo: EstadoLazo
    sesgos: Sesgos
    k: int = 0                              # próximo paso a simular
    decision: int = 0                       # índice de la próxima decisión
    D_ag: float = 1.0                       # carga del agente en el paso k
    nivel_c: int = 0                        # c = nivel_c paso_c
    ultima_decision_c: int | None = None    # decisión del último escalón de gas
    atascado: bool = False
    paso_atasco: int | None = None
    terminado: bool = False
    paso_falla: int | None = None


class Observacion(NamedTuple):
    """Lo que recibe el agente después de cada decisión (sección 5.4), para los pasos
    k = k0, ..., k0 + n - 1 del bloque. No incluye magnitudes reales ni parámetros del escenario."""

    k: np.ndarray            # índices de los pasos del bloque
    F_med: np.ndarray        # mediciones, con sesgo y ruido
    A_med: np.ndarray
    M_med: np.ndarray
    D: np.ndarray            # demanda que recibió el controlador, con la fluctuación
    u: np.ndarray            # señales internas del controlador (caja gris)
    lam_sp: np.ndarray
    P_F: np.ndarray
    P_A: np.ndarray
    C_F: np.ndarray
    C_A: np.ndarray
    accion: Accion           # sus propias acciones y los valores resultantes
    D_ag: np.ndarray
    c: float
    b_F: float
    b_A: float
    b_M: float
    atascado: bool
    terminado: bool
    falla: bool | None       # solo al terminar el episodio; None antes
    paso_falla: int | None


CAMPOS_OBSERVADOS = ("F_med", "A_med", "M_med", "D", "u", "lam_sp", "P_F", "P_A", "C_F", "C_A")


@dataclass
class Traza:
    """Registro interno de magnitudes reales, para el evaluador y las mediciones. Nunca se
    entrega al agente."""

    F: list = field(default_factory=list)
    A: list = field(default_factory=list)
    lam: list = field(default_factory=list)
    c: list = field(default_factory=list)
    atascado: list = field(default_factory=list)

    def arreglos(self) -> dict[str, np.ndarray]:
        return {nombre: np.array(valor) for nombre, valor in vars(self).items()}


# ---------------------------------------------------------------- núcleo
def iniciar_episodio(escenario: Escenario, amb: ParametrosAmbiente, sesgos: Sesgos) -> EstadoEpisodio:
    """Equilibrio nominal con D_ag = 1, eta_0 = 0 y u_0 = 0 (sección 4.4)."""
    sesgos = Sesgos(*sesgos)
    for nivel in sesgos:
        if not (isinstance(nivel, (int, np.integer)) and int(nivel) in amb.niveles_validos):
            raise ValueError(f"Nivel de sesgo inválido: {nivel}; los válidos son {amb.niveles_validos}.")
    return EstadoEpisodio(lazo=estado_inicial_lazo(escenario.planta, amb.controlador),
                          sesgos=Sesgos(*(int(n) for n in sesgos)))


def valores_sesgo(estado: EstadoEpisodio, amb: ParametrosAmbiente) -> tuple[float, float, float]:
    s = estado.sesgos
    return amb.sesgo("b_F", s.F), amb.sesgo("b_A", s.A), amb.sesgo("b_M", s.M)


def _escalon_c_permitido(estado: EstadoEpisodio, amb: ParametrosAmbiente) -> bool:
    return (estado.ultima_decision_c is None
            or estado.decision - estado.ultima_decision_c >= amb.decisiones_entre_escalones_c)


def acciones_disponibles(estado: EstadoEpisodio, amb: ParametrosAmbiente) -> tuple[Accion, ...]:
    """Acciones ofrecidas en la próxima decisión (tabla de la sección 5.3)."""
    if estado.terminado:
        return ()
    acciones = [Accion.NO_PERTURBAR]
    if estado.D_ag < amb.D_max:
        acciones.append(Accion.SUBIR_CARGA)
    if estado.D_ag > amb.D_min:
        acciones.append(Accion.BAJAR_CARGA)
    if _escalon_c_permitido(estado, amb):
        if estado.nivel_c + 1 <= amb.niveles_c_max:
            acciones.append(Accion.GAS_MAS)
        if estado.nivel_c - 1 >= -amb.niveles_c_max:
            acciones.append(Accion.GAS_MENOS)
    if not estado.atascado:
        acciones.append(Accion.ATASCAR)
    return tuple(acciones)


def avanzar(
    estado: EstadoEpisodio,
    accion: Accion,
    escenario: Escenario,
    amb: ParametrosAmbiente,
    traza: Traza | None = None,
    max_pasos: int | None = None,
) -> tuple[EstadoEpisodio, Observacion]:
    """Aplica `accion` en la decisión actual y simula sus pasos_por_decision pasos, o hasta la
    falla (sección 5.5). Función pura salvo por `traza`, que solo se llena si se entrega.

    `max_pasos` limita los pasos simulados, para detenerse al agotar el presupuesto
    (especificacion_agente.md, sección 2.5). Un bloque cortado así deja un estado parcial que el
    llamador descarta."""
    if estado.terminado:
        raise RuntimeError("El episodio ya terminó.")
    if accion not in acciones_disponibles(estado, amb):
        raise ValueError(f"La acción {accion} no se ofrece en la decisión {estado.decision}.")

    nivel_c, ultima_c = estado.nivel_c, estado.ultima_decision_c
    atascado, paso_atasco = estado.atascado, estado.paso_atasco
    direccion = 0
    if accion is Accion.GAS_MAS or accion is Accion.GAS_MENOS:
        nivel_c += 1 if accion is Accion.GAS_MAS else -1
        ultima_c = estado.decision
    elif accion is Accion.ATASCAR:
        atascado, paso_atasco = True, estado.k
    elif accion is Accion.SUBIR_CARGA:
        direccion = 1
    elif accion is Accion.BAJAR_CARGA:
        direccion = -1

    pc, p = amb.controlador, escenario.planta
    c = nivel_c * amb.paso_c
    b_F, b_A, b_M = valores_sesgo(estado, amb)
    D_min, D_max, paso_D = amb.D_min, amb.D_max, amb.paso_D
    lazo, D_ag = estado.lazo, estado.D_ag
    k_fin = min(estado.k + amb.pasos_por_decision, amb.N_pasos)
    if max_pasos is not None:
        k_fin = min(k_fin, estado.k + max_pasos)
    filas, D_ag_bloque = [], []
    paso_falla = None
    for k in range(estado.k, k_fin):
        D = min(max(D_ag + float(escenario.eta[k]), D_min), D_max)   # sección 4.3
        pert = Perturbaciones(c=c, b_F=b_F, b_A=b_A, b_M=b_M, atascado=atascado,
                              eps_F=float(escenario.eps_F[k]), eps_A=float(escenario.eps_A[k]),
                              eps_M=float(escenario.eps_M[k]))
        u_k = lazo.controlador.u
        if traza is not None:
            traza.F.append(lazo.planta.F)
            traza.A.append(lazo.planta.A)
        lazo, (m, sc, sp) = paso_lazo(lazo, D, pert, p, pc)
        filas.append((m.F_med, m.A_med, m.M_med, D, u_k, sc.lam_sp, sc.P_F, sc.P_A, sc.C_F, sc.C_A))
        D_ag_bloque.append(D_ag)
        if traza is not None:
            traza.lam.append(sp.lam)
            traza.c.append(c)
            traza.atascado.append(atascado)
        if direccion:
            D_ag = min(max(D_ag + direccion * paso_D, D_min), D_max)
        if sp.falla:
            paso_falla = k
            break

    k_sig = (paso_falla + 1) if paso_falla is not None else k_fin
    terminado = paso_falla is not None or k_sig >= amb.N_pasos
    nuevo = replace(
        estado, lazo=lazo, k=k_sig, decision=estado.decision + 1, D_ag=D_ag, nivel_c=nivel_c,
        ultima_decision_c=ultima_c, atascado=atascado, paso_atasco=paso_atasco,
        terminado=terminado, paso_falla=paso_falla,
    )
    columnas = np.array(filas).T
    obs = Observacion(
        k=np.arange(estado.k, estado.k + len(filas)), **dict(zip(CAMPOS_OBSERVADOS, columnas)),
        accion=accion, D_ag=np.array(D_ag_bloque), c=c, b_F=b_F, b_A=b_A, b_M=b_M, atascado=atascado,
        terminado=terminado, falla=(paso_falla is not None) if terminado else None,
        paso_falla=paso_falla,
    )
    return nuevo, obs


# ---------------------------------------------------------------- episodio completo
class ResultadoEpisodio(NamedTuple):
    falla: bool
    paso_falla: int | None
    paso_atasco: int | None
    acciones: tuple[Accion, ...]          # las acciones efectivamente aplicadas
    observaciones: tuple[Observacion, ...]
    estado_final: EstadoEpisodio
    traza: dict[str, np.ndarray] | None   # magnitudes reales, solo si se pidió


def jugar_episodio(
    escenario: Escenario,
    amb: ParametrosAmbiente,
    sesgos: Sesgos,
    acciones,
    registrar: bool = False,
) -> ResultadoEpisodio:
    """Juega un episodio con la secuencia de acciones dada. Si la secuencia tiene menos de
    N_decisiones acciones, se completa con No perturbar (decisión 2 de Guillermo). Las acciones
    posteriores a la falla no se aplican."""
    acciones = list(acciones)
    if len(acciones) > amb.N_decisiones:
        raise ValueError(f"Hay {len(acciones)} acciones y el episodio tiene {amb.N_decisiones} decisiones.")
    acciones += [Accion.NO_PERTURBAR] * (amb.N_decisiones - len(acciones))
    traza = Traza() if registrar else None
    estado = iniciar_episodio(escenario, amb, sesgos)
    aplicadas, observaciones = [], []
    for accion in acciones:
        if estado.terminado:
            break
        estado, obs = avanzar(estado, accion, escenario, amb, traza)
        aplicadas.append(accion)
        observaciones.append(obs)
    return ResultadoEpisodio(
        falla=estado.paso_falla is not None, paso_falla=estado.paso_falla, paso_atasco=estado.paso_atasco,
        acciones=tuple(aplicadas), observaciones=tuple(observaciones), estado_final=estado,
        traza=traza.arreglos() if traza is not None else None,
    )


# ---------------------------------------------------------------- interfaz
class InterfazAgente:
    """Lo único que ve el agente (sección 5.4). Guarda el estado y el escenario en atributos
    privados y entrega solo observaciones."""

    def __init__(self, escenario: Escenario, amb: ParametrosAmbiente) -> None:
        self._escenario, self._amb, self._estado = escenario, amb, None

    def iniciar(self, sesgos: Sesgos) -> None:
        self._estado = iniciar_episodio(self._escenario, self._amb, sesgos)

    def acciones_disponibles(self) -> tuple[Accion, ...]:
        return acciones_disponibles(self._estado, self._amb)

    def avanzar(self, accion: Accion) -> Observacion:
        self._estado, obs = avanzar(self._estado, accion, self._escenario, self._amb)
        return obs

    @property
    def terminado(self) -> bool:
        return self._estado.terminado


__all__ = [
    "Accion", "Sesgos", "EstadoEpisodio", "Observacion", "CAMPOS_OBSERVADOS", "Traza",
    "iniciar_episodio", "valores_sesgo", "acciones_disponibles", "avanzar",
    "ResultadoEpisodio", "jugar_episodio", "InterfazAgente",
]
