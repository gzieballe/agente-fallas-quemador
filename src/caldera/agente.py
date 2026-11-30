"""Parámetros del agente, presupuesto, margen, recompensa y novedad (especificacion_agente.md v1.2,
secciones 2, 3 y 16).

El presupuesto se cuenta en pasos simulados (sección 2.1). El contador es único por método y
escenario y toda simulación pasa por él (requisito 16.3). Cuando se agota, el método se detiene en
ese paso, aunque esté a mitad de una planificación o de un episodio (sección 2.5).
"""

from __future__ import annotations

import math
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from caldera.ambiente import ParametrosAmbiente
from caldera.parametros import RUTA_CONFIG_POR_DEFECTO

# Categorías de pasos que se descuentan (sección 2.3).
REAL, INTERNO, CLASIFICACION = "real", "interno", "clasificacion"
CATEGORIAS = (REAL, INTERNO, CLASIFICACION)


@dataclass(frozen=True)
class ParametrosAgente:
    """Sección [agente] del TOML (requisito 16.6). Los derivados en pasos se calculan aquí."""

    presupuesto: int          # B, pasos
    T_hor: float              # s
    C_p: float
    K: int
    J: int
    duracion_accion_voraz: float   # s
    amb: ParametrosAmbiente = field(repr=False, compare=False)

    pasos_hor: int = field(init=False)          # T_hor / dt
    pasos_accion_voraz: int = field(init=False)

    def __post_init__(self) -> None:
        for nombre in ("presupuesto", "K", "J"):
            v = getattr(self, nombre)
            if not (isinstance(v, int) and v > 0):
                raise ValueError(f"{nombre} debe ser un entero positivo (vale {v}).")
        if not (self.T_hor > 0 and self.C_p > 0 and self.duracion_accion_voraz > 0):
            raise ValueError("T_hor, C_p y duracion_accion_voraz deben ser positivos.")
        dt = self.amb.dt
        pasos_hor = int(round(self.T_hor / dt))
        pasos_voraz = int(round(self.duracion_accion_voraz / dt))
        if abs(pasos_hor * dt - self.T_hor) > 1e-9 or abs(pasos_voraz * dt - self.duracion_accion_voraz) > 1e-9:
            raise ValueError("T_hor y duracion_accion_voraz deben ser múltiplos de dt.")
        if pasos_hor % self.amb.pasos_por_decision or pasos_voraz % self.amb.pasos_por_decision:
            raise ValueError("T_hor y duracion_accion_voraz deben ser múltiplos del intervalo de decisión.")
        object.__setattr__(self, "pasos_hor", pasos_hor)
        object.__setattr__(self, "pasos_accion_voraz", pasos_voraz)


def cargar_parametros_agente(amb: ParametrosAmbiente, ruta: str | Path | None = None) -> ParametrosAgente:
    ruta = Path(ruta) if ruta is not None else RUTA_CONFIG_POR_DEFECTO
    with open(ruta, "rb") as archivo:
        a = tomllib.load(archivo)["agente"]
    return ParametrosAgente(
        presupuesto=int(a["presupuesto"]), T_hor=float(a["T_hor"]), C_p=float(a["C_p"]),
        K=int(a["K"]), J=int(a["J"]), duracion_accion_voraz=float(a["duracion_accion_voraz"]), amb=amb,
    )


# ---------------------------------------------------------------- presupuesto (sección 2)
class PresupuestoAgotado(Exception):
    """Se agotó el presupuesto. El método se detiene en ese paso (sección 2.5)."""


class Presupuesto:
    """Contador único de pasos de un método en un escenario (requisito 16.3)."""

    def __init__(self, B: int) -> None:
        if not (isinstance(B, int) and B >= 0):
            raise ValueError(f"El presupuesto debe ser un entero no negativo (vale {B}).")
        self.B = B
        self.usado = 0
        self.por_categoria = {c: 0 for c in CATEGORIAS}

    @property
    def restante(self) -> int:
        return self.B - self.usado

    @property
    def agotado(self) -> bool:
        return self.usado >= self.B

    def permitidos(self, pedidos: int) -> int:
        """Cuántos de `pedidos` pasos pueden simularse. Si el presupuesto ya está agotado, lanza
        PresupuestoAgotado antes de simular nada."""
        if self.agotado:
            raise PresupuestoAgotado()
        return min(pedidos, self.restante)

    def descontar(self, pasos: int, categoria: str) -> None:
        if categoria not in self.por_categoria:
            raise ValueError(f"Categoría desconocida: {categoria}.")
        if pasos < 0 or pasos > self.restante:
            raise ValueError(f"No se pueden descontar {pasos} pasos con {self.restante} restantes.")
        self.usado += pasos
        self.por_categoria[categoria] += pasos


# ---------------------------------------------------------------- margen y recompensa (sección 3)
def margen(lam: float, lambda_nom: float) -> float:
    """m_k = (lambda_k - 1)/(lambda_nom - 1) (sección 3.1). 1 nominal, 0 en el límite, negativo con falla."""
    return (lam - 1.0) / (lambda_nom - 1.0)


def contiene_firma_conocida(usados: Iterable[str], firmas: Iterable[tuple[str, ...]]) -> bool:
    """Si el conjunto de tipos usados contiene alguna firma conocida (sección 3.3). La firma
    vacía, de una falla sin perturbaciones del agente, queda excluida (v1.2)."""
    u = set(usados)
    return any(len(f) > 0 and set(f) <= u for f in firmas)


def recompensa(min_margen: float, usados: Iterable[str] = (), firmas: Iterable[tuple[str, ...]] = ()) -> float:
    """r = recorte(1 - min m_k, 0, 1) (sección 3.2), y r = 0 si la simulación llegó a la falla
    con tipos que contienen una firma conocida (regla de novedad, sección 3.3)."""
    if min_margen < 0 and contiene_firma_conocida(usados, firmas):
        return 0.0
    return min(max(1.0 - min_margen, 0.0), 1.0)


def ucb(promedio: float, n_a: int, N: int, C_p: float) -> float:
    """UCT, r̄_a + C_p sqrt(ln N / n_a) (sección 5), para una acción ya probada."""
    return promedio + C_p * math.sqrt(math.log(N) / n_a)


__all__ = [
    "REAL", "INTERNO", "CLASIFICACION", "CATEGORIAS", "ParametrosAgente", "cargar_parametros_agente",
    "PresupuestoAgotado", "Presupuesto", "margen", "contiene_firma_conocida", "recompensa", "ucb",
]
