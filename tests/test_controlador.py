"""Pruebas del controlador (especificacion_controlador.md v1.0, sección 8)."""

import pytest

from caldera.controlador import cargar_parametros_controlador
from caldera.estequiometria import o2_equilibrio
from caldera.parametros import cargar_parametros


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
