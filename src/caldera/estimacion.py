"""Estimación de estado del agente (especificacion_estimacion.md v1.0).

Filtro de histograma por cadenas (Thrun, Burgard y Fox, 2005, cap. 4). La planta se separa en
tres cadenas independientes (sección 3): gas (tau_F), aire (tau_A) y oxígeno (tau_H, theta,
tau_M). Para cada cadena se mantiene una creencia sobre una grilla fija de sus parámetros, con
los pesos en logaritmo.

El estimador recibe solo lo que permite la tabla 5.4 de la especificación de perturbaciones,
más las acciones propias del agente (requisito 7.2). Nunca recibe un Escenario ni sus semillas:
la creencia la guarda quien llama, una por escenario, y la reinicia al cambiar de escenario
(sección 4.5). La estructura del modelo (estequiometría, equilibrio nominal, dt) sale de la
planta nominal del TOML, que el agente conoce (supuesto 1).
"""

from __future__ import annotations

import math
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import NamedTuple

import numpy as np

from caldera.ambiente import ParametrosAmbiente
from caldera.parametros import RUTA_CONFIG_POR_DEFECTO


def _solo_lectura(x, dtype=float) -> np.ndarray:
    x = np.array(x, dtype=dtype)
    x.flags.writeable = False
    return x


# ---------------------------------------------------------------- parámetros y grillas
@dataclass(frozen=True)
class ParametrosEstimacion:
    """Tamaños de las grillas (sección 4.1) y grillas derivadas. Los rangos son los del ambiente."""

    puntos_tau_F: int
    puntos_tau_A: int
    puntos_theta: int
    puntos_tau_H: int
    puntos_tau_M: int
    amb: ParametrosAmbiente = field(repr=False)

    # --- Derivados ---
    dt: float = field(init=False)
    tau_F: np.ndarray = field(init=False, repr=False)      # grilla de la cadena del gas
    tau_A: np.ndarray = field(init=False, repr=False)      # grilla de la cadena del aire
    tau_H: np.ndarray = field(init=False, repr=False)      # grillas de la cadena del oxígeno
    n: np.ndarray = field(init=False, repr=False)          # pasos de retardo de la grilla de theta
    theta: np.ndarray = field(init=False, repr=False)      # n dt
    tau_M: np.ndarray = field(init=False, repr=False)
    # Producto de las grillas del oxígeno, aplanado: índice en tau_H, theta y tau_M de cada punto.
    iH: np.ndarray = field(init=False, repr=False)
    iT: np.ndarray = field(init=False, repr=False)
    iM: np.ndarray = field(init=False, repr=False)
    n_max: int = field(init=False)                         # largo de la historia de H

    def __post_init__(self) -> None:
        for nombre in ("puntos_tau_F", "puntos_tau_A", "puntos_theta", "puntos_tau_H", "puntos_tau_M"):
            if not getattr(self, nombre) >= 2:
                raise ValueError(f"{nombre} debe ser al menos 2 (vale {getattr(self, nombre)}).")
        r, dt = self.amb.rangos, self.amb.dt
        lineal = {nombre: np.linspace(*r[nombre], getattr(self, f"puntos_{nombre}"))
                  for nombre in ("tau_F", "tau_A", "tau_H", "tau_M")}
        # theta: espaciado logarítmico, redondeado a pasos enteros de dt y sin repetidos.
        bajo, alto = r["theta"]
        n = np.unique(np.rint(np.geomspace(bajo, alto, self.puntos_theta) / dt).astype(int))
        iH, iT, iM = np.meshgrid(np.arange(self.puntos_tau_H), np.arange(len(n)),
                                 np.arange(self.puntos_tau_M), indexing="ij")
        derivados = {
            "dt": dt,
            **{nombre: _solo_lectura(v) for nombre, v in lineal.items()},
            "n": _solo_lectura(n, int),
            # Redondeado a 10 decimales para que n dt sea exactamente múltiplo de dt en decimal
            # y la planta no advierta un redondeo del retardo (regla 3.2.4).
            "theta": _solo_lectura(np.round(n * dt, 10)),
            "iH": _solo_lectura(iH.ravel(), int),
            "iT": _solo_lectura(iT.ravel(), int),
            "iM": _solo_lectura(iM.ravel(), int),
            "n_max": int(round(alto / dt)),
        }
        for nombre, valor in derivados.items():
            object.__setattr__(self, nombre, valor)

    @property
    def puntos_oxigeno(self) -> int:
        return len(self.iH)


