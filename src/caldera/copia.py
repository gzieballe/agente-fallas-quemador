"""Copia del simulador con la que planifica el agente (especificacion_agente.md v1.2, secciones 3, 5
y 6; especificacion_estimacion.md v1.1, sección 5).

La copia usa la misma dinámica que la planta real (caldera.episodio.avanzar), pero con la planta de
las medianas de la creencia, el estado reconstruido y secuencias de ruido y de fluctuación
sorteadas de nuevo con el flujo de semillas del método. El estado del menú (sesgos, carga del
agente, nivel de c, separación de los escalones, atascamiento) son las propias acciones del agente
y las conoce.

Convenciones (decisiones de Guillermo)
- La fluctuación de la copia continúa el proceso de la sección 4.3 de la especificación de
  perturbaciones desde eta_est, D_k - D_ag_k del último paso observado. En t = 0 parte de eta_0 = 0.
- En t = 0 la raíz es el equilibrio nominal de la planta de las medianas iniciales.
- Cada simulación interna cubre T_hor desde el instante de decisión, o hasta la falla o el fin del
  episodio, y cada paso se descuenta del presupuesto (requisito 16.3).
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass
from typing import NamedTuple

import numpy as np

from caldera.agente import INTERNO, ParametrosAgente, Presupuesto, PresupuestoAgotado, margen
from caldera.ambiente import ParametrosAmbiente
from caldera.episodio import (
    Accion, EstadoEpisodio, Sesgos, Traza, acciones_disponibles, avanzar,
)
from caldera.escenarios import Escenario
from caldera.evaluador import tipo_de_accion, tipos_de_sesgos
from caldera.lazo_cerrado import EstadoLazo, estado_inicial_lazo


@dataclass(frozen=True)
class MenuAgente:
    """Estado del menú, que el agente conoce porque son sus propias acciones."""

    sesgos: Sesgos
    k: int
    decision: int
    D_ag: float
    nivel_c: int
    ultima_decision_c: int | None
    atascado: bool
    paso_atasco: int | None


def menu_de(estado: EstadoEpisodio) -> MenuAgente:
    """Extrae el estado del menú de un estado de episodio, sin el lazo."""
    return MenuAgente(estado.sesgos, estado.k, estado.decision, estado.D_ag, estado.nivel_c,
                      estado.ultima_decision_c, estado.atascado, estado.paso_atasco)


def menu_inicial() -> MenuAgente:
    return MenuAgente(Sesgos(), 0, 0, 1.0, 0, None, False, None)


def estado_con_menu(lazo: EstadoLazo, menu: MenuAgente, sesgos: Sesgos | None = None) -> EstadoEpisodio:
    """Estado de episodio de la copia con el lazo dado y el menú del agente."""
    return EstadoEpisodio(
        lazo=lazo, sesgos=Sesgos(*(sesgos if sesgos is not None else menu.sesgos)), k=menu.k,
        decision=menu.decision, D_ag=menu.D_ag, nivel_c=menu.nivel_c,
        ultima_decision_c=menu.ultima_decision_c, atascado=menu.atascado, paso_atasco=menu.paso_atasco,
    )


def disponibles_del_menu(menu: MenuAgente, amb: ParametrosAmbiente) -> tuple[Accion, ...]:
    """Acciones disponibles en la próxima decisión, que dependen solo del menú."""
    return acciones_disponibles(estado_con_menu(None, menu), amb)


class Raiz(NamedTuple):
    """Punto de partida de las simulaciones internas en un instante de decisión."""

    planta: object          # ParametrosPlanta con las medianas
    lazo: EstadoLazo        # estado reconstruido en el paso menu.k
    menu: MenuAgente
    eta_previo: float       # fluctuación en el paso menu.k - 1; 0 en t = 0


def raiz_inicial(planta_medianas, amb: ParametrosAmbiente) -> Raiz:
    """Raíz en t = 0: equilibrio nominal con la planta de las medianas iniciales."""
    return Raiz(planta_medianas, estado_inicial_lazo(planta_medianas, amb.controlador), menu_inicial(), 0.0)


def raiz_desde_estimacion(estimacion, menu: MenuAgente) -> Raiz:
    """Raíz desde la estimación puntual de la sección 5 de la especificación de estimación."""
    if estimacion.k != menu.k:
        raise ValueError(f"La estimación corresponde al paso {estimacion.k} y el menú al {menu.k}.")
    return Raiz(estimacion.planta, estimacion.estado, menu, estimacion.eta_est)


# ---------------------------------------------------------------- tiempos
class Tiempos:
    """Acumulador de tiempo de cómputo por categoría (sección 4.4)."""

    def __init__(self) -> None:
        self.s: dict[str, float] = {}

    def sumar(self, categoria: str, segundos: float) -> None:
        self.s[categoria] = self.s.get(categoria, 0.0) + segundos


# ---------------------------------------------------------------- secuencias
def sortear_secuencias(rng: np.random.Generator, amb: ParametrosAmbiente, k0: int, pasos: int,
                       eta_previo: float) -> tuple[np.ndarray, ...]:
    """Ruido y fluctuación de una simulación interna, arreglos de largo N_pasos con valores en
    k0, ..., k0 + pasos - 1. eta_{k0} sigue al eta_previo del paso k0 - 1, salvo en k0 = 0, donde
    eta_0 = 0 (sección 4.3 de la especificación de perturbaciones)."""
    N = amb.N_pasos
    z = rng.standard_normal((4, pasos))
    eps = [np.zeros(N) for _ in range(3)]
    for e, sigma, fila in zip(eps, (amb.sigma_F, amb.sigma_A, amb.sigma_M), z[:3]):
        e[k0:k0 + pasos] = sigma * fila
    eta = np.zeros(N)
    a, g = amb.a_D, amb.sigma_D * math.sqrt(1 - amb.a_D * amb.a_D)
    x = eta_previo
    valores = []
    for t, w in enumerate(z[3].tolist()):
        x = 0.0 if (k0 == 0 and t == 0) else a * x + g * w
        valores.append(x)
    eta[k0:k0 + pasos] = valores
    return eps[0], eps[1], eps[2], eta


# ---------------------------------------------------------------- simulación interna
class Simulacion:
    """Una simulación interna sobre la copia, desde la raíz hasta T_hor, la falla o el fin del
    episodio. Se avanza una decisión a la vez con aplicar(), y cada paso se descuenta del
    presupuesto. Si el presupuesto se agota a mitad de un bloque, lanza PresupuestoAgotado."""

    def __init__(self, raiz: Raiz, sesgos: Sesgos, amb: ParametrosAmbiente, pa: ParametrosAgente,
                 presupuesto: Presupuesto, rng: np.random.Generator | None = None,
                 usados_reales=(), tiempos: Tiempos | None = None, secuencias=None) -> None:
        self.amb, self.presupuesto, self.tiempos = amb, presupuesto, tiempos
        k0 = raiz.menu.k
        self.k_fin = min(k0 + pa.pasos_hor, amb.N_pasos)
        if secuencias is None:
            secuencias = sortear_secuencias(rng, amb, k0, self.k_fin - k0, raiz.eta_previo)
        eps_F, eps_A, eps_M, eta = secuencias
        self.escenario = Escenario(indice=-1, episodio=-1, ocultos={}, planta=raiz.planta,
                                   eps_F=eps_F, eps_A=eps_A, eps_M=eps_M, eta=eta)
        self.estado = estado_con_menu(raiz.lazo, raiz.menu, sesgos)
        self.usados = set(usados_reales) | tipos_de_sesgos(self.estado.sesgos)
        self.traza = Traza()
        self.pasos = 0

    @property
    def terminada(self) -> bool:
        return self.estado.terminado or self.estado.k >= self.k_fin

    @property
    def falla(self) -> bool:
        return self.estado.paso_falla is not None

    def disponibles(self) -> tuple[Accion, ...]:
        return acciones_disponibles(self.estado, self.amb)

    def aplicar(self, accion: Accion) -> None:
        if self.terminada:
            raise RuntimeError("La simulación interna ya terminó.")
        pedidos = min(self.amb.pasos_por_decision, self.k_fin - self.estado.k)
        n = self.presupuesto.permitidos(pedidos)
        t0 = time.perf_counter()
        estado, obs = avanzar(self.estado, accion, self.escenario, self.amb, self.traza, max_pasos=n)
        if self.tiempos is not None:
            self.tiempos.sumar("simulacion_interna", time.perf_counter() - t0)
        simulados = len(obs.k)
        self.presupuesto.descontar(simulados, INTERNO)
        self.pasos += simulados
        if n < pedidos and obs.paso_falla is None:
            raise PresupuestoAgotado()
        self.estado = estado
        t = tipo_de_accion(accion)
        if t is not None:
            self.usados.add(t)

    def margen_minimo(self) -> float:
        """Mínimo de m_k sobre todos los pasos simulados (sección 3.2)."""
        lam_nom = self.amb.controlador.planta_nominal.lambda_nom
        return margen(min(self.traza.lam), lam_nom)


__all__ = [
    "MenuAgente", "menu_de", "menu_inicial", "estado_con_menu", "disponibles_del_menu", "Raiz",
    "raiz_inicial", "raiz_desde_estimacion", "Tiempos", "sortear_secuencias", "Simulacion",
]
