"""Utilidades compartidas por las pruebas."""

import re
from pathlib import Path

import pytest

from caldera.parametros import RUTA_CONFIG_POR_DEFECTO, cargar_parametros


@pytest.fixture
def params():
    """Parámetros de referencia leídos de config/planta.toml."""
    return cargar_parametros()


@pytest.fixture
def toml_modificado(tmp_path):
    """Devuelve una función que copia el TOML real cambiando una clave `clave = valor`
    dentro de una sección, y entrega la ruta de la copia."""

    def _crear(seccion: str, clave: str, valor: str) -> Path:
        texto = RUTA_CONFIG_POR_DEFECTO.read_text(encoding="utf-8")
        inicio = texto.index(f"[{seccion}]")
        fin = texto.find("\n[", inicio + 1)
        fin = len(texto) if fin == -1 else fin
        bloque, cambios = re.subn(rf"(?m)^{clave}\s*=.*$", f"{clave} = {valor}", texto[inicio:fin])
        assert cambios == 1, f"No se encontró {clave} en [{seccion}]"
        ruta = tmp_path / "planta.toml"
        ruta.write_text(texto[:inicio] + bloque + texto[fin:], encoding="utf-8")
        return ruta

    return _crear
