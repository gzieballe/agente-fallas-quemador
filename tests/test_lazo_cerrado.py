"""Pruebas del lazo cerrado (especificacion_controlador.md v1.0, sección 8, pruebas 3, 5 a 12)."""

import copy

import numpy as np
import pytest

from caldera.controlador import cargar_parametros_controlador
from caldera.lazo_cerrado import escalon, estado_inicial_lazo, paso_lazo, simular_lazo
from caldera.planta import PERTURBACIONES_NEUTRAS as NEUTRAS
from caldera.planta import Consignas, Perturbaciones, medir, paso

T_ESCALON = 60.0      # s, instante de los escalones de las pruebas 5 a 12
VENTANA = 10.0        # s, ventana de las pruebas 5 y 6
CORTA = 900.0         # s, pruebas 5, 6 y 10
LARGA = 1500.0        # s, pruebas 7, 8 y 12


@pytest.fixture
def pc(params):
    return cargar_parametros_controlador(planta_nominal=params)


def k_de(t, p):
    return int(round(t / p.dt))


def sin_enrollamiento(tr, pc):
    """Prueba 9, primera parte: -L <= u_k <= L en todo paso."""
    return bool(np.all((tr.u >= -pc.L) & (tr.u <= pc.L)))


# ---------------------------------------------------------------- prueba 3
def test_03_equilibrio_en_lazo_cerrado(params, pc):
    tr = simular_lazo(np.ones(3000), params, pc)
    for serie in (tr.F, tr.A, tr.H, tr.M, tr.u):
        assert np.max(np.abs(serie - serie[0])) <= 1e-12
    cola0 = estado_inicial_lazo(params, pc).planta.cola
    assert max(abs(a - b) for a, b in zip(tr.estado_final.planta.cola, cola0)) <= 1e-12
    assert not tr.falla.any()


# ---------------------------------------------------------------- prueba 5
def test_05_subida_de_carga(params, pc):
    tr = simular_lazo(escalon(CORTA, T_ESCALON, 1.0, 1.1, params), params, pc)
    k0, kv = k_de(T_ESCALON, params), k_de(T_ESCALON + VENTANA, params)
    assert np.all(tr.C_F[k0:kv] < tr.P_F[k0:kv])
    assert tr.lam.min() >= 1.13
    assert not tr.falla.any()
    assert sin_enrollamiento(tr, pc)


# ---------------------------------------------------------------- prueba 6
def test_06_bajada_de_carga(params, pc):
    tr = simular_lazo(escalon(CORTA, T_ESCALON, 1.0, 0.9, params), params, pc)
    k0, kv = k_de(T_ESCALON, params), k_de(T_ESCALON + VENTANA, params)
    assert np.all(tr.C_A[k0:kv] > tr.P_A[k0:kv])
    assert tr.lam.min() >= 1.13
    assert not tr.falla.any()
    assert sin_enrollamiento(tr, pc)


# ---------------------------------------------------------------- prueba 7
def test_07_composicion(params, pc):
    c = escalon(LARGA, T_ESCALON, 0.0, 0.05, params)
    tr = simular_lazo(np.ones_like(c), params, pc, c=c)
    # lambda_k baja a cerca de 1,15/1,05 = 1,095.
    assert tr.lam.min() == pytest.approx(1.095, abs=1e-3)
    # M_med vuelve a menos de 5e-4 de la consigna antes de t = 600 s y ahí se queda.
    fuera = np.flatnonzero(np.abs(tr.M_med - pc.o2_sp) >= 5e-4)
    assert tr.t[fuera[-1] + 1] < 600.0
    assert tr.u[-1] == pytest.approx(0.049, abs=1e-3)
    assert not tr.falla.any()
    assert sin_enrollamiento(tr, pc)


# ---------------------------------------------------------------- prueba 8
def test_08_piso_del_limitador(params, pc):
    b_M = escalon(LARGA, T_ESCALON, 0.0, 0.03, params)
    tr = simular_lazo(np.ones_like(b_M), params, pc, b_M=b_M)
    assert np.any(tr.u == -pc.L)
    assert tr.lam[-1] == pytest.approx(params.lambda_nom * (1 - pc.L), abs=1e-6)
    assert tr.lam[-1] == pytest.approx(1.035, abs=1e-6)
    assert not tr.falla.any()
    assert sin_enrollamiento(tr, pc)


# ---------------------------------------------------------------- prueba 9
def test_09_antienrollamiento(params, pc):
    """b_kM = 0,03 entre 60 s y 400 s. Al retirarlo, u_k sale de -L en el paso siguiente."""
    b_M = escalon(LARGA, T_ESCALON, 0.0, 0.03, params)
    k_r = k_de(400.0, params)
    b_M[k_r:] = 0.0
    tr = simular_lazo(np.ones_like(b_M), params, pc, b_M=b_M)
    assert sin_enrollamiento(tr, pc)
    assert tr.u[k_r] == -pc.L            # saturado cuando se retira el sesgo
    assert tr.u[k_r + 1] > -pc.L         # empieza a moverse en el paso siguiente


