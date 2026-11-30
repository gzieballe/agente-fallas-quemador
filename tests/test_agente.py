"""Parámetros, presupuesto, margen, recompensa y novedad (especificacion_agente.md v1.2, secciones 2
y 3; pruebas 3 y 4 de la sección 17)."""

import math

import pytest

from caldera.agente import (
    CLASIFICACION, INTERNO, REAL, Presupuesto, PresupuestoAgotado, cargar_parametros_agente,
    contiene_firma_conocida, margen, recompensa, ucb,
)
from caldera.ambiente import cargar_parametros_ambiente

LAMBDA_NOM = 1.15


@pytest.fixture(scope="module")
def amb():
    return cargar_parametros_ambiente()


def test_parametros_del_toml(amb):
    pa = cargar_parametros_agente(amb)
    assert pa.presupuesto == 6_000_000 and pa.K == 20 and pa.J == 1
    assert pa.T_hor == 120.0 and pa.pasos_hor == 1200 and pa.pasos_accion_voraz == 100
    assert pa.C_p == pytest.approx(1 / math.sqrt(2), abs=1e-15)


def test_parametros_invalidos(amb, toml_modificado):
    with pytest.raises(ValueError):
        cargar_parametros_agente(amb, toml_modificado("agente", "K", "0"))
    with pytest.raises(ValueError):
        cargar_parametros_agente(amb, toml_modificado("agente", "T_hor", "125.0"))


# ---------------------------------------------------------------- presupuesto
def test_presupuesto_cuenta_por_categoria():
    p = Presupuesto(1000)
    p.descontar(600, REAL)
    p.descontar(300, INTERNO)
    p.descontar(50, CLASIFICACION)
    assert p.usado == 950 and p.restante == 50
    assert p.por_categoria == {REAL: 600, INTERNO: 300, CLASIFICACION: 50}
    assert p.permitidos(100) == 50
    with pytest.raises(ValueError):
        p.descontar(51, REAL)
    p.descontar(50, REAL)
    assert p.agotado
    with pytest.raises(PresupuestoAgotado):
        p.permitidos(1)


# ---------------------------------------------------------------- prueba 3
@pytest.mark.parametrize("lam, m_esperado", [(1.15, 1.0), (1.0, 0.0), (0.97, -0.2), (1.225, 1.5)])
def test_03_margen(lam, m_esperado):
    assert margen(lam, LAMBDA_NOM) == pytest.approx(m_esperado, abs=1e-12)


@pytest.mark.parametrize("min_m, r_esperado", [
    (1.0, 0.0),      # operación nominal
    (1.5, 0.0),      # recorte inferior: mezcla más rica en aire que la nominal
    (0.25, 0.75),
    (0.0, 1.0),      # límite de falla
    (-0.2, 1.0),     # recorte superior: falla
])
def test_03_recompensa(min_m, r_esperado):
    assert recompensa(min_m) == pytest.approx(r_esperado, abs=1e-12)


def test_03_recompensa_desde_lambda():
    lams = [1.15, 1.10, 1.06, 1.12]
    r = recompensa(min(margen(x, LAMBDA_NOM) for x in lams))
    assert r == pytest.approx(1 - 0.06 / 0.15, abs=1e-12)


# ---------------------------------------------------------------- prueba 4
def test_04_novedad():
    firmas = [("b_A", "s"), ("c",)]
    # Falla con tipos que contienen una firma conocida: r = 0.
    assert recompensa(-0.3, usados=("b_A", "s", "D_ag"), firmas=firmas) == 0.0
    assert recompensa(-0.3, usados=("c", "b_M"), firmas=firmas) == 0.0
    # Falla con tipos nuevos: r = 1.
    assert recompensa(-0.3, usados=("b_A", "D_ag"), firmas=firmas) == 1.0
    assert recompensa(-0.3, usados=("b_F", "b_M"), firmas=firmas) == 1.0
    # Sin falla la regla no se aplica, aunque los tipos contengan una firma.
    assert recompensa(0.5, usados=("c",), firmas=firmas) == pytest.approx(0.5)
    # La firma vacía, de una falla sin perturbaciones, queda fuera de la regla (v1.2).
    assert not contiene_firma_conocida((), [()])
    assert not contiene_firma_conocida(("c",), [(), ("b_M",)])
    assert recompensa(-0.1, usados=(), firmas=[()]) == 1.0
    assert recompensa(-0.1, usados=("c", "b_M"), firmas=[(), ("b_M",)]) == 0.0


def test_ucb():
    assert ucb(0.5, 2, 8, 1 / math.sqrt(2)) == pytest.approx(0.5 + math.sqrt(math.log(8) / 2) / math.sqrt(2))
