"""Escenarios y semillas (especificacion_perturbaciones.md v1.2, secciones 4 y 6; pruebas 2, 3 a 6 y 17).

Las pruebas 3 y 17 generan también los escenarios reservados, pero solo comparan igualdad y
nunca muestran sus valores (decisión 10 de Guillermo; CLAUDE.md, Validez de la evaluación).
"""

import dataclasses
import hashlib
import math

import numpy as np
import pytest

from caldera.ambiente import cargar_parametros_ambiente
from caldera.escenarios import (
    DESARROLLO, RESERVADO, PARAMETROS_OCULTOS, construir_escenario, division, escenario_nulo,
    escenarios_de_desarrollo, fluctuacion, generar_escenario, leer_division, semilla_metodo,
    semilla_parametros, semillas_episodio, sortear_parametros, sortear_ruido, texto_division,
)
from caldera.escenarios import RUTA_DIVISION


@pytest.fixture(scope="module")
def amb():
    return cargar_parametros_ambiente()


def huella(e):
    h = hashlib.sha256(repr(sorted(e.ocultos.items())).encode())
    for x in (e.eps_F, e.eps_A, e.eps_M, e.eta):
        h.update(x.tobytes())
    return h.hexdigest()


EPISODIOS = (0, 1, 7)


def semillas_de(amb, i):
    return [semilla_parametros(amb, i)] + [s for j in EPISODIOS for s in semillas_episodio(amb, i, j)]


# ---------------------------------------------------------------- prueba 3
def test_03_independencia_de_flujos(amb):
    antes = [huella(construir_escenario(amb, i, j)) for i in range(amb.N_esc) for j in EPISODIOS]
    # Usar semillas de métodos de búsqueda, con cualquier valor, no altera ningún escenario ni episodio.
    for clave in [(0, 0, 0), (1, 3, 7), (2, 49, 123456)]:
        np.random.default_rng(semilla_metodo(amb, *clave)).random(10_000)
    assert [huella(construir_escenario(amb, i, j)) for i in range(amb.N_esc) for j in EPISODIOS] == antes
    # Las claves de los métodos están separadas de las de los escenarios y de la división.
    estados_esc = {tuple(s.generate_state(4)) for i in range(amb.N_esc) for s in semillas_de(amb, i)}
    estados_met = {tuple(semilla_metodo(amb, m, i).generate_state(4)) for m in range(3) for i in range(amb.N_esc)}
    assert not estados_esc & estados_met
    # Cada escenario depende solo de su índice, no de N_esc.
    otro = dataclasses.replace(amb, N_esc=80)
    assert huella(construir_escenario(otro, 7, 1)) == antes[7 * len(EPISODIOS) + 1]


def test_flujos_independientes_dentro_del_escenario(amb):
    s = semillas_de(amb, 0)
    assert len({tuple(x.generate_state(4)) for x in s}) == 1 + 2 * len(EPISODIOS)


# ---------------------------------------------------------------- prueba 2, secuencias por episodio
def test_02_secuencias_por_episodio(amb):
    """Sección 6.4: los parámetros dependen solo del escenario; el ruido y la fluctuación, del
    escenario y del número de episodio, y son las mismas para el episodio j de cualquier método
    (la generación no recibe ninguna semilla de método)."""
    i = escenarios_de_desarrollo(amb)[0]
    e0, e0b, e1 = (generar_escenario(amb, i, episodio=j) for j in (0, 0, 1))
    assert e0.ocultos == e1.ocultos and e0.planta == e1.planta
    assert (e0.indice, e0.episodio, e1.episodio) == (i, 0, 1)
    for nombre in ("eps_F", "eps_A", "eps_M", "eta"):
        assert np.array_equal(getattr(e0, nombre), getattr(e0b, nombre))
        assert not np.array_equal(getattr(e0, nombre), getattr(e1, nombre))
    with pytest.raises(ValueError):
        generar_escenario(amb, i, episodio=-1)


# ---------------------------------------------------------------- prueba 4
def test_04_parametros_sorteados(amb):
    rng = np.random.default_rng(4)
    sorteos = [sortear_parametros(rng, amb) for _ in range(10_000)]
    for nombre in PARAMETROS_OCULTOS:
        bajo, alto = amb.rangos[nombre]
        x = np.array([s[nombre] for s in sorteos])
        assert np.all((x >= bajo) & (x <= alto)), nombre
        if nombre == "theta":
            esperado = (math.log(bajo) + math.log(alto)) / 2
            assert abs(np.mean(np.log(x)) - esperado) / esperado < 0.02
        else:
            assert abs(np.mean(x) - (bajo + alto) / 2) / ((bajo + alto) / 2) < 0.02


