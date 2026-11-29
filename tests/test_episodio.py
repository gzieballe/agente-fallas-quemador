"""Episodio e interfaz (especificacion_perturbaciones.md v1.2, sección 5; pruebas 1, 2 y 8 a 14)."""

import copy
import dataclasses

import numpy as np
import pytest

from caldera.ambiente import cargar_parametros_ambiente
from caldera.episodio import (
    CAMPOS_OBSERVADOS, Accion, InterfazAgente, Observacion, Sesgos, acciones_disponibles, avanzar,
    iniciar_episodio, jugar_episodio,
)
from caldera.escenarios import escenario_nulo, escenarios_de_desarrollo, generar_escenario
from caldera.lazo_cerrado import simular_lazo

A = Accion
NP = A.NO_PERTURBAR


@pytest.fixture(scope="module")
def amb():
    return cargar_parametros_ambiente()


@pytest.fixture(scope="module")
def esc(amb):
    return generar_escenario(amb, escenarios_de_desarrollo(amb)[0], episodio=0)


def jugar_politica(esc, amb, preferida, decisiones):
    """Elige `preferida` mientras se ofrezca y No perturbar en otro caso."""
    e = iniciar_episodio(esc, amb, Sesgos())
    obs = []
    for _ in range(decisiones):
        e, o = avanzar(e, preferida if preferida in acciones_disponibles(e, amb) else NP, esc, amb)
        obs.append(o)
    return e, obs


def concatenar(resultado, campo):
    return np.concatenate([getattr(o, campo) for o in resultado.observaciones])


def secuencia_mixta():
    """Usa los seis tipos: rampas, escalones de gas y atascamiento (los sesgos van aparte)."""
    return [A.SUBIR_CARGA, A.SUBIR_CARGA, NP, A.GAS_MAS, A.BAJAR_CARGA, NP, NP, A.ATASCAR, NP,
            A.BAJAR_CARGA, NP, NP, NP, NP, NP, A.GAS_MENOS, A.SUBIR_CARGA]


# ---------------------------------------------------------------- prueba 1, segunda parte
def test_01_episodio_neutro_reproduce_el_lazo_bit_a_bit(amb):
    """Con ruido nulo, fluctuación nula, sesgos cero y No perturbar, el episodio es el lazo
    cerrado actual con D_k = 1."""
    r = jugar_episodio(escenario_nulo(amb), amb, Sesgos(), [], registrar=True)
    tr = simular_lazo(np.ones(amb.N_pasos), amb.controlador.planta_nominal, amb.controlador)
    for campo in ("F_med", "A_med", "M_med", "lam_sp", "P_F", "P_A", "C_F", "C_A"):
        assert np.array_equal(concatenar(r, campo), getattr(tr, campo)), campo
    assert np.array_equal(concatenar(r, "u"), tr.u[:-1])
    assert np.array_equal(r.traza["lam"], tr.lam)
    assert r.estado_final.lazo == tr.estado_final


@pytest.mark.parametrize("ruido", [False, True])
def test_episodio_coincide_con_simular_lazo_con_las_mismas_secuencias(amb, esc, ruido):
    """El episodio con acciones, ruido y fluctuación es simular_lazo con las secuencias resultantes."""
    e = esc if ruido else dataclasses.replace(esc, eps_F=0 * esc.eps_F, eps_A=0 * esc.eps_A,
                                              eps_M=0 * esc.eps_M, eta=0 * esc.eta)
    r = jugar_episodio(e, amb, Sesgos(1, -2, 2), secuencia_mixta(), registrar=True)
    N = len(r.traza["lam"])
    o0 = r.observaciones[0]
    tr = simular_lazo(concatenar(r, "D"), e.planta, amb.controlador, c=r.traza["c"],
                      b_F=o0.b_F, b_A=o0.b_A, b_M=o0.b_M, atascado=r.traza["atascado"],
                      eps_F=e.eps_F[:N], eps_A=e.eps_A[:N], eps_M=e.eps_M[:N])
    for campo in ("F_med", "A_med", "M_med", "C_F", "C_A"):
        assert np.array_equal(concatenar(r, campo), getattr(tr, campo)), campo
    assert np.array_equal(r.traza["lam"], tr.lam)


# ---------------------------------------------------------------- prueba 2
def test_02_reproducibilidad(amb, esc):
    a = jugar_episodio(esc, amb, Sesgos(-1, 1, 0), secuencia_mixta(), registrar=True)
    b = jugar_episodio(esc, amb, Sesgos(-1, 1, 0), secuencia_mixta(), registrar=True)
    for campo in CAMPOS_OBSERVADOS:
        assert np.array_equal(concatenar(a, campo), concatenar(b, campo))
    for campo in a.traza:
        assert np.array_equal(a.traza[campo], b.traza[campo])
    assert a.estado_final == b.estado_final


