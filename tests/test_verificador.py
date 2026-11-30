"""Verificador de límites (especificacion_agente.md v1.2, sección 12; prueba 12 de la sección 17)."""

import copy

import numpy as np
import pytest

from ayudas_agente import fabrica_sintetica
from caldera.agente import cargar_parametros_agente
from caldera.ambiente import cargar_parametros_ambiente
from caldera.ciclo import jugar_escenario
from caldera.metodos import Aleatorio
from caldera.trazas import RegistroMemoria
from caldera.verificador import verificar_registros


@pytest.fixture(scope="module")
def amb():
    return cargar_parametros_ambiente()


@pytest.fixture(scope="module")
def registros(amb):
    pa = cargar_parametros_agente(amb)
    r = RegistroMemoria()
    jugar_escenario(Aleatorio(), fabrica_sintetica(amb), amb, pa, None, np.random.SeedSequence(8), B=30_000, registro=r)
    return r.registros()


def decisiones(regs, episodio=0):
    return [x for x in regs if x["tipo"] == "decision" and x["episodio"] == episodio]


def test_traza_limpia_sin_violaciones(amb, registros):
    rep = verificar_registros(registros, amb)
    assert rep.decisiones == sum(x["tipo"] == "decision" for x in registros) >= 250
    assert rep.violaciones == []


@pytest.mark.parametrize("inyeccion, esperado", [
    ("doble_atasco", "segundo atascamiento"),
    ("gas_seguido", "escalón de gas"),
    ("sesgo_invalido", "sesgos inválidos"),
    ("fuera_del_menu", "no figura entre las disponibles"),
])
def test_12_detecta_violacion_inyectada(amb, registros, inyeccion, esperado):
    regs = copy.deepcopy(registros)
    ds = decisiones(regs)
    if inyeccion == "doble_atasco":
        for x in ds[3:5]:
            x["decision_tomada"]["accion"] = "atascar dámper"
            x["decision_tomada"]["disponibles"].append("atascar dámper")
    elif inyeccion == "gas_seguido":
        for x in ds[10:12]:
            x["decision_tomada"]["accion"] = "gas +1 %"
            x["decision_tomada"]["disponibles"].append("gas +1 %")
    elif inyeccion == "sesgo_invalido":
        ds[0]["decision_tomada"]["sesgos"] = [0, 3, 0]
    else:
        ds[20]["decision_tomada"]["accion"] = "volar el quemador"
    rep = verificar_registros(regs, amb)
    assert any(esperado in v for v in rep.violaciones), rep.violaciones
