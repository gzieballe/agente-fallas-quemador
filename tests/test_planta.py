"""Pruebas obligatorias 2, 3, 4, 5, 8 y 11, más pureza y copia del estado (sección 7)."""

import copy
import dataclasses
import math

import pytest

from caldera.estequiometria import o2_equilibrio
from caldera.planta import PERTURBACIONES_NEUTRAS as NEUTRAS
from caldera.planta import Consignas, EstadoPlanta, estado_inicial, paso

TOL_BLOQUE = 1e-10


def correr(estado, consignas, p, pasos):
    """Aplica consignas constantes durante `pasos` pasos. Devuelve (estados 0..N, salidas 0..N-1)."""
    estados, salidas = [estado], []
    for _ in range(pasos):
        estado, s = paso(estado, consignas, NEUTRAS, p)
        estados.append(estado)
        salidas.append(s)
    return estados, salidas


def exacta(z_inicial, z_final, tau, t):
    """Solución exacta de la prueba 3, z(t) = z_final + (z_inicial - z_final) e^{-t/tau}."""
    return z_final + (z_inicial - z_final) * math.exp(-t / tau)


# ---------------------------------------------------------------- prueba 2
def test_02_estado_estacionario(params):
    e0 = estado_inicial(params)
    estados, salidas = correr(e0, Consignas(params.F_nom, params.A_nom), params, 1000)
    for e in estados:
        assert abs(e.F - e0.F) <= 1e-12
        assert abs(e.A - e0.A) <= 1e-12
        assert abs(e.H - e0.H) <= 1e-12
        assert abs(e.M - e0.M) <= 1e-12
        assert max(abs(h - e0.H) for h in e.cola) <= 1e-12
    assert not any(s.falla for s in salidas)
    assert all(abs(s.lam - params.lambda_nom) <= 1e-12 for s in salidas)


# ---------------------------------------------------------------- prueba 3
N_BLOQUE = 300  # 30 s: varias constantes de tiempo de cada bloque


def test_03_respuesta_valvula_de_gas(params):
    e0 = estado_inicial(params)
    C_F = 1.05 * params.F_nom
    estados, _ = correr(e0, Consignas(C_F, params.A_nom), params, N_BLOQUE)
    for k, e in enumerate(estados):
        assert abs(e.F - exacta(e0.F, C_F, params.tau_F, k * params.dt)) < TOL_BLOQUE


def test_03_respuesta_actuador_de_aire(params):
    e0 = estado_inicial(params)
    C_A = 0.9 * params.A_nom
    estados, _ = correr(e0, Consignas(params.F_nom, C_A), params, N_BLOQUE)
    for k, e in enumerate(estados):
        assert abs(e.A - exacta(e0.A, C_A, params.tau_A, k * params.dt)) < TOL_BLOQUE


def test_03_respuesta_mezcla_en_el_hogar(params):
    """Escalón en la entrada del hogar: F y A se fijan en lambda = 1,3 y se mantienen."""
    lam2 = 1.3
    A2 = lam2 * params.R_st * params.F_nom
    e0 = dataclasses.replace(estado_inicial(params), A=A2)
    H_final = o2_equilibrio(lam2, 0.0, params)
    estados, _ = correr(e0, Consignas(params.F_nom, A2), params, N_BLOQUE)
    for k, e in enumerate(estados):
        assert abs(e.H - exacta(e0.H, H_final, params.tau_H, k * params.dt)) < TOL_BLOQUE


def test_03_respuesta_analizador(params):
    """Escalón en la entrada del analizador: la cola y H ya están en el nuevo valor."""
    lam2 = 1.3
    A2 = lam2 * params.R_st * params.F_nom
    h2 = o2_equilibrio(lam2, 0.0, params)
    e0 = dataclasses.replace(estado_inicial(params), A=A2, H=h2, cola=(h2,) * params.n)
    estados, _ = correr(e0, Consignas(params.F_nom, A2), params, N_BLOQUE)
    for k, e in enumerate(estados):
        assert abs(e.M - exacta(e0.M, h2, params.tau_M, k * params.dt)) < TOL_BLOQUE


# ---------------------------------------------------------------- prueba 4
def test_04_retardo_exacto_con_escalon_de_gas(params):
    """El cambio de H aparece en la entrada del analizador exactamente n pasos después."""
    e0 = estado_inicial(params)
    estados, _ = correr(e0, Consignas(params.F_nom, params.A_nom), params, 10)
    estados2, salidas2 = correr(estados[-1], Consignas(1.05 * params.F_nom, params.A_nom), params, 3 * params.n)
    estados = estados[:-1] + estados2
    salidas = [None] * 10 + salidas2
    k0 = next(k for k, e in enumerate(estados) if e.H != e0.H)
    for k in range(10, k0 + params.n):
        assert salidas[k].entrada_analizador == e0.H
    assert salidas[k0 + params.n].entrada_analizador != e0.H
    assert salidas[k0 + params.n].entrada_analizador == estados[k0].H


