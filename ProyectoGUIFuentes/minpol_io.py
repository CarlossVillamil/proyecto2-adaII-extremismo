"""Lectura/escritura de instancias MinPol y ejecución de MiniZinc.

Lo usan la interfaz gráfica (app.py) y los scripts de pruebas (../pruebas).
Formatos:
  * .mpl  -> formato de entrada del enunciado (sección 3.1)
  * .dzn  -> datos para Proyecto.mzn
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

# Carpeta raíz del repositorio (donde está Proyecto.mzn)
RAIZ = Path(__file__).resolve().parent.parent
MODELO = RAIZ / "Proyecto.mzn"
DZN_SALIDA = RAIZ / "DatosProyecto.dzn"

SOLVERS = ["highs", "cbc", "gecode"]   # highs fue el más rápido en las pruebas


# --------------------------------------------------------------------------
# Instancia
# --------------------------------------------------------------------------
@dataclass
class Instancia:
    n: int
    m: int
    p: list[int]
    v: list[float]
    ce: list[float]
    c: list[list[float]]
    ct: float
    maxM: int

    def validar(self) -> list[str]:
        """Devuelve la lista de errores (vacía si la instancia es válida)."""
        e: list[str] = []
        m = self.m
        if m < 1:
            e.append("m debe ser >= 1")
        if len(self.p) != m:
            e.append(f"p debe tener {m} valores (tiene {len(self.p)})")
        if len(self.v) != m:
            e.append(f"v debe tener {m} valores (tiene {len(self.v)})")
        if len(self.ce) != m:
            e.append(f"ce debe tener {m} valores (tiene {len(self.ce)})")
        if len(self.c) != m or any(len(f) != m for f in self.c):
            e.append(f"c debe ser una matriz {m}x{m}")
        if any(x < 0 for x in self.p):
            e.append("p no puede tener valores negativos")
        if sum(self.p) != self.n:
            e.append(f"la suma de p ({sum(self.p)}) debe ser igual a n ({self.n})")
        if any(not 0.0 <= x <= 1.0 for x in self.v):
            e.append("los valores v deben estar en [0, 1]")
        if any(x < 0 for x in self.ce):
            e.append("ce no puede tener valores negativos")
        if len(self.c) == m and all(len(f) == m for f in self.c):
            if any(self.c[i][i] != 0 for i in range(m)):
                e.append("la diagonal de c debe ser 0 (c[i][i] = 0)")
            if any(x < 0 for f in self.c for x in f):
                e.append("c no puede tener valores negativos")
        if self.ct < 0:
            e.append("ct no puede ser negativo")
        if self.maxM < 0:
            e.append("maxM no puede ser negativo")
        return e


# --------------------------------------------------------------------------
# .mpl
# --------------------------------------------------------------------------
def _nums(linea: str, tipo=float) -> list:
    return [tipo(t) for t in re.split(r"[,\s;]+", linea.strip()) if t]


def _entero(t: str) -> int:
    x = float(t)
    if x != int(x):
        raise ValueError(f"se esperaba un entero y llegó {t}")
    return int(x)


def parse_mpl(texto: str) -> Instancia:
    lineas = [l for l in (s.strip() for s in texto.splitlines()) if l]
    if len(lineas) < 2:
        raise ValueError("archivo .mpl incompleto")
    try:
        n = _entero(lineas[0])
        m = _entero(lineas[1])
        esperado = 2 + 3 + m + 2
        if len(lineas) < esperado:
            raise ValueError(f"se esperaban {esperado} líneas no vacías y hay {len(lineas)}")
        p = [_entero(t) for t in _nums(lineas[2], str)]
        v = _nums(lineas[3])
        ce = _nums(lineas[4])
        c = [_nums(lineas[5 + i]) for i in range(m)]
        ct = float(lineas[5 + m])
        maxM = _entero(lineas[6 + m])
    except ValueError as ex:
        raise ValueError(f"formato .mpl inválido: {ex}") from None
    return Instancia(n, m, p, v, ce, c, ct, maxM)


def leer_mpl(ruta: str | os.PathLike) -> Instancia:
    return parse_mpl(Path(ruta).read_text(encoding="utf-8-sig"))


def _g(x: float) -> str:
    """Número 'bonito' para .mpl (sin .0 innecesario)."""
    return f"{x:.10g}"


def a_mpl(inst: Instancia) -> str:
    filas = [str(inst.n), str(inst.m),
             ",".join(str(x) for x in inst.p),
             ",".join(_g(x) for x in inst.v),
             ",".join(_g(x) for x in inst.ce)]
    filas += [",".join(_g(x) for x in f) for f in inst.c]
    filas += [_g(inst.ct), str(inst.maxM)]
    return "\n".join(filas) + "\n"


def escribir_mpl(inst: Instancia, ruta: str | os.PathLike) -> None:
    Path(ruta).write_text(a_mpl(inst), encoding="utf-8")


# --------------------------------------------------------------------------
# .dzn
# --------------------------------------------------------------------------
def _f(x: float) -> str:
    """Literal float válido para MiniZinc (siempre con punto, sin notación e)."""
    s = f"{float(x):.10f}".rstrip("0")
    return s + "0" if s.endswith(".") else s


def a_dzn(inst: Instancia) -> str:
    """Texto .dzn para Proyecto.mzn. Usa los nombres de la batería del profesor:
    la matriz se llama `costo` y el máximo de movimientos `MaxMovs`."""
    filas_c = "\n         | ".join(", ".join(_f(x) for x in f) for f in inst.c)
    return (f"n = {inst.n};\n"
            f"m = {inst.m};\n"
            f"p = [{', '.join(str(x) for x in inst.p)}];\n"
            f"v = [{', '.join(_f(x) for x in inst.v)}];\n"
            f"ce = [{', '.join(_f(x) for x in inst.ce)}];\n"
            f"costo = [| {filas_c} |];\n"
            f"ct = {_f(inst.ct)};\n"
            f"MaxMovs = {inst.maxM};\n")


def escribir_dzn(inst: Instancia, ruta: str | os.PathLike = DZN_SALIDA) -> Path:
    ruta = Path(ruta)
    ruta.write_text(a_dzn(inst), encoding="utf-8")
    return ruta


# Variantes de nombres vistas en los .dzn del profesor (se comparan en minúsculas)
_NOMBRES_MATRIZ = ("costo", "c", "costos", "cost")
_NOMBRES_MAXMOVS = ("maxmovs", "maxm", "max_movs", "maxmovimientos")
_NUM = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")


def parse_dzn(texto: str) -> Instancia:
    """Lee un .dzn de MinPol aceptando las variantes de nombres de la batería
    (costo / c / C para la matriz; MaxMovs / maxM para el máximo de movimientos),
    sin importar mayúsculas, con comentarios % y con enteros donde van floats."""
    texto = re.sub(r"%[^\n]*", "", texto)            # quitar comentarios
    asign: dict[str, str] = {}
    for nombre, valor in re.findall(r"([A-Za-z_]\w*)\s*=\s*([^;]*);", texto, re.S):
        clave = nombre.lower()
        if clave in asign:
            raise ValueError(f"el parámetro '{nombre}' aparece dos veces")
        asign[clave] = valor

    def buscar(*nombres: str) -> str:
        for k in nombres:
            if k in asign:
                return asign[k]
        extra = f" (o una variante: {', '.join(nombres[1:])})" if len(nombres) > 1 else ""
        raise ValueError(f"falta el parámetro {nombres[0]}{extra}")

    def nums(s: str) -> list[float]:
        return [float(t) for t in _NUM.findall(s)]

    def entero(s: str, nombre: str) -> int:
        vals = nums(s)
        if len(vals) != 1 or vals[0] != int(vals[0]):
            raise ValueError(f"{nombre} debe ser un entero")
        return int(vals[0])

    try:
        n = entero(buscar("n"), "n")
        m = entero(buscar("m"), "m")
        p_f = nums(buscar("p"))
        if any(x != int(x) for x in p_f):
            raise ValueError("p debe contener enteros")
        planos = nums(buscar(*_NOMBRES_MATRIZ))
        if len(planos) != m * m:
            raise ValueError(f"la matriz de costos debe tener {m * m} valores y tiene {len(planos)}")
        ct_vals = nums(buscar("ct"))
        if len(ct_vals) != 1:
            raise ValueError("ct debe ser un único número")
        inst = Instancia(n=n, m=m, p=[int(x) for x in p_f], v=nums(buscar("v")), ce=nums(buscar("ce")),
                         c=[planos[i * m:(i + 1) * m] for i in range(m)], ct=ct_vals[0],
                         maxM=entero(buscar(*_NOMBRES_MAXMOVS), "MaxMovs"))
    except ValueError as ex:
        raise ValueError(f"formato .dzn inválido: {ex}") from None
    return inst


def leer_dzn(ruta: str | os.PathLike, validar: bool = True) -> Instancia:
    """Lee un .dzn (ver parse_dzn). Si validar=True, lanza ValueError si la instancia no es válida."""
    inst = parse_dzn(Path(ruta).read_text(encoding="utf-8-sig"))
    if validar:
        errores = inst.validar()
        if errores:
            raise ValueError(f"{Path(ruta).name}: " + "; ".join(errores))
    return inst


# --------------------------------------------------------------------------
# MiniZinc
# --------------------------------------------------------------------------
# Ruta elegida a mano por el usuario (la GUI la fija con un diálogo y se
# recuerda mientras el programa esté abierto). None = buscar automáticamente.
MINIZINC_RUTA: str | None = None


def buscar_minizinc() -> str | None:
    """Ruta al ejecutable minizinc (elegida por el usuario, PATH o rutas típicas)."""
    if MINIZINC_RUTA and Path(MINIZINC_RUTA).is_file():
        return MINIZINC_RUTA
    en_path = shutil.which("minizinc")
    if en_path:
        return en_path
    candidatos = [
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "MiniZinc" / "minizinc.exe",
        Path(r"C:\Program Files\MiniZinc\minizinc.exe"),
        Path(r"C:\Program Files (x86)\MiniZinc\minizinc.exe"),
        Path("/Applications/MiniZincIDE.app/Contents/Resources/minizinc"),
        Path("/usr/bin/minizinc"),
        Path("/usr/local/bin/minizinc"),
    ]
    for c in candidatos:
        if c.is_file():
            return str(c)
    return None


@dataclass
class Resultado:
    estado: str                      # OPTIMO, FACTIBLE, INSATISFACTIBLE, DESCONOCIDO, ERROR, CANCELADO
    polarizacion: float | None = None
    costo: float | None = None
    movimientos: int | None = None
    mediana: float | None = None
    p_inicial: list[int] = field(default_factory=list)
    p_final: list[int] = field(default_factory=list)
    x: list[list[int]] = field(default_factory=list)
    tiempo: float = 0.0              # segundos de reloj (incluye compilar el modelo)
    estadisticas: dict = field(default_factory=dict)
    salida: str = ""                 # salida completa de MiniZinc
    error: str = ""


def _lista_int(s: str) -> list[int]:
    return [int(t) for t in re.findall(r"-?\d+", s)]


def parse_salida(texto: str) -> Resultado:
    r = Resultado(estado="DESCONOCIDO", salida=texto)
    if "=====UNSATISFIABLE=====" in texto:
        r.estado = "INSATISFACTIBLE"
    elif "=====ERROR=====" in texto:
        r.estado = "ERROR"
    elif "==========" in texto:
        r.estado = "OPTIMO"
    elif "----------" in texto:
        r.estado = "FACTIBLE"

    # estadísticas (%%%mzn-stat: clave=valor)
    for k, val in re.findall(r"%%%mzn-stat:\s*(\w+)=(\S+)", texto):
        r.estadisticas[k] = val

    # Si hay varias soluciones intermedias, nos quedamos con la última
    bloques = [b for b in texto.split("----------") if "Polarizacion:" in b]
    if not bloques:
        return r
    b = bloques[-1]

    def campo(nombre):
        mt = re.search(rf"^{nombre}:\s*(.+)$", b, re.M)
        return mt.group(1).strip() if mt else None

    if (s := campo("Polarizacion")) is not None:
        r.polarizacion = float(s)
    if (s := campo("Costo")) is not None:
        r.costo = float(s)
    if (s := campo("Movimientos")) is not None:
        r.movimientos = int(s)
    if (s := campo("Mediana")) is not None:
        r.mediana = float(s)
    if (s := campo("Distribucion inicial")) is not None:
        r.p_inicial = _lista_int(s)
    if (s := campo("Distribucion final")) is not None:
        r.p_final = _lista_int(s)
    mt = re.search(r"x = \[\|(.*?)\|\]", b, re.S)
    if mt:
        r.x = [_lista_int(f) for f in mt.group(1).split("|") if f.strip()]
    return r


def resolver(inst: Instancia, solver: str = "highs", limite_s: float = 60,
             ruta_dzn: str | os.PathLike = DZN_SALIDA,
             modelo: str | os.PathLike = MODELO, al_iniciar=None) -> Resultado:
    """Crea el .dzn, ejecuta Proyecto.mzn y devuelve el resultado ya interpretado.
    al_iniciar: ver ejecutar()."""
    errores = inst.validar()
    if errores:
        return Resultado(estado="ERROR", error="Datos inválidos:\n- " + "\n- ".join(errores))
    escribir_dzn(inst, ruta_dzn)
    return ejecutar(ruta_dzn, solver, limite_s, modelo, al_iniciar=al_iniciar)


def terminar(proc: subprocess.Popen) -> None:
    """Detiene MiniZinc y los procesos del solver que haya lanzado (p. ej. fzn-gecode)."""
    if proc.poll() is not None:
        return
    proc._minpol_cancelado = True          # marca para que ejecutar() sepa que fue a propósito
    try:
        if sys.platform == "win32":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                           capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
        else:
            # MiniZinc puede lanzar el solver en otro grupo de procesos: matar descendientes
            pids, pendientes = [], [proc.pid]
            while pendientes:
                pid = pendientes.pop()
                pids.append(pid)
                hijos = subprocess.run(["pgrep", "-P", str(pid)], capture_output=True, text=True)
                pendientes += [int(x) for x in hijos.stdout.split()]
            for pid in reversed(pids):
                try:
                    os.kill(pid, 9)
                except OSError:
                    pass
    except Exception:
        pass
    if proc.poll() is None:
        proc.kill()


def ejecutar(ruta_dzn: str | os.PathLike, solver: str = "highs", limite_s: float = 60,
             modelo: str | os.PathLike = MODELO, al_iniciar=None) -> Resultado:
    """Ejecuta MiniZinc y espera el resultado.
    al_iniciar(proc): función opcional que recibe el subprocess.Popen apenas arranca,
    para poder cancelarlo desde otro hilo con terminar(proc)."""
    mzn = buscar_minizinc()
    if not mzn:
        return Resultado(estado="ERROR", error=(
            "No se encontró MiniZinc. Instálelo desde https://www.minizinc.org "
            "y agregue la carpeta de minizinc al PATH."))
    cmd = [mzn, "--solver", solver, "-s", "--time-limit", str(int(limite_s * 1000)),
           str(modelo), str(ruta_dzn)]
    extra = ({"creationflags": subprocess.CREATE_NO_WINDOW} if sys.platform == "win32"
             else {"start_new_session": True})
    t0 = time.perf_counter()
    try:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                encoding="utf-8", errors="replace", **extra)
    except OSError as ex:
        return Resultado(estado="ERROR", error=f"No se pudo ejecutar MiniZinc ({mzn}): {ex}")
    if al_iniciar:
        al_iniciar(proc)
    try:
        salida, err = proc.communicate(timeout=limite_s + 30)
    except subprocess.TimeoutExpired:
        terminar(proc)
        salida, err = proc.communicate()
        r = parse_salida(salida)
        r.tiempo = time.perf_counter() - t0
        if r.polarizacion is None:
            r.estado = "DESCONOCIDO"
            r.error = "Se agotó el tiempo y MiniZinc no respondió."
        return r
    r = parse_salida(salida)
    r.tiempo = time.perf_counter() - t0
    if getattr(proc, "_minpol_cancelado", False):
        # Cancelado por el usuario: si alcanzó a imprimir una solución se conserva,
        # pero no está probado que sea óptima.
        r.estado = "CANCELADO"
        return r
    if proc.returncode != 0 and r.polarizacion is None:
        r.estado = "ERROR"
        r.error = (err or salida).strip()
    return r
