"""Pruebas de las hipótesis (especificacion_agente.md v1.1, sección 13; precisión 2.16 de
docs/cambios_respecto_al_avance.md).

Detalles de cálculo decididos por Guillermo antes del congelamiento
- Wilcoxon pareada de una cola (Wilcoxon, 1945). Se descartan las diferencias nulas, los empates
  reciben rangos medios y el valor p es exacto, sobre todas las asignaciones de signos. Se calcula
  con la distribución exacta por programación dinámica, que equivale a enumerarlas.
- Spearman de una cola (Spearman, 1904). Rangos medios para los empates y valor p con 10^5
  permutaciones, con la clave de semilla (3,).

Tamaño de efecto (sección 13.3, sin definición en la especificación). Para Wilcoxon, la
correlación biserial de rangos pareada, (W+ - W-)/(W+ + W-), y para Spearman el propio rho.
"""

from __future__ import annotations

from typing import NamedTuple

import numpy as np


def rangos_medios(x) -> np.ndarray:
    """Rangos de 1 a n, con el promedio de los rangos en los empates."""
    x = np.asarray(x, dtype=float)
    orden = np.argsort(x, kind="mergesort")
    r = np.empty(len(x))
    i = 0
    xs = x[orden]
    while i < len(x):
        j = i
        while j + 1 < len(x) and xs[j + 1] == xs[i]:
            j += 1
        r[orden[i:j + 1]] = (i + j) / 2 + 1
        i = j + 1
    return r


class Wilcoxon(NamedTuple):
    n: int                # pares con diferencia no nula
    W_mas: float
    W_menos: float
    p: float              # P(W+ >= W+ observado) bajo la hipótesis nula
    biserial: float | None


def wilcoxon_una_cola(x, y) -> Wilcoxon:
    """H1: x tiende a ser mayor que y."""
    d = np.asarray(x, dtype=float) - np.asarray(y, dtype=float)
    d = d[d != 0]
    n = len(d)
    if n == 0:
        return Wilcoxon(0, 0.0, 0.0, 1.0, None)
    r = rangos_medios(np.abs(d))
    W_mas = float(r[d > 0].sum())
    W_menos = float(r[d < 0].sum())
    # Los rangos medios son múltiplos de 1/2, así que 2r es entero.
    dobles = np.rint(2 * r).astype(int)
    total = int(dobles.sum())
    dist = np.zeros(total + 1)
    dist[0] = 1.0
    for v in dobles:
        nueva = dist.copy()
        nueva[v:] += dist[:total + 1 - v]
        dist = nueva
    dist /= 2.0 ** n
    p = float(dist[int(round(2 * W_mas)):].sum())
    return Wilcoxon(n, W_mas, W_menos, min(p, 1.0), (W_mas - W_menos) / (W_mas + W_menos))


class Spearman(NamedTuple):
    n: int
    rho: float | None
    p: float | None       # None si no es contrastable (alguna variable constante)


def _pearson(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    a = a - a.mean(axis=-1, keepdims=True)
    b = b - b.mean(axis=-1, keepdims=True)
    return (a * b).sum(axis=-1) / np.sqrt((a * a).sum(axis=-1) * (b * b).sum(axis=-1))


def spearman_una_cola(x, y, rng: np.random.Generator, permutaciones: int = 100_000) -> Spearman:
    """H1: correlación de rangos positiva entre x e y. p = (1 + #{rho_perm >= rho}) / (1 + P)."""
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    n = len(x)
    if n < 2 or np.all(x == x[0]) or np.all(y == y[0]):
        return Spearman(n, None, None)
    rx, ry = rangos_medios(x), rangos_medios(y)
    rho = float(_pearson(rx, ry))
    mayores = 0
    hechas = 0
    while hechas < permutaciones:
        m = min(10_000, permutaciones - hechas)
        perm = rng.permuted(np.tile(ry, (m, 1)), axis=1)
        mayores += int((_pearson(np.tile(rx, (m, 1)), perm) >= rho - 1e-12).sum())
        hechas += m
    return Spearman(n, rho, (1 + mayores) / (1 + permutaciones))


__all__ = ["rangos_medios", "Wilcoxon", "wilcoxon_una_cola", "Spearman", "spearman_una_cola"]
