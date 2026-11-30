"""Métodos de búsqueda (especificacion_agente.md v1.2, secciones 5, 6 y 7).

Cada método recibe un Contexto (caldera.ciclo) y el generador de su flujo de semillas, y devuelve
su elección y la justificación que va a la traza (sección 10.1). MCTS y la búsqueda voraz usan
exactamente el mismo margen, la misma recompensa y la misma regla de novedad (sección 3.4).
"""

from __future__ import annotations

import numpy as np

from caldera.agente import ParametrosAgente, recompensa, ucb
from caldera.ambiente import ParametrosAmbiente
from caldera.ciclo import Contexto
from caldera.copia import Simulacion
from caldera.episodio import Accion, Sesgos

NIVELES = (-2, -1, 0, 1, 2)

# Índices m de la clave de semillas (1, m, i) (decisión de Guillermo).
INDICE_MCTS, INDICE_VORAZ, INDICE_ALEATORIO = 0, 1, 2


def _al_azar(opciones, rng: np.random.Generator):
    return opciones[int(rng.integers(0, len(opciones)))]


def mejores(valores: dict, rng: np.random.Generator):
    """Clave de mayor valor, con empates al azar con el flujo del método."""
    maximo = max(valores.values())
    return _al_azar([k for k, v in valores.items() if v == maximo], rng)


def recompensa_de(sim: Simulacion, ctx: Contexto) -> float:
    """Recompensa de la sección 3 con la regla de novedad."""
    return recompensa(sim.margen_minimo(), sim.usados, ctx.firmas)


# ---------------------------------------------------------------- muestreo aleatorio (sección 7)
class Aleatorio:
    """Sortea cada sesgo de manera uniforme entre sus cinco niveles al inicio de cada episodio y,
    en cada decisión, una de las acciones disponibles."""

    nombre = "aleatorio"
    indice = INDICE_ALEATORIO
    usa_estimacion = False

    def elegir_sesgos(self, ctx: Contexto, rng: np.random.Generator) -> tuple[Sesgos, dict]:
        return Sesgos(*(NIVELES[int(i)] for i in rng.integers(0, len(NIVELES), size=3))), {"eleccion": "uniforme"}

    def elegir_accion(self, ctx: Contexto, rng: np.random.Generator) -> tuple[Accion, dict]:
        return ctx.disponibles[int(rng.integers(0, len(ctx.disponibles)))], {"eleccion": "uniforme"}


# ---------------------------------------------------------------- búsqueda voraz (sección 6)
class Voraz:
    """Para cada acción disponible simula la acción durante 10 s y luego No perturbar hasta
    T_hor, J veces con ruido y fluctuación sorteados de nuevo, y aplica la de mayor recompensa
    promedio. En t = 0 elige los sesgos uno por uno, b_F con los otros en cero, luego b_A con el
    b_F elegido y por último b_M. Cada nivel se evalúa con No perturbar durante todo el horizonte,
    porque un sesgo no es una acción que dure 10 s (interpretación de la sección 6.3)."""

    nombre = "voraz"
    indice = INDICE_VORAZ
    usa_estimacion = True

    def __init__(self, amb: ParametrosAmbiente, pa: ParametrosAgente, J: int | None = None) -> None:
        self.amb, self.pa, self.J = amb, pa, pa.J if J is None else J
        self.bloques_accion = pa.pasos_accion_voraz // amb.pasos_por_decision

    def _promedio(self, ctx: Contexto, rng, sesgos: Sesgos, accion: Accion | None) -> float:
        total = 0.0
        for _ in range(self.J):
            sim = Simulacion(ctx.raiz, sesgos, self.amb, self.pa, ctx.presupuesto, rng,
                             ctx.usados_reales, ctx.tiempos)
            bloque = 0
            while not sim.terminada:
                usar = accion is not None and bloque < self.bloques_accion and accion in sim.disponibles()
                sim.aplicar(accion if usar else Accion.NO_PERTURBAR)
                bloque += 1
            total += recompensa_de(sim, ctx)
        return total / self.J

    def elegir_sesgos(self, ctx: Contexto, rng) -> tuple[Sesgos, dict]:
        elegidos = [0, 0, 0]
        justificacion = {}
        for i, nombre in enumerate(("b_F", "b_A", "b_M")):
            promedios = {}
            for nivel in NIVELES:
                prueba = list(elegidos)
                prueba[i] = nivel
                promedios[nivel] = self._promedio(ctx, rng, Sesgos(*prueba), None)
            elegidos[i] = mejores(promedios, rng)
            justificacion[nombre] = {str(n): v for n, v in promedios.items()}
        return Sesgos(*elegidos), {"recompensa_promedio": justificacion}

    def elegir_accion(self, ctx: Contexto, rng) -> tuple[Accion, dict]:
        sesgos = ctx.raiz.menu.sesgos
        promedios = {a: self._promedio(ctx, rng, sesgos, a) for a in ctx.disponibles}
        return mejores(promedios, rng), {"recompensa_promedio": {a.value: v for a, v in promedios.items()}}


# ---------------------------------------------------------------- MCTS (sección 5)
class Nodo:
    __slots__ = ("hijos", "n", "total")

    def __init__(self) -> None:
        self.hijos: dict = {}
        self.n = 0
        self.total = 0.0

    @property
    def promedio(self) -> float:
        return self.total / self.n if self.n else 0.0


