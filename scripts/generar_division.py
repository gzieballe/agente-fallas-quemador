"""Genera config/division_escenarios.txt (especificacion_perturbaciones.md, sección 6.3).

    python scripts/generar_division.py

La división se sortea con la semilla maestra del TOML. El archivo se versiona y se congela con
la etiqueta que autoriza Guillermo; no se edita a mano.
"""

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from caldera.ambiente import cargar_parametros_ambiente  # noqa: E402
from caldera.escenarios import RUTA_DIVISION, texto_division  # noqa: E402

if __name__ == "__main__":
    RUTA_DIVISION.write_text(texto_division(cargar_parametros_ambiente()), encoding="utf-8", newline="\n")
    print(f"División escrita en {RUTA_DIVISION}")
