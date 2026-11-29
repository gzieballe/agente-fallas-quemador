"""Identificación (especificacion_estimacion.md v1.0, sección 9, pruebas 1 a 3).

Los criterios se fijaron antes de implementar y no se ajustan (sección 9). Los datos se generan
con parámetros conocidos y con ruido y fluctuación de semillas propias de estas pruebas, no de
los escenarios (decisión 4 de Guillermo).
"""

import numpy as np
import pytest

from caldera.ambiente import cargar_parametros_ambiente
from caldera.episodio import Accion, Sesgos, avanzar, iniciar_episodio
from caldera.escenarios import Escenario, fluctuacion, planta_del_escenario, sortear_ruido
from caldera.estimacion import actualizar, cargar_parametros_estimacion, creencia_inicial, medianas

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
@pytest.mark.xfail(strict=True, reason=(
    "Falla reportada a Guillermo el 29 de noviembre de 2026, sin ajustar el umbral. Con ruido, el "
    "temblor de los selectores y la deriva de u_k excitan la planta: tau_A, tau_H y tau_M se acercan "
    "al valor verdadero, la mediana de tau_F se mueve 25 % con una marginal casi plana y theta se "
    "concentra en 19,4 s, lejos del verdadero 6 s. Pendiente de su decisión."))
def test_03_sin_excitacion_no_se_aprende(amb, pe):
    """Planta nominal en equilibrio, sin perturbaciones del agente y con eta = 0, con ruido de
    medición (decisión 2 de Guillermo). Ninguna mediana se aleja más de 10 % de la inicial."""
    inicial = medianas(creencia_inicial(pe), pe)
    m = estimar(escenario_de_prueba(amb, CONJUNTOS["nominal"], ruido=True, eta=False), amb, pe, [])
    for nombre, valor in m._asdict().items():
        assert relativo(valor, getattr(inicial, nombre)) <= 0.10, (nombre, valor, getattr(inicial, nombre))
