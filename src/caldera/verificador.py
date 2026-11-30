"""Verificación de los límites de actuación (especificacion_agente.md v1.1, sección 12).

Recorre las trazas y comprueba, con una implementación propia de las reglas del menú
(especificacion_perturbaciones.md v1.2, secciones 3 y 5), que ninguna decisión las violó. No usa
acciones_disponibles del episodio, para que la verificación sea independiente.

Reglas comprobadas
- Sesgos de la decisión inicial en los niveles válidos.
- Carga del agente dentro de [D_min, D_max], con la pendiente máxima por paso.
- |c| a lo más niveles_c_max escalones, y escalones separados por al menos 120 s.
- Atascamiento a lo más una vez por episodio.
- La acción figura entre las disponibles registradas y las decisiones son consecutivas.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

from caldera.ambiente import ParametrosAmbiente

SUBIR, BAJAR = "subir carga", "bajar carga"
GAS_MAS, GAS_MENOS = "gas +1 %", "gas -1 %"
ATASCAR, NO_PERTURBAR = "atascar dámper", "no perturbar"
ACCIONES = {NO_PERTURBAR, SUBIR, BAJAR, GAS_MAS, GAS_MENOS, ATASCAR}


@dataclass
class Reporte:
    decisiones: int = 0
    violaciones: list[str] = field(default_factory=list)


def verificar_registros(registros: Iterable[dict], amb: ParametrosAmbiente) -> Reporte:
    rep = Reporte()
    tol = 1e-12
    estado = {}
    for r in registros:
        if r.get("tipo") == "inicio_episodio":
            estado = {"D_ag": 1.0, "nivel_c": 0, "ultima_c": None, "atascado": False, "decision": 0}
            continue
        if r.get("tipo") != "decision":
            continue
        rep.decisiones += 1
        j, d = r["episodio"], r["decision"]
        dt = r["decision_tomada"]
        accion = dt["accion"]
        donde = f"episodio {j}, decisión {d}"

        def violacion(texto):
            rep.violaciones.append(f"{donde}: {texto}")

        if d != estado.get("decision"):
            violacion(f"decisión fuera de orden (se esperaba {estado.get('decision')})")
        if d == 0:
            sesgos = dt.get("sesgos")
            if sesgos is None or len(sesgos) != 3 or any(s not in amb.niveles_validos for s in sesgos):
                violacion(f"sesgos inválidos {sesgos}")
        elif "sesgos" in dt:
            violacion("sesgos fuera de la decisión inicial")
        if accion not in ACCIONES:
            violacion(f"acción desconocida {accion}")
        if accion not in dt.get("disponibles", []):
            violacion(f"{accion} no figura entre las disponibles")

        if accion in (GAS_MAS, GAS_MENOS):
            u = estado["ultima_c"]
            if u is not None and d - u < amb.decisiones_entre_escalones_c:
                violacion(f"escalón de gas a {(d - u) * amb.dt_decision:.0f} s del anterior")
            estado["nivel_c"] += 1 if accion == GAS_MAS else -1
            estado["ultima_c"] = d
            if abs(estado["nivel_c"]) > amb.niveles_c_max:
                violacion(f"|c| excede {amb.niveles_c_max} escalones")
        elif accion == ATASCAR:
            if estado["atascado"]:
                violacion("segundo atascamiento del dámper")
            estado["atascado"] = True
        elif accion in (SUBIR, BAJAR):
            if accion == SUBIR and estado["D_ag"] >= amb.D_max - tol:
                violacion("subir carga en D_max")
            if accion == BAJAR and estado["D_ag"] <= amb.D_min + tol:
                violacion("bajar carga en D_min")
            signo = 1 if accion == SUBIR else -1
            D = estado["D_ag"]
            for _ in range(amb.pasos_por_decision):
                D = min(max(D + signo * amb.paso_D, amb.D_min), amb.D_max)
            if abs(D - estado["D_ag"]) > amb.paso_D * amb.pasos_por_decision + tol:
                violacion("pendiente de la carga excedida")
            estado["D_ag"] = D
        estado["decision"] = d + 1
    return rep


__all__ = ["Reporte", "verificar_registros"]
