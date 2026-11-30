"""Corrida final y replicación (especificacion_agente.md v1.2, sección 8).

Uso
    python scripts/correr.py final [--procesos 2]          # 15 escenarios reservados, una sola vez
    python scripts/correr.py replicacion [--procesos 2]    # 35 escenarios de desarrollo
Opciones
    --metodos mcts voraz aleatorio   métodos a correr (por defecto los tres)
    --escenarios 3 7 ...             subconjunto de escenarios (por defecto todos los del conjunto)

Cada combinación de método y escenario es independiente y determinista (requisito 16.4) y escribe
resultados/trazas/<conjunto>/<metodo>_<escenario>.jsonl.gz. Una combinación cuya traza ya existe
se salta, para poder retomar una replicación parcial. La replicación ordena los trabajos por
escenario, para que una corrida parcial deje escenarios completos.

Protección (CLAUDE.md, Validez de la evaluación, regla 3; sección 9). El comando se niega a correr
si no existe la etiqueta entornocongelado, si el commit actual no la contiene o si src/ y config/
difieren de la versión etiquetada. Retomar una corrida interrumpida no la repite, porque cada
combinación es determinista y las ya terminadas se saltan.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

ETIQUETA = "entornocongelado"
CARPETA = RAIZ / "resultados" / "trazas"


def _git(*args) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=RAIZ, capture_output=True, text=True)


def verificar_congelamiento() -> None:
    if _git("rev-parse", "-q", "--verify", f"refs/tags/{ETIQUETA}").returncode != 0:
        sys.exit(f"No existe la etiqueta {ETIQUETA}. No se corre ninguna búsqueda sobre escenarios antes de "
                 "que Guillermo la autorice (especificacion_agente.md, sección 9).")
    if _git("merge-base", "--is-ancestor", ETIQUETA, "HEAD").returncode != 0:
        sys.exit(f"El commit actual no contiene la etiqueta {ETIQUETA}.")
    if _git("diff", "--quiet", ETIQUETA, "--", "src", "config").returncode != 0:
        sys.exit(f"src/ o config/ difieren de {ETIQUETA}. Todo cambio posterior requiere autorización de Guillermo.")


def trabajo(args):
    """Corre un método en un escenario y escribe su traza. Se ejecuta en un proceso aparte."""
    metodo_nombre, i, conjunto, salida = args
    from caldera.agente import cargar_parametros_agente
    from caldera.ambiente import cargar_parametros_ambiente
    from caldera.ciclo import fabrica_de_escenario, jugar_escenario
    from caldera.escenarios import construir_escenario, semilla_metodo
    from caldera.estimacion import cargar_parametros_estimacion
    from caldera.metodos import crear_metodo
    from caldera.trazas import RegistroArchivo

    amb = cargar_parametros_ambiente()
    pa = cargar_parametros_agente(amb)
    pe = cargar_parametros_estimacion(amb)
    metodo = crear_metodo(metodo_nombre, amb, pa)
    ruta = Path(salida) / f"{metodo_nombre}_{i:02d}.jsonl.gz"
    temporal = ruta.with_suffix(".tmp")
    t0 = time.perf_counter()
    with RegistroArchivo(temporal) as reg:
        esc = construir_escenario(amb, i, 0)
        reg.escribir("verdad", {"escenario": i, "conjunto": conjunto, "ocultos": esc.ocultos,
                                "theta_ef": esc.theta_ef})
        res = jugar_escenario(metodo, fabrica_de_escenario(amb, i, reservado_autorizado=(conjunto == "final")),
                              amb, pa, pe, semilla_metodo(amb, metodo.indice, i), registro=reg)
    temporal.replace(ruta)
    resumen = {
        "metodo": metodo_nombre, "escenario": i, "conjunto": conjunto,
        "fallas_distintas": res.n_fallas_distintas, "episodios_completos": res.episodios_completos,
        "pasos_hasta_primera_falla": None if not res.fallas else res.pasos_hasta_primera_falla,
        "fallas": [{
            "episodio": f.episodio, "paso_falla": f.paso_falla, "pasos_presupuesto": f.pasos_presupuesto,
            "firma": None if f.evaluacion is None else list(f.evaluacion.firma),
            "firma_propia": None if f.firma_propia is None else list(f.firma_propia),
            "n_tipos_usados": None if f.evaluacion is None else f.evaluacion.n_tipos_usados,
            "plausibilidad": None if f.evaluacion is None or f.evaluacion.plausibilidad is None
            else f.evaluacion.plausibilidad._asdict(),
            "tiempo_atasco_falla": None if f.evaluacion is None else f.evaluacion.tiempo_atasco_falla,
        } for f in res.fallas],
        "escenario_defectuoso": res.defectuoso,
        "presupuesto": res.presupuesto, "tiempos_s": res.tiempos, "tiempo_total_s": time.perf_counter() - t0,
    }
    ruta.with_name(ruta.name.replace(".jsonl.gz", ".json")).write_text(
        json.dumps(resumen, ensure_ascii=False, indent=1), encoding="utf-8")
    return metodo_nombre, i, resumen["fallas_distintas"], resumen["tiempo_total_s"]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("conjunto", choices=["final", "replicacion"])
    ap.add_argument("--procesos", type=int, default=2)
    ap.add_argument("--metodos", nargs="+", default=["mcts", "voraz", "aleatorio"])
    ap.add_argument("--escenarios", nargs="+", type=int)
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    verificar_congelamiento()

    from multiprocessing import Pool

    from caldera.ambiente import cargar_parametros_ambiente
    from caldera.escenarios import DESARROLLO, RESERVADO, leer_division

    amb = cargar_parametros_ambiente()
    tipo = RESERVADO if a.conjunto == "final" else DESARROLLO
    escenarios = sorted(i for i, c in leer_division().items() if c == tipo)
    if a.escenarios:
        if not set(a.escenarios) <= set(escenarios):
            sys.exit(f"Los escenarios {sorted(set(a.escenarios) - set(escenarios))} no son de {a.conjunto}.")
        escenarios = sorted(a.escenarios)
    salida = CARPETA / a.conjunto
    salida.mkdir(parents=True, exist_ok=True)
    trabajos = [(m, i, a.conjunto, str(salida)) for i in escenarios for m in a.metodos
                if not (salida / f"{m}_{i:02d}.jsonl.gz").exists()]
    print(f"{a.conjunto}: {len(trabajos)} combinaciones de método y escenario, {a.procesos} procesos")
    with Pool(a.procesos) as pool:
        for m, i, n, t in pool.imap_unordered(trabajo, trabajos):
            print(f"{m:<9} escenario {i:>2}  fallas distintas {n:>3}  {t / 60:.1f} min", flush=True)


if __name__ == "__main__":
    main()