def cargar_parametros_estimacion(amb: ParametrosAmbiente, ruta: str | Path | None = None) -> ParametrosEstimacion:
    """Lee [estimacion] del TOML (requisito 7.4)."""
    ruta = Path(ruta) if ruta is not None else RUTA_CONFIG_POR_DEFECTO
    with open(ruta, "rb") as archivo:
        e = tomllib.load(archivo)["estimacion"]
    return ParametrosEstimacion(
        puntos_tau_F=int(e["puntos_tau_F"]), puntos_tau_A=int(e["puntos_tau_A"]),
        puntos_theta=int(e["puntos_theta"]), puntos_tau_H=int(e["puntos_tau_H"]),
        puntos_tau_M=int(e["puntos_tau_M"]), amb=amb,
    )


# ---------------------------------------------------------------- cadenas (sección 3)
@dataclass(frozen=True, eq=False)
class EstadoCadenas:
    """Estado simulado de las tres cadenas en el paso k, para P_F, P_A y P_O puntos y P_H valores
    de tau_H. Inmutable; sus arreglos son de solo lectura."""

    F: np.ndarray             # (P_F,) F_k
    A: np.ndarray             # (P_A,) A_k
    H: np.ndarray             # (P_H,) H_k
    historia_H: np.ndarray    # (P_H, n_max): H_{k-n_max}, ..., H_{k-1}, el más antiguo primero
    M: np.ndarray             # (P_O,) M_k

    def __post_init__(self) -> None:
        for nombre in ("F", "A", "H", "historia_H", "M"):
            object.__setattr__(self, nombre, _solo_lectura(getattr(self, nombre)))


@dataclass(frozen=True, eq=False)
class ParametrosCadenas:
    """Parámetros de los puntos simulados de cada cadena. En el oxígeno, cada punto p usa el
    valor de tau_H de índice iH[p], el retardo n[p] y la constante tau_M[p]."""

    tau_F: np.ndarray
    tau_A: np.ndarray
    tau_H: np.ndarray
    iH: np.ndarray
    n: np.ndarray
    tau_M: np.ndarray
    n_max: int


def cadenas_de_la_grilla(pe: ParametrosEstimacion) -> ParametrosCadenas:
    return ParametrosCadenas(tau_F=pe.tau_F, tau_A=pe.tau_A, tau_H=pe.tau_H, iH=pe.iH,
                             n=pe.n[pe.iT], tau_M=pe.tau_M[pe.iM], n_max=pe.n_max)


def cadenas_de_un_punto(pe: ParametrosEstimacion, tau_F: float, tau_A: float, tau_H: float,
                        n: int, tau_M: float) -> ParametrosCadenas:
    """Un solo punto con parámetros cualesquiera, por ejemplo los verdaderos (prueba 6)."""
    if not 0 < n <= pe.n_max:
        raise ValueError(f"El retardo de {n} pasos está fuera de 1 a {pe.n_max}.")
    return ParametrosCadenas(tau_F=np.array([tau_F]), tau_A=np.array([tau_A]), tau_H=np.array([tau_H]),
                             iH=np.array([0]), n=np.array([int(n)]), tau_M=np.array([tau_M]), n_max=pe.n_max)


def estado_nominal(pe: ParametrosEstimacion, pc: ParametrosCadenas) -> EstadoCadenas:
    """Equilibrio nominal (sección 4.3): no depende de los parámetros, y la cola está llena."""
    from caldera.planta import estado_inicial

    e0 = estado_inicial(pe.amb.controlador.planta_nominal)
    return EstadoCadenas(
        F=np.full(len(pc.tau_F), e0.F), A=np.full(len(pc.tau_A), e0.A), H=np.full(len(pc.tau_H), e0.H),
        historia_H=np.full((len(pc.tau_H), pc.n_max), e0.H), M=np.full(len(pc.n), e0.M),
    )


