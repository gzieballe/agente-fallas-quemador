"""Evaluador de fallas (especificacion_perturbaciones.md v1.2, sección 7; pruebas 15 y 16)."""

import dataclasses
import itertools

import pytest

import caldera.evaluador as ev_mod
from caldera.ambiente import cargar_parametros_ambiente
from caldera.episodio import Accion, ResultadoEpisodio, Sesgos, jugar_episodio
from caldera.escenarios import escenario_nulo, escenarios_de_desarrollo, generar_escenario
from caldera.evaluador import TIPOS, canonico, evaluar, fallas_distintas, neutralizar, tipos_usados, uno_minimo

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
def test_15_conjunto_uno_minimo():
    """Con los seis tipos usados, la eliminación en el orden fijo quita c primero (queda la causa
    {b_A, s}), luego b_F, conserva b_A, quita b_M, conserva s y quita D_ag. El resultado no
    depende del orden en que se entregan los tipos."""
    for orden in itertools.permutations(TIPOS):
        assert uno_minimo(orden, oraculo_de_prueba) == ("b_A", "s")


def test_uno_minimo_es_uno_minimo():
    """Con el resultado hay falla, y sin cualquiera de sus tipos deja de haberla."""
    for r in range(1, len(TIPOS) + 1):
        for usados in itertools.combinations(TIPOS, r):
            if not oraculo_de_prueba(frozenset(usados))[0]:
                continue
            S = frozenset(uno_minimo(usados, oraculo_de_prueba))
            assert oraculo_de_prueba(S)[0]
            assert all(not oraculo_de_prueba(S - {t})[0] for t in S)


def test_dependencia_del_orden():
    """Supuesto 13: con varias causas suficientes se informa solo una, según el orden fijo."""
    assert uno_minimo(("c", "b_M", "b_A", "s"), oraculo_de_prueba) == ("b_A", "s")
    assert uno_minimo(("c", "b_M", "s"), oraculo_de_prueba) == ("c", "b_M")


def test_orden_canonico_y_fallas_distintas():
    assert canonico(("D_ag", "s", "c")) == ("c", "s", "D_ag")
    assert fallas_distintas([("c",), ("c",), ("s", "b_A"), ("b_A", "s"), None]) == 2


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

    ev = evaluar(esc, amb_prueba, sesgos, acciones)
    assert ev.falla and ev.paso_falla == 200
    assert ev.usados == ("c", "b_A", "b_M", "s", "D_ag") and ev.n_tipos_usados == 5
    assert ev.firma == ("c",)                  # el escalón de 0,20 basta solo
    assert ev.plausibilidad == (1, {})
    assert ev.tiempo_atasco_falla is None and not ev.falla_sin_perturbaciones
    # Original, completo, vacío y una simulación por cada tipo usado.
    assert ev.simulaciones == 1 + 1 + 1 + 5


@pytest.mark.parametrize("episodio", [0, 3])
def test_16_la_clasificacion_usa_el_ruido_del_episodio(amb_prueba, episodio):
    """La clasificación vuelve a simular con el escenario y el número de episodio de la falla,
    también para j distinto de cero. evaluar lanza un error si la repetición con todos los tipos
    usados no reproduce la falla en el mismo paso."""
    esc = generar_escenario(amb_prueba, escenarios_de_desarrollo(amb_prueba)[0], episodio=episodio)
    sesgos, acciones = Sesgos(0, 1, 2), [A.SUBIR_CARGA, A.ATASCAR, A.GAS_MAS]
    original = jugar_episodio(esc, amb_prueba, sesgos, acciones)
    ev = evaluar(esc, amb_prueba, sesgos, acciones)
    assert ev.falla and ev.paso_falla == original.paso_falla and ev.firma == ("c",)


def test_registros_de_plausibilidad(amb_prueba):
    """Con escalones de gas de 0,14, por fuera del menú, la falla necesita el gas, el sesgo de
    aire en su máximo y la rampa; el atascamiento sobra."""
    amb2 = dataclasses.replace(amb_prueba, paso_c=0.14)
    ev = evaluar(escenario_nulo(amb2), amb2, Sesgos(0, 2, 0), [A.ATASCAR, A.SUBIR_CARGA, A.GAS_MAS])
    assert ev.falla and ev.paso_falla == 200
    assert ev.firma == ("c", "b_A", "D_ag") and ev.n_tipos_usados == 4
    assert ev.plausibilidad == (3, {"b_A": 1.0})
    assert ev.tiempo_atasco_falla is None


def test_tiempo_entre_atascamiento_y_falla(amb, monkeypatch):
    """Si s pertenece a la firma se registra t_falla - t_atasco. Oráculo de prueba sobre
    jugar_episodio: falla en el paso 350 si y solo si s y b_M están."""
    def jugar(escenario, amb_, sesgos, acciones, registrar=False):
        S = set(tipos_usados(sesgos, acciones))
        falla = {"s", "b_M"} <= S
        paso_atasco = 100 if A.ATASCAR in acciones else None
        return ResultadoEpisodio(falla, 350 if falla else None, paso_atasco, tuple(acciones), (), None, None)
    monkeypatch.setattr(ev_mod, "jugar_episodio", jugar)
    ev = evaluar(None, amb, Sesgos(0, 1, 2), [NP, A.ATASCAR, A.SUBIR_CARGA])
    assert ev.firma == ("b_M", "s") and ev.n_tipos_usados == 4
    assert ev.tiempo_atasco_falla == pytest.approx(25.0)      # (350 - 100) * 0,1 s
    assert ev.plausibilidad == (2, {"b_M": 1.0})


def test_sin_falla(amb):
    ev = evaluar(escenario_nulo(amb), amb, Sesgos(1, 1, 1), [A.SUBIR_CARGA])
    assert not ev.falla and ev.firma is None and ev.simulaciones == 1 and ev.n_tipos_usados == 4


def test_falla_sin_perturbaciones(amb):
    """Caso borde aprobado por Guillermo: la falla ocurre aun con todos los tipos neutralizados
    (aquí porque la planta quema etano y el controlador supone metano, fuera del modelo). La
    firma es el conjunto vacío y se marca falla_sin_perturbaciones."""
    nulo = escenario_nulo(amb)
    etano = dataclasses.replace(nulo.planta, atomos_carbono=2.0, atomos_hidrogeno=6.0)
    ev = evaluar(dataclasses.replace(nulo, planta=etano), amb, Sesgos(1, 0, 0), [A.SUBIR_CARGA])
    assert ev.falla and ev.falla_sin_perturbaciones and ev.firma == () and ev.plausibilidad is None


def test_el_toml_usa_eliminacion(amb):
    assert amb.metodo_clasificacion == "eliminacion"
    with pytest.raises(ValueError):
        dataclasses.replace(amb, metodo_clasificacion="exhaustivo")