def seleccionar_uct(nodo: Nodo, opciones, C_p: float, rng: np.random.Generator):
    """Selección de la sección 5. Si hay opciones no probadas devuelve una de ellas al azar, porque
    se prueban primero (Kocsis y Szepesvári, 2006). Si no, la de mayor r̄_a + C_p sqrt(ln N / n_a),
    con N la suma de las visitas de las opciones, y empates al azar. Devuelve la opción y si es nueva."""
    no_probadas = [o for o in opciones if o not in nodo.hijos]
    if no_probadas:
        return _al_azar(no_probadas, rng), True
    N = sum(nodo.hijos[o].n for o in opciones)
    valores = {o: ucb(nodo.hijos[o].promedio, nodo.hijos[o].n, N, C_p) for o in opciones}
    return mejores(valores, rng), False


def eleccion_final(raiz: Nodo, rng: np.random.Generator):
    """La opción de la raíz más visitada; empates por mayor recompensa promedio y luego al azar."""
    maximo = max(h.n for h in raiz.hijos.values())
    return mejores({o: h.promedio for o, h in raiz.hijos.items() if h.n == maximo}, rng)


class MCTS:
    """MCTS con UCT (sección 5; Browne et al., 2012). En cada decisión se construye un árbol nuevo
    con K simulaciones internas. En t = 0 hay cuatro árboles sucesivos (decisión de Guillermo), uno
    para b_F, otro para b_A con el b_F elegido, otro para b_M y el último para la primera acción.
    En cada árbol, los sesgos aún no elegidos son niveles del árbol antes de las acciones, y en el
    despliegue se sortean de manera uniforme."""

    nombre = "mcts"
    indice = INDICE_MCTS
    usa_estimacion = True

    def __init__(self, amb: ParametrosAmbiente, pa: ParametrosAgente, K: int | None = None) -> None:
        self.amb, self.pa, self.K = amb, pa, pa.K if K is None else K

    def _arbol(self, ctx: Contexto, rng, fijos: list[int]) -> Nodo:
        raiz = Nodo()
        C_p = self.pa.C_p
        for _ in range(self.K):
            nodo, camino, expandido = raiz, [raiz], False
            niveles = list(fijos)
            # Selección y expansión en los niveles de los sesgos.
            while len(niveles) < 3 and not expandido:
                nivel, expandido = seleccionar_uct(nodo, NIVELES, C_p, rng)
                if expandido:
                    nodo.hijos[nivel] = Nodo()
                nodo = nodo.hijos[nivel]
                camino.append(nodo)
                niveles.append(nivel)
            while len(niveles) < 3:
                niveles.append(_al_azar(NIVELES, rng))
            sim = Simulacion(ctx.raiz, Sesgos(*niveles), self.amb, self.pa, ctx.presupuesto, rng,
                             ctx.usados_reales, ctx.tiempos)
            # Selección y expansión en los niveles de las acciones.
            while not expandido and not sim.terminada:
                accion, expandido = seleccionar_uct(nodo, sim.disponibles(), C_p, rng)
                if expandido:
                    nodo.hijos[accion] = Nodo()
                nodo = nodo.hijos[accion]
                camino.append(nodo)
                sim.aplicar(accion)
            # Despliegue con acciones uniformes entre las disponibles.
            while not sim.terminada:
                sim.aplicar(_al_azar(sim.disponibles(), rng))
            r = recompensa_de(sim, ctx)
            for n in camino:
                n.n += 1
                n.total += r
        return raiz

    @staticmethod
    def _justificacion(raiz: Nodo) -> dict:
        return {str(getattr(o, "value", o)): {"visitas": h.n, "recompensa_promedio": h.promedio}
                for o, h in raiz.hijos.items()}

    def elegir_sesgos(self, ctx: Contexto, rng) -> tuple[Sesgos, dict]:
        fijos: list[int] = []
        justificacion = {}
        for nombre in ("b_F", "b_A", "b_M"):
            arbol = self._arbol(ctx, rng, fijos)
            fijos.append(eleccion_final(arbol, rng))
            justificacion[nombre] = self._justificacion(arbol)
        return Sesgos(*fijos), justificacion

    def elegir_accion(self, ctx: Contexto, rng) -> tuple[Accion, dict]:
        arbol = self._arbol(ctx, rng, list(ctx.raiz.menu.sesgos))
        return eleccion_final(arbol, rng), self._justificacion(arbol)


# ---------------------------------------------------------------- configuración
METODOS = ("mcts", "voraz", "aleatorio")


def crear_metodo(nombre: str, amb: ParametrosAmbiente, pa: ParametrosAgente):
    """Método con la configuración de la sección 8.2."""
    if nombre == "mcts":
        return MCTS(amb, pa)
    if nombre == "voraz":
        return Voraz(amb, pa)
    if nombre == "aleatorio":
        return Aleatorio()
    raise ValueError(f"Método desconocido: {nombre}.")


__all__ = [
    "NIVELES", "INDICE_MCTS", "INDICE_VORAZ", "INDICE_ALEATORIO", "METODOS", "Aleatorio", "Voraz",
    "Nodo", "MCTS", "seleccionar_uct", "eleccion_final", "mejores", "recompensa_de", "crear_metodo",
]
