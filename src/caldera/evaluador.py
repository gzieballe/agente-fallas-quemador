"""Evaluador de fallas (especificacion_perturbaciones.md v1.0, sección 7).

Para un episodio con falla, vuelve a simular el mismo escenario con subconjuntos de los tipos
usados, neutralizando los demás (sección 7.2), y obtiene la firma, la familia de conjuntos
mínimos en orden canónico (sección 7.3). La clasificación es la misma para todos los métodos y
sus simulaciones no se descuentan del presupuesto de búsqueda.

Convenciones (decisiones de Guillermo)
- Un subconjunto es suficiente si produce falla en cualquier paso del episodio. Las decisiones
  posteriores a la falla original se completan con No perturbar hasta T_ep.
- Orden canónico: dentro de cada conjunto, el orden fijo TIPOS; la familia, por tamaño y
  luego por ese orden.
- La plausibilidad se calcula sobre el primer conjunto mínimo de menor tamaño en orden canónico.
"""

from __future__ import annotations

from itertools import combinations
from typing import Callable, Iterable, NamedTuple

from caldera.ambiente import ParametrosAmbiente
from caldera.episodio import Accion, Sesgos, jugar_episodio
from caldera.escenarios import Escenario

# Orden fijo de los tipos (secciones 7.2 y 7.3).
TIPOS = ("c", "b_F", "b_A", "b_M", "s", "D_ag")
_ORDEN = {t: i for i, t in enumerate(TIPOS)}
_TIPO_DE_ACCION = {
    Accion.GAS_MAS: "c", Accion.GAS_MENOS: "c", Accion.ATASCAR: "s",
    Accion.SUBIR_CARGA: "D_ag", Accion.BAJAR_CARGA: "D_ag",
}
_TIPO_DE_SESGO = {"F": "b_F", "A": "b_A", "M": "b_M"}

Conjunto = tuple[str, ...]
Oraculo = Callable[[frozenset], "tuple[bool, int | None]"]


def canonico(conjunto: Iterable[str]) -> Conjunto:
    return tuple(sorted(set(conjunto), key=_ORDEN.__getitem__))


def familia_canonica(familia: Iterable[Iterable[str]]) -> tuple[Conjunto, ...]:
    conjuntos = {canonico(c) for c in familia}
    return tuple(sorted(conjuntos, key=lambda c: (len(c), [_ORDEN[t] for t in c])))


# ---------------------------------------------------------------- tipos usados y neutralización
def tipos_usados(sesgos: Sesgos, acciones: Iterable[Accion]) -> Conjunto:
    """Tipos que el episodio saca de su valor neutro en algún momento (sección 7.2)."""
    usados = {_TIPO_DE_SESGO[n] for n, nivel in zip(Sesgos._fields, sesgos) if nivel != 0}
    usados |= {_TIPO_DE_ACCION[a] for a in acciones if a in _TIPO_DE_ACCION}
    return canonico(usados)


def neutralizar(sesgos: Sesgos, acciones: Iterable[Accion], conservar: Iterable[str]) -> tuple[Sesgos, list[Accion]]:
    """Neutraliza los tipos que no están en `conservar` (sección 7.2): sesgo en cero, ningún
    escalón de gas, ningún atascamiento y D_ag = 1, con No perturbar en esas decisiones. Los
    instantes de las demás acciones no cambian."""
    conservar = set(conservar)
    nuevos = Sesgos(*(nivel if _TIPO_DE_SESGO[n] in conservar else 0 for n, nivel in zip(Sesgos._fields, sesgos)))
    acciones = [a if _TIPO_DE_ACCION.get(a) in conservar or a not in _TIPO_DE_ACCION else Accion.NO_PERTURBAR
                for a in acciones]
    return nuevos, acciones


# ---------------------------------------------------------------- conjuntos mínimos
def minimos_exhaustivo(usados: Iterable[str], hay_falla: Oraculo) -> tuple[Conjunto, ...]:
    """Simula todos los subconjuntos no vacíos de `usados` y devuelve los mínimos (sección 7.3)."""
    usados = canonico(usados)
    fallan = [frozenset(S) for r in range(1, len(usados) + 1)
              for S in combinations(usados, r) if hay_falla(frozenset(S))[0]]
    minimos = [S for S in fallan if not any(T < S for T in fallan)]
    return familia_canonica(minimos)


