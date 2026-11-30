"""Convierte un episodio de una traza en texto legible, una línea por decisión
(especificacion_agente.md v1.2, sección 10.4).

Uso
    python scripts/leer_traza.py resultados/trazas/final/mcts_07.jsonl.gz --episodio 0
    python scripts/leer_traza.py ... --con-verdad      # agrega el lambda real de la sección de verdad
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from caldera.trazas import leer_traza, texto_legible  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("traza")
    ap.add_argument("--episodio", type=int, default=None, help="por defecto, todos")
    ap.add_argument("--con-verdad", action="store_true")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    for linea in texto_legible(leer_traza(a.traza), a.episodio, a.con_verdad):
        print(linea)


if __name__ == "__main__":
    main()
