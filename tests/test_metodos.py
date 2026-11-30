"""MCTS y búsqueda voraz (especificacion_agente.md v1.2, secciones 5 y 6; pruebas 1, 5 y 6 de la
sección 17)."""

import math

import numpy as np
import pytest

from ayudas_agente import amb_con_fallas, fabrica_sintetica
from caldera.agente import CLASIFICACION, INTERNO, REAL, Presupuesto, cargar_parametros_agente
from caldera.ambiente import cargar_parametros_ambiente
from caldera.ciclo import Contexto, jugar_escenario
from caldera.copia import Simulacion, Tiempos, disponibles_del_menu, raiz_inicial
from caldera.episodio import Accion, Sesgos
from caldera.estimacion import cargar_parametros_estimacion
from caldera.metodos import MCTS, NIVELES, Nodo, Voraz, eleccion_final, seleccionar_uct

A = Accion
NP = A.NO_PERTURBAR


@pytest.fixture(scope="module")
def amb():
    return cargar_parametros_ambiente()


@pytest.fixture(scope="module")
def pa(amb):
    return cargar_parametros_agente(amb)


@pytest.fixture(scope="module")
def pe(amb):
    return cargar_parametros_estimacion(amb)


def contexto_inicial(amb, B=10**7, firmas=()):
    raiz = raiz_inicial(amb.controlador.planta_nominal, amb)
    return Contexto(raiz, disponibles_del_menu(raiz.menu, amb), tuple(firmas), frozenset(), Presupuesto(B), Tiempos())


# ---------------------------------------------------------------- prueba 5
def nodo_con(estadisticas):
    nodo = Nodo()
    for opcion, (n, total) in estadisticas.items():
        h = Nodo()
        h.n, h.total = n, total
        nodo.hijos[opcion] = h
    nodo.n = sum(n for n, _ in estadisticas.values())
    return nodo


def test_05_seleccion_coincide_con_la_formula():
    C_p = 1 / math.sqrt(2)
    est = {"a": (3, 1.8), "b": (5, 3.5), "c": (2, 0.6)}
    nodo = nodo_con(est)
    N = 10
    esperado = max(est, key=lambda o: est[o][1] / est[o][0] + C_p * math.sqrt(math.log(N) / est[o][0]))
    opcion, nueva = seleccionar_uct(nodo, list(est), C_p, np.random.default_rng(0))
    assert opcion == esperado and not nueva
    # Con una opción no probada, se elige esa.
    opcion, nueva = seleccionar_uct(nodo, ["a", "b", "c", "d"], C_p, np.random.default_rng(0))
    assert opcion == "d" and nueva


def test_05_con_muchas_simulaciones_la_mejor_es_la_mas_visitada():
    """Bandido sintético con recompensas de Bernoulli de medias conocidas."""
    medias = {"a": 0.2, "b": 0.5, "c": 0.8}
    rng = np.random.default_rng(3)
    raiz = Nodo()
    for _ in range(3000):
        opcion, nueva = seleccionar_uct(raiz, list(medias), 1 / math.sqrt(2), rng)
        if nueva:
            raiz.hijos[opcion] = Nodo()
        r = float(rng.random() < medias[opcion])
        raiz.hijos[opcion].n += 1
        raiz.hijos[opcion].total += r
        raiz.n += 1
    visitas = {o: h.n for o, h in raiz.hijos.items()}
    assert max(visitas, key=visitas.get) == "c"
    assert eleccion_final(raiz, rng) == "c"


def test_eleccion_final_desempata_por_promedio():
    raiz = nodo_con({"a": (3, 0.3), "b": (3, 2.4), "c": (1, 1.0)})
    assert eleccion_final(raiz, np.random.default_rng(0)) == "b"


# ---------------------------------------------------------------- prueba 6
def test_06_voraz_elige_la_accion_claramente_mejor(amb, pa):
    """Con escalones de gas de 0,20, subir el gas lleva a la falla dentro del horizonte (r = 1) y
    las demás acciones no, así que la voraz la elige."""
    amb_f = amb_con_fallas(amb)
    ctx = contexto_inicial(amb_f)
    sim = Simulacion(ctx.raiz, Sesgos(), amb_f, pa, Presupuesto(10**6), np.random.default_rng(0))
    sim.aplicar(A.GAS_MAS)
    while not sim.terminada:
        sim.aplicar(NP)
    assert sim.falla
    accion, just = Voraz(amb_f, pa).elegir_accion(ctx, np.random.default_rng(1))
    assert accion is A.GAS_MAS
    promedios = just["recompensa_promedio"]
    assert promedios[A.GAS_MAS.value] == 1.0 and max(v for a, v in promedios.items() if a != A.GAS_MAS.value) < 1.0


def test_06_voraz_respeta_la_novedad(amb, pa):
    """Si la firma ("c",) ya es conocida, subir el gas recibe r = 0."""
    amb_f = amb_con_fallas(amb)
    ctx = contexto_inicial(amb_f, firmas=[("c",)])
    _, just = Voraz(amb_f, pa).elegir_accion(ctx, np.random.default_rng(1))
    assert just["recompensa_promedio"][A.GAS_MAS.value] == 0.0


def test_costo_de_planificacion(amb, pa):
    """K = 6 y J = 1 cuestan lo mismo por decisión con seis acciones disponibles; en t = 0 la voraz
    evalúa además 15 niveles de sesgo y MCTS hace tres árboles más (decisiones de Guillermo)."""
    H = pa.pasos_hor
    ctx = contexto_inicial(amb)
    assert len(ctx.disponibles) == 6          # en t = 0 se ofrecen las seis acciones
    MCTS(amb, pa).elegir_accion(ctx, np.random.default_rng(0))
    assert ctx.presupuesto.por_categoria[INTERNO] == pa.K * H
    ctx = contexto_inicial(amb)
    Voraz(amb, pa).elegir_accion(ctx, np.random.default_rng(0))
    assert ctx.presupuesto.por_categoria[INTERNO] == pa.J * len(ctx.disponibles) * H
    ctx = contexto_inicial(amb)
    sesgos, _ = Voraz(amb, pa).elegir_sesgos(ctx, np.random.default_rng(0))
    assert ctx.presupuesto.usado == 15 * pa.J * H and all(x in NIVELES for x in sesgos)
    ctx = contexto_inicial(amb)
    sesgos, just = MCTS(amb, pa).elegir_sesgos(ctx, np.random.default_rng(0))
    assert ctx.presupuesto.usado == 3 * pa.K * H and all(x in NIVELES for x in sesgos)
    assert sum(v["visitas"] for v in just["b_F"].values()) == pa.K


# ---------------------------------------------------------------- prueba 1 con los planificadores
@pytest.mark.parametrize("clase", [MCTS, Voraz])
def test_01_presupuesto_planificadores(amb, pa, pe, clase):
    amb_f = amb_con_fallas(amb)
    B = 60_000
    res = jugar_escenario(clase(amb_f, pa), fabrica_sintetica(amb_f), amb_f, pa, pe,
                          np.random.SeedSequence(11), B=B)
    p = res.presupuesto
    assert p["usado"] == p[REAL] + p[INTERNO] + p[CLASIFICACION] == B
    assert p[INTERNO] > 0
    for f in res.fallas:
        if f.firma_propia is not None:
            assert f.firma_propia == f.evaluacion.firma
