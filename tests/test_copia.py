"""Copia del simulador del agente (especificacion_agente.md v1.1, secciones 3 y 5)."""

import math

import numpy as np
import pytest

from ayudas_agente import escenario_sintetico
from caldera.agente import INTERNO, Presupuesto, PresupuestoAgotado, cargar_parametros_agente, margen
from caldera.ambiente import cargar_parametros_ambiente
from caldera.copia import Raiz, Simulacion, menu_de, raiz_inicial, sortear_secuencias
from caldera.episodio import Accion, Sesgos, Traza, avanzar, iniciar_episodio

A = Accion
NP = A.NO_PERTURBAR


@pytest.fixture(scope="module")
def amb():
    return cargar_parametros_ambiente()


@pytest.fixture(scope="module")
def pa(amb):
    return cargar_parametros_agente(amb)


def jugar(esc, amb, sesgos, acciones, traza=None):
    e = iniciar_episodio(esc, amb, sesgos)
    for a in acciones:
        e, _ = avanzar(e, a, esc, amb, traza)
    return e


def test_copia_exacta_con_parametros_y_ruido_verdaderos(amb, pa):
    """Con la planta, el estado y las secuencias reales, la copia reproduce exactamente la
    trayectoria real de lambda."""
    esc = escenario_sintetico(amb)
    sesgos = Sesgos(1, -2, 0)
    previas = [NP, A.SUBIR_CARGA, A.SUBIR_CARGA, A.GAS_MAS, NP]
    siguientes = [A.ATASCAR, A.BAJAR_CARGA, NP, NP, NP, NP, NP, NP, NP, NP, NP, NP]
    real = Traza()
    e = jugar(esc, amb, sesgos, previas)
    k0 = e.k
    jugar(esc, amb, sesgos, previas + siguientes, real)
    raiz = Raiz(esc.planta, e.lazo, menu_de(e), float(esc.eta[k0 - 1]))
    p = Presupuesto(10_000)
    sim = Simulacion(raiz, sesgos, amb, pa, p, secuencias=(esc.eps_F, esc.eps_A, esc.eps_M, esc.eta))
    for a in siguientes:
        sim.aplicar(a)
    assert sim.terminada and sim.pasos == pa.pasos_hor == p.por_categoria[INTERNO]
    assert sim.traza.lam == real.lam[k0:k0 + pa.pasos_hor]
    assert sim.usados == {"b_F", "b_A", "s", "D_ag"}


def test_horizonte_recortado_al_fin_del_episodio(amb, pa):
    esc = escenario_sintetico(amb)
    e = jugar(esc, amb, Sesgos(), [NP] * 55)
    raiz = Raiz(esc.planta, e.lazo, menu_de(e), 0.0)
    p = Presupuesto(10_000)
    sim = Simulacion(raiz, Sesgos(), amb, pa, p, rng=np.random.default_rng(1))
    while not sim.terminada:
        sim.aplicar(NP)
    assert sim.pasos == 500 == p.usado


def test_agotamiento_a_mitad_de_bloque(amb, pa):
    raiz = raiz_inicial(amb.controlador.planta_nominal, amb)
    p = Presupuesto(250)
    sim = Simulacion(raiz, Sesgos(), amb, pa, p, rng=np.random.default_rng(1))
    sim.aplicar(NP)
    sim.aplicar(NP)
    with pytest.raises(PresupuestoAgotado):
        sim.aplicar(NP)
    assert p.usado == 250 and p.agotado
    with pytest.raises(PresupuestoAgotado):
        sim.aplicar(NP)


def test_margen_nominal_sin_perturbaciones(amb, pa):
    """En el equilibrio nominal, sin acciones, el margen mínimo queda cerca de 1."""
    raiz = raiz_inicial(amb.controlador.planta_nominal, amb)
    sim = Simulacion(raiz, Sesgos(), amb, pa, Presupuesto(10_000), rng=np.random.default_rng(2))
    while not sim.terminada:
        sim.aplicar(NP)
    assert 0.8 < sim.margen_minimo() <= 1.2
    assert sim.margen_minimo() == margen(min(sim.traza.lam), 1.15)


def test_secuencias_continuan_la_fluctuacion(amb):
    a, g = amb.a_D, amb.sigma_D * math.sqrt(1 - amb.a_D ** 2)
    rng, ref = np.random.default_rng(5), np.random.default_rng(5)
    eps_F, eps_A, eps_M, eta = sortear_secuencias(rng, amb, 300, 1200, 0.02)
    z = ref.standard_normal((4, 1200))
    assert eps_F[300] == amb.sigma_F * z[0, 0] and eps_M[1499] == amb.sigma_M * z[2, -1]
    assert eta[300] == a * 0.02 + g * z[3, 0]
    assert eta[301] == a * eta[300] + g * z[3, 1]
    assert eta[299] == 0 and eta[1500] == 0
    _, _, _, eta0 = sortear_secuencias(np.random.default_rng(5), amb, 0, 1200, 0.5)
    assert eta0[0] == 0.0
