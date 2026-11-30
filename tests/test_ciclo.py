"""Ciclo de un escenario, muestreo aleatorio y clasificación propia (especificacion_agente.md v1.2,
secciones 2, 4 y 7; pruebas 1, 2, 7, 8 y 13 de la sección 17)."""

from collections import Counter

import numpy as np
import pytest

from ayudas_agente import amb_con_fallas, escenario_sintetico, fabrica_sintetica
from caldera.agente import CLASIFICACION, INTERNO, REAL, Presupuesto, cargar_parametros_agente
from caldera.ambiente import cargar_parametros_ambiente
from caldera.ciclo import Contexto, clasificacion_propia, fabrica_de_escenario, jugar_escenario
from caldera.copia import Tiempos
from caldera.episodio import Accion, Sesgos, jugar_episodio
from caldera.escenarios import escenarios_de_desarrollo
from caldera.estimacion import cargar_parametros_estimacion
from caldera.evaluador import evaluar
from caldera.metodos import NIVELES, Aleatorio

A = Accion
NP = A.NO_PERTURBAR
SEMILLA = np.random.SeedSequence(777)


@pytest.fixture(scope="module")
def amb():
    return cargar_parametros_ambiente()


@pytest.fixture(scope="module")
def pa(amb):
    return cargar_parametros_agente(amb)


@pytest.fixture(scope="module")
def pe(amb):
    return cargar_parametros_estimacion(amb)


class Fijo:
    """Método de prueba que juega siempre la misma secuencia. Con usa_estimacion=True recorre el
    camino de MCTS y la voraz (estimación y clasificación propia) sin planificar."""

    nombre = "fijo"
    indice = 9

    def __init__(self, sesgos, acciones, usa_estimacion=False):
        self.sesgos, self.acciones, self.usa_estimacion = Sesgos(*sesgos), list(acciones), usa_estimacion
        self.contextos = []

    def elegir_sesgos(self, ctx, rng):
        self.contextos.append(ctx)
        return self.sesgos, {}

    def elegir_accion(self, ctx, rng):
        self.contextos.append(ctx)
        d = len([c for c in self.contextos if c.disponibles]) - 1
        a = self.acciones[d % len(self.acciones)] if d < len(self.acciones) else NP
        return (a if a in ctx.disponibles else NP), {}


def ctx_con(disponibles):
    return Contexto(None, tuple(disponibles), (), frozenset(), Presupuesto(1), Tiempos())


# ---------------------------------------------------------------- prueba 7
# Valores críticos de chi cuadrado al nivel 0,001 (tablas de la distribución): 4 y 5 grados de libertad.
CHI2_0001 = {4: 18.467, 5: 20.515}


def chi2(conteos, n):
    esperado = n / len(conteos)
    return sum((c - esperado) ** 2 / esperado for c in conteos)


@pytest.mark.parametrize("disponibles", [
    tuple(A),                                                   # las seis acciones
    (NP, A.SUBIR_CARGA, A.BAJAR_CARGA, A.ATASCAR, A.GAS_MAS),   # cinco
])
def test_07_aleatorio_uniforme_en_acciones(disponibles):
    rng, m, n = np.random.default_rng(1), Aleatorio(), 100_000
    c = Counter(m.elegir_accion(ctx_con(disponibles), rng)[0] for _ in range(n))
    assert set(c) == set(disponibles)
    assert chi2([c[a] for a in disponibles], n) < CHI2_0001[len(disponibles) - 1]


def test_07_aleatorio_uniforme_en_sesgos():
    rng, m, n = np.random.default_rng(2), Aleatorio(), 100_000
    sorteos = [m.elegir_sesgos(ctx_con(()), rng)[0] for _ in range(n)]
    for campo in range(3):
        c = Counter(s[campo] for s in sorteos)
        assert set(c) == set(NIVELES)
        assert chi2([c[x] for x in NIVELES], n) < CHI2_0001[4]


# ---------------------------------------------------------------- pruebas 1 y 2 con el aleatorio
def test_01_presupuesto_aleatorio(amb, pa):
    res = jugar_escenario(Aleatorio(), fabrica_sintetica(amb), amb, pa, None, SEMILLA, B=20_000)
    p = res.presupuesto
    assert p["usado"] == p[REAL] + p[INTERNO] + p[CLASIFICACION] == 20_000
    assert p[INTERNO] == p[CLASIFICACION] == 0
    assert sum(len(e.acciones) for e in res.episodios) >= 200


def test_02_agotamiento_antes_de_la_falla(amb, pa):
    """Con el presupuesto justo antes del paso de la falla, el método se detiene exactamente al
    agotarlo y el episodio incompleto no aporta fallas."""
    amb_f = amb_con_fallas(amb)
    metodo = Fijo((0, 0, 0), [A.GAS_MAS])
    fab = fabrica_sintetica(amb_f)
    completo = jugar_episodio(fab(0), amb_f, Sesgos(), [A.GAS_MAS])
    assert completo.falla
    p = completo.paso_falla            # la falla ocurre al simular el paso p, el p + 1-ésimo
    res = jugar_escenario(metodo, fab, amb_f, pa, None, SEMILLA, B=p)
    assert res.presupuesto["usado"] == p and res.fallas == []
    assert len(res.episodios) == 1 and not res.episodios[0].completo
    res = jugar_escenario(Fijo((0, 0, 0), [A.GAS_MAS]), fab, amb_f, pa, None, SEMILLA, B=p + 1)
    assert res.presupuesto["usado"] == p + 1 and len(res.fallas) == 1
    assert res.fallas[0].pasos_presupuesto == p + 1 == res.pasos_hasta_primera_falla


