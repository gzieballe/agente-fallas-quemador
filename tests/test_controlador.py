"""Pruebas del controlador (especificacion_controlador.md v1.0, sección 8)."""

import pytest

from caldera.controlador import (
    EstadoControlador,
    cargar_parametros_controlador,
    estado_inicial_controlador,
    paso_controlador,
)
from caldera.estequiometria import o2_equilibrio
from caldera.parametros import cargar_parametros
from caldera.planta import Mediciones


@pytest.fixture
def pc(params):
    return cargar_parametros_controlador(planta_nominal=params)


# ---------------------------------------------------------------- prueba 2
def test_02_coincidencia_nominal(params, pc):
    assert pc.R_st_sup == params.R_st
    assert pc.o2_sp == o2_equilibrio(params.lambda_nom, 0.0, params)
    assert pc.lambda_nom == params.lambda_nom and pc.dt == params.dt


# ---------------------------------------------------------------- prueba 4
def test_04_sintonia(pc):
    assert abs(pc.K_I - 0.0773) < 1e-3
    assert pc.k_o2 == pytest.approx(0.1695, abs=1e-4)
    assert pc.theta_ef_o2 == pytest.approx(16.3, abs=1e-12)


@pytest.mark.parametrize("seccion, clave, valor", [
    ("dinamica", "tau_A", "6.0"),
    ("dinamica", "theta", "8.0"),
    ("operacion", "lambda_nom", "1.2"),
])
def test_04_sintonia_cambia_con_la_planta_del_toml(pc, toml_modificado, seccion, clave, valor):
    ruta = toml_modificado(seccion, clave, valor)
    otro = cargar_parametros_controlador(ruta)
    assert otro.K_I != pc.K_I


def test_composicion_supuesta_no_se_comparte_con_la_planta(params, toml_modificado):
    """Cambiar [combustible] cambia R_st de la planta pero no el R_st supuesto (requisito 6.4)."""
    ruta = toml_modificado("combustible", "atomos_hidrogeno", "6")
    otro = cargar_parametros_controlador(ruta)
    assert otro.R_st_sup == params.R_st
    assert cargar_parametros(ruta).R_st != params.R_st


def test_rango_de_la_demanda(pc):
    assert pc.D_max == pytest.approx(1.333, abs=1e-3)
    assert pc.D_min == pytest.approx(0.4, abs=1e-12)


# ---------------------------------------------------------------- prueba 13, parámetros
@pytest.mark.parametrize("cambios", [{"L": 0.14}, {"L": 0.5}])
def test_13_limitador_con_piso_rico(params, cambios):
    assert params.lambda_nom * (1 - cambios["L"]) <= 1
    with pytest.raises(ValueError):
        cargar_parametros_controlador(planta_nominal=params, **cambios)


def test_13_lambda_nominal_con_piso_rico(toml_modificado):
    """Con lambda_nom = 1,05 y L = 0,10, lambda_nom (1 - L) = 0,945 <= 1."""
    with pytest.raises(ValueError):
        cargar_parametros_controlador(toml_modificado("operacion", "lambda_nom", "1.05"))


@pytest.mark.parametrize("cambios", [
    {"fraccion_carga_minima": 0.8},
    {"fraccion_carga_nominal": 1.2},
    {"tau_c": 0.0},
])
def test_parametros_del_controlador_invalidos(params, cambios):
    with pytest.raises(ValueError):
        cargar_parametros_controlador(planta_nominal=params, **cambios)


def test_cambio_desconocido(params):
    with pytest.raises(KeyError):
        cargar_parametros_controlador(planta_nominal=params, K_I=0.1)


# ---------------------------------------------------------------- paso_controlador
def nominales(params, pc):
    return Mediciones(F_med=params.F_nom, A_med=params.A_nom, M_med=pc.o2_sp)


def test_equilibrio_del_controlador(params, pc):
    e0 = estado_inicial_controlador(pc)
    e1, s = paso_controlador(e0, nominales(params, pc), 1.0, pc)
    assert e1 == e0 == EstadoControlador(u=0.0)
    assert s.lam_sp == params.lambda_nom
    assert s.P_F == 1.0 and s.P_A == params.A_nom
    assert s.C_F == pytest.approx(1.0, abs=1e-15) and s.C_A == params.A_nom


def test_selector_de_minimo_limita_al_gas(params, pc):
    """Si el aire medido no alcanza, el gas pide solo lo que ese aire puede quemar."""
    m = Mediciones(F_med=1.0, A_med=0.9 * params.A_nom, M_med=pc.o2_sp)
    _, s = paso_controlador(estado_inicial_controlador(pc), m, 1.0, pc)
    assert s.C_F < s.P_F
    assert s.C_F == m.A_med / (pc.R_st_sup * s.lam_sp)


def test_selector_de_maximo_sostiene_al_aire(params, pc):
    """Si el gas medido es mayor que el pedido, el aire pide lo que ese gas necesita."""
    m = Mediciones(F_med=1.0, A_med=params.A_nom, M_med=pc.o2_sp)
    _, s = paso_controlador(estado_inicial_controlador(pc), m, 0.9, pc)
    assert s.C_A > s.P_A
    assert s.C_A == m.F_med * pc.R_st_sup * s.lam_sp


def test_correccion_integral(params, pc):
    m = Mediciones(F_med=1.0, A_med=params.A_nom, M_med=pc.o2_sp + 0.001)
    e1, _ = paso_controlador(estado_inicial_controlador(pc), m, 1.0, pc)
    assert e1.u == 0.0 - pc.K_I * pc.dt * (m.M_med - pc.o2_sp)
    assert e1.u == pytest.approx(-pc.K_I * pc.dt * 0.001, rel=1e-9)


@pytest.mark.parametrize("u, sesgo, limite", [(0.0999, -0.5, "L"), (-0.0999, 0.5, "-L")])
def test_recorte_al_limitador(params, pc, u, sesgo, limite):
    m = Mediciones(F_med=1.0, A_med=params.A_nom, M_med=pc.o2_sp + sesgo)
    e1, _ = paso_controlador(EstadoControlador(u=u), m, 1.0, pc)
    assert e1.u == (pc.L if limite == "L" else -pc.L)


def test_paso_controlador_es_puro(params, pc):
    e = EstadoControlador(u=0.03)
    m = Mediciones(F_med=1.02, A_med=10.5, M_med=0.02)
    assert paso_controlador(e, m, 1.1, pc) == paso_controlador(e, m, 1.1, pc)
    assert e == EstadoControlador(u=0.03)


# ---------------------------------------------------------------- prueba 13, demanda
@pytest.mark.parametrize("D", [0.39, 1.34, 0.0, -1.0, float("nan")])
def test_13_demanda_fuera_de_rango(params, pc, D):
    with pytest.raises(ValueError):
        paso_controlador(estado_inicial_controlador(pc), nominales(params, pc), D, pc)


@pytest.mark.parametrize("D", ["D_min", "D_max"])
def test_demanda_en_los_extremos_es_valida(params, pc, D):
    paso_controlador(estado_inicial_controlador(pc), nominales(params, pc), getattr(pc, D), pc)
