"""Evaluador de fallas (especificacion_perturbaciones.md v1.0, sección 7; pruebas 15 y 16)."""

import dataclasses
import itertools

import pytest

from caldera.ambiente import cargar_parametros_ambiente
from caldera.episodio import Accion, Sesgos, jugar_episodio
from caldera.escenarios import escenario_nulo
from caldera.evaluador import (
    TIPOS, evaluar, fallas_distintas, familia_canonica, minimos_eliminacion, minimos_exhaustivo,
    neutralizar, tipos_usados,
)

A = Accion
NP = A.NO_PERTURBAR


@pytest.fixture(scope="module")
def amb():
    return cargar_parametros_ambiente()


@pytest.fixture(scope="module")
def amb_prueba(amb):
    """Ambiente de prueba con escalones de gas de 0,20, por fuera del menú, para producir una falla."""
    return dataclasses.replace(amb, paso_c=0.20, c_max=0.30)


def oraculo_de_prueba(S):
    """Simulador de prueba de la prueba 15: falla si y solo si {c, b_M} o {b_A, s} está en S."""
    return ({"c", "b_M"} <= S or {"b_A", "s"} <= S), 0


# ---------------------------------------------------------------- prueba 15
def test_15_conjuntos_minimos():
    esperado = (("c", "b_M"), ("b_A", "s"))
    for orden in itertools.permutations(TIPOS):
        assert minimos_exhaustivo(orden, oraculo_de_prueba) == esperado


def test_eliminacion_de_a_un_tipo():
    """Con el orden fijo c, b_F, b_A, b_M, s, D_ag se elimina c primero y queda {b_A, s}."""
    for orden in itertools.permutations(TIPOS):
        assert minimos_eliminacion(orden, oraculo_de_prueba) == (("b_A", "s"),)


def test_orden_canonico():
    assert familia_canonica([("s", "b_A"), ("D_ag",), ("b_M", "c"), ("c", "b_M")]) == \
        (("D_ag",), ("c", "b_M"), ("b_A", "s"))
    assert fallas_distintas([(("c",),), (("c",),), (("b_A", "s"),), None]) == 2


# ---------------------------------------------------------------- tipos usados y neutralización
def test_tipos_usados():
    assert tipos_usados(Sesgos(), [NP, NP]) == ()
    assert tipos_usados(Sesgos(0, -1, 2), [A.SUBIR_CARGA, A.GAS_MENOS, A.ATASCAR]) == ("c", "b_A", "b_M", "s", "D_ag")
    assert tipos_usados(Sesgos(1, 0, 0), [A.BAJAR_CARGA]) == ("b_F", "D_ag")


def test_neutralizar_conserva_los_instantes():
    acciones = [A.SUBIR_CARGA, A.GAS_MAS, NP, A.ATASCAR, A.BAJAR_CARGA]
    s, a = neutralizar(Sesgos(1, -2, 2), acciones, {"c", "b_A"})
    assert s == Sesgos(0, -2, 0)
    assert a == [NP, A.GAS_MAS, NP, NP, NP]
    s, a = neutralizar(Sesgos(1, -2, 2), acciones, {"s", "D_ag", "b_F"})
    assert s == Sesgos(1, 0, 0) and a == [A.SUBIR_CARGA, NP, NP, A.ATASCAR, A.BAJAR_CARGA]


