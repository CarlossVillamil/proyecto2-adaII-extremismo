"""Ejecuta Proyecto.mzn sobre todas las instancias y genera la tabla y las gráficas del informe.

Uso (desde la raíz del repositorio):
    python pruebas/ejecutar_pruebas.py                     # cbc, highs y gecode, 60 s
    python pruebas/ejecutar_pruebas.py --solvers cbc highs --limite 120
    python pruebas/ejecutar_pruebas.py --carpetas DatosProyecto

Busca archivos .mpl en DatosProyecto/ y MisInstancias/.
Si junto a una instancia X.mpl existe X.esperado (un número, o una línea
"Polarizacion: <valor>"), se compara con el óptimo obtenido.

Genera:
    pruebas/resultados.csv
    pruebas/resultados.md         (tabla lista para pegar en el informe)
    informe/figuras/*.png         (si matplotlib está instalado)
"""
from __future__ import annotations

import argparse
import csv
import re
import statistics
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "ProyectoGUIFuentes"))
import minpol_io as io  # noqa: E402

CAMPOS = ["instancia", "carpeta", "n", "m", "ct", "maxM", "solver", "estado", "polarizacion",
          "costo", "movimientos", "tiempo_s", "nodos", "esperado", "comparacion"]

TOLERANCIA = 0.002  # la tabla del profesor redondea a 3 decimales


def leer_esperado(mpl: Path) -> float | None:
    f = mpl.with_suffix(".esperado")
    if not f.exists():
        return None
    mt = re.search(r"-?\d+(?:\.\d+)?", f.read_text(encoding="utf-8"))
    return float(mt.group()) if mt else None


def comparar(obtenido: float | None, esperado: float | None) -> str:
    """OK si coincide con el esperado; MEJOR si la polarización es menor; PEOR si es mayor."""
    if obtenido is None or esperado is None:
        return ""
    if abs(obtenido - esperado) <= TOLERANCIA:
        return "OK"
    return "MEJOR" if obtenido < esperado else "PEOR"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--solvers", nargs="+", default=io.SOLVERS)
    ap.add_argument("--limite", type=float, default=60, help="segundos por ejecución")
    ap.add_argument("--carpetas", nargs="+", default=["DatosProyecto", "MisInstancias"])
    a = ap.parse_args()

    instancias = sorted(p for c in a.carpetas for p in (RAIZ / c).glob("*.mpl"))
    if not instancias:
        sys.exit("No se encontraron archivos .mpl")
    filas = []
    tmp = Path(tempfile.gettempdir()) / "minpol_prueba.dzn"
    for mpl in instancias:
        try:
            inst = io.leer_mpl(mpl)
        except ValueError as ex:
            print(f"[x] {mpl.name}: {ex}")
            continue
        esperado = leer_esperado(mpl)
        for s in a.solvers:
            r = io.resolver(inst, s, a.limite, ruta_dzn=tmp)
            comparacion = comparar(r.polarizacion, esperado)
            fila = dict(instancia=mpl.stem, carpeta=mpl.parent.name, n=inst.n, m=inst.m, ct=inst.ct,
                        maxM=inst.maxM, solver=s, estado=r.estado, polarizacion=r.polarizacion,
                        costo=r.costo, movimientos=r.movimientos, tiempo_s=round(r.tiempo, 3),
                        nodos=r.estadisticas.get("nodes", ""), esperado=esperado, comparacion=comparacion)
            filas.append(fila)
            print(f"{mpl.stem:<25} {s:<7} {r.estado:<15} pol={r.polarizacion} "
                  f"t={r.tiempo:.2f}s {comparacion} {r.error[:80]}")

    out = RAIZ / "pruebas"
    with open(out / "resultados.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, CAMPOS)
        w.writeheader()
        w.writerows(filas)

    # Tabla markdown
    lineas = ["| Instancia | n | m | Solver | Estado | Polarización | Costo | Movs | Tiempo (s) | Nodos | Comparación |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
    for f in filas:
        lineas.append(f"| {f['instancia']} | {f['n']} | {f['m']} | {f['solver']} | {f['estado']} | "
                      f"{f['polarizacion']} | {f['costo']} | {f['movimientos']} | {f['tiempo_s']} | "
                      f"{f['nodos']} | {f['comparacion']} |")
    lineas += ["", "| Solver | Tiempo promedio | Desv. estándar | Máximo | Óptimos probados |", "|---|---|---|---|---|"]
    for s in a.solvers:
        t = [f["tiempo_s"] for f in filas if f["solver"] == s]
        opt = sum(f["estado"] == "OPTIMO" for f in filas if f["solver"] == s)
        if t:
            lineas.append(f"| {s} | {statistics.mean(t):.3f} | "
                          f"{statistics.pstdev(t):.3f} | {max(t):.3f} | {opt}/{len(t)} |")
    lineas += ["", "Comparación contra el valor esperado: OK = coincide (±0.002), "
               "MEJOR = polarización menor que la esperada, PEOR = mayor.", "",
               "| Solver | OK | MEJOR | PEOR | Sin valor esperado |", "|---|---|---|---|---|"]
    for s in a.solvers:
        cs = [f["comparacion"] for f in filas if f["solver"] == s]
        if cs:
            lineas.append(f"| {s} | {cs.count('OK')} | {cs.count('MEJOR')} | {cs.count('PEOR')} | {cs.count('')} |")
    (out / "resultados.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print(f"\nGuardado: {out / 'resultados.csv'} y {out / 'resultados.md'}")

    graficas(filas, a.solvers)


def graficas(filas, solvers):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib no está instalado: no se generan gráficas (python -m pip install matplotlib)")
        return
    fig_dir = RAIZ / "informe" / "figuras"
    fig_dir.mkdir(parents=True, exist_ok=True)
    nombres = list(dict.fromkeys(f["instancia"] for f in filas))

    # 1) tiempo por instancia y solver
    fig, ax = plt.subplots(figsize=(max(6, len(nombres) * 0.8), 4))
    ancho = 0.8 / len(solvers)
    for k, s in enumerate(solvers):
        t = {f["instancia"]: f["tiempo_s"] for f in filas if f["solver"] == s}
        ax.bar([i + k * ancho for i in range(len(nombres))], [t.get(nm, 0) for nm in nombres],
               width=ancho, label=s)
    ax.set_xticks([i + ancho * (len(solvers) - 1) / 2 for i in range(len(nombres))])
    ax.set_xticklabels(nombres, rotation=45, ha="right")
    ax.set_ylabel("Tiempo (s)")
    ax.set_title("Tiempo de solución por instancia y solver")
    ax.legend()
    fig.tight_layout()
    fig.savefig(fig_dir / "tiempo_por_instancia.png", dpi=150)
    plt.close(fig)

    # 2) tiempo vs tamaño (n * m)
    fig, ax = plt.subplots(figsize=(6, 4))
    for s in solvers:
        pts = [(f["n"] * f["m"], f["tiempo_s"]) for f in filas if f["solver"] == s]
        ax.scatter(*zip(*pts), label=s) if pts else None
    ax.set_xlabel("Tamaño n · m")
    ax.set_ylabel("Tiempo (s)")
    ax.set_title("Tiempo de solución vs tamaño de la instancia")
    ax.legend()
    fig.tight_layout()
    fig.savefig(fig_dir / "tiempo_vs_tamano.png", dpi=150)
    plt.close(fig)
    print(f"Gráficas en {fig_dir}")


if __name__ == "__main__":
    main()