# ---------------------------------------------------------------- prueba 10
def test_10_damper_atascado(params, pc):
    D = escalon(CORTA, T_ESCALON, 1.0, 1.1, params)
    s = escalon(CORTA, T_ESCALON, 0.0, 1.0, params).astype(bool)
    tr = simular_lazo(D, params, pc, atascado=s)
    # El gas no pide más de lo que permite el aire medido, y por eso no sube.
    assert np.all(tr.C_F <= tr.A_med / (pc.R_st_sup * tr.lam_sp))
    k0 = k_de(T_ESCALON, params)
    assert np.all(tr.A[k0:] == tr.A[k0])
    assert tr.F.max() <= params.F_nom + 1e-9
    assert tr.lam.min() >= 1.14
    assert not tr.falla.any()
    assert sin_enrollamiento(tr, pc)


# ---------------------------------------------------------------- prueba 11
def test_11_orden_de_calculo(params, pc):
    """Cambiar las consignas del paso k no modifica las mediciones del paso k."""
    e = estado_inicial_lazo(params, pc).planta
    pert = Perturbaciones(c=0.03, b_F=0.02, b_A=-0.01, b_M=0.001)
    m_antes = medir(e, pert, params)
    for C in [Consignas(0.5, 5.0), Consignas(1.3, 14.0)]:
        paso(e, C, pert, params)
        assert medir(e, pert, params) == m_antes
    # En el lazo, las mediciones del paso k son las del estado al inicio del paso.
    _, s = paso_lazo(estado_inicial_lazo(params, pc), 1.2, pert, params, pc)
    assert s.mediciones == m_antes


# ---------------------------------------------------------------- prueba 12
def test_12_margen_nominal(params, pc):
    c = escalon(LARGA, T_ESCALON, 0.0, 0.14, params)
    tr = simular_lazo(np.ones_like(c), params, pc, c=c)
    assert tr.lam.min() == pytest.approx(params.lambda_nom / 1.14, abs=1e-9)
    assert tr.lam.min() == pytest.approx(1.009, abs=1e-3)
    assert not tr.falla.any()
    assert np.any(tr.u == pc.L)
    assert sin_enrollamiento(tr, pc)

    c = escalon(LARGA, T_ESCALON, 0.0, 0.20, params)
    tr = simular_lazo(np.ones_like(c), params, pc, c=c)
    k_falla = int(np.argmax(tr.falla))
    assert tr.falla.any() and tr.t[k_falla] == pytest.approx(T_ESCALON, abs=1e-9)


# ---------------------------------------------------------------- requisitos 6.1, 6.3 y 6.5
def test_paso_lazo_es_puro_y_el_estado_copiable(params, pc):
    tr = simular_lazo(escalon(100.0, 20.0, 1.0, 1.1, params), params, pc)
    e = tr.estado_final
    copia = copy.deepcopy(e)
    assert copia == e
    pert = Perturbaciones(c=0.02, atascado=True)
    a = paso_lazo(e, 1.0, pert, params, pc)
    b = paso_lazo(copia, 1.0, pert, params, pc)
    assert a == b and e == copia


def test_simular_lazo_coincide_con_paso_a_paso(params, pc):
    D = escalon(30.0, 5.0, 1.0, 0.8, params)
    c = escalon(30.0, 10.0, 0.0, 0.03, params)
    tr = simular_lazo(D, params, pc, c=c, b_A=0.02)
    e = estado_inicial_lazo(params, pc)
    for k in range(len(D)):
        e, s = paso_lazo(e, D[k], Perturbaciones(c=c[k], b_A=0.02), params, pc)
        assert tr.u[k + 1] == e.controlador.u and tr.M[k + 1] == e.planta.M
        assert tr.C_F[k] == s.controlador.C_F and tr.M_med[k] == s.mediciones.M_med
        assert tr.lam[k] == s.planta.lam
    assert tr.estado_final == e


def test_simular_lazo_rechaza_formas_invalidas(params, pc):
    with pytest.raises(ValueError):
        simular_lazo(np.ones((10, 2)), params, pc)
    with pytest.raises(ValueError):
        simular_lazo(np.ones(10), params, pc, c=np.zeros(9))


def test_neutras_en_lazo_es_la_planta_de_v11(params, pc):
    """Con perturbaciones neutras, la planta del lazo recibe las consignas del controlador y
    responde igual que la planta v1.1 con esas mismas consignas."""
    tr = simular_lazo(escalon(60.0, 5.0, 1.0, 1.2, params), params, pc)
    e = estado_inicial_lazo(params, pc).planta
    for k in range(len(tr.D)):
        e, _ = paso(e, Consignas(tr.C_F[k], tr.C_A[k]), NEUTRAS, params)
    assert e == tr.estado_final.planta