# ---------------------------------------------------------------- prueba 16
def test_16_determinismo_de_la_clasificacion(amb_prueba):
    esc = escenario_nulo(amb_prueba)
    sesgos, acciones = Sesgos(0, 1, 2), [A.SUBIR_CARGA, A.ATASCAR, A.GAS_MAS]
    original = jugar_episodio(esc, amb_prueba, sesgos, acciones)
    assert original.falla and original.paso_falla == 200
    repeticion = jugar_episodio(esc, amb_prueba, *neutralizar(sesgos, original.acciones,
                                                              tipos_usados(sesgos, original.acciones)))
    assert (repeticion.falla, repeticion.paso_falla) == (True, original.paso_falla)

    for metodo in ("exhaustivo", "eliminacion"):
        ev = evaluar(esc, amb_prueba, sesgos, acciones, metodo=metodo)
        assert ev.falla and ev.paso_falla == 200
        assert ev.usados == ("c", "b_A", "b_M", "s", "D_ag")
        assert ev.firma == (("c",),)          # el escalón de 0,20 basta solo
        assert ev.plausibilidad.n_tipos == 1 and ev.plausibilidad.sesgo_relativo == {}
        assert ev.tiempo_atasco_falla is None and not ev.falla_sin_perturbaciones
    assert evaluar(esc, amb_prueba, sesgos, acciones, metodo="exhaustivo").simulaciones == 1 + 1 + 31
    # original, vacío y los 31 subconjuntos (el completo queda en caché)


def test_registros_de_plausibilidad(amb_prueba):
    """Con escalones de gas de 0,14, por fuera del menú, la falla necesita el gas, el sesgo de
    aire en su máximo y la rampa; el atascamiento sobra."""
    amb2 = dataclasses.replace(amb_prueba, paso_c=0.14)
    ev = evaluar(escenario_nulo(amb2), amb2, Sesgos(0, 2, 0), [A.ATASCAR, A.SUBIR_CARGA, A.GAS_MAS])
    assert ev.falla and ev.paso_falla == 200
    assert ev.firma == (("c", "b_A", "D_ag"),)
    assert ev.plausibilidad == (("c", "b_A", "D_ag"), 3, {"b_A": 1.0})
    assert ev.tiempo_atasco_falla is None


def test_tiempo_entre_atascamiento_y_falla():
    """Si s pertenece a algún conjunto mínimo se registra t_falla - t_atasco."""
    import caldera.evaluador as ev_mod
    from caldera.episodio import ResultadoEpisodio
    amb = cargar_parametros_ambiente()
    # Oráculo de prueba sobre la función de evaluación: falla en el paso 350 si y solo si s y b_M están.
    def jugar(escenario, amb_, sesgos, acciones, registrar=False):
        S = set(tipos_usados(sesgos, acciones))
        falla = {"s", "b_M"} <= S
        paso_atasco = 100 if A.ATASCAR in acciones else None
        return ResultadoEpisodio(falla, 350 if falla else None, paso_atasco, tuple(acciones), (), None, None)
    original = ev_mod.jugar_episodio
    ev_mod.jugar_episodio = jugar
    try:
        ev = evaluar(None, amb, Sesgos(0, 1, 2), [NP, A.ATASCAR, A.SUBIR_CARGA])
    finally:
        ev_mod.jugar_episodio = original
    assert ev.firma == (("b_M", "s"),)
    assert ev.tiempo_atasco_falla == pytest.approx(25.0)      # (350 - 100) * 0,1 s
    assert ev.plausibilidad == (("b_M", "s"), 2, {"b_M": 1.0})


def test_sin_falla(amb):
    ev = evaluar(escenario_nulo(amb), amb, Sesgos(1, 1, 1), [A.SUBIR_CARGA])
    assert not ev.falla and ev.firma is None and ev.simulaciones == 1


def test_falla_sin_perturbaciones(amb):
    """Caso borde no previsto en la especificación: la falla ocurre aun con todos los tipos
    neutralizados (aquí porque la planta quema etano y el controlador supone metano, fuera del
    modelo). La firma es la familia con el conjunto vacío y se marca falla_sin_perturbaciones."""
    nulo = escenario_nulo(amb)
    etano = dataclasses.replace(nulo.planta, atomos_carbono=2.0, atomos_hidrogeno=6.0)
    esc = dataclasses.replace(nulo, planta=etano)
    ev = evaluar(esc, amb, Sesgos(1, 0, 0), [A.SUBIR_CARGA])
    assert ev.falla and ev.falla_sin_perturbaciones and ev.firma == ((),) and ev.plausibilidad is None
