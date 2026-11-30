"""Vista compacta de las trazas para proyectar la demostración (pedido de Guillermo del 30 de
noviembre de 2026). La usan scripts/demo.py y scripts/leer_traza.py con --compacta. No modifica
src/ ni el formato normal de texto_legible.

Cada línea cabe en unos 100 caracteres y no usa caracteres con marcas combinadas. Las columnas
llevan nombres legibles en un encabezado que se escribe una vez por episodio. Los sesgos se
muestran una sola vez, al inicio. Al final de un episodio con falla se resumen la falla, las
re-simulaciones de la eliminación de a uno y la firma 1-mínima.
"""

from __future__ import annotations

ANCHO = 100
CORTO = {
    "no perturbar": "no pert.", "subir carga": "subir", "bajar carga": "bajar",
    "gas +1 %": "gas+1%", "gas -1 %": "gas-1%", "atascar dámper": "atascar",
}
NOMBRE_TIPO = {"c": "composición (c)", "b_F": "sesgo F", "b_A": "sesgo A", "b_M": "sesgo O2", "s": "dámper", "D_ag": "carga"}


def _num(x, formato):
    return "-" if x is None else format(x, formato)


def encabezado(con_verdad: bool) -> list[str]:
    cols = f"{'t (s)':>5}  {'acción':<14}  {'D':>6}  {'u':>7}  {'theta_est (s) [90 %]':<19}  {'preferidas':<22}"
    if con_verdad:
        cols += f"  {'lambda_min':>10}"
    cols = cols.rstrip()
    return [cols, "-" * len(cols)]


def _preferidas(just) -> str:
    """Las dos acciones más visitadas (MCTS) o de mayor recompensa promedio (voraz)."""
    if not isinstance(just, dict):
        return ""
    if "accion" in just and "sesgos" in just:
        just = just["accion"]
    if "eleccion" in just:
        return "al azar"
    if "recompensa_promedio" in just:
        r = sorted(just["recompensa_promedio"].items(), key=lambda kv: -kv[1])[:2]
        return ", ".join(f"{CORTO.get(a, a)} {v:.2f}" for a, v in r)
    v = sorted(((a, x["visitas"]) for a, x in just.items() if isinstance(x, dict) and "visitas" in x),
               key=lambda kv: -kv[1])[:2]
    return ", ".join(f"{CORTO.get(a, a)} {n}" for a, n in v)


def sesgos_iniciales(r: dict) -> str | None:
    s = r["decision_tomada"].get("sesgos")
    if s is None:
        return None
    return (f"Sesgos iniciales (niveles de -2 a 2): medidor de gas {s[0]:+d}, medidor de aire {s[1]:+d}, "
            f"analizador de O2 {s[2]:+d}")


def linea(r: dict, lam_min: float | None = None, con_verdad: bool = False) -> str:
    u = r["percibido"]["ultimo_paso"] or {}
    c = r["interno"].get("creencia")
    if c:
        th = c["theta"]
        theta = f"{th['mediana']:.1f} [{th['intervalo_90'][0]:.1f}, {th['intervalo_90'][1]:.1f}]"
    else:
        theta = "no estima"
    texto = (f"{r['percibido']['t']:5.0f}  {r['decision_tomada']['accion']:<14}  {_num(u.get('D'), '6.3f'):>6}  "
             f"{_num(u.get('u'), '+7.4f'):>7}  {theta:<19}  {_preferidas(r['justificacion']):<22}")
    if con_verdad:
        texto += f"  {_num(lam_min, '10.4f'):>10}"
    return texto.rstrip()


def _conjunto(tipos) -> str:
    return "{" + ", ".join(NOMBRE_TIPO.get(t, t) for t in tipos) + "}" if tipos else "{ninguna}"


def resumen_falla(eventos: list[dict], dt: float = 0.1) -> list[str]:
    """Eventos posteriores a fin_episodio de un episodio con falla, en el orden de la traza."""
    L = []
    firma_propia = firma_eval = None
    for r in eventos:
        if r["tipo"] == "falla":
            L.append(f"FALLA en t = {r['paso_falla'] * dt:.1f} s (lambda < 1). Eliminación de a uno:")
        elif r["tipo"] == "resimulacion":
            if r.get("completa", True):
                res = f"falla en t = {r['paso_falla'] * dt:.1f} s" if r["falla"] else "sin falla"
            else:
                res = "incompleta, se agotó el presupuesto"
            L.append(f"  solo con {_conjunto(r['conjunto'])}: {res}")
        elif r["tipo"] == "firma_propia":
            firma_propia = r["firma"]
        elif r["tipo"] == "verdad" and "evaluacion" in r:
            firma_eval = r["evaluacion"]["firma"]
    if not any(x.startswith("  solo con") for x in L):
        L.append("  (el método no clasifica; las re-simulaciones las hace solo el evaluador)")
    if firma_eval is not None:
        L.append(f"Firma 1-mínima (evaluador): {_conjunto(firma_eval)}")
    elif firma_propia is not None:
        L.append(f"Firma 1-mínima (clasificación del método): {_conjunto(firma_propia)}")
    else:
        L.append("Firma 1-mínima: se ve con --con-verdad")
    return L


def texto_compacto(registros: list[dict], episodio: int | None = None, con_verdad: bool = False,
                   dt: float = 0.1) -> list[str]:
    """Vista compacta de los episodios de una traza."""
    lam = {(r["episodio"], r["decision"]): r["lam_min"] for r in registros
           if r.get("seccion") == "verdad" and "lam_min" in r}
    L, ep, cola = [], None, []

    def cerrar():
        if cola and any(x["tipo"] == "falla" for x in cola):
            L.extend(resumen_falla(cola, dt))
        cola.clear()

    for r in registros:
        if r["tipo"] == "inicio_episodio":
            cerrar()
            ep = r["episodio"]
            if episodio is None or ep == episodio:
                L += ["", f"Episodio {ep}"] + encabezado(con_verdad)
            continue
        if episodio is not None and ep != episodio:
            continue
        if r["tipo"] == "decision":
            s = sesgos_iniciales(r)
            if s:
                L.insert(len(L) - 2, s)
            L.append(linea(r, lam.get((r["episodio"], r["decision"])), con_verdad))
        elif r["tipo"] in ("falla", "resimulacion", "firma_propia") or (
                con_verdad and r["tipo"] == "verdad" and "evaluacion" in r):
            cola.append(r)
    cerrar()
    return L[1:] if L and L[0] == "" else L


__all__ = ["ANCHO", "encabezado", "sesgos_iniciales", "linea", "resumen_falla", "texto_compacto"]
