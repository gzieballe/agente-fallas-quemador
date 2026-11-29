"""Identificación (especificacion_estimacion.md v1.1, sección 9, pruebas 1 a 3).

Los criterios se fijaron antes de implementar y no se ajustan (sección 9). Los datos se generan
con parámetros conocidos y con ruido y fluctuación de semillas propias de estas pruebas, no de
los escenarios (decisión 4 de Guillermo).
"""

import numpy as np
import pytest

from caldera.ambiente import cargar_parametros_ambiente
from caldera.episodio import Accion, Sesgos, avanzar, iniciar_episodio
from caldera.escenarios import Escenario, fluctuacion, planta_del_escenario, sortear_ruido
from caldera.estimacion import (
    actualizar, cargar_parametros_estimacion, creencia_inicial, intervalo_central, marginales, medianas,
)

A = Accion
NP = A.NO_PERTURBAR
# Excitación de la sección 8: subir la carga 30 s desde t = 60 s y gas +1 % en t = 300 s.
EXCITACION = [NP] * 6 + [A.SUBIR_CARGA] * 3 + [NP] * 21 + [A.GAS_MAS]

# Conjuntos de parámetros de la prueba 1 (decisión 4): nominales del TOML, todos en el mínimo de
# su rango y todos en el máximo.
CONJUNTOS = {
    "nominal": dict(tau_F=1.0, tau_A=5.0, tau_H=1.0, theta=6.0, tau_M=4.3),
    "minimo": dict(tau_F=0.3, tau_A=3.0, tau_H=0.6, theta=4.0, tau_M=2.2),
    "maximo": dict(tau_F=2.0, tau_A=10.0, tau_H=1.2, theta=60.0, tau_M=4.3),
}
SEMILLA_PRUEBAS = 20261130


@pytest.fixture(scope="module")
def amb():
    return cargar_parametros_ambiente()


@pytest.fixture(scope="module")
def pe(amb):
    return cargar_parametros_estimacion(amb)


def escenario_de_prueba(amb, ocultos, ruido=True, eta=True, semilla=SEMILLA_PRUEBAS):
    rng = np.random.default_rng(semilla)
    N = amb.N_pasos
    eps = sortear_ruido(rng, amb, N) if ruido else (np.zeros(N),) * 3
    w = rng.standard_normal(N - 1)
    return Escenario(
        indice=-1, episodio=-1, ocultos=ocultos,
        planta=planta_del_escenario(amb.controlador.planta_nominal, ocultos),
        eps_F=eps[0], eps_A=eps[1], eps_M=eps[2],
        eta=fluctuacion(w, amb.a_D, amb.sigma_D) if eta else np.zeros(N),
    )


def estimar(esc, amb, pe, acciones):
    c = creencia_inicial(pe)
    e = iniciar_episodio(esc, amb, Sesgos())
    for accion in list(acciones) + [NP] * (amb.N_decisiones - len(acciones)):
        e, obs = avanzar(e, accion, esc, amb)
        c = actualizar(c, obs, pe)
    return medianas(c, pe)


@pytest.fixture(scope="module")
def estimaciones(amb, pe):
    return {nombre: estimar(escenario_de_prueba(amb, ocultos), amb, pe, EXCITACION)
            for nombre, ocultos in CONJUNTOS.items()}


def relativo(estimado, verdadero):
    return abs(estimado - verdadero) / verdadero


# ---------------------------------------------------------------- prueba 1
@pytest.mark.parametrize("nombre", list(CONJUNTOS))
def test_01_identificacion_con_excitacion(estimaciones, amb, nombre):
    """La mediana de theta queda a menos de 10 % del valor verdadero y las de tau_F y tau_A a
    menos de 20 %. Se compara con el theta efectivo de la planta, n dt."""
    v, m = CONJUNTOS[nombre], estimaciones[nombre]
    theta_ef = planta_del_escenario(amb.controlador.planta_nominal, v).theta_efectivo
    assert relativo(m.theta_est, theta_ef) < 0.10, (nombre, m)
    assert relativo(m.tau_F_est, v["tau_F"]) < 0.20, (nombre, m)
    assert relativo(m.tau_A_est, v["tau_A"]) < 0.20, (nombre, m)


