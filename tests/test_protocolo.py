"""Estadística de las hipótesis, tabla principal y protección del congelamiento
(especificacion_agente.md v1.2, secciones 8, 9, 13 y requisito 16.5)."""

import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from ayudas_agente import amb_con_fallas, fabrica_sintetica
from caldera.agente import cargar_parametros_agente
from caldera.ambiente import cargar_parametros_ambiente
from caldera.ciclo import jugar_escenario
from caldera.estadistica import rangos_medios, spearman_una_cola, wilcoxon_una_cola
from caldera.estimacion import cargar_parametros_estimacion
from caldera.metodos import MCTS, Aleatorio, Voraz
from caldera.tabla import FINAL, REPLICACION, resumir_carpeta, tabla_markdown
from caldera.trazas import RegistroArchivo

RAIZ = Path(__file__).resolve().parents[1]


def test_rangos_medios():
    assert list(rangos_medios([3, 1, 3, 2])) == [3.5, 1.0, 3.5, 2.0]


def test_wilcoxon_exacto():
    w = wilcoxon_una_cola([1, 2, 3, 4, 5], [0, 0, 0, 0, 0])
    assert (w.n, w.W_mas, w.W_menos) == (5, 15.0, 0.0) and w.p == pytest.approx(1 / 32)
    assert w.biserial == 1.0


def test_wilcoxon_con_cero_y_empates():
    """d = [0, 1, -1, 2, 2]. Se descarta el cero; rangos medios 1,5, 1,5, 3,5, 3,5; W+ = 8,5. De
    las 16 asignaciones de signos, 3 dan W+ >= 8,5."""
    w = wilcoxon_una_cola([5, 6, 4, 7, 7], [5, 5, 5, 5, 5])
    assert (w.n, w.W_mas, w.W_menos) == (4, 8.5, 1.5)
    assert w.p == pytest.approx(3 / 16) and w.biserial == pytest.approx(0.7)


def test_wilcoxon_enumeracion_directa():
    """Compara la programación dinámica con la enumeración de los 2^n signos."""
    import itertools

    rng = np.random.default_rng(4)
    x, y = rng.integers(0, 6, 9), rng.integers(0, 6, 9)
    w = wilcoxon_una_cola(x, y)
    d = (x - y)[(x - y) != 0]
    r = rangos_medios(np.abs(d))
    sumas = [sum(ri for ri, s in zip(r, signos) if s) for signos in itertools.product([0, 1], repeat=len(d))]
    assert w.p == pytest.approx(np.mean([s >= w.W_mas - 1e-9 for s in sumas]))


def test_wilcoxon_sin_diferencias():
    assert wilcoxon_una_cola([2, 2], [2, 2]).p == 1.0


def test_spearman():
    rng = np.random.default_rng(0)
    s = spearman_una_cola([1, 2, 3, 4, 5], [2, 4, 5, 8, 9], rng)
    assert s.rho == pytest.approx(1.0) and s.p == pytest.approx(1 / 120, abs=0.002)
    s = spearman_una_cola([1, 1, 2, 2, 3, 3], [0, 0, 0, 1, 1, 1], rng, permutaciones=20_000)
    assert 0.8 < s.rho < 1 and s.p < 0.2
    assert spearman_una_cola([1, 1, 1], [0, 1, 1], rng).p is None


# ---------------------------------------------------------------- tabla principal
@pytest.fixture(scope="module")
def carpeta(tmp_path_factory):
    amb = amb_con_fallas(cargar_parametros_ambiente())
    pa, pe = cargar_parametros_agente(amb), cargar_parametros_estimacion(amb)
    carpeta = tmp_path_factory.mktemp("trazas")
    for i in (0, 1):
        for m in (MCTS(amb, pa), Voraz(amb, pa), Aleatorio()):
            with RegistroArchivo(carpeta / f"{m.nombre}_{i:02d}.jsonl.gz") as reg:
                jugar_escenario(m, fabrica_sintetica(amb, semilla=100 + i), amb, pa, pe,
                                np.random.SeedSequence(i), B=40_000, registro=reg)
    return carpeta


def test_tabla_principal(carpeta):
    resumenes = resumir_carpeta(carpeta)
    assert len(resumenes) == 6
    texto = tabla_markdown(resumenes, FINAL, [0, 1], 19990102)
    assert "**Principal.**" in texto and "**Secundaria.**" in texto and "Parcial" not in texto
    assert texto == tabla_markdown(resumir_carpeta(carpeta), FINAL, [0, 1], 19990102)
    texto = tabla_markdown(resumenes, REPLICACION, [0, 1, 2], 19990102)
    assert "**Parcial.**" in texto and "Principal" not in texto and "Faltan 2" in texto


# ---------------------------------------------------------------- protección
def test_correr_se_niega_sin_etiqueta():
    existe = subprocess.run(["git", "rev-parse", "-q", "--verify", "refs/tags/entornocongelado"],
                            cwd=RAIZ, capture_output=True).returncode == 0
    if existe:
        pytest.skip("La etiqueta entornocongelado ya existe.")
    r = subprocess.run([sys.executable, str(RAIZ / "scripts" / "correr.py"), "final"], cwd=RAIZ,
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode != 0 and "entornocongelado" in r.stderr
    assert not (RAIZ / "resultados" / "trazas" / "final").exists()


def test_tabla_principal_no_depende_de_pythonhashseed():
    """La tabla principal de la corrida final es la misma con distintos PYTHONHASHSEED, porque las
    firmas de la hipótesis secundaria se recorren en un orden determinista."""
    import os

    carpeta = RAIZ / "resultados" / "trazas" / "final"
    if not any(carpeta.glob("*.jsonl.gz")):
        pytest.skip("No hay trazas de la corrida final.")
    codigo = ("import sys; sys.path.insert(0, 'src'); sys.stdout.reconfigure(encoding='utf-8')\n"
              "from caldera.tabla import resumir_carpeta, tabla_markdown\n"
              "from caldera.escenarios import leer_division, RESERVADO\n"
              "e = sorted(i for i, c in leer_division().items() if c == RESERVADO)\n"
              "print(tabla_markdown(resumir_carpeta('resultados/trazas/final'), 'final', e, 19990102))")
    salidas = []
    for semilla in ("0", "1", "12345"):
        env = dict(os.environ, PYTHONHASHSEED=semilla)
        salidas.append(subprocess.run([sys.executable, "-c", codigo], cwd=RAIZ, env=env, capture_output=True,
                                      text=True, encoding="utf-8", check=True).stdout)
    assert salidas[0] == salidas[1] == salidas[2]
    assert "**Secundaria.**" in salidas[0]
