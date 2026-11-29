"""Parámetros del ambiente (especificacion_perturbaciones.md v1.0, secciones 3 a 6, y prueba 7)."""

import math

import numpy as np
import pytest

from caldera.ambiente import cargar_parametros_ambiente


@pytest.fixture(scope="module")
def amb():
    return cargar_parametros_ambiente()


def test_valores_literales_de_la_especificacion(amb):
    assert (amb.c_max, amb.paso_c, amb.separacion_escalones_c) == (0.071, 0.01, 120.0)
    assert (amb.b_F_max, amb.b_A_max, amb.b_M_max) == (0.013, 0.020, 0.0030)
    assert (amb.sigma_F, amb.sigma_A, amb.sigma_M) == (1.3e-3, 5.0e-4, 2.5e-4)
    assert amb.niveles_sesgo == (-1.0, -0.5, 0.0, 0.5, 1.0)
    assert (amb.T_ep, amb.dt_decision, amb.N_esc, amb.semilla_maestra) == (600.0, 10.0, 50, 19990102)


def test_rangos_de_los_parametros_ocultos(amb):
    """Sección 4.1."""
    assert amb.rangos == {"tau_F": (0.3, 2.0), "tau_A": (3.0, 10.0), "tau_H": (0.6, 1.2),
                          "theta": (4.0, 60.0), "tau_M": (2.2, 4.3)}
    assert amb.log_uniformes == ("theta",)


def test_tiempos_del_episodio(amb):
    """Sección 5.1: 6000 pasos, 100 pasos por decisión, 60 decisiones; 120 s son 12 decisiones."""
    assert (amb.N_pasos, amb.pasos_por_decision, amb.N_decisiones) == (6000, 100, 60)
    assert amb.decisiones_entre_escalones_c == 12
    assert amb.niveles_c_max == 7
    assert amb.N_desarrollo == 35


def test_pendiente_de_la_carga(amb):
    """Sección 3.5: 0,35 / 0,75 * 0,1 / 60 = 7,78e-4 por paso."""
    assert amb.r_D_max == pytest.approx(0.35 / 0.75 / 60, rel=1e-15)
    assert amb.paso_D == pytest.approx(7.78e-4, abs=1e-6)
    assert amb.D_min == 0.30 / 0.75 and amb.D_max == 1 / 0.75


def test_fluctuacion_derivados(amb):
    """Sección 4.3: tau_D = 133 s y sigma_D = 0,0324."""
    assert amb.tau_D == pytest.approx(133.33, abs=0.01)
    assert amb.sigma_D == pytest.approx(0.0324, abs=1e-4)
    assert amb.sigma_D == pytest.approx(0.003 * (1 - 0.0075) / math.sqrt(2 * 0.0075) / 0.75, rel=1e-14)
    assert amb.a_D == math.exp(-0.1 / amb.tau_D)


def test_descomposicion_del_filtro(amb):
    """(b1 s + b0)/(s + p) = b1 + residuo/(s + p) en varias frecuencias."""
    for w in (1e-4, 7.5e-3, 0.1, 3.0):
        s = 1j * w
        completo = (amb.coef_s * s + amb.coef_0) / (s + amb.polo)
        assert abs(completo - (amb.coef_s + amb.residuo / (s + amb.polo))) < 1e-15


def test_07_fluctuacion_derivacion(amb):
    """Prueba 7. Filtro de primer orden de Pellegrinetti en tiempo continuo, dx = -p x dt + r dW,
    con ruido blanco de intensidad unitaria y paso fino (Euler-Maruyama). La desviación
    estacionaria coincide con residuo / sqrt(2 p) con error relativo menor que 5 %."""
    rng = np.random.default_rng(20261129)
    h, caminos, T = 0.05, 4000, 3000.0   # paso fino, realizaciones, duración (22 tau_D)
    x = np.zeros(caminos)
    for _ in range(int(T / h)):
        x += -amb.polo * x * h + amb.residuo * math.sqrt(h) * rng.standard_normal(caminos)
    assert np.std(x) == pytest.approx(amb.sigma_D_pellegrinetti, rel=0.05)


def test_sesgos_por_nivel(amb):
    assert amb.niveles_validos == (-2, -1, 0, 1, 2)
    assert amb.sesgo("b_M", 2) == 0.0030 and amb.sesgo("b_F", -1) == -0.0065 and amb.sesgo("b_A", 0) == 0.0
    with pytest.raises(ValueError):
        amb.sesgo("b_A", 3)