def test_parametros_del_escenario(amb):
    e = generar_escenario(amb, escenarios_de_desarrollo(amb)[0], episodio=0)
    assert tuple(e.ocultos) == PARAMETROS_OCULTOS
    for nombre in ("tau_F", "tau_A", "tau_H", "tau_M"):
        assert getattr(e.planta, nombre) == e.ocultos[nombre]
    assert e.planta.theta == e.ocultos["theta"]
    assert e.theta_ef == e.planta.n * amb.dt and abs(e.theta_ef - e.ocultos["theta"]) <= amb.dt / 2 + 1e-12
    # El controlador no cambia entre escenarios (sección 4.1).
    assert amb.controlador.planta_nominal.tau_A == 5.0


# ---------------------------------------------------------------- prueba 5
def test_05_ruido_de_medicion(amb):
    # Criterio de la media ampliado de 3 a 4 sigma por decisión de Guillermo: con 3 sigma la
    # prueba fallaba por azar en cerca de 0,8 % de las semillas, y con la semilla 5 eps_M dio
    # -3,01 sigma. Se conserva la semilla 5 en lugar de cambiarla.
    N = 10**6
    for x, sigma in zip(sortear_ruido(np.random.default_rng(5), amb, N), (amb.sigma_F, amb.sigma_A, amb.sigma_M)):
        assert abs(np.mean(x)) < 4 * sigma / math.sqrt(N)
        assert abs(np.std(x) - sigma) / sigma < 0.01


def test_ruido_independiente_entre_instrumentos(amb):
    eF, eA, eM = sortear_ruido(np.random.default_rng(6), amb, 10**5)
    c = np.corrcoef([eF, eA, eM])
    assert np.all(np.abs(c[np.triu_indices(3, 1)]) < 0.02)


# ---------------------------------------------------------------- prueba 6
def test_06_fluctuacion_implementacion(amb):
    w = np.random.default_rng(6).standard_normal(10**7 - 1)
    eta = fluctuacion(w, amb.a_D, amb.sigma_D)
    assert eta[0] == 0.0
    assert abs(np.std(eta) - amb.sigma_D) / amb.sigma_D < 0.05
    retardo = int(round(amb.tau_D / amb.dt))
    x = eta - eta.mean()
    rho = np.dot(x[:-retardo], x[retardo:]) / np.dot(x, x)
    assert abs(rho - math.exp(-1)) < 0.05


def test_fluctuacion_es_la_recursion(amb):
    w = np.array([0.3, -1.2, 2.0])
    eta = fluctuacion(w, amb.a_D, amb.sigma_D)
    g = amb.sigma_D * math.sqrt(1 - amb.a_D**2)
    assert eta[1] == g * 0.3 and eta[2] == amb.a_D * eta[1] + g * -1.2 and len(eta) == 4


# ---------------------------------------------------------------- prueba 17
def test_17_division(amb):
    d = division(amb)
    assert len(d) == 50 and sorted(d) == list(range(50))
    assert sum(c == DESARROLLO for c in d.values()) == 35
    assert sum(c == RESERVADO for c in d.values()) == 15
    assert division(amb) == d                                  # reproducible
    assert leer_division() == d                                # el archivo versionado coincide
    assert RUTA_DIVISION.read_text(encoding="utf-8") == texto_division(amb)
    assert len({huella(construir_escenario(amb, i, 0)) for i in range(50)}) == 50   # sin repetidos


def test_los_reservados_no_se_generan_sin_autorizacion(amb):
    reservado = next(i for i, c in leer_division().items() if c == RESERVADO)
    with pytest.raises(PermissionError):
        generar_escenario(amb, reservado, episodio=0)
    assert len(escenarios_de_desarrollo(amb)) == 35


def test_escenario_inmutable(amb):
    e = generar_escenario(amb, escenarios_de_desarrollo(amb)[0], episodio=0)
    with pytest.raises(dataclasses.FrozenInstanceError):
        e.indice = 3
    with pytest.raises(ValueError):
        e.eta[5] = 1.0
    assert len(e.eta) == len(e.eps_M) == amb.N_pasos and e.eta[0] == 0.0


def test_escenario_nulo(amb):
    e = escenario_nulo(amb)
    assert not e.eps_F.any() and not e.eps_A.any() and not e.eps_M.any() and not e.eta.any()
    assert e.planta == amb.controlador.planta_nominal
