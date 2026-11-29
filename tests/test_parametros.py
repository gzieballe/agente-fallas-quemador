"""Pruebas de la carga de parámetros (sección 3) y prueba obligatoria 9."""

import math
import warnings

import pytest

from caldera.parametros import AdvertenciaRetardo, cargar_parametros, pasos_de_retardo


def test_valores_de_referencia_y_derivados(params):
    """Tabla 3.1: los derivados coinciden con los valores declarados."""
    assert params.nu_o2 == 2
    assert params.delta_gases == 1
    assert params.R_st == pytest.approx(9.52, abs=1e-12)
    assert params.A_nom == pytest.approx(10.948, abs=1e-12)
    assert params.n == 60
    assert params.theta_efectivo == 6.0
    assert params.a_F == math.exp(-params.dt / params.tau_F)
    assert params.a_M == math.exp(-params.dt / params.tau_M)


def test_rangos_se_cargan_aparte(params):
    """Regla 3.2.3: los rangos viven en su propia sección."""
    assert params.rangos == {
        "tau_F": (0.3, 2.0),
        "tau_A": (3.0, 10.0),
        "tau_H": (0.6, 1.2),
        "theta": (4.0, 60.0),
    }


def test_09_retardo_no_multiplo_de_dt():
    """Prueba 9: con theta = 6,05 s y dt = 0,1 s se advierte y se usa el theta efectivo redondeado.
    Empate exacto 60,5 -> 61 (mitad hacia arriba, aritmética decimal)."""
    with pytest.warns(AdvertenciaRetardo, match="no es múltiplo"):
        p = cargar_parametros(theta=6.05, dt=0.1)
    assert p.n == 61
    assert p.theta_efectivo == pytest.approx(6.1, abs=1e-12)
    assert p.theta == 6.05  # el valor pedido se conserva junto al efectivo


def test_retardo_multiplo_no_advierte():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        p = cargar_parametros(theta=6.0, dt=0.01)
    assert p.n == 600


@pytest.mark.parametrize(
    ("theta", "dt", "n_esperado"),
    [(6.04, 0.1, 60), (6.06, 0.1, 61), (6.15, 0.1, 62), (4.0, 0.1, 40), (60.0, 0.1, 600)],
)
def test_redondeo_al_entero_mas_cercano(theta, dt, n_esperado):
    n, _, _ = pasos_de_retardo(theta, dt)
    assert n == n_esperado


def test_10_parametros_salen_del_toml(toml_modificado):
    """Prueba 10 (parte de parámetros): cambiar el TOML cambia los parámetros derivados."""
    p = cargar_parametros(toml_modificado("operacion", "lambda_nom", "1.30"))
    assert p.A_nom == pytest.approx(1.30 * 9.52, abs=1e-12)
    p = cargar_parametros(toml_modificado("aire", "n2_por_o2", "3.0"))
    assert p.R_st == pytest.approx(8.0, abs=1e-12)


@pytest.mark.parametrize("nombre", ["tau_F", "tau_A", "tau_H", "tau_M", "dt"])
def test_parametros_no_positivos_se_rechazan(nombre):
    with pytest.raises(ValueError):
        cargar_parametros(**{nombre: 0.0})
