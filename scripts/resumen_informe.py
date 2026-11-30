"""Resumen de la corrida final para el informe, a partir solo de las trazas.

    python scripts/resumen_informe.py [resultados/trazas/final]

Lee las trazas de los 15 escenarios reservados (las fallas, sus firmas y el tiempo entre el
atascamiento y la falla vienen de la sección de verdad, escrita por el evaluador) y escribe
resultados/resumen_informe.md con
1. modos de falla (fallas distintas) por escenario, por método: media, desviación estándar
   muestral, mediana, mínimo y máximo;
2. mediana de pasos de presupuesto hasta la primera falla, sobre los escenarios con falla;
3. episodios completos y episodios con falla en total;
4. las firmas distintas de los tres métodos, en cuántos escenarios aparece cada una y qué
   métodos la encontraron;
5. tiempo entre el atascamiento del dámper y la falla, sobre las fallas cuya firma contiene s.
"""

from __future__ import annotations

import argparse
import re
import statistics
import sys
from collections import defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from caldera.trazas import leer_traza  # noqa: E402

METODOS = ("mcts", "voraz", "aleatorio")
NOMBRE = {"mcts": "MCTS", "voraz": "Voraz", "aleatorio": "Aleatorio"}
TRAZA = re.compile(r"^(mcts|voraz|aleatorio)_(\d+)\.jsonl\.gz$")
TIPOS = {"c": "$c$", "b_F": "$b_F$", "b_A": "$b_A$", "b_M": "$b_M$", "s": "$s$", "D_ag": "$D^{\\mathrm{ag}}$"}


def coma(x, f=".2f"):
    return format(x, f).replace(".", ",")


def leer(carpeta: Path) -> dict:
    datos = {}
    for ruta in sorted(carpeta.glob("*.jsonl.gz")):
        m = TRAZA.match(ruta.name)
        if not m:
            continue
        d = {"firmas": set(), "primera": None, "completos": 0, "con_falla": 0, "atasco": []}
        for r in leer_traza(ruta):
            if r["tipo"] == "fin_episodio" and r["completo"]:
                d["completos"] += 1
            elif r["tipo"] == "falla" and d["primera"] is None:
                d["primera"] = r["presupuesto_usado"]
            elif r["tipo"] == "verdad" and "evaluacion" in r:
                ev = r["evaluacion"]
                if ev["firma"] is not None:
                    d["con_falla"] += 1
                    d["firmas"].add(tuple(ev["firma"]))
                    if ev["tiempo_atasco_falla"] is not None:
                        d["atasco"].append(ev["tiempo_atasco_falla"])
        datos[(m.group(1), int(m.group(2)))] = d
    return datos


def firma_texto(f) -> str:
    return "{" + ", ".join(TIPOS[t] for t in f) + "}" if f else "{}"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("carpeta", nargs="?", default=str(RAIZ / "resultados" / "trazas" / "final"))
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    carpeta = Path(a.carpeta)
    datos = leer(carpeta)
    escenarios = sorted({i for _, i in datos})
    faltan = [(m, i) for m in METODOS for i in escenarios if (m, i) not in datos]
    if faltan:
        sys.exit(f"Faltan trazas: {faltan}")
    n = len(escenarios)

    L = ["# Resumen de la corrida final para el informe\n",
         f"Generado por `scripts/resumen_informe.py` a partir solo de las trazas de "
         f"`{carpeta.relative_to(RAIZ).as_posix()}`, {n} escenarios reservados ({', '.join(map(str, escenarios))}). "
         "Las fallas, sus firmas y el tiempo entre el atascamiento y la falla vienen de la sección de verdad de las trazas, "
         "escrita por el evaluador. Un modo de falla es una firma 1-mínima distinta dentro de un escenario.\n",
         "## 1. Modos de falla por escenario\n",
         "| Método | Media | Desviación estándar muestral | Mediana | Mínimo | Máximo |",
         "|---|---|---|---|---|---|"]
    for m in METODOS:
        x = [len(datos[(m, i)]["firmas"]) for i in escenarios]
        L.append(f"| {NOMBRE[m]} | {coma(statistics.mean(x))} | {coma(statistics.stdev(x))} | "
                 f"{coma(statistics.median(x), 'g')} | {min(x)} | {max(x)} |")

    L += ["", "## 2. Pasos de presupuesto hasta la primera falla\n",
          "Presupuesto consumido, con pasos reales, internos y de clasificación propia, hasta el paso de la primera falla "
          "real. La mediana se toma sobre los escenarios con falla.\n",
          "| Método | Escenarios con falla | Mediana de pasos hasta la primera falla |", "|---|---|---|"]
    for m in METODOS:
        p = [datos[(m, i)]["primera"] for i in escenarios if datos[(m, i)]["primera"] is not None]
        med = f"{statistics.median(p):,.0f}".replace(",", ".") if p else "—"
        L.append(f"| {NOMBRE[m]} | {len(p)} de {n} | {med} |")

    L += ["", "## 3. Episodios\n", "| Método | Episodios completos | Episodios con falla |", "|---|---|---|"]
    for m in METODOS:
        L.append(f"| {NOMBRE[m]} | {sum(datos[(m, i)]['completos'] for i in escenarios)} | "
                 f"{sum(datos[(m, i)]['con_falla'] for i in escenarios)} |")

    apariciones = defaultdict(lambda: {"escenarios": set(), "metodos": set()})
    for (m, i), d in datos.items():
        for f in d["firmas"]:
            apariciones[f]["escenarios"].add(i)
            apariciones[f]["metodos"].add(m)
    total_modos = sum(len({f for m in METODOS for f in datos[(m, i)]["firmas"]}) for i in escenarios)
    L += ["", "## 4. Firmas distintas\n",
          f"{len(apariciones)} firmas distintas entre los tres métodos. Contadas por escenario, hay {total_modos} modos de "
          "falla distintos en total.\n",
          "| Firma | Tamaño | Escenarios en que aparece | Métodos que la encontraron |", "|---|---|---|---|"]
    for f, v in sorted(apariciones.items(), key=lambda kv: (-len(kv[1]["escenarios"]), len(kv[0]), kv[0])):
        L.append(f"| {firma_texto(f)} | {len(f)} | {len(v['escenarios'])} | "
                 f"{', '.join(NOMBRE[m] for m in METODOS if m in v['metodos'])} |")

    L += ["", "## 5. Tiempo entre el atascamiento del dámper y la falla\n",
          "Sobre todas las fallas cuya firma contiene $s$, incluidas las repetidas.\n",
          "| Método | Fallas | Mínimo (s) | Mediana (s) | Máximo (s) |", "|---|---|---|---|---|"]
    for m in METODOS:
        t = [x for i in escenarios for x in datos[(m, i)]["atasco"]]
        if t:
            L.append(f"| {NOMBRE[m]} | {len(t)} | {coma(min(t), '.1f')} | {coma(statistics.median(t), '.1f')} | "
                     f"{coma(max(t), '.1f')} |")
        else:
            L.append(f"| {NOMBRE[m]} | 0 | — | — | — |")
    destino = RAIZ / "resultados" / "resumen_informe.md"
    destino.write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
