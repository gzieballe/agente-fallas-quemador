"""Información permitida, determinismo y trazas (especificacion_agente.md v1.1, secciones 10 y 16;
pruebas 9, 10 y 11 de la sección 17)."""

import inspect
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from ayudas_agente import CONJUNTOS, amb_con_fallas, fabrica_sintetica
from caldera.agente import cargar_parametros_agente
from caldera.ambiente import cargar_parametros_ambiente
from caldera.ciclo import Contexto, jugar_escenario
from caldera.copia import Raiz
from caldera.escenarios import Escenario
from caldera.estimacion import cargar_parametros_estimacion
from caldera.metodos import MCTS, Aleatorio, Voraz
from caldera.trazas import PARTES_DECISION, RegistroArchivo, RegistroMemoria, leer_traza, sin_verdad, texto_legible

RAIZ = Path(__file__).resolve().parents[1]
B = 60_000


@pytest.fixture(scope="module")
def amb():
    return amb_con_fallas(cargar_parametros_ambiente())


@pytest.fixture(scope="module")
def pa(amb):
    return cargar_parametros_agente(amb)


@pytest.fixture(scope="module")
def pe(amb):
    return cargar_parametros_estimacion(amb)


def metodos(amb, pa):
    return [MCTS(amb, pa), Voraz(amb, pa), Aleatorio()]


def correr(metodo, amb, pa, pe, registro, ocultos=None):
    return jugar_escenario(metodo, fabrica_sintetica(amb, ocultos), amb, pa, pe,
                           np.random.SeedSequence(5), B=B, registro=registro)


@pytest.fixture(scope="module")
def trazas(amb, pa, pe):
    salida = {}
    for m in metodos(amb, pa):
        r = RegistroMemoria()
        correr(m, amb, pa, pe, r)
        salida[m.nombre] = r
    return salida


# ---------------------------------------------------------------- prueba 9
def test_09_contexto_sin_magnitudes_reales():
    """El contexto, lo único que recibe un método, no tiene campos del escenario, de la traza real
    ni del registro."""
    prohibidos = {"Escenario", "Traza", "Registro", "RegistroMemoria", "RegistroArchivo", "EstadoEpisodio"}
    for nombre, tipo in Contexto.__annotations__.items():
        assert not any(p in str(tipo) for p in prohibidos), nombre
    for nombre, tipo in Raiz.__annotations__.items():
        assert not any(p in str(tipo) for p in prohibidos), nombre
    for clase in (MCTS, Voraz, Aleatorio):
        for metodo in ("elegir_sesgos", "elegir_accion"):
            assert list(inspect.signature(getattr(clase, metodo)).parameters) == ["self", "ctx", "rng"]


def test_09_el_metodo_ve_la_planta_estimada_y_no_la_real(amb, pa, pe):
    vistos = []

    class Espia(Voraz):
        def elegir_accion(self, ctx, rng):
            vistos.append(ctx)
            return super().elegir_accion(ctx, rng)

    res = correr(Espia(amb, pa), amb, pa, pe, None, CONJUNTOS["maximo"])
    assert vistos
    theta_real = 60.0
    for ctx in vistos:
        for campo in ctx:
            assert not isinstance(campo, Escenario)
        assert ctx.raiz.planta.theta != theta_real or ctx.raiz.planta.tau_A != 10.0
    assert res.presupuesto["usado"] == B


def test_09_la_verdad_esta_marcada_y_separada(trazas):
    for r in trazas.values():
        regs = r.registros()
        verdad = [x for x in regs if x["tipo"] == "verdad"]
        assert verdad and all(x["seccion"] == "verdad" for x in verdad)
        for x in sin_verdad(regs):
            assert "lam_min" not in str(x) and "evaluacion" not in x


# ---------------------------------------------------------------- prueba 10
def test_10_determinismo(amb, pa, pe, trazas):
    for m in metodos(amb, pa):
        r = RegistroMemoria()
        correr(m, amb, pa, pe, r)
        assert r.lineas == trazas[m.nombre].lineas, m.nombre


# ---------------------------------------------------------------- prueba 11
def test_11_cuatro_partes_y_una_linea_por_decision(trazas):
    for nombre, r in trazas.items():
        regs = r.registros()
        decisiones = [x for x in regs if x["tipo"] == "decision"]
        assert decisiones
        for x in decisiones:
            assert all(p in x for p in PARTES_DECISION), (nombre, x.keys())
        assert len(texto_legible(regs)) == len(decisiones)
        assert len(texto_legible(regs, episodio=0)) == sum(x["episodio"] == 0 for x in decisiones)
        tipos = {x["tipo"] for x in regs}
        assert {"inicio_episodio", "fin_episodio", "decision", "verdad"} <= tipos
    assert "resimulacion" in {x["tipo"] for x in trazas["voraz"].registros()} | {
        x["tipo"] for x in trazas["mcts"].registros()}
    assert "elección uniforme" in texto_legible(trazas["aleatorio"].registros())[0]


def test_11_archivo_y_script(tmp_path, trazas):
    ruta = tmp_path / "voraz.jsonl.gz"
    with RegistroArchivo(ruta) as reg:
        for x in trazas["voraz"].lineas:
            reg._f.write(x + "\n")
    regs = leer_traza(ruta)
    assert regs == trazas["voraz"].registros()
    salida = subprocess.run([sys.executable, str(RAIZ / "scripts" / "leer_traza.py"), str(ruta), "--episodio", "0"],
                            capture_output=True, text=True, encoding="utf-8", check=True).stdout
    assert len(salida.strip().splitlines()) == sum(1 for x in regs if x["tipo"] == "decision" and x["episodio"] == 0)
