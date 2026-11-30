"""Métodos de búsqueda (especificacion_agente.md v1.1, secciones 5, 6 y 7).

Cada método recibe un Contexto (caldera.ciclo) y el generador de su flujo de semillas, y devuelve
su elección y la justificación que va a la traza (sección 10.1).
"""

from __future__ import annotations

import numpy as np

from caldera.ciclo import Contexto
from caldera.episodio import Accion, Sesgos

NIVELES = (-2, -1, 0, 1, 2)

# Índices m de la clave de semillas (1, m, i) (decisión de Guillermo).
INDICE_MCTS, INDICE_VORAZ, INDICE_ALEATORIO = 0, 1, 2


class Aleatorio:
    """Muestreo aleatorio (sección 7). Sortea cada sesgo de manera uniforme entre sus cinco niveles
    al inicio de cada episodio y, en cada decisión, una de las acciones disponibles."""

    nombre = "aleatorio"
    indice = INDICE_ALEATORIO
    usa_estimacion = False

    def elegir_sesgos(self, ctx: Contexto, rng: np.random.Generator) -> tuple[Sesgos, dict]:
        return Sesgos(*(NIVELES[int(i)] for i in rng.integers(0, len(NIVELES), size=3))), {"eleccion": "uniforme"}

    def elegir_accion(self, ctx: Contexto, rng: np.random.Generator) -> tuple[Accion, dict]:
        return ctx.disponibles[int(rng.integers(0, len(ctx.disponibles)))], {"eleccion": "uniforme"}


__all__ = ["NIVELES", "INDICE_MCTS", "INDICE_VORAZ", "INDICE_ALEATORIO", "Aleatorio"]
