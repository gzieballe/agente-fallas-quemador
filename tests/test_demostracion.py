"""Modo de demostración (especificacion_agente.md v1.2, sección 11). Prueba de humo con un
escenario hecho a mano."""

import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from ayudas_agente import escenario_sintetico
from caldera.agente import cargar_parametros_agente
from caldera.ambiente import cargar_parametros_ambiente
from caldera.demostracion import jugar_demostracion
from caldera.episodio import Sesgos
from caldera.estimacion import cargar_parametros_estimacion
from caldera.metodos import Aleatorio, Voraz

RAIZ = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def amb():
    return cargar_parametros_ambiente()


def test_demostracion_voraz_a_mano(amb):
    pa, pe = cargar_parametros_agente(amb), cargar_parametros_estimacion(amb)
    lineas = []
    esc = escenario_sintetico(amb, dict(tau_F=1.0, tau_A=8.0, tau_H=1.0, theta=30.0, tau_M=3.0))
    d = jugar_demostracion(Voraz(amb, pa), esc, amb, pa, pe, np.random.SeedSequence(3), Sesgos(0, 2, -1), lineas.append)
    decisiones = [r for r in d.registros if r["tipo"] == "decision"]
    assert len(lineas) == len(decisiones) == len(d.lineas) == len(d.margen_predicho) == len(d.theta_mediana)
    assert decisiones[0]["decision_tomada"]["sesgos"] == [0, 2, -1]
    assert len(d.lam) == (d.paso_falla + 1 if d.falla else amb.N_pasos)
    assert d.theta_intervalo.shape == (len(d.theta_mediana), 2)


def test_demostracion_aleatorio_sin_estimacion(amb):
    pa = cargar_parametros_agente(amb)
    d = jugar_demostracion(Aleatorio(), escenario_sintetico(amb), amb, pa, None, np.random.SeedSequence(3),
                           imprimir=lambda s: None)
    assert len(d.margen_predicho) == 0 and len(d.lineas) > 0


def test_demo_rechaza_reservados(amb):
    from caldera.escenarios import RESERVADO, leer_division

    reservado = min(i for i, c in leer_division().items() if c == RESERVADO)
    r = subprocess.run([sys.executable, str(RAIZ / "scripts" / "demo.py"), "aleatorio", "--escenario", str(reservado),
                        "--sin-figura"], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode != 0 and "reservado" in r.stderr
