"""Análisis de las violaciones aparentes de límites de carga en las trazas (decisión de Guillermo
del 30 de noviembre de 2026). No modifica el verificador ni nada de src/.

    python scripts/analizar_violaciones.py [resultados/trazas/final]

El verificador (src/caldera/verificador.py) reconstruye la carga del agente D_ag a partir de las
acciones registradas y marca "bajar carga en D_min" o "subir carga en D_max" cuando D_ag está a
menos de 1e-12 del límite. El ambiente ofrece esas acciones si D_ag > D_min o D_ag < D_max en
sentido estricto. Este script recorre todas las decisiones de todas las trazas, reconstruye D_ag
con la misma aritmética del ambiente (un paso de rampa por paso simulado, recortado al rango) y,
para cada violación aparente, informa el método, el escenario, el episodio, la decisión, la acción
y la distancia entre D_ag y el límite. Comprueba que la lista coincide con la del verificador.

Además comprueba en todas las trazas que la carga nunca salió de [D_min, D_max], de dos formas.
1. D_ag reconstruida al inicio y al final de cada bloque de 100 pasos, con comparación exacta. Una
   rampa es monótona dentro del bloque, así que sus extremos acotan todos los pasos.
2. La demanda D_k que recibió el controlador en el último paso de cada bloque, registrada en lo
   percibido. Se guarda con 7 cifras significativas, así que se compara con tolerancia 1e-6.
Las trazas no guardan D_ag paso a paso, por eso la primera comprobación es una reconstrucción.

Escribe resultados/violaciones_limites.md.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from caldera.ambiente import cargar_parametros_ambiente  # noqa: E402
from caldera.trazas import leer_traza  # noqa: E402
from caldera.verificador import verificar_registros  # noqa: E402

NOMBRE = re.compile(r"^(mcts|voraz|aleatorio)_(\d+)\.jsonl\.gz$")
TOL_VERIFICADOR = 1e-12
TOL_D_REGISTRADA = 1e-6


def coma(x, f=".3g"):
    return format(x, f).replace(".", ",")


def analizar(registros, amb, metodo, escenario):
    aparentes, fuera_rango, fuera_D = [], [], []
    D = 1.0
    for r in registros:
        if r["tipo"] == "inicio_episodio":
            D, ep = 1.0, r["episodio"]
            continue
        if r["tipo"] != "decision":
            continue
        d, accion = r["decision"], r["decision_tomada"]["accion"]
        u = r["percibido"]["ultimo_paso"]
        if u is not None and not (amb.D_min - TOL_D_REGISTRADA <= u["D"] <= amb.D_max + TOL_D_REGISTRADA):
            fuera_D.append((ep, d, u["D"]))
        if accion == "bajar carga" and D <= amb.D_min + TOL_VERIFICADOR:
            aparentes.append((metodo, escenario, ep, d, accion, D - amb.D_min))
        if accion == "subir carga" and D >= amb.D_max - TOL_VERIFICADOR:
            aparentes.append((metodo, escenario, ep, d, accion, amb.D_max - D))
        signo = {"subir carga": 1, "bajar carga": -1}.get(accion, 0)
        if signo:
            for _ in range(amb.pasos_por_decision):
                D = min(max(D + signo * amb.paso_D, amb.D_min), amb.D_max)
        if not (amb.D_min <= D <= amb.D_max):
            fuera_rango.append((ep, d, D))
    return aparentes, fuera_rango, fuera_D


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("carpeta", nargs="?", default=str(RAIZ / "resultados" / "trazas" / "final"))
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    amb = cargar_parametros_ambiente()
    carpeta = Path(a.carpeta)
    todas, fuera_rango, fuera_D = [], [], []
    decisiones = coinciden = trazas = 0
    for ruta in sorted(carpeta.glob("*.jsonl.gz")):
        m = NOMBRE.match(ruta.name)
        if not m:
            continue
        trazas += 1
        regs = leer_traza(ruta)
        ap_, fr, fd = analizar(regs, amb, m.group(1), int(m.group(2)))
        rep = verificar_registros(regs, amb)
        decisiones += rep.decisiones
        # Coincidencia con el verificador, violación por violación.
        esperadas = sorted(f"episodio {x[2]}, decisión {x[3]}: {x[4]} en {'D_min' if x[4] == 'bajar carga' else 'D_max'}"
                           for x in ap_)
        if esperadas != sorted(rep.violaciones):
            sys.exit(f"{ruta.name}: la lista no coincide con la del verificador.")
        coinciden += len(ap_)
        todas += ap_
        fuera_rango += [(ruta.name, *x) for x in fr]
        fuera_D += [(ruta.name, *x) for x in fd]

    distancias = [x[5] for x in todas]
    por_metodo = Counter(x[0] for x in todas)
    por_accion = Counter(x[4] for x in todas)
    maxima = max(distancias) if distancias else 0.0
    L = ["# Violaciones aparentes de límites de carga\n",
         f"Generado por `scripts/analizar_violaciones.py` sobre `{carpeta.relative_to(RAIZ).as_posix()}`. No modifica el "
         "verificador ni nada de `src/`.\n",
         "## Resumen\n",
         f"- Trazas revisadas, {trazas}. Decisiones revisadas, {decisiones}.",
         f"- Violaciones aparentes, {len(todas)}, idénticas una a una a las que reporta el verificador ({coinciden}).",
         f"- Por acción, {por_accion.get('bajar carga', 0)} \"bajar carga en $D_{{\\min}}$\" y "
         f"{por_accion.get('subir carga', 0)} \"subir carga en $D_{{\\max}}$\".",
         f"- Por método, " + ", ".join(f"{m} {por_metodo.get(m, 0)}" for m in ("mcts", "voraz", "aleatorio")) + ".",
         f"- Distancia entre $D^{{\\mathrm{{ag}}}}$ y el límite, máxima {maxima:.3e}, mínima {min(distancias):.3e}."
         if distancias else "- Sin violaciones aparentes.",
         f"- **{'Todas' if all(x < 1e-12 for x in distancias) else 'No todas'} quedan bajo $10^{{-12}}$.** "
         f"Distancias nulas, {sum(x == 0 for x in distancias)}; positivas, {sum(x > 0 for x in distancias)}.",
         f"- $D^{{\\mathrm{{ag}}}}$ reconstruida fuera de $[D_{{\\min}}, D_{{\\max}}]$ = [{coma(amb.D_min, '.4g')}, "
         f"{coma(amb.D_max, '.4g')}], con comparación exacta, en {len(fuera_rango)} bloques.",
         f"- Demanda $D_k$ registrada fuera del rango, con tolerancia $10^{{-6}}$, en {len(fuera_D)} decisiones.\n",
         "Una distancia positiva significa que $D^{\\mathrm{ag}}$ estaba por encima de $D_{\\min}$ (o por debajo de "
         "$D_{\\max}$) en sentido estricto, de modo que el ambiente ofrecía la acción. La acción movió la carga a lo más "
         "esa distancia antes de quedar en el límite. Una distancia nula significaría una acción ofrecida en el límite "
         "exacto.\n",
         "## Detalle\n",
         "| Método | Escenario | Episodio | Decisión | Acción | Distancia al límite |",
         "|---|---|---|---|---|---|"]
    for x in sorted(todas):
        L.append(f"| {x[0]} | {x[1]} | {x[2]} | {x[3]} | {x[4]} | {x[5]:.3e} |")
    if fuera_rango or fuera_D:
        L += ["", "## Fuera de rango\n"] + [f"- {x}" for x in fuera_rango + fuera_D]
    destino = RAIZ / "resultados" / "violaciones_limites.md"
    destino.write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(L[:14]))


if __name__ == "__main__":
    main()
