"""Mediciones con ruido (especificación del controlador v1.1, sección 3.3, y de perturbaciones,
secciones 4.2 y 9.1)."""

import numpy as np

from caldera.controlador import cargar_parametros_controlador
from caldera.lazo_cerrado import simular_lazo
from caldera.planta import PERTURBACIONES_NEUTRAS as NEUTRAS
from caldera.planta import Consignas, Perturbaciones, estado_inicial, medir, paso


def test_ruido_neutro_es_cero():
    assert (NEUTRAS.eps_F, NEUTRAS.eps_A, NEUTRAS.eps_M) == (0.0, 0.0, 0.0)


def test_medir_con_ruido(params):
    e = estado_inicial(params)
    pert = Perturbaciones(b_F=0.01, b_A=-0.02, b_M=0.003, eps_F=1e-3, eps_A=-5e-4, eps_M=2e-4)
    m = medir(e, pert, params)
    assert m.F_med == (1 + 0.01 + 1e-3) * e.F
    assert m.A_med == (1 - 0.02 - 5e-4) * e.A
    assert m.M_med == e.M + 0.003 + 2e-4


def test_el_ruido_no_afecta_a_la_planta(params):
    """El ruido entra solo en medir; paso no lo usa."""
    e = estado_inicial(params)
    C = Consignas(1.1, 1.2 * params.A_nom)
    assert paso(e, C, Perturbaciones(eps_F=0.1, eps_A=0.1, eps_M=0.1), params) == paso(e, C, NEUTRAS, params)


def test_simular_lazo_con_ruido_coincide_con_paso_a_paso(params):
    pc = cargar_parametros_controlador(planta_nominal=params)
    rng = np.random.default_rng(1)
    N = 200
    eps = {n: s * rng.standard_normal(N) for n, s in (("eps_F", 1.3e-3), ("eps_A", 5e-4), ("eps_M", 2.5e-4))}
    tr = simular_lazo(np.ones(N), params, pc, **eps)
    # Mediciones del paso k con el estado al inicio del paso.
    for k in (0, 57, 199):
        assert tr.F_med[k] == (1 + 0.0 + eps["eps_F"][k]) * tr.F[k]
        assert tr.A_med[k] == (1 + 0.0 + eps["eps_A"][k]) * tr.A[k]
        assert tr.M_med[k] == tr.M[k] + 0.0 + eps["eps_M"][k]
    assert np.array_equal(tr.eps_M, eps["eps_M"])
    assert np.any(tr.u != 0.0)
