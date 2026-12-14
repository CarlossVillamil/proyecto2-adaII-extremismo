"""Ejecuta Proyecto.mzn sobre todas las instancias y genera la tabla y las gráficas del informe.

Uso (desde la raíz del repositorio):
    python pruebas/ejecutar_pruebas.py                     # cbc, highs y gecode, 60 s
    python pruebas/ejecutar_pruebas.py --solvers cbc highs --limite 120
    python pruebas/ejecutar_pruebas.py --carpetas DatosProyecto
    python pruebas/ejecutar_pruebas.py --desde-csv         # regenera tabla y gráficas sin correr nada

Busca archivos .mpl en DatosProyecto/ y MisInstancias/.
Si junto a una instancia X.mpl existe X.esperado (un número, o una línea
"Polarizacion: <valor>"), se compara con el resultado obtenido:
    OK          coincide con el esperado (±0.002)
    MEJOR       polarización menor que la esperada
    PEOR        polarización mayor con óptimo probado
    NO TERMINÓ  polarización mayor, pero el solver no probó el óptimo (límite de tiempo)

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
NO_TERMINO = "NO TERMINÓ"


def leer_esperado(mpl: Path) -> float | None:
    f = mpl.with_suffix(".esperado")
    if not f.exists():
        return None
    mt = re.search(r"-?\d+(?:\.\d+)?", f.read_text(encoding="utf-8"))
    return float(mt.group()) if mt else None


def comparar(obtenido: float | None, esperado: float | None, estado: str = "OPTIMO") -> str:
    """OK si coincide; MEJOR si es menor; PEOR si es mayor con óptimo probado;
    NO TERMINÓ si es mayor pero el solver no probó el óptimo."""
    if obtenido is None or esperado is None:
        return ""
    if abs(obtenido - esperado) <= TOLERANCIA:
        return "OK"
    if obtenido < esperado:
        return "MEJOR"
    return "PEOR" if estado == "OPTIMO" else NO_TERMINO


def orden_natural(nombre: str):
    """MinPol1..MinPol30, Prueba31, ejemplo_2_4, inst1..inst5 (números como números)."""
    grupos = ["MinPol", "Prueba", "ejemplo", "inst"]
    rango = next((i for i, g in enumerate(grupos) if nombre.startswith(g)), len(grupos))
    return (rango, [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", nombre)])


def _num(s, tipo=float):
    return tipo(s) if s not in ("", "None", None) else None


def cargar_csv(ruta: Path) -> list[dict]:
    """Lee resultados.csv y recalcula la columna de comparación con la regla vigente."""
    filas = []
    with open(ruta, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            r["n"], r["m"] = int(r["n"]), int(r["m"])
            r["tiempo_s"] = float(r["tiempo_s"])
            r["polarizacion"] = _num(r["polarizacion"])
            r["esperado"] = _num(r["esperado"])
            r["nodos"] = _num(r["nodos"]) if r["nodos"] != "" else ""
            if r["nodos"] != "" and r["nodos"] is not None:
                r["nodos"] = int(r["nodos"]) if float(r["nodos"]).is_integer() else r["nodos"]
            for k in ("costo", "movimientos"):
                if r[k] in ("", "None"):
                    r[k] = None
            r["comparacion"] = comparar(r["polarizacion"], r["esperado"], r["estado"])
            filas.append(r)
    return filas


def escribir_csv(filas, out: Path):
    with open(out / "resultados.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, CAMPOS)
        w.writeheader()
        w.writerows(filas)


def escribir_resumen(filas, solvers, out: Path):
    filas_t = sorted(filas, key=lambda f: (orden_natural(f["instancia"]), solvers.index(f["solver"])))
    lineas = ["| Instancia | n | m | Solver | Estado | Polarización | Costo | Movs | Tiempo (s) | Nodos | Comparación |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
    for f in filas_t:
        lineas.append(f"| {f['instancia']} | {f['n']} | {f['m']} | {f['solver']} | {f['estado']} | "
                      f"{f['polarizacion']} | {f['costo']} | {f['movimientos']} | {f['tiempo_s']} | "
                      f"{f['nodos']} | {f['comparacion']} |")
    lineas += ["", "| Solver | Tiempo promedio | Desv. estándar | Máximo | Óptimos probados |", "|---|---|---|---|---|"]
    for s in solvers:
        t = [f["tiempo_s"] for f in filas if f["solver"] == s]
        opt = sum(f["estado"] == "OPTIMO" for f in filas if f["solver"] == s)
        if t:
            lineas.append(f"| {s} | {statistics.mean(t):.3f} | "
                          f"{statistics.pstdev(t):.3f} | {max(t):.3f} | {opt}/{len(t)} |")
    lineas += ["", "Comparación contra el valor esperado: OK = coincide (±0.002), "
               "MEJOR = polarización menor que la esperada, "
               "PEOR = mayor con óptimo probado, "
               f"{NO_TERMINO} = mayor pero el solver no probó el óptimo en el límite de tiempo.", "",
               f"| Solver | OK | MEJOR | PEOR | {NO_TERMINO} | Sin valor esperado |",
               "|---|---|---|---|---|---|"]
    for s in solvers:
        cs = [f["comparacion"] for f in filas if f["solver"] == s]
        if cs:
            lineas.append(f"| {s} | {cs.count('OK')} | {cs.count('MEJOR')} | {cs.count('PEOR')} | "
                          f"{cs.count(NO_TERMINO)} | {cs.count('')} |")
    (out / "resultados.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--solvers", nargs="+", default=io.SOLVERS)
    ap.add_argument("--limite", type=float, default=60, help="segundos por ejecución")
    ap.add_argument("--carpetas", nargs="+", default=["DatosProyecto", "MisInstancias"])
    ap.add_argument("--desde-csv", action="store_true",
                    help="no ejecuta nada: regenera resultados.md y las gráficas desde resultados.csv")
    a = ap.parse_args()
    out = RAIZ / "pruebas"

    if a.desde_csv:
        filas = cargar_csv(out / "resultados.csv")
        solvers = [s for s in io.SOLVERS if any(f["solver"] == s for f in filas)]
        escribir_resumen(filas, solvers, out)
        print(f"Regenerado {out / 'resultados.md'} desde resultados.csv")
        graficas(filas, solvers)
        return

    instancias = sorted((p for c in a.carpetas for p in (RAIZ / c).glob("*.mpl")),
                        key=lambda p: orden_natural(p.stem))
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
            comparacion = comparar(r.polarizacion, esperado, r.estado)
            fila = dict(instancia=mpl.stem, carpeta=mpl.parent.name, n=inst.n, m=inst.m, ct=inst.ct,
                        maxM=inst.maxM, solver=s, estado=r.estado, polarizacion=r.polarizacion,
                        costo=r.costo, movimientos=r.movimientos, tiempo_s=round(r.tiempo, 3),
                        nodos=r.estadisticas.get("nodes", ""), esperado=esperado, comparacion=comparacion)
            filas.append(fila)
            print(f"{mpl.stem:<25} {s:<7} {r.estado:<15} pol={r.polarizacion} "
                  f"t={r.tiempo:.2f}s {comparacion} {r.error[:80]}")

    escribir_csv(filas, out)
    escribir_resumen(filas, a.solvers, out)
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
    nombres = sorted(dict.fromkeys(f["instancia"] for f in filas), key=orden_natural)

    # 1) tiempo por instancia y solver: barras horizontales, eje x logarítmico
    alto = 0.32 * len(nombres) + 1.5
    fig, ax = plt.subplots(figsize=(7, min(alto, 10)))
    ancho = 0.8 / len(solvers)
    for k, s in enumerate(solvers):
        t = {f["instancia"]: f["tiempo_s"] for f in filas if f["solver"] == s}
        ax.barh([i + k * ancho for i in range(len(nombres))],
                [max(t.get(nm, 0.01), 0.01) for nm in nombres], height=ancho, label=s)
    ax.set_yticks([i + ancho * (len(solvers) - 1) / 2 for i in range(len(nombres))])
    ax.set_yticklabels(nombres, fontsize=7)
    ax.invert_yaxis()
    ax.set_xscale("log")
    ax.set_xlim(left=0.1)
    ax.set_xlabel("Tiempo (s, escala log; el límite fue 60 s)")
    ax.set_title("Tiempo de solución por instancia y solver")
    ax.grid(True, axis="x", which="both", alpha=0.3)
    ax.legend(loc="lower right")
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

    # 3) y 4) tiempo vs m y vs n por solver (eje y logarítmico)
    for clave, etiqueta, archivo in (("m", "m (número de opiniones)", "tiempo_vs_m.png"),
                                     ("n", "n (número de personas)", "tiempo_vs_n.png")):
        fig, ax = plt.subplots(figsize=(6, 4))
        for s in solvers:
            pts = sorted((f[clave], max(f["tiempo_s"], 1e-3)) for f in filas if f["solver"] == s)
            if pts:
                ax.scatter(*zip(*pts), label=s, alpha=0.7)
        ax.set_yscale("log")
        ax.set_xlabel(etiqueta)
        ax.set_ylabel("Tiempo (s, escala log)")
        ax.set_title(f"Tiempo de solución vs {clave} por solver")
        ax.grid(True, which="both", alpha=0.3)
        ax.legend()
        fig.tight_layout()
        fig.savefig(fig_dir / archivo, dpi=150)
        plt.close(fig)

    # 5) nodos explorados vs tamaño (n * m)
    fig, ax = plt.subplots(figsize=(6, 4))
    hay = False
    for s in solvers:
        pts = sorted((f["n"] * f["m"], max(float(f["nodos"]), 1)) for f in filas
                     if f["solver"] == s and f["nodos"] not in ("", None))
        if pts:
            hay = True
            ax.scatter(*zip(*pts), label=s, alpha=0.7)
    if hay:
        ax.set_yscale("log")
        ax.set_xlabel("Tamaño n · m")
        ax.set_ylabel("Nodos explorados (escala log)")
        ax.set_title("Nodos explorados vs tamaño de la instancia")
        ax.grid(True, which="both", alpha=0.3)
        ax.legend()
        fig.tight_layout()
        fig.savefig(fig_dir / "nodos_vs_tamano.png", dpi=150)
    plt.close(fig)
    print(f"Gráficas en {fig_dir}")


if __name__ == "__main__":
    main()