# ---------------------------------------------------------------- prueba 2
@pytest.mark.parametrize("nombre", list(CONJUNTOS))
def test_02_suma_de_los_bloques_en_serie(estimaciones, nombre):
    v, m = CONJUNTOS[nombre], estimaciones[nombre]
    assert relativo(m.tau_H_est + m.tau_M_est, v["tau_H"] + v["tau_M"]) < 0.20, (nombre, m)


# ---------------------------------------------------------------- prueba 3
SEMILLAS_CALIBRACION = (SEMILLA_PRUEBAS, SEMILLA_PRUEBAS + 1, SEMILLA_PRUEBAS + 2)


def estimar_creencia(esc, amb, pe, acciones):
    c = creencia_inicial(pe)
    e = iniciar_episodio(esc, amb, Sesgos())
    for accion in list(acciones) + [NP] * (amb.N_decisiones - len(acciones)):
        e, obs = avanzar(e, accion, esc, amb)
        c = actualizar(c, obs, pe)
    return c


@pytest.fixture(scope="module")
def coberturas(amb, pe):
    """Para cada condición y parámetro, en cuántas de las 9 corridas (3 conjuntos por 3 semillas)
    el valor verdadero queda dentro del intervalo central de 90 % de su marginal."""
    condiciones = {
        "con excitación": dict(acciones=EXCITACION, eta=True),
        "sin excitación": dict(acciones=[], eta=False),
    }
    resultado = {}
    for condicion, opciones in condiciones.items():
        conteo = {"theta": 0, "tau_F": 0, "tau_A": 0}
        detalle = []
        for nombre, ocultos in CONJUNTOS.items():
            for semilla in SEMILLAS_CALIBRACION:
                esc = escenario_de_prueba(amb, ocultos, ruido=True, eta=opciones["eta"], semilla=semilla)
                m = marginales(estimar_creencia(esc, amb, pe, opciones["acciones"]), pe)
                verdadero = {"theta": esc.planta.theta_efectivo, "tau_F": ocultos["tau_F"], "tau_A": ocultos["tau_A"]}
                intervalos = {
                    "theta": intervalo_central(m.theta, pe.theta, geometrico=True),
                    "tau_F": intervalo_central(m.tau_F, pe.tau_F),
                    "tau_A": intervalo_central(m.tau_A, pe.tau_A),
                }
                for p, (bajo, alto) in intervalos.items():
                    dentro = bajo <= verdadero[p] <= alto
                    conteo[p] += dentro
                    detalle.append((nombre, semilla, p, verdadero[p], round(bajo, 3), round(alto, 3), dentro))
        resultado[condicion] = (conteo, detalle)
    return resultado


@pytest.mark.parametrize("condicion", ["con excitación", "sin excitación"])
@pytest.mark.parametrize("parametro", ["theta", "tau_F", "tau_A"])
def test_03_calibracion(coberturas, condicion, parametro):
    """Prueba 3 (v1.1). El valor verdadero queda dentro del intervalo central de 90 % de su
    marginal en al menos 7 de las 9 corridas, en cada condición."""
    conteo, detalle = coberturas[condicion]
    fuera = [d for d in detalle if d[2] == parametro and not d[6]]
    assert conteo[parametro] >= 7, (condicion, parametro, conteo[parametro], fuera)


def test_intervalo_central():
    grilla = np.array([1.0, 2.0, 3.0, 4.0])
    assert intervalo_central(np.array([0.0, 1.0, 0.0, 0.0]), grilla) == (1.5, 2.5)
    assert intervalo_central(np.full(4, 0.25), grilla) == (0.5, 4.5)
    bajo, alto = intervalo_central(np.array([1.0, 0.0]), np.array([4.0, 16.0]), geometrico=True)
    assert bajo == pytest.approx(2.0) and alto == pytest.approx(8.0)
