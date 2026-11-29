"""Estimación de estado (especificacion_estimacion.md v1.0)."""

import copy
import dataclasses

import numpy as np
import pytest

from caldera.ambiente import cargar_parametros_ambiente
from caldera.episodio import Accion, Sesgos, avanzar, iniciar_episodio
from caldera.escenarios import escenario_nulo, escenarios_de_desarrollo, generar_escenario
from caldera.estimacion import (
    bloque_de, cadenas_de_un_punto, cargar_parametros_estimacion, creencia_inicial, estado_nominal,
    nuevo_episodio, simular_cadenas,
)

A = Accion
NP = A.NO_PERTURBAR
# Excitación de la sección 8: subir la carga 30 s desde t = 60 s y gas +1 % en t = 300 s.
EXCITACION = [NP] * 6 + [A.SUBIR_CARGA] * 3 + [NP] * 21 + [A.GAS_MAS]
# Secuencia con los seis tipos, para probar las cadenas en todos sus casos.
MIXTA = [A.SUBIR_CARGA, A.SUBIR_CARGA, NP, A.GAS_MAS, A.BAJAR_CARGA, NP, NP, A.ATASCAR, NP,
         A.BAJAR_CARGA, NP, NP, NP, NP, NP, A.GAS_MENOS, A.SUBIR_CARGA]


@pytest.fixture(scope="module")
def amb():
    return cargar_parametros_ambiente()


@pytest.fixture(scope="module")
def pe(amb):
    return cargar_parametros_estimacion(amb)


# ---------------------------------------------------------------- grillas (sección 4.1)
def test_grillas(pe):
    assert (len(pe.tau_F), len(pe.tau_A), len(pe.tau_H), len(pe.tau_M)) == (30, 30, 5, 8)
    assert pe.tau_F[0] == 0.3 and pe.tau_F[-1] == 2.0 and pe.tau_A[0] == 3.0 and pe.tau_A[-1] == 10.0
    assert pe.tau_H[0] == 0.6 and pe.tau_H[-1] == 1.2 and pe.tau_M[0] == 2.2 and pe.tau_M[-1] == 4.3
    assert np.allclose(np.diff(pe.tau_F), np.diff(pe.tau_F)[0])
    # theta: logarítmica de 4 a 60 s, redondeada a pasos enteros, sin repetidos.
    assert len(pe.n) == 25 and len(np.unique(pe.n)) == 25 and pe.n[0] == 40 and pe.n[-1] == 600
    razones = pe.n[1:] / pe.n[:-1]
    assert np.allclose(razones, (60 / 4) ** (1 / 24), rtol=0.02)
    assert np.array_equal(pe.theta, pe.n * pe.dt)
    assert pe.puntos_oxigeno == 5 * 25 * 8 == 1000 and pe.n_max == 600


def test_producto_del_oxigeno(pe):
    combos = set(zip(pe.iH.tolist(), pe.iT.tolist(), pe.iM.tolist()))
    assert len(combos) == pe.puntos_oxigeno


# ---------------------------------------------------------------- prueba 8
def test_08_creencia_inicial(pe):
    c = creencia_inicial(pe)
    for w in c.pesos:
        assert np.all(w == w[0])
        assert abs(w.sum() - 1) < 1e-12


def test_creencia_inmutable_y_copiable(pe):
    c = creencia_inicial(pe)
    with pytest.raises(dataclasses.FrozenInstanceError):
        c.k = 3
    with pytest.raises(ValueError):
        c.logw_F[0] = 0.0
    d = copy.deepcopy(c)
    assert np.array_equal(d.logw_O, c.logw_O) and np.array_equal(d.estado.historia_H, c.estado.historia_H)


def test_estado_inicial_es_el_equilibrio_nominal(amb, pe):
    from caldera.planta import estado_inicial
    e0 = estado_inicial(amb.controlador.planta_nominal)
    c = creencia_inicial(pe)
    e = c.estado
    assert np.all(e.F == e0.F) and np.all(e.A == e0.A) and np.all(e.H == e0.H)
    assert np.all(e.M == e0.M) and np.all(e.historia_H == e0.H)
    assert nuevo_episodio(c, pe).k == 0


# ---------------------------------------------------------------- cadenas (sección 3)
def jugar_y_reconstruir(esc, amb, pe, sesgos, acciones, decisiones=60):
    """Juega el episodio bloque a bloque y reconstruye las cadenas con los parámetros verdaderos.
    Devuelve pares (estado real de la planta, estado reconstruido) al final de cada bloque."""
    p = esc.planta
    pc = cadenas_de_un_punto(pe, p.tau_F, p.tau_A, p.tau_H, p.n, p.tau_M)
    rec = estado_nominal(pe, pc)
    e = iniciar_episodio(esc, amb, sesgos)
    acciones = list(acciones) + [NP] * (decisiones - len(acciones))
    pares = []
    for accion in acciones[:decisiones]:
        e, obs = avanzar(e, accion, esc, amb)
        rec, _ = simular_cadenas(pc, rec, bloque_de(obs), pe)
        pares.append((e.lazo.planta, rec))
        if e.terminado:
            break
    return pares


def diferencias(real, rec, n):
    cola_rec = rec.historia_H[0, -n:]
    return {
        "F": abs(real.F - rec.F[0]), "A": abs(real.A - rec.A[0]), "H": abs(real.H - rec.H[0]),
        "M": abs(real.M - rec.M[0]), "cola": float(np.max(np.abs(np.array(real.cola) - cola_rec))),
    }


def test_cadenas_sin_ruido_reproducen_la_planta(amb, pe):
    """Con ruido y fluctuación nulos y los parámetros verdaderos, las cadenas reproducen la
    planta con error menor que 1e-12, incluidos sesgos, escalones de gas, rampas y atascamiento."""
    real = generar_escenario(amb, escenarios_de_desarrollo(amb)[0], episodio=0)
    esc = escenario_nulo(amb, planta=real.planta)
    for real_e, rec in jugar_y_reconstruir(esc, amb, pe, Sesgos(1, -2, 2), MIXTA, decisiones=25):
        for nombre, d in diferencias(real_e, rec, real.planta.n).items():
            assert d <= 1e-12, nombre


def test_06_estado_reconstruido(amb, pe):
    """Prueba 6. Con ruido y fluctuación del episodio y los parámetros verdaderos, H_k, M_k y la
    cola reconstruidos coinciden con los reales con error absoluto menor que 5 sigma_M."""
    for i in escenarios_de_desarrollo(amb)[:2]:
        esc = generar_escenario(amb, i, episodio=0)
        for real_e, rec in jugar_y_reconstruir(esc, amb, pe, Sesgos(1, -1, 2), EXCITACION):
            d = diferencias(real_e, rec, esc.planta.n)
            assert max(d["H"], d["M"], d["cola"]) < 5 * amb.sigma_M, (i, d)