class Bloque(NamedTuple):
    """Datos observables de un bloque de pasos entre dos decisiones (tabla 5.4)."""

    F_med: np.ndarray
    A_med: np.ndarray
    M_med: np.ndarray
    C_F: np.ndarray
    C_A: np.ndarray
    c: float
    b_F: float
    b_A: float
    b_M: float
    atascado: bool


def bloque_de(obs) -> Bloque:
    """Extrae de una Observacion lo que usa el estimador."""
    return Bloque(obs.F_med, obs.A_med, obs.M_med, obs.C_F, obs.C_A, obs.c, obs.b_F, obs.b_A,
                  obs.b_M, obs.atascado)


def entrada_oxigeno(F: np.ndarray, A: np.ndarray, c: float, pe: ParametrosEstimacion) -> np.ndarray:
    """O2_eq(lambda_est_k, c_k), con lambda_est calculada con los caudales predichos F y A del
    bloque (sección 3, v1.1). No usa los caudales medidos."""
    from caldera.estequiometria import o2_equilibrio
    from caldera.planta import razon_de_aire

    pn = pe.amb.controlador.planta_nominal
    return np.array([o2_equilibrio(razon_de_aire(f, a, c, pn), c, pn)
                     for f, a in zip(np.asarray(F).tolist(), np.asarray(A).tolist())])


class Predicciones(NamedTuple):
    """Estado de cada punto al inicio de cada paso del bloque, (L, P)."""

    F: np.ndarray
    A: np.ndarray
    M: np.ndarray


def simular_caudales(pc: ParametrosCadenas, estado: EstadoCadenas, bloque: Bloque,
                     pe: ParametrosEstimacion) -> tuple[np.ndarray, np.ndarray]:
    """Cadenas de gas y aire durante el bloque, vectorizadas sobre los puntos (requisito 7.6), con
    las ecuaciones de `paso`. Devuelve F y A de forma (L + 1, P): estado al inicio de cada paso y
    al final del bloque."""
    dt = pe.dt
    L = len(bloque.C_F)
    a_F = np.exp(-dt / np.asarray(pc.tau_F, dtype=float))
    a_A = np.exp(-dt / np.asarray(pc.tau_A, dtype=float))
    C_F, C_A = np.asarray(bloque.C_F), np.asarray(bloque.C_A)
    F = np.empty((L + 1, len(pc.tau_F)))
    A = np.empty((L + 1, len(pc.tau_A)))
    F[0], A[0] = estado.F, estado.A
    for k in range(L):
        F[k + 1] = a_F * F[k] + (1 - a_F) * C_F[k]
        A[k + 1] = A[k] if bloque.atascado else a_A * A[k] + (1 - a_A) * C_A[k]
    return F, A


