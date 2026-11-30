"""Trazas (especificacion_agente.md v1.2, sección 10).

Un archivo JSONL comprimido con gzip por método y escenario. Cada línea es un objeto con un campo
"tipo". Los registros de decisión tienen cuatro partes, lo percibido, el estado interno, la
decisión y la justificación. Los eventos son inicio y fin de episodio, falla, firma propia y cada
re-simulación de la clasificación propia. Las líneas de tipo "verdad" forman la sección de verdad,
marcada con "seccion": "verdad". Las escribe el árbitro (caldera.ciclo) en el papel del evaluador y
nunca llegan al método. Por decisión guardan el mínimo y el último lambda_k real del bloque
(decisión de Guillermo), y por escenario sus parámetros.

Los números de punto flotante se guardan con 7 cifras significativas para acotar el tamaño de
los archivos. No se registran las simulaciones internas una por una (sección 10.5).
"""

from __future__ import annotations

import gzip
import json
import math
from pathlib import Path
from typing import Iterable

CIFRAS = 7
PARTES_DECISION = ("percibido", "interno", "decision_tomada", "justificacion")


def _compactar(x):
    if isinstance(x, float):
        if math.isinf(x) or math.isnan(x):
            return str(x)
        return float(f"{x:.{CIFRAS}g}")
    if isinstance(x, dict):
        return {str(k): _compactar(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_compactar(v) for v in x]
    if hasattr(x, "item"):          # escalares de numpy
        return _compactar(x.item())
    return x


def linea(tipo: str, datos: dict) -> str:
    registro = {"tipo": tipo}
    if tipo == "verdad":
        registro["seccion"] = "verdad"
    registro.update(datos)
    return json.dumps(_compactar(registro), ensure_ascii=False, separators=(",", ":"))


class RegistroMemoria:
    """Registro en memoria, para pruebas y para el modo de demostración."""

    def __init__(self) -> None:
        self.lineas: list[str] = []

    def escribir(self, tipo: str, datos: dict) -> None:
        self.lineas.append(linea(tipo, datos))

    def registros(self) -> list[dict]:
        return [json.loads(x) for x in self.lineas]


class RegistroArchivo:
    """Registro en un archivo .jsonl.gz. Se usa como administrador de contexto."""

    def __init__(self, ruta: str | Path) -> None:
        self.ruta = Path(ruta)
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        self._f = gzip.open(self.ruta, "wt", encoding="utf-8", compresslevel=6)

    def escribir(self, tipo: str, datos: dict) -> None:
        self._f.write(linea(tipo, datos) + "\n")

    def cerrar(self) -> None:
        self._f.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc) -> None:
        self.cerrar()


def leer_traza(ruta: str | Path) -> list[dict]:
    with gzip.open(Path(ruta), "rt", encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def sin_verdad(registros: Iterable[dict]) -> list[dict]:
    return [r for r in registros if r.get("seccion") != "verdad"]


# ---------------------------------------------------------------- texto legible
def _fmt(x, formato=".4f"):
    return "—" if x is None else format(x, formato)


def _resumen_justificacion(j) -> str:
    if not isinstance(j, dict):
        return ""
    if "eleccion" in j:
        return "elección uniforme"
    if "accion" in j and "sesgos" in j:
        return _resumen_justificacion(j["accion"])
    if "recompensa_promedio" in j:
        r = j["recompensa_promedio"]
        return "r̄ " + ", ".join(f"{a} {v:.2f}" for a, v in r.items() if isinstance(v, (int, float)))
    partes = []
    for a, v in j.items():
        if isinstance(v, dict) and "visitas" in v:
            partes.append(f"{a} {v['visitas']}/{v['recompensa_promedio']:.2f}")
    return "visitas/r̄ " + ", ".join(partes)


def texto_legible(registros: Iterable[dict], episodio: int | None = None, con_verdad: bool = False) -> list[str]:
    """Una línea legible por decisión. Si con_verdad, agrega el lambda real de la sección de verdad."""
    registros = list(registros)
    verdad = {(r["episodio"], r["decision"]): r for r in registros
              if r.get("seccion") == "verdad" and "decision" in r}
    lineas = []
    for r in registros:
        if r["tipo"] != "decision" or (episodio is not None and r["episodio"] != episodio):
            continue
        p, i, d = r["percibido"], r["interno"], r["decision_tomada"]
        u = p["ultimo_paso"] or {}
        texto = (f"ep {r['episodio']:>3} | t {p['t']:6.1f} s | {d['accion']:<14}"
                 f" | M̃ {_fmt(u.get('M_med'))} | D {_fmt(u.get('D'), '.3f')} | u {_fmt(u.get('u'), '+.4f')}")
        if "sesgos" in d:
            texto += f" | sesgos {d['sesgos']}"
        if "creencia" in i:
            c = i["creencia"]
            texto += f" | θ̂ {c['theta']['mediana']:.1f} s [{c['theta']['intervalo_90'][0]:.1f}, {c['theta']['intervalo_90'][1]:.1f}]"
        texto += f" | firmas {len(i['firmas_conocidas'])} | B rest {i['presupuesto_restante']}"
        texto += f" | {_resumen_justificacion(r['justificacion'])}"
        if con_verdad and (r["episodio"], r["decision"]) in verdad:
            texto += f" | λ min {verdad[(r['episodio'], r['decision'])]['lam_min']:.4f}"
        lineas.append(texto)
    return lineas


__all__ = [
    "PARTES_DECISION", "linea", "RegistroMemoria", "RegistroArchivo", "leer_traza", "sin_verdad",
    "texto_legible",
]
