"""Genera tests/datos/regresion_lazo.json. Se ejecutó una sola vez, antes de introducir el ruido.

    python tests/generar_regresion.py
"""

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
sys.path.insert(0, str(RAIZ / "tests"))

from caldera.controlador import cargar_parametros_controlador  # noqa: E402
from caldera.parametros import cargar_parametros  # noqa: E402
from casos_regresion import RUTA_REFERENCIA, huellas  # noqa: E402

if __name__ == "__main__":
    p = cargar_parametros()
    pc = cargar_parametros_controlador(planta_nominal=p)
    RUTA_REFERENCIA.parent.mkdir(exist_ok=True)
    RUTA_REFERENCIA.write_text(json.dumps(huellas(p, pc), indent=1, sort_keys=True) + "\n",
                               encoding="utf-8", newline="\n")
    print(f"Referencia escrita en {RUTA_REFERENCIA}")
