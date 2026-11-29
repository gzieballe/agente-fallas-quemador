"""Efectos de las perturbaciones sobre la planta (especificación del controlador, secciones 3.1 y 3.2)."""

import pytest

from caldera.estequiometria import o2_equilibrio
from caldera.planta import PERTURBACIONES_NEUTRAS as NEUTRAS
from caldera.planta import Consignas, Mediciones, Perturbaciones, estado_inicial, medir, paso, razon_de_aire


def correr(estado, consignas, perturbaciones, p, pasos):
    estados, salidas = [estado], []
    for _ in range(pasos):
        estado, s = paso(estado, consignas, perturbaciones, p)
        estados.append(estado)
        salidas.append(s)
    return estados, salidas


def nominales(p):
    return Consignas(p.F_nom, p.A_nom)


# ---------------------------------------------------------------- composición del gas
def test_neutras_son_los_valores_por_defecto():
    assert NEUTRAS == Perturbaciones(c=0.0, b_F=0.0, b_A=0.0, b_M=0.0, atascado=False)


def test_razon_de_aire_con_composicion(params):
    lam0 = razon_de_aire(params.F_nom, params.A_nom, 0.0, params)
    assert razon_de_aire(params.F_nom, params.A_nom, 0.05, params) == pytest.approx(lam0 / 1.05, rel=1e-14)


def test_o2_equilibrio_con_composicion(params):
    lam, c = 1.1, 0.05
    esperado = params.nu_o2 * (1 + c) * (lam - 1) / (params.R_st * (1 + c) * lam + params.delta_gases)
    assert o2_equilibrio(lam, c, params) == esperado
    assert o2_equilibrio(0.99, c, params) == 0.0


def test_composicion_cambia_lambda_desde_el_mismo_paso(params):
    e0 = estado_inicial(params)
    _, s = paso(e0, nominales(params), Perturbaciones(c=0.05), params)
    assert s.lam == pytest.approx(params.lambda_nom / 1.05, rel=1e-14)
    assert s.o2_eq == o2_equilibrio(s.lam, 0.05, params)


def test_composicion_grande_produce_falla_inmediata(params):
    """Con c_k = 0,20 y caudales nominales, lambda_k = 1,15/1,20 < 1 en el mismo paso."""
    _, s = paso(estado_inicial(params), nominales(params), Perturbaciones(c=0.20), params)
    assert s.falla and s.lam < 1


def test_composicion_lleva_H_al_nuevo_equilibrio(params):
    c = 0.05
    estados, _ = correr(estado_inicial(params), nominales(params), Perturbaciones(c=c), params, 300)
    H_final = o2_equilibrio(params.lambda_nom / (1 + c), c, params)
    assert estados[-1].H == pytest.approx(H_final, abs=1e-12)


@pytest.mark.parametrize("c", [-1.0, -1.5, float("nan"), float("inf")])
def test_composicion_invalida(params, c):
    with pytest.raises(ValueError):
        paso(estado_inicial(params), nominales(params), Perturbaciones(c=c), params)


# ---------------------------------------------------------------- dámper atascado
def test_damper_atascado_conserva_el_caudal_de_aire(params):
    e0 = estado_inicial(params)
    C = Consignas(1.1 * params.F_nom, 1.1 * params.A_nom)
    estados, _ = correr(e0, C, Perturbaciones(atascado=True), params, 100)
    assert all(e.A == e0.A for e in estados)
    # El gas sí sigue su consigna.
    assert estados[-1].F == pytest.approx(1.1 * params.F_nom, abs=1e-4)


def test_damper_liberado_vuelve_al_primer_orden(params):
    e0 = estado_inicial(params)
    C = Consignas(params.F_nom, 1.1 * params.A_nom)
    estados, _ = correr(e0, C, Perturbaciones(atascado=True), params, 20)
    e1, _ = paso(estados[-1], C, NEUTRAS, params)
    assert e1.A == params.a_A * e0.A + (1 - params.a_A) * C.C_A


# ---------------------------------------------------------------- sesgos
def test_sesgos_no_cambian_la_planta(params):
    """Los sesgos solo afectan a las mediciones (sección 3.3), nunca al estado real."""
    C = Consignas(1.05 * params.F_nom, 0.95 * params.A_nom)
    con, s_con = correr(estado_inicial(params), C, Perturbaciones(b_F=0.1, b_A=-0.1, b_M=0.03), params, 200)
    sin, s_sin = correr(estado_inicial(params), C, NEUTRAS, params, 200)
    assert con == sin and s_con == s_sin


def test_composicion_cero_coincide_bit_a_bit_con_v11(params):
    """Con c_k = 0, lambda_k y O2_eq son idénticos a las fórmulas de la versión 1.1."""
    for F, A in [(1.0, 10.948), (0.7, 9.1), (1.3, 15.2)]:
        lam = razon_de_aire(F, A, 0.0, params)
        assert lam == A / (params.R_st * F)
        assert o2_equilibrio(lam, 0.0, params) == params.nu_o2 * (lam - 1) / (params.R_st * lam + params.delta_gases)


# ---------------------------------------------------------------- mediciones (sección 3.3)
def test_mediciones_neutras_son_el_estado_real(params):
    e = estado_inicial(params)
    assert medir(e, NEUTRAS, params) == Mediciones(F_med=e.F, A_med=e.A, M_med=e.M)


def test_mediciones_con_sesgos(params):
    estados, _ = correr(estado_inicial(params), Consignas(1.05, 10.0), NEUTRAS, params, 50)
    e = estados[-1]
    m = medir(e, Perturbaciones(b_F=0.04, b_A=-0.03, b_M=0.002), params)
    assert m.F_med == (1 + 0.04) * e.F
    assert m.A_med == (1 - 0.03) * e.A
    assert m.M_med == e.M + 0.002


def test_mediciones_no_dependen_de_composicion_ni_damper(params):
    e = estado_inicial(params)
    assert medir(e, Perturbaciones(c=0.1, atascado=True), params) == medir(e, NEUTRAS, params)
