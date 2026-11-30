"""Tabla principal de resultados a partir de las trazas (especificacion_agente.md v1.2, requisito
16.5 y secciones 8 y 13).

Las fallas distintas de cada método y escenario se cuentan con las firmas del evaluador, que
están en la sección de verdad de la traza. En la corrida final (escenarios reservados) se
contrastan las hipótesis. En la replicación (escenarios de desarrollo) los resultados son
descriptivos, no entran en las pruebas de hipótesis y se marcan como parciales si faltan
escenarios.
"""

from __future__ import annotations

import math
import re
from pathlib import Path
from typing import NamedTuple

import numpy as np

from caldera.estadistica import spearman_una_cola, wilcoxon_una_cola
from caldera.trazas import leer_traza

FINAL, REPLICACION = "final", "replicacion"
NOMBRE_TRAZA = re.compile(r"^(mcts|voraz|aleatorio)_(\d+)\.jsonl\.gz$")
CLAVE_ANALISIS = (3,)


class Resumen(NamedTuple):
    metodo: str
    escenario: int
    firmas: frozenset
    pasos_primera_falla: float
    episodios_completos: int
    fallas: int
    defectuoso: bool = False

    @property
    def fallas_distintas(self) -> int:
        return len(self.firmas)


def resumir(registros: list[dict], metodo: str, escenario: int) -> Resumen:
    firmas = set()
    primera = math.inf
    completos = fallas = 0
    defectuoso = False
    for r in registros:
        if r["tipo"] == "verdad" and "evaluacion" in r and r["evaluacion"]["firma"] is not None:
            firmas.add(tuple(r["evaluacion"]["firma"]))
            fallas += 1
            defectuoso = defectuoso or r["evaluacion"]["falla_sin_perturbaciones"]
        elif r["tipo"] == "falla" and primera == math.inf:
            primera = r["presupuesto_usado"]
        elif r["tipo"] == "fin_episodio" and r["completo"]:
            completos += 1
    return Resumen(metodo, escenario, frozenset(firmas), primera, completos, fallas, defectuoso)


def resumir_carpeta(carpeta: str | Path) -> dict[tuple[str, int], Resumen]:
    salida = {}
    for ruta in sorted(Path(carpeta).glob("*.jsonl.gz")):
        m = NOMBRE_TRAZA.match(ruta.name)
        if m:
            metodo, i = m.group(1), int(m.group(2))
            salida[(metodo, i)] = resumir(leer_traza(ruta), metodo, i)
    return salida


def _fmt(x, f=".3f"):
    return "—" if x is None else format(x, f)


def tabla_markdown(resumenes: dict, conjunto: str, escenarios_esperados: list[int],
                   semilla_maestra: int) -> str:
    metodos = ("mcts", "voraz", "aleatorio")
    completos = sorted(i for i in escenarios_esperados if all((m, i) in resumenes for m in metodos))
    faltan = sorted(set(escenarios_esperados) - set(completos))
    titulo = "corrida final, escenarios reservados" if conjunto == FINAL else "replicación, escenarios de desarrollo"
    L = [f"# Tabla principal, {titulo}\n"]
    if conjunto == REPLICACION:
        L.append("Replicación con la misma configuración de la corrida final. No entra en las pruebas de hipótesis "
                 "(especificacion_agente.md v1.2, sección 8.4).\n")
    if faltan:
        L.append(f"**Parcial.** Escenarios completos {len(completos)} de {len(escenarios_esperados)}. "
                 f"Faltan {', '.join(map(str, faltan))}.\n")
    L += ["| Escenario | Fallas distintas MCTS | Voraz | Aleatorio | Pasos hasta la primera falla MCTS | Voraz | Aleatorio "
          "| Episodios completos MCTS | Voraz | Aleatorio |", "|---|---|---|---|---|---|---|---|---|---|"]
    for i in completos:
        r = [resumenes[(m, i)] for m in metodos]
        L.append(f"| {i} | " + " | ".join(str(x.fallas_distintas) for x in r) + " | "
                 + " | ".join("∞" if math.isinf(x.pasos_primera_falla) else f"{x.pasos_primera_falla:.0f}" for x in r)
                 + " | " + " | ".join(str(x.episodios_completos) for x in r) + " |")
    defectuosos = [i for i in completos if any(resumenes[(m, i)].defectuoso for m in metodos)]
    if defectuosos:
        L.append("")
        L.append(f"**Escenarios defectuosos.** {', '.join(map(str, defectuosos))}. Algún método encontró una falla "
                 "sin ninguna perturbación del agente, con firma vacía (sección 3.3, v1.2).")
    if not completos:
        return "\n".join(L) + "\n"
    f = {m: np.array([resumenes[(m, i)].fallas_distintas for i in completos]) for m in metodos}
    L.append("")
    L.append("| Método | Fallas distintas, media | Mediana |")
    L.append("|---|---|---|")
    for m in metodos:
        L.append(f"| {m} | {f[m].mean():.2f} | {np.median(f[m]):.1f} |")
    L.append("")
    if conjunto != FINAL:
        return "\n".join(L) + "\n"

    L.append("## Hipótesis (sección 13)\n")
    w = wilcoxon_una_cola(f["mcts"], f["aleatorio"])
    L.append(f"**Principal.** Wilcoxon pareada de una cola, MCTS mayor que el aleatorio. Pares no nulos {w.n}, "
             f"W+ = {w.W_mas:.1f}, W- = {w.W_menos:.1f}, p = {_fmt(w.p, '.4f')}, biserial de rangos {_fmt(w.biserial)}. "
             f"{'Se rechaza' if w.p < 0.05 else 'No se rechaza'} la hipótesis nula al nivel 0,05.\n")
    tam, mcts = [], []
    for i in completos:
        a, b = resumenes[("mcts", i)].firmas, resumenes[("aleatorio", i)].firmas
        # Orden determinista (tamaño y luego nombre): el orden de un conjunto depende de
        # PYTHONHASHSEED y alteraría las permutaciones de la prueba de Spearman.
        for firma in sorted(a | b, key=lambda f: (len(f), f)):
            tam.append(len(firma))
            mcts.append(1 if firma in a else 0)
    rng = np.random.default_rng(np.random.SeedSequence(semilla_maestra, spawn_key=CLAVE_ANALISIS))
    s = spearman_una_cola(tam, mcts, rng)
    if s.rho is None:
        L.append(f"**Secundaria.** Con {s.n} firmas, el tamaño o el indicador de MCTS es constante, así que la "
                 "hipótesis no es contrastable.\n")
    else:
        L.append(f"**Secundaria.** Spearman de una cola entre el tamaño de la firma y si la encontró MCTS, sobre {s.n} "
                 f"firmas. rho = {s.rho:.3f}, p = {s.p:.4f}. {'Se rechaza' if s.p < 0.05 else 'No se rechaza'} "
                 "la hipótesis nula al nivel 0,05.\n")
    v = wilcoxon_una_cola(f["mcts"], f["voraz"])
    L.append(f"**Análisis secundario, sin hipótesis.** MCTS frente a la voraz, Wilcoxon de una cola. Pares no nulos "
             f"{v.n}, W+ = {v.W_mas:.1f}, W- = {v.W_menos:.1f}, p = {_fmt(v.p, '.4f')}, biserial de rangos "
             f"{_fmt(v.biserial)}.\n")
    return "\n".join(L) + "\n"


__all__ = ["FINAL", "REPLICACION", "Resumen", "resumir", "resumir_carpeta", "tabla_markdown"]
