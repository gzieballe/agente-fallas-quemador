"""Pruebas obligatorias 6, 7 y 10 (sobre trayectorias completas)."""

import numpy as np
import pytest

from caldera.estequiometria import o2_equilibrio
from caldera.parametros import cargar_parametros
from caldera.planta import PERTURBACIONES_NEUTRAS as NEUTRAS
from caldera.planta import Consignas, estado_inicial, paso
from caldera.simulacion import consignas_constantes, simular

DURACION = 120.0  # s, suficiente para que M se asiente (theta + varias constantes)


def escalon_gas(p, factor=1.05, duracion=DURACION):
    return simular(consignas_constantes(factor * p.F_nom, p.A_nom, duracion, p), p)


def cambio_total_M(p, factor=1.05):
    """Cambio total de M ante el escalón de gas, desde el equilibrio estequiométrico."""
    lam_final = p.A_nom / (p.R_st * factor * p.F_nom)
    return o2_equilibrio(lam_final, 0.0, p) - o2_equilibrio(p.lambda_nom, 0.0, p)


def test_simular_coincide_con_paso_a_paso(params):
    c = consignas_constantes(1.05, 9.5, 20.0, params)
    tr = simular(c, params)
    e = estado_inicial(params)
    for k in range(len(c)):
        e, s = paso(e, Consignas(*c[k]), NEUTRAS, params)
        assert tr.M[k + 1] == e.M and tr.lam[k] == s.lam and tr.falla[k] == s.falla
    assert tr.estado_final == e
    assert len(tr.t) == len(tr.M) == len(c) + 1


def test_simular_rechaza_forma_invalida(params):
    with pytest.raises(ValueError):
        simular(np.ones((10, 3)), params)


# ---------------------------------------------------------------- prueba 6
def test_06_convergencia_con_el_paso():
    p1 = cargar_parametros(dt=0.1)
    p2 = cargar_parametros(dt=0.01)
    M1 = escalon_gas(p1).M
    M2 = escalon_gas(p2).M[::10]  # mismos instantes t = 0,1 j
    assert len(M1) == len(M2)
    diferencia = np.max(np.abs(M1 - M2)) / abs(cambio_total_M(p1))
    print(f"\nPrueba 6: diferencia máxima = {100 * diferencia:.3f} % del cambio total de M")
    assert diferencia < 0.02


# ---------------------------------------------------------------- prueba 7
def test_07_consistencia_con_abbott(params):
    tr = escalon_gas(params)
    M0, dM = tr.M[0], cambio_total_M(params)
    assert abs(tr.M[-1] - (M0 + dM)) < 1e-3 * abs(dM)  # ya se asentó
    k_inicio = int(np.argmax(np.abs(tr.M - M0) > 1e-12))
    k_63 = int(np.argmax(np.abs(tr.M - M0) >= 0.63 * abs(dM)))
    t_63 = tr.t[k_63] - tr.t[k_inicio]
    print(f"\nPrueba 7: M empieza a cambiar en t = {tr.t[k_inicio]:.1f} s; 63 % a los {t_63:.1f} s")
    assert 3.0 <= t_63 <= 13.0


# ---------------------------------------------------------------- prueba 10
@pytest.mark.parametrize(
    ("seccion", "clave", "valor"),
    [
        ("dinamica", "tau_M", "8.0"),
        ("dinamica", "tau_F", "2.0"),
        ("dinamica", "tau_A", "3.0"),
        ("dinamica", "tau_H", "0.6"),
        ("dinamica", "theta", "10.0"),
        ("operacion", "lambda_nom", "1.25"),
        ("aire", "n2_por_o2", "3.5"),
        ("combustible", "atomos_hidrogeno", "6"),
        ("simulacion", "dt", "0.05"),
    ],
)
def test_10_cambiar_el_toml_cambia_la_simulacion(params, toml_modificado, seccion, clave, valor):
    p_mod = cargar_parametros(toml_modificado(seccion, clave, valor))
    # Escalón en ambas consignas para excitar todos los bloques; se compara en t = 30 s.
    def M_en_30s(p):
        c = consignas_constantes(1.05 * p.F_nom, 0.97 * p.A_nom, 30.0, p)
        return simular(c, p).M[-1]

    assert M_en_30s(p_mod) != pytest.approx(M_en_30s(params), rel=1e-6)


def test_10_lambda_falla_viene_del_toml(params, toml_modificado):
    p_mod = cargar_parametros(toml_modificado("operacion", "lambda_falla", "1.2"))
    tr = simular(consignas_constantes(p_mod.F_nom, p_mod.A_nom, 1.0, p_mod), p_mod)
    assert tr.falla.all()  # lambda_nom = 1,15 < 1,2
