"""Genera una instancia aleatoria MinPol en formato .mpl (y su .dzn).

Uso (desde la raíz del repositorio):
    python pruebas/generar_instancia.py --n 100 --m 10 --semilla 1 --salida MisInstancias/inst1

Opciones útiles para diseñar instancias "retadoras":
    --vacias 3        cuántas opiniones empiezan sin personas (activan el costo extra ce)
    --polarizada      reparte la población en los dos extremos (caso más polarizado)
    --ct-frac 0.3     presupuesto = fracción del costo de llevar a todos a la mediana
    --movs-frac 0.3   maxM = fracción de los movimientos de ese mismo consenso
"""
from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "ProyectoGUIFuentes"))
import minpol_io as io  # noqa: E402


def generar(n, m, semilla, vacias, polarizada, ct_frac, movs_frac) -> io.Instancia:
    rnd = random.Random(semilla)
    v = [round(i / (m - 1), 4) if m > 1 else 0.0 for i in range(m)]
    # distribución inicial
    if polarizada:
        pesos = [1.0 if i in (0, m - 1) else 0.05 for i in range(m)]
    else:
        pesos = [rnd.random() for _ in range(m)]
    for i in rnd.sample(range(m), min(vacias, max(0, m - 1))):
        pesos[i] = 0.0
    p = [0] * m
    for _ in range(n):
        p[rnd.choices(range(m), weights=pesos)[0]] += 1
    # costos: crecen con la distancia entre opiniones + ruido
    c = [[0.0 if i == j else round(abs(i - j) * rnd.uniform(0.8, 1.6) + rnd.uniform(0, 1), 2)
          for j in range(m)] for i in range(m)]
    ce = [round(rnd.uniform(0.5, 3.0), 2) for _ in range(m)]
    # presupuesto y movimientos relativos al costo de llevar a todos a la opinión central
    k = m // 2
    costo_consenso = sum(p[i] * (c[i][k] * (1 + p[i] / n) + (ce[k] if p[k] == 0 else 0))
                         for i in range(m) if i != k)
    movs_consenso = sum(p[i] * abs(i - k) for i in range(m))
    ct = round(max(1.0, costo_consenso * ct_frac), 2)
    maxM = max(1, int(movs_consenso * movs_frac))
    return io.Instancia(n, m, p, v, ce, c, ct, maxM)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, required=True)
    ap.add_argument("--m", type=int, required=True)
    ap.add_argument("--semilla", type=int, default=0)
    ap.add_argument("--vacias", type=int, default=0)
    ap.add_argument("--polarizada", action="store_true")
    ap.add_argument("--ct-frac", type=float, default=0.4)
    ap.add_argument("--movs-frac", type=float, default=0.4)
    ap.add_argument("--salida", required=True, help="ruta sin extensión, ej. MisInstancias/inst1")
    a = ap.parse_args()
    inst = generar(a.n, a.m, a.semilla, a.vacias, a.polarizada, a.ct_frac, a.movs_frac)
    base = Path(a.salida)
    base.parent.mkdir(parents=True, exist_ok=True)
    io.escribir_mpl(inst, base.with_suffix(".mpl"))
    io.escribir_dzn(inst, base.with_suffix(".dzn"))
    print(f"Creado {base.with_suffix('.mpl')} y {base.with_suffix('.dzn')}  (n={inst.n}, m={inst.m}, "
          f"ct={inst.ct}, maxM={inst.maxM})")


if __name__ == "__main__":
    main()
