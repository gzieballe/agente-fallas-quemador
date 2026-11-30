"""Modo de demostración (especificacion_agente.md v1.1, sección 11).

Juega un episodio con un método y muestra en vivo una línea legible por decisión. Guarda lo
necesario para la figura, el lambda_k real (del árbitro), el margen predicho por el método y su
creencia sobre theta.

Convenciones (decisiones de Guillermo)
- Margen predicho en cada decisión, (lambda_est - 1)/(lambda_nom - 1), con lambda_est calculada con
  los caudales del estado reconstruido, es decir, los que predicen las cadenas de gas y aire con
  las medianas, y el c del menú.
- El muestreo aleatorio no estima, así que su figura muestra solo lambda_k.
- En un escenario hecho a mano, los sesgos dados reemplazan la elección inicial del método.
"""

from __future__ import annotations

from typing import Callable, NamedTuple

import numpy as np

from caldera.agente import margen
from caldera.ciclo import jugar_escenario
from caldera.episodio import Sesgos, jugar_episodio
from caldera.planta import razon_de_aire
from caldera.trazas import RegistroMemoria, texto_legible


class _Observado:
    """Envuelve un método para anotar su predicción en cada decisión, sin cambiar sus elecciones
    salvo los sesgos dados a mano."""

    def __init__(self, metodo, sesgos: Sesgos | None, amb) -> None:
        self.m, self.sesgos, self.amb = metodo, sesgos, amb
        self.nombre, self.indice, self.usa_estimacion = metodo.nombre, metodo.indice, metodo.usa_estimacion
        self.predichos: list[tuple[float, float]] = []

    def elegir_sesgos(self, ctx, rng):
        if self.sesgos is not None:
            return self.sesgos, {"eleccion": "dada a mano"}
        return self.m.elegir_sesgos(ctx, rng)

    def elegir_accion(self, ctx, rng):
        if ctx.raiz is not None:
            r = ctx.raiz
            c = r.menu.nivel_c * self.amb.paso_c
            lam = razon_de_aire(r.lazo.planta.F, r.lazo.planta.A, c, r.planta)
            self.predichos.append((r.menu.k * self.amb.dt, margen(lam, self.amb.controlador.planta_nominal.lambda_nom)))
        return self.m.elegir_accion(ctx, rng)


class _EnVivo(RegistroMemoria):
    def __init__(self, imprimir: Callable[[str], None]) -> None:
        super().__init__()
        self.imprimir = imprimir

    def escribir(self, tipo: str, datos: dict) -> None:
        super().escribir(tipo, datos)
        if tipo == "decision":
            self.imprimir(texto_legible([self.registros()[-1]])[0])


class Demostracion(NamedTuple):
    metodo: str
    lineas: list[str]
    t: np.ndarray                 # tiempo de cada paso simulado
    lam: np.ndarray               # lambda_k real
    t_decision: np.ndarray
    margen_predicho: np.ndarray   # vacío para el aleatorio
    theta_mediana: np.ndarray     # vacío para el aleatorio
    theta_intervalo: np.ndarray   # (n, 2)
    falla: bool
    paso_falla: int | None
    registros: list[dict]


def jugar_demostracion(metodo, esc, amb, pa, pe, semilla: np.random.SeedSequence,
                       sesgos: Sesgos | None = None, imprimir: Callable[[str], None] = print) -> Demostracion:
    obs = _Observado(metodo, sesgos, amb)
    reg = _EnVivo(imprimir)
    res = jugar_escenario(obs, lambda j: esc, amb, pa, pe if metodo.usa_estimacion else None, semilla,
                          registro=reg, max_episodios=1, evaluar_fallas=False)
    ep = res.episodios[0]
    real = jugar_episodio(esc, amb, ep.sesgos, ep.acciones, registrar=True)
    lam = real.traza["lam"]
    regs = reg.registros()
    decisiones = [r for r in regs if r["tipo"] == "decision"]
    theta = [r["interno"]["creencia"]["theta"] for r in decisiones if "creencia" in r["interno"]]
    return Demostracion(
        metodo=metodo.nombre, lineas=texto_legible(regs), t=np.arange(len(lam)) * amb.dt, lam=np.asarray(lam),
        t_decision=np.array([t for t, _ in obs.predichos]), margen_predicho=np.array([m for _, m in obs.predichos]),
        theta_mediana=np.array([x["mediana"] for x in theta]),
        theta_intervalo=np.array([x["intervalo_90"] for x in theta]).reshape(-1, 2),
        falla=real.falla, paso_falla=real.paso_falla, registros=regs,
    )


__all__ = ["Demostracion", "jugar_demostracion"]