def simular_oxigeno(pc: ParametrosCadenas, estado: EstadoCadenas, u: np.ndarray,
                    pe: ParametrosEstimacion) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Cadena del oxígeno con la entrada u_k = O2_eq(lambda_est_k, c_k) del bloque. Devuelve H al
    final del bloque, la nueva historia de H y M de forma (L + 1, P_O)."""
    dt = pe.dt
    L = len(u)
    a_H = np.exp(-dt / np.asarray(pc.tau_H, dtype=float))
    a_M = np.exp(-dt / np.asarray(pc.tau_M, dtype=float))
    H = np.empty((L + 1, len(pc.tau_H)))
    M = np.empty((L + 1, len(pc.n)))
    H[0], M[0] = estado.H, estado.M
    for k in range(L):
        H[k + 1] = a_H * H[k] + (1 - a_H) * u[k]
    # Historia extendida: la columna n_max + k contiene H_k del bloque (k = 0..L-1).
    ext = np.concatenate([estado.historia_H, H[:L].T], axis=1)
    base = pc.n_max - np.asarray(pc.n)
    for k in range(L):
        entrada = ext[pc.iH, base + k]          # H_{k-n} de cada punto
        M[k + 1] = a_M * M[k] + (1 - a_M) * entrada
    return H[L], ext[:, L:], M


def simular_cadenas(pc: ParametrosCadenas, estado: EstadoCadenas, bloque: Bloque,
                    pe: ParametrosEstimacion, jF: int = 0, jA: int = 0) -> tuple[EstadoCadenas, Predicciones]:
    """Simula primero las cadenas de gas y aire y después la del oxígeno, cuya entrada usa los
    caudales predichos por los puntos jF y jA (sección 4.4, v1.1). Con un solo punto por cadena
    (cadenas_de_un_punto), jF = jA = 0. Función pura."""
    F, A = simular_caudales(pc, estado, bloque, pe)
    L = len(bloque.C_F)
    u = entrada_oxigeno(F[:L, jF], A[:L, jA], bloque.c, pe)
    H, historia, M = simular_oxigeno(pc, estado, u, pe)
    nuevo = EstadoCadenas(F=F[L], A=A[L], H=H, historia_H=historia, M=M[L])
    return nuevo, Predicciones(F=F[:L], A=A[:L], M=M[:L])


# ---------------------------------------------------------------- creencia
@dataclass(frozen=True, eq=False)
class Creencia:
    """Creencia de las tres cadenas: log-pesos normalizados de cada punto de la grilla y estado
    simulado de cada punto en el paso k del episodio. Inmutable y copiable (requisito 7.3).

    Los pesos persisten entre episodios de un mismo escenario; el estado vuelve al equilibrio
    nominal al iniciar cada episodio (sección 4.5)."""

    logw_F: np.ndarray        # puntos_tau_F
    logw_A: np.ndarray        # puntos_tau_A
    logw_O: np.ndarray        # puntos del producto del oxígeno
    estado: EstadoCadenas
    k: int = 0                # paso del episodio al que corresponde el estado

    def __post_init__(self) -> None:
        for nombre in ("logw_F", "logw_A", "logw_O"):
            object.__setattr__(self, nombre, _solo_lectura(getattr(self, nombre)))

    @property
    def pesos(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Pesos w de cada cadena, que suman uno."""
        return np.exp(self.logw_F), np.exp(self.logw_A), np.exp(self.logw_O)


def creencia_inicial(pe: ParametrosEstimacion) -> Creencia:
    """Pesos iguales en cada cadena (sección 4.2) y estado de equilibrio nominal (sección 4.3)."""
    return Creencia(
        logw_F=np.full(pe.puntos_tau_F, -math.log(pe.puntos_tau_F)),
        logw_A=np.full(pe.puntos_tau_A, -math.log(pe.puntos_tau_A)),
        logw_O=np.full(pe.puntos_oxigeno, -math.log(pe.puntos_oxigeno)),
        estado=estado_nominal(pe, cadenas_de_la_grilla(pe)), k=0,
    )


def nuevo_episodio(creencia: Creencia, pe: ParametrosEstimacion) -> Creencia:
    """Conserva los pesos y devuelve el estado de cada punto al equilibrio nominal (sección 4.5)."""
    return Creencia(logw_F=creencia.logw_F, logw_A=creencia.logw_A, logw_O=creencia.logw_O,
                    estado=estado_nominal(pe, cadenas_de_la_grilla(pe)), k=0)


# ---------------------------------------------------------------- actualización (sección 4.4)
def _normalizar(logw: np.ndarray) -> np.ndarray:
    """Resta el logaritmo de la suma, de forma estable, para que los pesos sumen uno."""
    m = np.max(logw)
    return logw - (m + math.log(np.sum(np.exp(logw - m))))


def log_verosimilitud_caudales(F: np.ndarray, A: np.ndarray, bloque: Bloque,
                                pe: ParametrosEstimacion) -> tuple[np.ndarray, np.ndarray]:
    """Log-verosimilitud de cada punto de las cadenas de gas y aire, con F y A de forma (L, P) y
    ruido normal independiente de desviación conocida (sección 4.4). Se omite -0,5 log(2 pi)."""
    amb = pe.amb
    F_med, A_med = (np.asarray(x)[:, None] for x in (bloque.F_med, bloque.A_med))
    s_F, s_A = amb.sigma_F * F, amb.sigma_A * A
    r_F = (F_med - (1 + bloque.b_F) * F) / s_F
    r_A = (A_med - (1 + bloque.b_A) * A) / s_A
    return (-0.5 * np.sum(r_F * r_F, axis=0) - np.sum(np.log(s_F), axis=0),
            -0.5 * np.sum(r_A * r_A, axis=0) - np.sum(np.log(s_A), axis=0))