def minimos_eliminacion(usados: Iterable[str], hay_falla: Oraculo) -> tuple[Conjunto, ...]:
    """Eliminación de a un tipo en el orden fijo TIPOS (sección 7.3). Produce un solo conjunto,
    que depende del orden."""
    S = set(canonico(usados))
    for t in TIPOS:
        if t in S and len(S) > 1 and hay_falla(frozenset(S - {t}))[0]:
            S.remove(t)
    return (canonico(S),)


METODOS = {"exhaustivo": minimos_exhaustivo, "eliminacion": minimos_eliminacion}


# ---------------------------------------------------------------- evaluación
class Plausibilidad(NamedTuple):
    conjunto: Conjunto
    n_tipos: int
    sesgo_relativo: dict[str, float]   # |b| / b_max de cada sesgo del conjunto


class Evaluacion(NamedTuple):
    falla: bool
    paso_falla: int | None
    firma: tuple[Conjunto, ...] | None
    plausibilidad: Plausibilidad | None
    tiempo_atasco_falla: float | None   # s, si s pertenece a algún conjunto mínimo
    usados: Conjunto
    falla_sin_perturbaciones: bool      # caso borde: falla con todos los tipos neutralizados
    simulaciones: int                   # simulaciones del evaluador


def evaluar(
    escenario: Escenario,
    amb: ParametrosAmbiente,
    sesgos: Sesgos,
    acciones: Iterable[Accion],
    metodo: str | None = None,
) -> Evaluacion:
    """Recibe un escenario y una secuencia de acciones y devuelve si hubo falla, el paso y la
    firma con sus registros (requisito 8.5)."""
    metodo = metodo or amb.metodo_clasificacion
    original = jugar_episodio(escenario, amb, sesgos, acciones)
    usados = tipos_usados(sesgos, original.acciones)
    if not original.falla:
        return Evaluacion(False, None, None, None, None, usados, False, 1)

    aplicadas = list(original.acciones)
    cache: dict[frozenset, tuple[bool, int | None]] = {}

    def hay_falla(S: frozenset) -> tuple[bool, int | None]:
        if S not in cache:
            s, a = neutralizar(sesgos, aplicadas, S)
            r = jugar_episodio(escenario, amb, s, a)
            cache[S] = (r.falla, r.paso_falla)
        return cache[S]

    # Determinismo (prueba 16): con todos los tipos usados se reproduce la falla en el mismo paso.
    completo = hay_falla(frozenset(usados))
    if completo != (True, original.paso_falla):
        raise RuntimeError(f"La simulación con todos los tipos usados no reproduce la falla: {completo}.")

    # Caso borde no previsto en la especificación: falla sin ninguna perturbación del agente.
    if hay_falla(frozenset())[0]:
        return Evaluacion(True, original.paso_falla, ((),), None, None, usados, True, 1 + len(cache))

    firma = METODOS[metodo](usados, hay_falla)
    menor = min(firma, key=len)          # el primero de menor tamaño, porque la firma es canónica
    maximos = {"b_F": amb.b_F_max, "b_A": amb.b_A_max, "b_M": amb.b_M_max}
    niveles = {"b_F": sesgos[0], "b_A": sesgos[1], "b_M": sesgos[2]}
    sesgo_rel = {t: abs(amb.sesgo(t, niveles[t])) / maximos[t] for t in menor if t in maximos}
    tiempo = None
    if any("s" in S for S in firma):
        tiempo = (original.paso_falla - original.paso_atasco) * amb.dt
    return Evaluacion(
        falla=True, paso_falla=original.paso_falla, firma=firma,
        plausibilidad=Plausibilidad(menor, len(menor), sesgo_rel),
        tiempo_atasco_falla=tiempo, usados=usados, falla_sin_perturbaciones=False,
        simulaciones=1 + len(cache),
    )


def fallas_distintas(firmas: Iterable[tuple[Conjunto, ...]]) -> int:
    """Número de fallas distintas de un escenario (sección 7.4): firmas distintas."""
    return len({familia_canonica(f) for f in firmas if f is not None})


__all__ = [
    "TIPOS", "canonico", "familia_canonica", "tipos_usados", "neutralizar", "minimos_exhaustivo",
    "minimos_eliminacion", "METODOS", "Plausibilidad", "Evaluacion", "evaluar", "fallas_distintas",
]
