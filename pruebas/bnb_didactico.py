"""Branch and Bound del ejemplo 2.4. La traza se imprime en JSON por líneas."""
import json
import math
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.optimize import linprog

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "ProyectoGUIFuentes"))
from minpol_io import leer_dzn

EPS = 1e-7


def presupuesto(d, arcos):
    """R5 de Proyecto.mzn, incluida la selección de escala antes de fijar x."""
    def escalar(valor, superior):
        a = valor * 1000
        ruido = 1e-12 * max(1, abs(a))
        return math.ceil(a - ruido) if superior else math.floor(a + ruido)

    def coef(i, j):
        extra = 0 if d.p[j] else d.n * escalar(d.ce[j], True)
        return escalar(d.c[i][j], True) * (d.n + d.p[i]) + extra

    tope = d.n * escalar(d.ct, False)
    max32 = 2147483646
    if tope <= max32 and all(coef(i, j) <= max32
                             for i in range(d.m) for j in range(d.m)):
        return [coef(i, j) for i, j in arcos], tope
    return [d.c[i][j] * (1 + d.p[i] / d.n) + (0 if d.p[j] else d.ce[j])
            for i, j in arcos], d.ct


def relajacion(d, arcos):
    # Orden de columnas: x activas, y, pol. Sustituimos pf = p + balance @ x.
    n, m, a = d.n, d.m, len(arcos)
    M = n * (max(d.v) - min(d.v))
    objetivo = np.zeros(a + m + 1)
    objetivo[-1] = 1
    limites = [(0, n)] * a + [(0, 1)] * m + [(0, M)]
    balance = np.zeros((m, a))
    salidas = np.zeros((m, a))
    costos, tope = presupuesto(d, arcos)
    pasos = []
    for t, (i, j) in enumerate(arcos):
        salidas[i, t] = 1
        balance[i, t], balance[j, t] = -1, 1
        pasos.append(abs(j - i))

    # Salidas acotadas y conservación implican 0 <= pf <= n y sum(pf) = n.
    A = np.zeros((2*m + 2, len(objetivo)))
    b = np.zeros(len(A))
    A[:m, :a], b[:m] = salidas, d.p
    A[m, :a], b[m] = costos, tope
    A[m+1, :a], b[m+1] = pasos, d.maxM
    for k, valor in enumerate(d.v):
        dist = np.abs(np.array(d.v) - valor)
        r = m + 2 + k
        A[r, :a] = dist @ balance
        A[r, a+k], A[r, -1] = M, -1
        b[r] = M - dist @ d.p
    eq = np.zeros((1, len(objetivo)))
    eq[0, a:-1] = 1
    return dict(c=objetivo, A_ub=A, b_ub=b, A_eq=eq, b_eq=[1]), limites


def buscar(d):
    arcos = [(i, j) for i in range(d.m) if d.p[i]
             for j in range(d.m) if i != j]
    nombres = [f"x[{i+1},{j+1}]" for i, j in arcos]
    nombres += [f"y[{k+1}]" for k in range(d.m)]
    lp, inicial = relajacion(d, arcos)
    pila = [(None, "raíz", inicial)]
    nodos = []
    mejor, matriz = None, None
    while pila:
        padre, entrada, limites = pila.pop()
        r = linprog(**lp, bounds=limites, method="highs")
        if r.status not in (0, 2):
            raise RuntimeError(r.message)
        num = len(nodos) + 1
        nodo = dict(id=num, padre=padre, entrada=entrada, lp=r.fun,
                    antes=mejor, rama=None)
        if r.status == 2:
            cierre = "infactible"
        elif mejor is not None and r.fun >= mejor - EPS:
            cierre = "cota"
        else:
            fraccion = np.abs(r.x[:-1] - np.rint(r.x[:-1]))
            t = int(fraccion.argmax())
            if fraccion[t] <= EPS:
                cierre = "incumbente"
                mejor = r.fun
                matriz = [[0] * d.m for _ in range(d.m)]
                for (i, j), cantidad in zip(arcos, r.x):
                    matriz[i][j] = round(cantidad)
                nodo["x"] = matriz
            else:
                cierre = "ramifica"
                valor = r.x[t]
                nodo["rama"] = f"{nombres[t]} = {valor:.8g}"
                bajo, alto = limites[t]
                piso = math.floor(valor)
                # Pila LIFO: se procesa primero el hijo izquierdo.
                for regla, intervalo in [(f"≥ {piso+1}", (piso+1, alto)),
                                         (f"≤ {piso}", (bajo, piso))]:
                    hijo = limites.copy()
                    hijo[t] = intervalo
                    pila.append((num, f"{nombres[t]} {regla}", hijo))
        nodo.update(estado=cierre, incumbente=mejor)
        nodos.append(nodo)
        print(json.dumps(nodo, ensure_ascii=False))
    return nodos, mejor, matriz


def dibujar(nodos):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch

    colores = {"ramifica": "#21557d", "incumbente": "#007860",
               "cota": "#854e0d", "infactible": "#a43048"}
    hijos = {n["id"]: [] for n in nodos}
    for n in nodos[1:]:
        hijos[n["padre"]].append(n["id"])
    pos = {}
    hojas = 0

    def ubicar(i, nivel):
        nonlocal hojas
        if hijos[i]:
            y = sum(ubicar(h, nivel+1) for h in hijos[i]) / 2
        else:
            y = hojas
            hojas += 1
        pos[i] = nivel, y
        return y

    ubicar(1, 0)
    profundidad = max(x for x, y in pos.values())
    fig, ax = plt.subplots(figsize=((profundidad+1)*1.85, hojas*.88+2))
    for n in nodos:
        i = n["id"]
        x, y = pos[i]
        if n["padre"]:
            u, v = pos[n["padre"]]
            ax.plot([u, u+.5, u+.5, x], [v, v, y, y], color="#8397aa", lw=1.4)
        lp = "—" if n["lp"] is None else f'{n["lp"]:.5g}'
        etiqueta = f'#{i}   LP {lp}\n{n["entrada"]}\n{n["rama"] or n["estado"]}'
        ax.text(x, y, etiqueta, ha="center", va="center", color="white", size=9,
                bbox=dict(boxstyle="round,pad=.55", fc=colores[n["estado"]], ec="none"))
    ax.set(xlim=(-.5, profundidad+.5), ylim=(hojas-.5, -.5))
    ax.axis("off")
    fig.subplots_adjust(left=.02, right=.98, top=.93, bottom=.015)
    fig.text(.025, .97, "Ejercicio 2.4   /   Branch and Bound didáctico", size=23,
             weight="bold", color="#173950")
    fig.text(.025, .947, f"{len(nodos)} nodos en profundidad   •   Cada recuadro indica número y cota LP, decisión de entrada y siguiente paso.", size=13)
    fig.legend(handles=[Patch(color=c, label=k.capitalize()) for k, c in colores.items()],
               loc="upper right", ncol=4, frameon=False, fontsize=13, borderaxespad=3)
    ruta = RAIZ / "informe/figuras/arbol_bnb.png"
    ruta.parent.mkdir(exist_ok=True)
    fig.savefig(ruta, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    datos = leer_dzn(RAIZ / "DatosProyecto/ejemplo_2_4.dzn")
    nodos, optimo, x = buscar(datos)
    print(json.dumps(dict(total=len(nodos), estados=Counter(n["estado"] for n in nodos),
                          optimo=optimo, x=x)))
    dibujar(nodos)