def log_verosimilitud_oxigeno(M: np.ndarray, bloque: Bloque, pe: ParametrosEstimacion) -> np.ndarray:
    r_M = (np.asarray(bloque.M_med)[:, None] - (M + bloque.b_M)) / pe.amb.sigma_M
    return -0.5 * np.sum(r_M * r_M, axis=0)


def actualizar(creencia: Creencia, obs, pe: ParametrosEstimacion, entrada_O2: np.ndarray | None = None) -> Creencia:
    """Actualiza la creencia con un bloque de observaciones (sección 4.4, v1.1). Primero las cadenas
    de gas y aire; después la del oxígeno, con la entrada calculada con los caudales que predicen
    los puntos de las medianas de tau_F y tau_A resultantes. `obs` es una Observacion o un Bloque.
    `entrada_O2` reemplaza esa entrada y solo se usa en diagnósticos. Función pura."""
    bloque = obs if isinstance(obs, Bloque) else bloque_de(obs)
    pc = cadenas_de_la_grilla(pe)
    L = len(bloque.C_F)
    F, A = simular_caudales(pc, creencia.estado, bloque, pe)
    ll_F, ll_A = log_verosimilitud_caudales(F[:L], A[:L], bloque, pe)
    logw_F = _normalizar(creencia.logw_F + ll_F)
    logw_A = _normalizar(creencia.logw_A + ll_A)
    jF, jA = indice_mediana(np.exp(logw_F)), indice_mediana(np.exp(logw_A))
    u = entrada_oxigeno(F[:L, jF], A[:L, jA], bloque.c, pe) if entrada_O2 is None else np.asarray(entrada_O2)
    H, historia, M = simular_oxigeno(pc, creencia.estado, u, pe)
    logw_O = _normalizar(creencia.logw_O + log_verosimilitud_oxigeno(M[:L], bloque, pe))
    return Creencia(logw_F=logw_F, logw_A=logw_A, logw_O=logw_O,
                    estado=EstadoCadenas(F=F[L], A=A[L], H=H, historia_H=historia, M=M[L]), k=creencia.k + L)


# ---------------------------------------------------------------- marginales y medianas
class Marginales(NamedTuple):
    """Distribución marginal de cada parámetro sobre su grilla (requisito 7.5)."""

    tau_F: np.ndarray
    tau_A: np.ndarray
    tau_H: np.ndarray
    theta: np.ndarray
    tau_M: np.ndarray


def marginales(creencia: Creencia, pe: ParametrosEstimacion) -> Marginales:
    w_F, w_A, w_O = creencia.pesos
    return Marginales(
        tau_F=w_F, tau_A=w_A,
        tau_H=np.bincount(pe.iH, weights=w_O, minlength=pe.puntos_tau_H),
        theta=np.bincount(pe.iT, weights=w_O, minlength=len(pe.n)),
        tau_M=np.bincount(pe.iM, weights=w_O, minlength=pe.puntos_tau_M),
    )


def indice_mediana(w: np.ndarray) -> int:
    """Menor índice de la grilla con probabilidad acumulada de al menos 0,5 (decisión 5)."""
    return int(np.searchsorted(np.cumsum(w), 0.5))


class Medianas(NamedTuple):
    tau_F_est: float
    tau_A_est: float
    tau_H_est: float
    theta_est: float
    tau_M_est: float


def medianas(creencia: Creencia, pe: ParametrosEstimacion) -> Medianas:
    """Medianas marginales de la creencia (sección 5), cada una un punto de su grilla."""
    m = marginales(creencia, pe)
    return Medianas(
        tau_F_est=float(pe.tau_F[indice_mediana(m.tau_F)]), tau_A_est=float(pe.tau_A[indice_mediana(m.tau_A)]),
        tau_H_est=float(pe.tau_H[indice_mediana(m.tau_H)]), theta_est=float(pe.theta[indice_mediana(m.theta)]),
        tau_M_est=float(pe.tau_M[indice_mediana(m.tau_M)]),
    )


