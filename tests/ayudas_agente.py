"""Escenarios sintéticos para las pruebas del agente. Usan semillas propias de las pruebas, nunca
las de los escenarios (CLAUDE.md, Validez de la evaluación)."""

import dataclasses

import numpy as np

from caldera.escenarios import Escenario, fluctuacion, planta_del_escenario, sortear_ruido

SEMILLA_PRUEBAS = 20261130

CONJUNTOS = {
    "nominal": dict(tau_F=1.0, tau_A=5.0, tau_H=1.0, theta=6.0, tau_M=4.3),
    "minimo": dict(tau_F=0.3, tau_A=3.0, tau_H=0.6, theta=4.0, tau_M=2.2),
    "maximo": dict(tau_F=2.0, tau_A=10.0, tau_H=1.2, theta=60.0, tau_M=4.3),
}


def escenario_sintetico(amb, ocultos=None, semilla=SEMILLA_PRUEBAS, episodio=-1, ruido=True, eta=True):
    """Escenario hecho a mano con ruido y fluctuación de una semilla de prueba."""
    ocultos = dict(CONJUNTOS["nominal"] if ocultos is None else ocultos)
    rng = np.random.default_rng(semilla)
    N = amb.N_pasos
    eps = sortear_ruido(rng, amb, N) if ruido else (np.zeros(N),) * 3
    w = rng.standard_normal(N - 1)
    return Escenario(
        indice=-1, episodio=episodio, ocultos=ocultos,
        planta=planta_del_escenario(amb.controlador.planta_nominal, ocultos),
        eps_F=eps[0], eps_A=eps[1], eps_M=eps[2],
        eta=fluctuacion(w, amb.a_D, amb.sigma_D) if eta else np.zeros(N),
    )


def fabrica_sintetica(amb, ocultos=None, semilla=SEMILLA_PRUEBAS):
    """Función j -> Escenario con secuencias distintas por episodio, como la sección 6.4 de la
    especificación de perturbaciones."""
    def fabrica(j):
        return escenario_sintetico(amb, ocultos, semilla=semilla * 1000 + j, episodio=j)
    return fabrica


def amb_con_fallas(amb):
    """Ambiente de prueba con escalones de gas de 0,20, por fuera del menú, para producir fallas
    (el mismo de test_evaluador.py)."""
    return dataclasses.replace(amb, paso_c=0.20, c_max=0.30)
