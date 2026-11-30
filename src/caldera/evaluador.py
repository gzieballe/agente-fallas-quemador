"""Evaluador de fallas (especificacion_perturbaciones.md v1.2, sección 7).

Para un episodio con falla, parte del conjunto de los tipos usados y lo reduce por eliminación
de a un tipo, en el orden fijo TIPOS, volviendo a simular el mismo escenario con los demás tipos
neutralizados (secciones 7.2 y 7.3). El resultado es un conjunto 1-mínimo (Zeller y Hildebrandt,
2002), que es la firma de la falla. La clasificación es la misma para todos los métodos y sus
simulaciones no se descuentan del presupuesto de búsqueda.

Convenciones (decisiones de Guillermo)
- Un subconjunto es suficiente si produce falla en cualquier paso del episodio. Las decisiones
  posteriores a la falla original se completan con No perturbar hasta T_ep.
- Si la falla ocurre aun con todos los tipos neutralizados, la firma es el conjunto vacío y se
  marca falla_sin_perturbaciones.
- La firma se escribe en el orden fijo TIPOS.
"""

from __future__ import annotations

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
    """Conjunto escrito en el orden fijo TIPOS."""
    return tuple(sorted(set(conjunto), key=_ORDEN.__getitem__))


# ---------------------------------------------------------------- tipos usados y neutralización
def tipo_de_accion(accion: Accion) -> str | None:
    """Tipo de perturbación que mueve una acción, o None para No perturbar."""
    return _TIPO_DE_ACCION.get(accion)


def tipos_de_sesgos(sesgos: Sesgos) -> set[str]:
    """Tipos de los sesgos distintos de cero."""
    return {_TIPO_DE_SESGO[n] for n, nivel in zip(Sesgos._fields, sesgos) if nivel != 0}


def tipos_usados(sesgos: Sesgos, acciones: Iterable[Accion]) -> Conjunto:
    """Tipos que el episodio saca de su valor neutro en algún momento (sección 7.2)."""
    usados = tipos_de_sesgos(sesgos)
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


# ---------------------------------------------------------------- conjunto 1-mínimo
def uno_minimo(usados: Iterable[str], hay_falla: Oraculo) -> Conjunto:
    """Eliminación de a un tipo en el orden fijo TIPOS (sección 7.3). Supone que con `usados`
    hay falla. Devuelve un conjunto 1-mínimo, que depende del orden si hay varias causas
    suficientes (supuesto 13)."""
    S = set(canonico(usados))
    for t in TIPOS:
        if t in S and len(S) > 1 and hay_falla(frozenset(S - {t}))[0]:
            S.remove(t)
    return canonico(S)


def firma_por_eliminacion(usados: Iterable[str], hay_falla: Oraculo) -> tuple[Conjunto, bool]:
    """Firma de una falla cuyo conjunto completo de tipos usados ya se sabe que falla. Primero se
    prueba el conjunto vacío (falla sin perturbaciones del agente, firma ()) y luego la eliminación
    de a uno. Devuelve la firma y si la falla ocurre sin perturbaciones. La usan el evaluador y la
    clasificación propia de los métodos (especificacion_agente.md, sección 4.3), con las mismas
    preguntas al oráculo en el mismo orden."""
    if hay_falla(frozenset())[0]:
        return (), True
    return uno_minimo(usados, hay_falla), False


# ---------------------------------------------------------------- evaluación
class Plausibilidad(NamedTuple):
    n_tipos: int                       # tipos del conjunto 1-mínimo
    sesgo_relativo: dict[str, float]   # |b| / b_max de cada sesgo del conjunto


class Evaluacion(NamedTuple):
    falla: bool
    paso_falla: int | None
    firma: Conjunto | None              # conjunto 1-mínimo; () si falla sin perturbaciones
    plausibilidad: Plausibilidad | None
    n_tipos_usados: int                 # tipos usados en el episodio (sección 7.5)
    tiempo_atasco_falla: float | None   # s, si s pertenece a la firma
    usados: Conjunto
    falla_sin_perturbaciones: bool      # falla con todos los tipos neutralizados
    simulaciones: int                   # simulaciones del evaluador


def evaluar(
    escenario: Escenario,
    amb: ParametrosAmbiente,
    sesgos: Sesgos,
    acciones: Iterable[Accion],
) -> Evaluacion:
    """Recibe un escenario y una secuencia de acciones y devuelve si hubo falla, el paso y la
    firma con sus registros (requisito 8.5)."""
    original = jugar_episodio(escenario, amb, sesgos, acciones)
    usados = tipos_usados(sesgos, original.acciones)
    if not original.falla:
        return Evaluacion(False, None, None, None, len(usados), None, usados, False, 1)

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

    # Falla sin ninguna perturbación del agente (decisión de Guillermo), o firma 1-mínima.
    firma, sin_perturbaciones = firma_por_eliminacion(usados, hay_falla)
    if sin_perturbaciones:
        return Evaluacion(True, original.paso_falla, (), None, len(usados), None, usados, True, 1 + len(cache))
    maximos = {"b_F": amb.b_F_max, "b_A": amb.b_A_max, "b_M": amb.b_M_max}
    niveles = {"b_F": sesgos[0], "b_A": sesgos[1], "b_M": sesgos[2]}
    sesgo_rel = {t: abs(amb.sesgo(t, niveles[t])) / maximos[t] for t in firma if t in maximos}
    tiempo = (original.paso_falla - original.paso_atasco) * amb.dt if "s" in firma else None
    return Evaluacion(
        falla=True, paso_falla=original.paso_falla, firma=firma,
        plausibilidad=Plausibilidad(len(firma), sesgo_rel), n_tipos_usados=len(usados),
        tiempo_atasco_falla=tiempo, usados=usados, falla_sin_perturbaciones=False,
        simulaciones=1 + len(cache),
    )


def fallas_distintas(firmas: Iterable[Conjunto | None]) -> int:
    """Número de fallas distintas de un escenario (sección 7.4): firmas distintas."""
    return len({canonico(f) for f in firmas if f is not None})


__all__ = [
    "TIPOS", "canonico", "tipo_de_accion", "tipos_de_sesgos", "tipos_usados", "neutralizar", "uno_minimo", "firma_por_eliminacion",
    "Plausibilidad", "Evaluacion", "evaluar", "fallas_distintas",
]
