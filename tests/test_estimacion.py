"""Estimación de estado (especificacion_estimacion.md v1.0)."""

import copy
import dataclasses

import numpy as np
import pytest

from caldera.ambiente import cargar_parametros_ambiente
from caldera.estimacion import cargar_parametros_estimacion, creencia_inicial, nuevo_episodio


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
    assert np.array_equal(d.logw_O, c.logw_O) and np.array_equal(d.historia_H, c.historia_H)


def test_estado_inicial_es_el_equilibrio_nominal(amb, pe):
    from caldera.planta import estado_inicial
    e0 = estado_inicial(amb.controlador.planta_nominal)
    c = creencia_inicial(pe)
    assert np.all(c.F == e0.F) and np.all(c.A == e0.A) and np.all(c.H == e0.H)
    assert np.all(c.M == e0.M) and np.all(c.historia_H == e0.H)
    assert nuevo_episodio(c, pe).k == 0
