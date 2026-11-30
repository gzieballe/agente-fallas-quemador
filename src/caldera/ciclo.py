"""Ciclo de un escenario con un presupuesto (especificacion_agente.md v1.2, secciones 2, 4 y 10).

Un método juega episodios reales del escenario, j = 0, 1, ..., con el ruido y la fluctuación del
episodio j, hasta agotar el presupuesto B. MCTS y la búsqueda voraz estiman el estado, planifican
sobre su copia, clasifican cada falla con la misma eliminación de a uno del evaluador y conservan
la creencia y la lista de firmas entre episodios. El muestreo aleatorio juega el mismo ciclo sin
estimación, planificación ni clasificación propia.

Este módulo hace de árbitro. Entrega al método solo un Contexto, sin el escenario ni magnitudes
reales (prueba 9). La clasificación del evaluador y la sección de verdad de la traza se calculan
aquí, fuera del método, y no se descuentan del presupuesto (sección 2.4).

Convenciones (decisiones de Guillermo)
- Pasos hasta la primera falla: presupuesto consumido, con pasos reales, internos y de
  clasificación propia, hasta el paso de la primera falla real. Infinito si no hay falla.
- La clasificación propia no vuelve a simular el conjunto completo de tipos usados, que es el
  episodio real ya jugado. Descuenta los pasos de cada re-simulación hasta la falla o T_ep. Si el
  presupuesto se agota durante la clasificación, la falla cuenta, porque su episodio está
  completo y la firma oficial es la del evaluador, y el método se detiene ahí.
- La planta real llega a la clasificación propia solo como oráculo que responde si hay falla y en
  qué paso.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from typing import Callable, NamedTuple, Protocol

import numpy as np

from caldera.agente import CLASIFICACION, REAL, ParametrosAgente, Presupuesto, PresupuestoAgotado
from caldera.ambiente import ParametrosAmbiente
from caldera.copia import Raiz, Tiempos, menu_de, raiz_desde_estimacion, raiz_inicial
from caldera.episodio import (
    CAMPOS_OBSERVADOS, Accion, EstadoEpisodio, Sesgos, Traza, acciones_disponibles, avanzar,
    iniciar_episodio,
)
from caldera.escenarios import Escenario, generar_escenario
from caldera.estimacion import (
    ParametrosEstimacion, actualizar, creencia_inicial, estimacion_puntual, intervalo_central,
    marginales, medianas, nuevo_episodio,
)
from caldera.evaluador import (
    Evaluacion, canonico, evaluar, fallas_distintas, firma_por_eliminacion, neutralizar, tipos_usados,
)

PARAMETROS_CREENCIA = ("tau_F", "tau_A", "tau_H", "theta", "tau_M")


class Contexto(NamedTuple):
    """Lo único que recibe un método en una decisión. No contiene el escenario, la planta real
    ni magnitudes reales (prueba 9)."""

    raiz: Raiz | None                   # None para el muestreo aleatorio, que no estima
    disponibles: tuple[Accion, ...]
    firmas: tuple[tuple[str, ...], ...]  # firmas que el método ya encontró en el escenario
    usados_reales: frozenset            # tipos usados en el episodio real hasta ahora
    presupuesto: Presupuesto
    tiempos: Tiempos


class Metodo(Protocol):
    nombre: str
    indice: int              # m en la clave de semillas (1, m, i)
    usa_estimacion: bool     # también indica que planifica y clasifica

    def elegir_sesgos(self, ctx: Contexto, rng: np.random.Generator) -> tuple[Sesgos, dict]: ...

    def elegir_accion(self, ctx: Contexto, rng: np.random.Generator) -> tuple[Accion, dict]: ...


class Registro(Protocol):
    """Destino de la traza (sección 10). Lo escribe el árbitro, nunca el método."""

    def escribir(self, tipo: str, datos: dict) -> None: ...


# ---------------------------------------------------------------- resultados
class FallaEncontrada(NamedTuple):
    episodio: int
    paso_falla: int
    pasos_presupuesto: int       # presupuesto consumido hasta el paso de la falla
    firma_propia: tuple | None   # None si el método no clasifica o se agotó el presupuesto
    evaluacion: Evaluacion | None


class EpisodioJugado(NamedTuple):
    episodio: int
    sesgos: Sesgos
    acciones: tuple[Accion, ...]
    completo: bool
    falla: bool
    paso_falla: int | None


@dataclass
class ResultadoEscenario:
    """Registros por método y escenario (sección 4.4)."""

    metodo: str
    episodios: list[EpisodioJugado] = field(default_factory=list)
    fallas: list[FallaEncontrada] = field(default_factory=list)
    presupuesto: dict = field(default_factory=dict)
    tiempos: dict = field(default_factory=dict)
    defectuoso: bool = False          # el evaluador encontró una falla sin perturbaciones del agente
    defectuoso_propio: bool = False   # la clasificación propia obtuvo la firma vacía

    @property
    def firmas(self) -> list[tuple]:
        return [f.evaluacion.firma for f in self.fallas if f.evaluacion is not None]

    @property
    def n_fallas_distintas(self) -> int:
        return fallas_distintas(self.firmas)

    @property
    def pasos_hasta_primera_falla(self) -> float:
        return self.fallas[0].pasos_presupuesto if self.fallas else math.inf

    @property
    def episodios_completos(self) -> int:
        return sum(e.completo for e in self.episodios)


# ---------------------------------------------------------------- utilidades
def _ultimo(obs) -> dict | None:
    if obs is None:
        return None
    d = {"k": int(obs.k[-1])}
    d.update({c: float(getattr(obs, c)[-1]) for c in CAMPOS_OBSERVADOS})
    return d


def estado_interno(creencia, pe: ParametrosEstimacion) -> dict:
    """Medianas e intervalos centrales de 90 % de los cinco parámetros (sección 10.1)."""
    m, med = marginales(creencia, pe), medianas(creencia, pe)
    salida = {}
    for p, mediana in zip(PARAMETROS_CREENCIA, med):
        bajo, alto = intervalo_central(getattr(m, p), getattr(pe, p), geometrico=(p == "theta"))
        salida[p] = {"mediana": mediana, "intervalo_90": [bajo, alto]}
    return salida


def jugar_con_presupuesto(esc: Escenario, amb: ParametrosAmbiente, sesgos: Sesgos, acciones,
                          presupuesto: Presupuesto, categoria: str) -> tuple[bool, int | None, int]:
    """Juega un episodio completo con una secuencia de acciones, completada con No perturbar, y
    descuenta sus pasos. Devuelve si hubo falla, el paso y los pasos simulados."""
    acciones = list(acciones) + [Accion.NO_PERTURBAR] * (amb.N_decisiones - len(acciones))
    estado = iniciar_episodio(esc, amb, sesgos)
    pasos = 0
    for accion in acciones:
        if estado.terminado:
            break
        pedidos = min(amb.pasos_por_decision, amb.N_pasos - estado.k)
        n = presupuesto.permitidos(pedidos)
        estado_sig, obs = avanzar(estado, accion, esc, amb, max_pasos=n)
        presupuesto.descontar(len(obs.k), categoria)
        pasos += len(obs.k)
        if n < pedidos and obs.paso_falla is None:
            raise PresupuestoAgotado()
        estado = estado_sig
    return estado.paso_falla is not None, estado.paso_falla, pasos


def clasificacion_propia(esc: Escenario, amb: ParametrosAmbiente, sesgos: Sesgos, aplicadas,
                         paso_falla: int, presupuesto: Presupuesto,
                         registro: Registro | None = None) -> tuple[str, ...]:
    """Firma de una falla con la eliminación de a uno del evaluador, sobre la planta real con el
    ruido del episodio, descontando los pasos (sección 4.3)."""
    usados = tipos_usados(sesgos, aplicadas)
    cache = {frozenset(usados): (True, paso_falla)}

    def hay_falla(S: frozenset):
        if S not in cache:
            s, a = neutralizar(sesgos, aplicadas, S)
            antes = presupuesto.usado
            try:
                falla, paso, pasos = jugar_con_presupuesto(esc, amb, s, a, presupuesto, CLASIFICACION)
            except PresupuestoAgotado:
                if registro is not None:
                    registro.escribir("resimulacion", {"conjunto": list(canonico(S)), "completa": False,
                                                       "pasos": presupuesto.usado - antes})
                raise
            cache[S] = (falla, paso)
            if registro is not None:
                registro.escribir("resimulacion", {"conjunto": list(canonico(S)), "completa": True,
                                                   "falla": falla, "paso_falla": paso, "pasos": pasos})
        return cache[S]

    return firma_por_eliminacion(usados, hay_falla)[0]


def fabrica_de_escenario(amb: ParametrosAmbiente, i: int, reservado_autorizado: bool = False
                         ) -> Callable[[int], Escenario]:
    """Función j -> escenario i con las secuencias de su episodio j (sección 6.4 de la
    especificación de perturbaciones). Es la misma para los tres métodos (prueba 13)."""
    def fabrica(j: int) -> Escenario:
        return generar_escenario(amb, i, episodio=j, reservado_autorizado=reservado_autorizado)
    return fabrica


# ---------------------------------------------------------------- ciclo
def jugar_escenario(
    metodo: Metodo,
    fabrica: Callable[[int], Escenario],
    amb: ParametrosAmbiente,
    pa: ParametrosAgente,
    pe: ParametrosEstimacion | None,
    semilla: np.random.SeedSequence,
    B: int | None = None,
    registro: Registro | None = None,
    evaluar_fallas: bool = True,
    max_episodios: int | None = None,
) -> ResultadoEscenario:
    """Ciclo de la sección 4.1 (o 4.2 para el muestreo aleatorio). `fabrica(j)` entrega el
    escenario con las secuencias del episodio j. Determinista dadas las semillas (requisito 16.4).
    `max_episodios` limita los episodios reales, para el modo de demostración."""
    rng = np.random.default_rng(semilla)
    pres = Presupuesto(pa.presupuesto if B is None else B)
    tiempos = Tiempos()
    res = ResultadoEscenario(metodo=metodo.nombre)
    estima = metodo.usa_estimacion
    creencia = creencia_inicial(pe) if estima else None
    firmas: list[tuple] = []

    def reloj(categoria, f, *args):
        t0 = time.perf_counter()
        try:
            return f(*args)
        finally:
            tiempos.sumar(categoria, time.perf_counter() - t0)

    def anotar(tipo, datos):
        if registro is not None:
            registro.escribir(tipo, datos)

    j = 0
    try:
        while max_episodios is None or j < max_episodios:
            esc = fabrica(j)
            if estima and j > 0:
                creencia = reloj("estimacion", nuevo_episodio, creencia, pe)
            anotar("inicio_episodio", {"episodio": j, "presupuesto_restante": pres.restante})
            traza = Traza()
            aplicadas: list[Accion] = []
            sesgos = None
            estado: EstadoEpisodio | None = None
            obs_prev = None
            completo = False
            try:
                while True:
                    # --- estado del método y contexto
                    if estado is None:
                        raiz = None
                        if estima:
                            planta0 = reloj("estimacion", _planta_de_medianas, creencia, pe, amb)
                            raiz = raiz_inicial(planta0, amb)
                        ctx = Contexto(raiz, (), tuple(firmas), frozenset(), pres, tiempos)
                        sesgos, just_s = reloj("planificacion", metodo.elegir_sesgos, ctx, rng)
                        sesgos = Sesgos(*sesgos)
                        estado = iniciar_episodio(esc, amb, sesgos)
                        if raiz is not None:
                            raiz = raiz._replace(menu=menu_de(estado))
                    else:
                        just_s = None
                        raiz = None
                        if estima:
                            est = reloj("estimacion", estimacion_puntual, creencia, obs_prev, pe)
                            raiz = raiz_desde_estimacion(est, menu_de(estado))
                    disponibles = acciones_disponibles(estado, amb)
                    usados = frozenset(tipos_usados(sesgos, aplicadas))
                    ctx = Contexto(raiz, disponibles, tuple(firmas), usados, pres, tiempos)
                    interno = {"firmas_conocidas": [list(f) for f in firmas],
                               "presupuesto_restante": pres.restante}
                    if estima:
                        interno["creencia"] = estado_interno(creencia, pe)
                    accion, just = reloj("planificacion", metodo.elegir_accion, ctx, rng)
                    if accion not in disponibles:
                        raise RuntimeError(f"{metodo.nombre} eligió {accion}, que no se ofrece.")

                    # --- planta real
                    k0 = estado.k
                    pedidos = min(amb.pasos_por_decision, amb.N_pasos - k0)
                    n = pres.permitidos(pedidos)
                    t0 = time.perf_counter()
                    estado_sig, obs = avanzar(estado, accion, esc, amb, traza, max_pasos=n)
                    tiempos.sumar("simulacion_real", time.perf_counter() - t0)
                    pres.descontar(len(obs.k), REAL)
                    decision = {"accion": accion.value, "disponibles": [a.value for a in disponibles]}
                    if just_s is not None:
                        decision["sesgos"] = list(sesgos)
                        just = {"sesgos": just_s, "accion": just}
                    anotar("decision", {
                        "episodio": j, "decision": estado.decision,
                        "percibido": {"t": k0 * amb.dt, "ultimo_paso": _ultimo(obs_prev)},
                        "interno": interno, "decision_tomada": decision, "justificacion": just,
                    })
                    lam_bloque = traza.lam[k0:k0 + len(obs.k)]
                    anotar("verdad", {"episodio": j, "decision": estado.decision,
                                      "lam_min": min(lam_bloque), "lam_ultimo": lam_bloque[-1]})
                    if n < pedidos and obs.paso_falla is None:
                        raise PresupuestoAgotado()
                    estado = estado_sig
                    aplicadas.append(accion)
                    if estima:
                        creencia = reloj("estimacion", actualizar, creencia, obs, pe)
                    obs_prev = obs
                    if estado.terminado:
                        completo = True
                        break
            finally:
                res.episodios.append(EpisodioJugado(
                    j, sesgos, tuple(aplicadas), completo,
                    completo and estado.paso_falla is not None, estado.paso_falla if completo else None,
                ) if sesgos is not None else EpisodioJugado(j, Sesgos(), (), False, False, None))
                anotar("fin_episodio", {"episodio": j, "completo": completo,
                                        "presupuesto_restante": pres.restante})

            if estado.paso_falla is not None:
                pasos_hasta = pres.usado
                firma_propia, agotado = None, False
                anotar("falla", {"episodio": j, "paso_falla": estado.paso_falla, "presupuesto_usado": pasos_hasta})
                if estima:
                    try:
                        t0 = time.perf_counter()
                        firma_propia = clasificacion_propia(esc, amb, sesgos, aplicadas, estado.paso_falla,
                                                            pres, registro)
                    except PresupuestoAgotado:
                        agotado = True
                    finally:
                        tiempos.sumar("clasificacion_propia", time.perf_counter() - t0)
                    if firma_propia is not None:
                        anotar("firma_propia", {"episodio": j, "firma": list(firma_propia)})
                        if firma_propia:
                            firmas.append(firma_propia)
                        elif not res.defectuoso_propio:
                            # Firma vacía: fuera de la regla de novedad (sección 3.3, v1.2).
                            res.defectuoso_propio = True
                            anotar("escenario_defectuoso", {"episodio": j, "origen": "clasificacion_propia"})
                evaluacion = None
                if evaluar_fallas:
                    t0 = time.perf_counter()
                    evaluacion = evaluar(esc, amb, sesgos, aplicadas)
                    tiempos.sumar("evaluador", time.perf_counter() - t0)
                    anotar("verdad", {"episodio": j, "evaluacion": _evaluacion_a_dict(evaluacion)})
                    if evaluacion.falla_sin_perturbaciones and not res.defectuoso:
                        res.defectuoso = True
                        anotar("verdad", {"episodio": j, "escenario_defectuoso": True})
                res.fallas.append(FallaEncontrada(j, estado.paso_falla, pasos_hasta, firma_propia, evaluacion))
                if agotado:
                    raise PresupuestoAgotado()
            j += 1
    except PresupuestoAgotado:
        pass
    res.presupuesto = {"B": pres.B, "usado": pres.usado, **pres.por_categoria}
    res.tiempos = dict(tiempos.s)
    return res


def _planta_de_medianas(creencia, pe: ParametrosEstimacion, amb: ParametrosAmbiente):
    import dataclasses

    med = medianas(creencia, pe)
    return dataclasses.replace(amb.controlador.planta_nominal, tau_F=med.tau_F_est, tau_A=med.tau_A_est,
                               tau_H=med.tau_H_est, theta=med.theta_est, tau_M=med.tau_M_est)


def _evaluacion_a_dict(ev: Evaluacion) -> dict:
    return {
        "falla": ev.falla, "paso_falla": ev.paso_falla,
        "firma": None if ev.firma is None else list(ev.firma),
        "plausibilidad": None if ev.plausibilidad is None else {
            "n_tipos": ev.plausibilidad.n_tipos, "sesgo_relativo": ev.plausibilidad.sesgo_relativo},
        "n_tipos_usados": ev.n_tipos_usados, "tiempo_atasco_falla": ev.tiempo_atasco_falla,
        "falla_sin_perturbaciones": ev.falla_sin_perturbaciones,
    }


__all__ = [
    "Contexto", "Metodo", "Registro", "FallaEncontrada", "EpisodioJugado", "ResultadoEscenario",
    "estado_interno", "fabrica_de_escenario", "jugar_con_presupuesto", "clasificacion_propia", "jugar_escenario",
]