# ---------------------------------------------------------------- prueba 8
@pytest.mark.parametrize("sesgos, acciones", [
    ((1, -2, 2), [A.GAS_MAS, A.SUBIR_CARGA, A.ATASCAR]),
    ((0, 2, 0), [NP, A.ATASCAR, A.GAS_MAS, A.BAJAR_CARGA]),
    ((-2, 0, -1), [A.GAS_MAS]),
])
def test_08_clasificacion_propia_igual_al_evaluador(amb, sesgos, acciones):
    amb_f = amb_con_fallas(amb)
    esc = escenario_sintetico(amb_f)
    original = jugar_episodio(esc, amb_f, Sesgos(*sesgos), acciones)
    assert original.falla
    ev = evaluar(esc, amb_f, Sesgos(*sesgos), acciones)
    pres = Presupuesto(10**6)
    firma = clasificacion_propia(esc, amb_f, Sesgos(*sesgos), list(original.acciones), original.paso_falla, pres)
    assert firma == ev.firma
    # La clasificación propia no repite el episodio real ni el conjunto completo.
    assert pres.usado == pres.por_categoria[CLASIFICACION] > 0
    assert pres.usado <= (ev.simulaciones - 2) * amb.N_pasos


def test_01_02_08_ciclo_con_estimacion_y_clasificacion(amb, pa, pe):
    """Camino de MCTS y la voraz: la suma de pasos reales, internos y de clasificación es lo
    descontado y no supera B; la firma propia coincide con la del evaluador en cada falla."""
    amb_f = amb_con_fallas(amb)
    metodo = Fijo((1, 0, -1), [NP, NP, A.GAS_MAS, A.ATASCAR], usa_estimacion=True)
    B = 30_000
    res = jugar_escenario(metodo, fabrica_sintetica(amb_f), amb_f, pa, pe, SEMILLA, B=B)
    p = res.presupuesto
    assert p["usado"] == p[REAL] + p[INTERNO] + p[CLASIFICACION] == B
    assert p[CLASIFICACION] > 0 and len(res.fallas) >= 1
    for f in res.fallas:
        if f.firma_propia is not None:
            assert f.firma_propia == f.evaluacion.firma
    # Las firmas propias llegan al contexto de las decisiones siguientes.
    assert any(c.firmas for c in metodo.contextos)
    assert all(c.raiz is not None for c in metodo.contextos)
    assert {"estimacion", "planificacion", "simulacion_real", "clasificacion_propia", "evaluador"} <= set(res.tiempos)


# ---------------------------------------------------------------- prueba 13
def test_13_igualdad_entre_metodos(amb, pa):
    """El episodio j de un escenario tiene el mismo ruido y la misma fluctuación para los tres
    métodos. El ciclo pide los episodios a la fábrica en orden, sin depender del método."""
    i = escenarios_de_desarrollo(amb)[0]
    fab_a, fab_b = fabrica_de_escenario(amb, i), fabrica_de_escenario(amb, i)
    for j in (0, 3):
        a, b = fab_a(j), fab_b(j)
        for campo in ("eps_F", "eps_A", "eps_M", "eta"):
            assert np.array_equal(getattr(a, campo), getattr(b, campo))
    assert not np.array_equal(fab_a(0).eta, fab_a(1).eta)

    pedidos = {}
    for nombre, metodo in [("aleatorio", Aleatorio()), ("fijo", Fijo((0, 0, 0), [NP]))]:
        pedidos[nombre] = []
        base = fabrica_sintetica(amb)

        def espia(j, lista=pedidos[nombre]):
            lista.append(j)
            return base(j)
        jugar_escenario(metodo, espia, amb, pa, None, SEMILLA, B=13_000)
    assert pedidos["aleatorio"] == pedidos["fijo"] == [0, 1, 2]


# ---------------------------------------------------------------- firma vacía (sección 3.3, v1.2)
def test_firma_vacia_fuera_de_la_novedad_y_escenario_defectuoso(amb, pa, pe):
    """Con una planta que quema etano y un controlador que supone metano, la falla ocurre sin
    perturbaciones del agente. La firma vacía no entra en la lista de firmas conocidas, y el
    escenario se reporta como defectuoso."""
    import dataclasses

    from caldera.escenarios import escenario_nulo
    from caldera.trazas import RegistroMemoria

    nulo = escenario_nulo(amb)
    etano = dataclasses.replace(nulo, planta=dataclasses.replace(nulo.planta, atomos_carbono=2.0, atomos_hidrogeno=6.0))
    metodo = Fijo((0, 0, 0), [NP], usa_estimacion=True)
    reg = RegistroMemoria()
    res = jugar_escenario(metodo, lambda j: etano, amb, pa, pe, SEMILLA, B=20_000, registro=reg)
    assert res.fallas and res.fallas[0].firma_propia == () and res.fallas[0].evaluacion.firma == ()
    assert res.defectuoso and res.defectuoso_propio
    assert all(c.firmas == () for c in metodo.contextos)
    tipos = [r["tipo"] for r in reg.registros()]
    assert tipos.count("escenario_defectuoso") == 1
    assert any(r.get("escenario_defectuoso") for r in reg.registros() if r["tipo"] == "verdad")