def bordes_de_celdas(grilla: np.ndarray, geometrico: bool = False) -> np.ndarray:
    """Bordes de las celdas de una grilla ordenada: punto medio entre vecinos (geométrico si se
    pide) y, en los extremos, medio espaciado hacia afuera. Devuelve len(grilla) + 1 bordes."""
    g = np.log(grilla) if geometrico else np.asarray(grilla, dtype=float)
    medios = (g[1:] + g[:-1]) / 2
    b = np.concatenate([[g[0] - (g[1] - g[0]) / 2], medios, [g[-1] + (g[-1] - g[-2]) / 2]])
    return np.exp(b) if geometrico else b


def intervalo_central(w: np.ndarray, grilla: np.ndarray, masa: float = 0.9,
                      geometrico: bool = False) -> tuple[float, float]:
    """Intervalo central de `masa` de una marginal sobre una grilla (prueba 3, v1.1): la unión de
    las celdas de los puntos entre los cuantiles (1 - masa)/2 y (1 + masa)/2."""
    acumulada = np.cumsum(w)
    bajo = int(np.searchsorted(acumulada, (1 - masa) / 2))
    alto = int(np.searchsorted(acumulada, (1 + masa) / 2))
    alto = min(alto, len(grilla) - 1)
    b = bordes_de_celdas(grilla, geometrico)
    return float(b[bajo]), float(b[alto + 1])


# ---------------------------------------------------------------- estimación puntual (sección 5)
class EstimacionPuntual(NamedTuple):
    """Lo que el agente usa para inicializar su copia del simulador (equivalencia cierta)."""

    medianas: Medianas
    planta: object            # ParametrosPlanta con las medianas
    estado: object            # EstadoLazo en el paso k + 1, siguiente a la última observación
    eta_est: float            # D_k - D_ag_k del último paso observado
    k: int                    # paso del estado entregado


def estimacion_puntual(creencia: Creencia, ultima_obs, pe: ParametrosEstimacion) -> EstimacionPuntual:
    """Medianas marginales, planta con esas medianas y estado reconstruido (sección 5).

    Como las medianas son puntos de las grillas, el estado de cada cadena con las medianas es el
    que ya se simuló para ese punto desde el inicio del episodio con las entradas observadas.
    u_{k+1} se calcula con el controlador, que el agente conoce (caja gris), a partir de la
    última observación, que trae u_k y no u_{k+1}."""
    import dataclasses

    from caldera.controlador import EstadoControlador, paso_controlador
    from caldera.lazo_cerrado import EstadoLazo
    from caldera.planta import EstadoPlanta, Mediciones

    m = marginales(creencia, pe)
    jF, jA, jH, jT, jM = (indice_mediana(w) for w in (m.tau_F, m.tau_A, m.tau_H, m.theta, m.tau_M))
    punto = (jH * len(pe.n) + jT) * pe.puntos_tau_M + jM          # orden de meshgrid "ij"
    assert (pe.iH[punto], pe.iT[punto], pe.iM[punto]) == (jH, jT, jM)
    med = medianas(creencia, pe)
    pc_ctrl = pe.amb.controlador
    planta = dataclasses.replace(pc_ctrl.planta_nominal, tau_F=med.tau_F_est, tau_A=med.tau_A_est,
                                 tau_H=med.tau_H_est, theta=med.theta_est, tau_M=med.tau_M_est)
    e = creencia.estado
    n = int(pe.n[jT])
    estado_planta = EstadoPlanta(F=float(e.F[jF]), A=float(e.A[jA]), H=float(e.H[jH]), M=float(e.M[punto]),
                                 cola=tuple(float(x) for x in e.historia_H[jH, pe.n_max - n:]))
    mediciones = Mediciones(float(ultima_obs.F_med[-1]), float(ultima_obs.A_med[-1]), float(ultima_obs.M_med[-1]))
    controlador, _ = paso_controlador(EstadoControlador(float(ultima_obs.u[-1])), mediciones,
                                      float(ultima_obs.D[-1]), pc_ctrl)
    return EstimacionPuntual(
        medianas=med, planta=planta, estado=EstadoLazo(planta=estado_planta, controlador=controlador),
        eta_est=float(ultima_obs.D[-1] - ultima_obs.D_ag[-1]), k=creencia.k,
    )

