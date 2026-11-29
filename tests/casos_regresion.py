"""Casos de la referencia de regresión del lazo cerrado (especificacion_perturbaciones.md, prueba 1).

Cada caso es una simulación de `simular_lazo` con perturbaciones deterministas. Su huella es el
SHA-256 de los bytes de cada trayectoria, así que dos huellas iguales significan trayectorias
idénticas bit a bit. La referencia se generó con el código anterior a la introducción del ruido
y de la fluctuación (commit 8661c65 más los documentos de bf1995b), con
    python tests/generar_regresion.py
y no debe regenerarse salvo autorización de Guillermo.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

from caldera.lazo_cerrado import escalon, simular_lazo

RUTA_REFERENCIA = Path(__file__).resolve().parent / "datos" / "regresion_lazo.json"

# Campos de TrayectoriasLazo que existían antes del ruido. Una lista fija, para que agregar
# campos nuevos no cambie la huella.
CAMPOS = (
    "t", "F", "A", "H", "M", "u", "D", "c", "b_F", "b_A", "b_M", "atascado",
    "F_med", "A_med", "M_med", "lam_sp", "P_F", "P_A", "C_F", "C_A",
    "lam", "falla", "o2_eq", "entrada_analizador",
)


def casos(p, pc):
    """Diccionario nombre -> trayectorias. Reproduce las entradas de las pruebas 3 y 5 a 12."""
    t0 = 60.0
    r = {}
    r["equilibrio"] = simular_lazo(np.ones(3000), p, pc)
    r["subida_de_carga"] = simular_lazo(escalon(900.0, t0, 1.0, 1.1, p), p, pc)
    r["bajada_de_carga"] = simular_lazo(escalon(900.0, t0, 1.0, 0.9, p), p, pc)
    c = escalon(1500.0, t0, 0.0, 0.05, p)
    r["composicion_005"] = simular_lazo(np.ones_like(c), p, pc, c=c)
    b_M = escalon(1500.0, t0, 0.0, 0.03, p)
    r["sesgo_analizador"] = simular_lazo(np.ones_like(b_M), p, pc, b_M=b_M)
    b_M = b_M.copy()
    b_M[int(round(400.0 / p.dt)):] = 0.0
    r["antienrollamiento"] = simular_lazo(np.ones_like(b_M), p, pc, b_M=b_M)
    D = escalon(900.0, t0, 1.0, 1.1, p)
    s = escalon(900.0, t0, 0.0, 1.0, p).astype(bool)
    r["damper_atascado"] = simular_lazo(D, p, pc, atascado=s)
    for valor in (0.14, 0.20):
        c = escalon(1500.0, t0, 0.0, valor, p)
        r[f"composicion_{valor:.2f}"] = simular_lazo(np.ones_like(c), p, pc, c=c)
    # Todas las perturbaciones a la vez.
    D = escalon(900.0, 30.0, 1.0, 1.2, p)
    c = escalon(900.0, 120.0, 0.0, 0.03, p)
    b_M = escalon(900.0, 200.0, 0.0, -0.002, p)
    s = escalon(900.0, 400.0, 0.0, 1.0, p).astype(bool)
    r["combinado"] = simular_lazo(D, p, pc, c=c, b_F=0.01, b_A=-0.02, b_M=b_M, atascado=s)
    return r


def huella(tr) -> dict[str, str]:
    """SHA-256 de cada campo de CAMPOS y del estado final."""
    h = {campo: hashlib.sha256(np.ascontiguousarray(getattr(tr, campo)).tobytes()).hexdigest()
         for campo in CAMPOS}
    h["estado_final"] = hashlib.sha256(repr(tr.estado_final).encode()).hexdigest()
    return h


def huellas(p, pc) -> dict[str, dict[str, str]]:
    return {nombre: huella(tr) for nombre, tr in casos(p, pc).items()}


def leer_referencia() -> dict[str, dict[str, str]]:
    return json.loads(RUTA_REFERENCIA.read_text(encoding="utf-8"))