def test_04_retardo_exacto_con_cambio_directo_de_H(params):
    e0 = estado_inicial(params)
    h_nuevo = 0.05
    e1 = dataclasses.replace(e0, H=h_nuevo)  # cambio en H en k0 = 0, con lambda nominal
    _, salidas = correr(e1, Consignas(params.F_nom, params.A_nom), params, params.n + 1)
    assert all(s.entrada_analizador == e0.H for s in salidas[: params.n])
    assert salidas[params.n].entrada_analizador == h_nuevo


# ---------------------------------------------------------------- prueba 5
def test_05_inicializacion_de_la_cola(params):
    """Aun con una perturbación fuerte desde el paso 0, los primeros n pasos leen O2_eq(lambda_nom)."""
    o2_nom = o2_equilibrio(params.lambda_nom, 0.0, params)
    e0 = estado_inicial(params)
    assert len(e0.cola) == params.n
    _, salidas = correr(e0, Consignas(2.0 * params.F_nom, 0.5 * params.A_nom), params, params.n)
    assert all(s.entrada_analizador == o2_nom for s in salidas)


# ---------------------------------------------------------------- prueba 8
def test_08_falla_sobre_el_estado_real(params):
    e0 = estado_inicial(params)
    C_A = 0.8 * params.R_st * params.F_nom  # lleva lambda hacia 0,8
    _, salidas = correr(e0, Consignas(params.F_nom, C_A), params, 3 * params.n)
    k_star = next(k for k, s in enumerate(salidas) if s.lam < 1)
    assert not any(s.falla for s in salidas[:k_star])
    assert salidas[k_star].falla
    assert salidas[k_star].M == e0.M  # la respuesta del analizador todavía no refleja el cambio
    assert all(s.falla for s in salidas[k_star:])


def test_falla_no_depende_de_la_medicion(params):
    """Decisión 5.1: una respuesta del analizador M absurda no produce falla si lambda real >= 1."""
    e = dataclasses.replace(estado_inicial(params), M=0.0, H=0.0, cola=(0.0,) * params.n)
    _, salidas = correr(e, Consignas(params.F_nom, params.A_nom), params, 50)
    assert not any(s.falla for s in salidas)


# ---------------------------------------------------------------- prueba 11
@pytest.mark.parametrize("consignas", [(-0.1, 10.0), (1.0, -1.0), (-1.0, -1.0), (float("nan"), 10.0)])
def test_11_consignas_negativas(params, consignas):
    with pytest.raises(ValueError):
        paso(estado_inicial(params), Consignas(*consignas), NEUTRAS, params)


@pytest.mark.parametrize("F", [0.0, -0.5])
def test_11_caudal_de_gas_no_positivo(params, F):
    e = dataclasses.replace(estado_inicial(params), F=F)
    with pytest.raises(ValueError):
        paso(e, Consignas(params.F_nom, params.A_nom), NEUTRAS, params)


def test_consigna_cero_es_valida(params):
    """C_F = 0 no es negativa, así que se acepta (el error de 4.5.2 es sobre F_k, no sobre la consigna)."""
    paso(estado_inicial(params), Consignas(0.0, params.A_nom), NEUTRAS, params)


# ---------------------------------------------------------------- sección 7
def test_paso_es_puro_y_determinista(params):
    e0 = estado_inicial(params)
    respaldo = copy.deepcopy(e0)
    c = Consignas(1.05, 9.0)
    r1 = paso(e0, c, NEUTRAS, params)
    r2 = paso(e0, c, NEUTRAS, params)
    assert e0 == respaldo
    assert r1 == r2


def test_estado_copiable_incluida_la_cola(params):
    e0 = estado_inicial(params)
    estados, _ = correr(e0, Consignas(1.05, params.A_nom), params, 80)
    copia = copy.deepcopy(estados[-1])
    assert copia == estados[-1] and copia.cola == estados[-1].cola
    a, _ = correr(estados[-1], Consignas(1.0, 9.0), params, 50)
    b, _ = correr(copia, Consignas(1.0, 9.0), params, 50)
    assert a == b


def test_cola_incompatible_con_parametros(params):
    e = EstadoPlanta(F=1.0, A=params.A_nom, H=0.02, M=0.02, cola=(0.02,) * (params.n - 1))
    with pytest.raises(ValueError):
        paso(e, Consignas(params.F_nom, params.A_nom), NEUTRAS, params)