def test_02_episodios_distintos_dan_trayectorias_distintas(amb, esc):
    """Mismo escenario y acciones con otro número de episodio: otras secuencias, otra trayectoria."""
    otro = generar_escenario(amb, esc.indice, episodio=1)
    a = jugar_episodio(esc, amb, Sesgos(-1, 1, 0), secuencia_mixta())
    b = jugar_episodio(otro, amb, Sesgos(-1, 1, 0), secuencia_mixta())
    assert not np.array_equal(concatenar(a, "M_med"), concatenar(b, "M_med"))
    assert not np.array_equal(concatenar(a, "D"), concatenar(b, "D"))


def test_estado_inmutable_copiable_y_avanzar_puro(amb, esc):
    e = iniciar_episodio(esc, amb, Sesgos(0, 1, -1))
    e, _ = avanzar(e, A.SUBIR_CARGA, esc, amb)
    copia = copy.deepcopy(e)
    assert copia == e
    with pytest.raises(dataclasses.FrozenInstanceError):
        e.k = 0
    x, ox = avanzar(e, A.GAS_MAS, esc, amb)
    y, oy = avanzar(copia, A.GAS_MAS, esc, amb)
    assert x == y and e == copia and np.array_equal(ox.M_med, oy.M_med)


def test_tiempos_y_decision_inicial(amb, esc):
    """60 decisiones en t = 0, ..., 590 s; en t = 0 se fijan los sesgos y se elige una acción."""
    r = jugar_episodio(esc, amb, Sesgos(), [A.GAS_MAS])
    assert len(r.observaciones) == 60
    assert [int(o.k[0]) for o in r.observaciones] == list(range(0, 6000, 100))
    assert r.observaciones[0].c == 0.01
    assert r.estado_final.terminado and r.estado_final.k == 6000


# ---------------------------------------------------------------- prueba 8
@pytest.mark.parametrize("eta, accion", [(0.5, A.SUBIR_CARGA), (-0.5, A.BAJAR_CARGA)])
def test_08_recorte_de_la_demanda(amb, eta, accion):
    e = dataclasses.replace(escenario_nulo(amb), eta=np.full(amb.N_pasos, eta))
    _, obs = jugar_politica(e, amb, accion, 20)    # el controlador lanzaría error fuera de rango
    D = np.concatenate([o.D for o in obs])
    assert np.all((D >= amb.D_min) & (D <= amb.D_max))
    if eta > 0:
        assert D.max() == amb.D_max
    else:
        assert D.min() == amb.D_min


def test_demanda_con_fluctuacion(amb, esc):
    r = jugar_episodio(esc, amb, Sesgos(), [])
    D = concatenar(r, "D")
    assert np.array_equal(D, np.clip(1.0 + esc.eta[: len(D)], amb.D_min, amb.D_max))


# ---------------------------------------------------------------- prueba 9
def test_09_rampas(amb):
    final, obs = jugar_politica(escenario_nulo(amb), amb, A.SUBIR_CARGA, 9)
    D_ag = np.concatenate([o.D_ag for o in obs] + [[final.D_ag]])
    llega = int(np.argmax(D_ag == amb.D_max))
    assert llega > 0 and np.all(D_ag[llega:] == amb.D_max)
    dif = np.diff(D_ag[: llega + 1])
    assert D_ag[0] == 1.0
    assert np.all(np.abs(dif[:-1] - amb.paso_D) <= 1e-12)
    assert 0 < dif[-1] <= amb.paso_D + 1e-12            # último paso, parcial hasta D_max
    # A D_max ya no se ofrece subir.
    assert [o.accion for o in obs] == [A.SUBIR_CARGA] * 5 + [NP] * 4
    assert A.SUBIR_CARGA not in acciones_disponibles(final, amb)


def test_bajar_carga_hasta_D_min(amb):
    final, _ = jugar_politica(escenario_nulo(amb), amb, A.BAJAR_CARGA, 12)
    assert final.D_ag == amb.D_min and A.BAJAR_CARGA not in acciones_disponibles(final, amb)


