"""Prueba obligatoria 1: estequiometría (sección 4.2)."""

import pytest

from caldera.estequiometria import o2_equilibrio


def test_01_estequiometria(params):
    assert o2_equilibrio(1.0, 0.0, params) == 0.0
    assert abs(o2_equilibrio(1.15, 0.0, params) - 0.025109) < 1e-6
    assert o2_equilibrio(0.9, 0.0, params) == 0.0


def test_valor_exacto_nominal(params):
    """Sección 4.4: O2_eq(lambda_nom) = 0,3 / 11,948."""
    assert o2_equilibrio(1.15, 0.0, params) == pytest.approx(0.3 / 11.948, rel=1e-12)


def test_monotona_y_acotada(params):
    """Más aire, más O2 sobrante, sin superar el 21 % del aire."""
    valores = [o2_equilibrio(1 + 0.05 * i, 0.0, params) for i in range(200)]
    assert all(b > a for a, b in zip(valores, valores[1:]))
    assert valores[-1] < 0.21
