"""Reproduce la tabla principal de resultados a partir de las trazas (especificacion_agente.md v1.2,
requisito 16.5).

Uso
    python scripts/tabla_principal.py final          # resultados/trazas/final -> resultados/tabla_principal_final.md
    python scripts/tabla_principal.py replicacion
"""

import argparse
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from caldera.ambiente import cargar_parametros_ambiente  # noqa: E402
from caldera.escenarios import DESARROLLO, RESERVADO, leer_division  # noqa: E402
from caldera.tabla import resumir_carpeta, tabla_markdown  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("conjunto", choices=["final", "replicacion"])
    ap.add_argument("--trazas", default=None, help="carpeta de trazas, por defecto resultados/trazas/<conjunto>")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    amb = cargar_parametros_ambiente()
    tipo = RESERVADO if a.conjunto == "final" else DESARROLLO
    esperados = sorted(i for i, c in leer_division().items() if c == tipo)
    carpeta = Path(a.trazas) if a.trazas else RAIZ / "resultados" / "trazas" / a.conjunto
    texto = tabla_markdown(resumir_carpeta(carpeta), a.conjunto, esperados, amb.semilla_maestra)
    destino = RAIZ / "resultados" / f"tabla_principal_{a.conjunto}.md"
    destino.write_text(texto, encoding="utf-8", newline="\n")
    print(texto)


if __name__ == "__main__":
    main()
