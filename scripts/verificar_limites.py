"""Verifica los límites de actuación en todas las trazas de una carpeta y escribe el reporte
(especificacion_agente.md v1.2, sección 12).

Uso
    python scripts/verificar_limites.py resultados/trazas/final
Escribe <carpeta>/verificacion_limites.md con las decisiones revisadas y las violaciones por
método y escenario.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from caldera.ambiente import cargar_parametros_ambiente  # noqa: E402
from caldera.trazas import leer_traza  # noqa: E402
from caldera.verificador import verificar_registros  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("carpeta")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    amb = cargar_parametros_ambiente()
    carpeta = Path(a.carpeta)
    L = ["# Verificación de los límites de actuación\n",
         f"Trazas de `{carpeta.as_posix()}` (especificacion_agente.md v1.2, sección 12).\n",
         "| Traza | Decisiones revisadas | Violaciones |", "|---|---|---|"]
    total_d = total_v = 0
    detalles = []
    for ruta in sorted(carpeta.glob("*.jsonl.gz")):
        rep = verificar_registros(leer_traza(ruta), amb)
        nombre = ruta.name.removesuffix(".jsonl.gz")
        L.append(f"| {nombre} | {rep.decisiones} | {len(rep.violaciones)} |")
        total_d += rep.decisiones
        total_v += len(rep.violaciones)
        detalles += [f"- {nombre}, {v}" for v in rep.violaciones]
    L.append(f"| **Total** | {total_d} | {total_v} |\n")
    if detalles:
        L += ["## Violaciones\n"] + detalles
    texto = "\n".join(L) + "\n"
    (carpeta / "verificacion_limites.md").write_text(texto, encoding="utf-8", newline="\n")
    print(texto)
    sys.exit(1 if total_v else 0)


if __name__ == "__main__":
    main()
