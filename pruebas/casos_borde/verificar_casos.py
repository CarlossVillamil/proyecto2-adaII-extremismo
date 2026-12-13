"""T1.3 - Casos borde del modelo MinPol.

Para cada X.mpl de esta carpeta:
  1. Resuelve con Proyecto.mzn en cada solver.
  2. Revisa la solución por fuera del modelo, a partir de la matriz x:
     pf, costo <= ct (sin tolerancia), movimientos <= MaxMovs y Pol con la mediana.
  3. Compara Pol con X.esperado (calculado a mano) y con una búsqueda
     exhaustiva independiente (solo si la instancia es pequeña).

Uso (desde la raíz del repositorio):
    python pruebas/casos_borde/verificar_casos.py
    python pruebas/casos_borde/verificar_casos.py --solvers highs
"""
from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent.parent
sys.path.insert(0, str(RAIZ / "ProyectoGUIFuentes"))
import minpol_io as io  # noqa: E402

TOL = 1e-6


def costo_unitario(inst, i, j):
    extra = inst.ce[j] if inst.p[j] == 0 else 0.0
    return inst.c[i][j] * (1 + inst.p[i] / inst.n) + extra


def polarizacion(pf, v):
    """Pol con la mediana 'de libro' (n par: promedio de los dos centrales)."""
    vals = sorted(val for cant, val in zip(pf, v) for _ in range(cant))
    n = len(vals)
    med = vals[n // 2] if n % 2 else (vals[n // 2 - 1] + vals[n // 2]) / 2
    return sum(abs(x - med) for x in vals)


def revisar(inst, r):
    """Errores de la solución r recalculada desde x (lista vacía si está bien)."""
    m, e = inst.m, []
    x = r.x
    if len(x) != m or any(len(f) != m for f in x):
        return ["la salida no trae una matriz x de m x m"]
    if any(x[i][i] for i in range(m)):
        e.append("x[i,i] != 0")
    for i in range(m):
        if sum(x[i]) > inst.p[i]:
            e.append(f"salen {sum(x[i])} de la opinión {i+1} y solo había {inst.p[i]}")
    pf = [inst.p[j] - sum(x[j]) + sum(x[i][j] for i in range(m)) for j in range(m)]
    if pf != r.p_final:
        e.append(f"pf recalculado {pf} != pf del modelo {r.p_final}")
    costo = sum(costo_unitario(inst, i, j) * x[i][j] for i in range(m) for j in range(m))
    if costo > inst.ct:  # sin tolerancia a propósito
        e.append(f"costo {costo!r} supera ct = {inst.ct!r}")
    movs = sum(abs(i - j) * x[i][j] for i in range(m) for j in range(m))
    if movs > inst.maxM:
        e.append(f"movimientos {movs} > MaxMovs {inst.maxM}")
    pol = polarizacion(pf, inst.v)
    if abs(pol - r.polarizacion) > 1e-3:
        e.append(f"Pol recalculada {pol:.4f} != Pol del modelo {r.polarizacion}")
    return e


def fuerza_bruta(inst, limite=200_000):
    """Mejor Pol probando todas las matrices x que caben en ct y MaxMovs.
    Devuelve None si la búsqueda se pasa del límite de nodos."""
    m = inst.m
    pares = [(i, j) for i in range(m) for j in range(m) if i != j]
    mejor = [polarizacion(inst.p, inst.v)]
    nodos = [0]
    pf = list(inst.p)
    salen = [0] * m

    def rec(k, costo, movs):
        nodos[0] += 1
        if nodos[0] > limite:
            raise OverflowError
        if k == len(pares):
            mejor[0] = min(mejor[0], polarizacion(pf, inst.v))
            return
        i, j = pares[k]
        cu, dm = costo_unitario(inst, i, j), abs(i - j)
        q = 0
        while True:
            rec(k + 1, costo + q * cu, movs + q * dm)
            q += 1
            if (salen[i] + 1 > inst.p[i] or costo + q * cu > inst.ct
                    or movs + q * dm > inst.maxM):
                break
            salen[i] += 1
            pf[i] -= 1
            pf[j] += 1
        salen[i] -= q - 1
        pf[i] += q - 1
        pf[j] -= q - 1

    try:
        rec(0, 0.0, 0)
    except OverflowError:
        return None
    return mejor[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--solvers", nargs="+", default=io.SOLVERS)
    ap.add_argument("--limite", type=float, default=30)
    a = ap.parse_args()

    tmp = Path(tempfile.gettempdir()) / "minpol_caso_borde.dzn"
    fallas = 0
    for mpl in sorted(AQUI.glob("*.mpl")):
        inst = io.leer_mpl(mpl)
        esperado = float(mpl.with_suffix(".esperado").read_text().split()[0])
        fb = fuerza_bruta(inst)
        linea_fb = "sin fuerza bruta" if fb is None else f"fuerza bruta {fb:.4f}"
        if fb is not None and abs(fb - esperado) > TOL:
            print(f"[x] {mpl.stem}: esperado a mano {esperado} pero {linea_fb}")
            fallas += 1
        for s in a.solvers:
            r = io.resolver(inst, s, a.limite, ruta_dzn=tmp)
            if r.estado != "OPTIMO" or r.polarizacion is None:
                print(f"[x] {mpl.stem:24} {s:7} estado={r.estado} {r.error.strip()[:200]}")
                fallas += 1
                continue
            errores = revisar(inst, r)
            if abs(r.polarizacion - esperado) > 1e-3:
                errores.append(f"Pol {r.polarizacion} != esperado {esperado}")
            marca = "ok" if not errores else "x "
            fallas += bool(errores)
            print(f"[{marca}] {mpl.stem:24} {s:7} Pol={r.polarizacion:<8g} costo={r.costo:<8g} "
                  f"movs={r.movimientos:<3} mediana={r.mediana:<6g} ({linea_fb})")
            for err in errores:
                print(f"       - {err}")
    print(f"\n{'TODO BIEN' if not fallas else f'{fallas} FALLAS'}")
    sys.exit(1 if fallas else 0)


if __name__ == "__main__":
    main()