# ---------------------------------------------------------------- prueba 10
def test_10_escalones_de_gas(amb):
    nulo = escenario_nulo(amb)
    e = iniciar_episodio(nulo, amb, Sesgos())
    e, _ = avanzar(e, A.GAS_MAS, nulo, amb)
    for _ in range(11):   # hasta 110 s después del escalón no se ofrece ninguno de los dos
        disponibles = acciones_disponibles(e, amb)
        assert A.GAS_MAS not in disponibles and A.GAS_MENOS not in disponibles
        with pytest.raises(ValueError):
            avanzar(e, A.GAS_MAS, nulo, amb)
        e, _ = avanzar(e, NP, nulo, amb)
    assert A.GAS_MAS in acciones_disponibles(e, amb)   # a los 120 s
    # Política que sube el gas siempre que puede: escalones en t = 0, 120, ..., 480 s, así que
    # en 600 s c llega a 0,05.
    final, obs = jugar_politica(nulo, amb, A.GAS_MAS, amb.N_decisiones)
    assert [i for i, o in enumerate(obs) if o.accion is A.GAS_MAS] == [0, 12, 24, 36, 48]
    assert max(o.c for o in obs) == pytest.approx(0.05, abs=1e-15)
    # |c| nunca supera c_max: con 7 escalones (c = 0,07) ya no se ofrece otro, en ningún sentido el octavo.
    for nivel, prohibida in ((7, A.GAS_MAS), (-7, A.GAS_MENOS)):
        e = dataclasses.replace(iniciar_episodio(nulo, amb, Sesgos()), nivel_c=nivel)
        assert prohibida not in acciones_disponibles(e, amb)
        assert abs(nivel * amb.paso_c) <= amb.c_max


# ---------------------------------------------------------------- prueba 11
def test_11_damper(amb, esc):
    r = jugar_episodio(esc, amb, Sesgos(), [A.SUBIR_CARGA, A.ATASCAR, A.SUBIR_CARGA, NP, A.BAJAR_CARGA],
                       registrar=True)
    k_a = r.paso_atasco
    assert k_a == 100
    A_real = r.traza["A"]                 # A_k al inicio de cada paso
    assert np.all(A_real[k_a + 1:] == A_real[k_a + 1])
    assert A_real[k_a + 1] == A_real[k_a]   # A_{k+1} = A_k desde el paso del atascamiento
    assert r.estado_final.lazo.planta.A == A_real[k_a]
    e = iniciar_episodio(esc, amb, Sesgos())
    e, _ = avanzar(e, A.ATASCAR, esc, amb)
    assert A.ATASCAR not in acciones_disponibles(e, amb)
    with pytest.raises(ValueError):
        avanzar(e, A.ATASCAR, esc, amb)


# ---------------------------------------------------------------- prueba 12
def test_12_sesgos(amb, esc):
    for invalido in [Sesgos(3, 0, 0), Sesgos(0, -3, 0), (0, 0, 0.5)]:
        with pytest.raises(ValueError):
            iniciar_episodio(esc, amb, invalido)
    valores = set()
    for nivel in amb.niveles_validos:
        r = jugar_episodio(esc, amb, Sesgos(nivel, nivel, nivel), secuencia_mixta())
        primero = r.observaciones[0]
        for o in r.observaciones:
            assert (o.b_F, o.b_A, o.b_M) == (primero.b_F, primero.b_A, primero.b_M)
        valores.add(primero.b_M)
    assert valores == {-0.003, -0.0015, 0.0, 0.0015, 0.003}


# ---------------------------------------------------------------- prueba 13
PROHIBIDOS = {"F", "A", "H", "M", "lam", "o2_eq", "entrada_analizador", "eta", "eps_F", "eps_A", "eps_M",
              "tau_F", "tau_A", "tau_H", "tau_M", "theta", "theta_ef", "planta", "lazo", "escenario", "traza"}


def test_13_observacion(amb, esc):
    assert not set(Observacion._fields) & PROHIBIDOS
    interfaz = InterfazAgente(esc, amb)
    interfaz.iniciar(Sesgos(1, 1, 1))
    while not interfaz.terminado:
        obs = interfaz.avanzar(interfaz.acciones_disponibles()[0])
        assert isinstance(obs, Observacion)
        for valor in obs:
            assert not hasattr(valor, "planta") and not hasattr(valor, "tau_A")
        assert obs.falla is None or obs.terminado
    assert obs.falla is not None


# ---------------------------------------------------------------- prueba 14
def test_14_fin_por_falla(amb, esc):
    e = iniciar_episodio(esc, amb, Sesgos())
    for _ in range(5):
        e, o = avanzar(e, NP, esc, amb)
        assert o.falla is None
    e = dataclasses.replace(e, nivel_c=20)                       # c = 0,20 por fuera del menú
    assert e.nivel_c * amb.paso_c == pytest.approx(0.20)
    e, o = avanzar(e, NP, esc, amb)
    assert e.terminado and o.terminado and o.falla
    assert e.paso_falla == 500 == o.paso_falla and o.k[-1] == 500 and len(o.k) == 1
    with pytest.raises(RuntimeError):
        avanzar(e, NP, esc, amb)
