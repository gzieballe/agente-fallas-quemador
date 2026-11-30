"""Vista compacta de scripts/demo.py y scripts/leer_traza.py (pedido de Guillermo del 30 de
noviembre de 2026). Sin --compacta la salida no cambia."""

import subprocess
import sys
import unicodedata
from pathlib import Path

import numpy as np
import pytest

from ayudas_agente import amb_con_fallas, fabrica_sintetica
from caldera.agente import cargar_parametros_agente
from caldera.ambiente import cargar_parametros_ambiente
from caldera.ciclo import jugar_escenario
from caldera.estimacion import cargar_parametros_estimacion
from caldera.metodos import MCTS, Aleatorio
from caldera.trazas import RegistroArchivo, leer_traza, texto_legible

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
from vista_compacta import ANCHO, texto_compacto  # noqa: E402


@pytest.fixture(scope="module")
def trazas(tmp_path_factory):
    amb = amb_con_fallas(cargar_parametros_ambiente())
    pa, pe = cargar_parametros_agente(amb), cargar_parametros_estimacion(amb)
    carpeta = tmp_path_factory.mktemp("compacta")
    rutas = {}
    for m in (MCTS(amb, pa), Aleatorio()):
        ruta = carpeta / f"{m.nombre}_00.jsonl.gz"
        with RegistroArchivo(ruta) as reg:
            jugar_escenario(m, fabrica_sintetica(amb), amb, pa, pe, np.random.SeedSequence(5), B=60_000, registro=reg)
        rutas[m.nombre] = ruta
    return rutas


def leer(ruta, *opciones):
    return subprocess.run([sys.executable, str(RAIZ / "scripts" / "leer_traza.py"), str(ruta), *opciones],
                          capture_output=True, text=True, encoding="utf-8", check=True).stdout.splitlines()


def test_sin_compacta_la_salida_no_cambia(trazas):
    regs = leer_traza(trazas["mcts"])
    assert leer(trazas["mcts"], "--episodio", "0") == texto_legible(regs, 0)
    assert leer(trazas["mcts"], "--con-verdad") == texto_legible(regs, None, True)


@pytest.mark.parametrize("metodo", ["mcts", "aleatorio"])
def test_compacta_ancho_y_caracteres(trazas, metodo):
    lineas = leer(trazas[metodo], "--compacta", "--con-verdad")
    assert lineas == texto_compacto(leer_traza(trazas[metodo]), None, True)
    assert max(len(x) for x in lineas) <= ANCHO
    assert not any(unicodedata.combining(ch) for x in lineas for ch in x)
    assert sum(x.startswith("Sesgos iniciales") for x in lineas) == sum(x.startswith("Episodio") for x in lineas)
    assert any("theta_est" in x and "lambda_min" in x for x in lineas)
    assert not any("firmas" in x or "B rest" in x for x in lineas)


def test_compacta_resume_la_falla(trazas):
    regs = leer_traza(trazas["mcts"])
    ep = next(r["episodio"] for r in regs if r["tipo"] == "falla")
    lineas = texto_compacto(regs, ep, con_verdad=True)
    i = next(k for k, x in enumerate(lineas) if x.startswith("FALLA"))
    assert lineas[i + 1].startswith("  solo con {ninguna}")
    assert lineas[-1].startswith("Firma 1-mínima (evaluador)")
    decisiones = sum(1 for r in regs if r["tipo"] == "decision" and r["episodio"] == ep)
    assert len(lineas) == 1 + 1 + 2 + decisiones + 1 + sum(x.startswith("  solo con") for x in lineas) + 1
