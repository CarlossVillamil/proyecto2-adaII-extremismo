"""Sensibilidad: polarización óptima vs presupuesto ct y vs MaxMovs en una instancia fija.

Uso (desde la raíz del repositorio):
    python pruebas/sensibilidad.py
    python pruebas/sensibilidad.py --instancia DatosProyecto/MinPol15.mpl --puntos 13

Una curva varía ct (con maxM original) y la otra varía maxM (con ct original).
Genera informe/figuras/sensibilidad_ct.png, sensibilidad_maxmovs.png y pruebas/sensibilidad.csv.
"""
from __future__ import annotations

import argparse
import csv
import dataclasses
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "ProyectoGUIFuentes"))
import minpol_io as io  # noqa: E402


def resolver(inst, solver, limite, tmp):
    r = io.resolver(inst, solver, limite, ruta_dzn=tmp)
    return r.polarizacion, r.estado, r.costo, r.movimientos


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--instancia", default="DatosProyecto/MinPol15.mpl")
    ap.add_argument("--solver", default="highs")
    ap.add_argument("--limite", type=float, default=60)
    ap.add_argument("--puntos", type=int, default=13)
    ap.add_argument("--ct-max", type=float, default=None, help="por defecto 2 x ct original")
    ap.add_argument("--maxm-max", type=int, default=None, help="por defecto 2 x maxM original")
    a = ap.parse_args()

    base = io.leer_mpl(RAIZ / a.instancia)
    nombre = Path(a.instancia).stem
    tmp = Path(tempfile.gettempdir()) / "minpol_sens.dzn"
    k = a.puntos - 1
    ct_max = a.ct_max if a.ct_max is not None else 2 * base.ct
    mm_max = a.maxm_max if a.maxm_max is not None else 2 * base.maxM
    cts = [round(ct_max * i / k, 2) for i in range(a.puntos)]
    mms = sorted({round(mm_max * i / k) for i in range(a.puntos)})

    filas = []
    print(f"Instancia {nombre}: n={base.n} m={base.m} ct={base.ct} maxM={base.maxM}, solver {a.solver}")
    print("\n-- Variando ct (maxM fijo =", base.maxM, ")")
    for ct in cts:
        pol, est, costo, mov = resolver(dataclasses.replace(base, ct=ct), a.solver, a.limite, tmp)
        filas.append(("ct", ct, pol, est, costo, mov))
        print(f"ct={ct:<8} pol={pol} estado={est} costo={costo} movs={mov}")
    print("\n-- Variando MaxMovs (ct fijo =", base.ct, ")")
    for mm in mms:
        pol, est, costo, mov = resolver(dataclasses.replace(base, maxM=mm), a.solver, a.limite, tmp)
        filas.append(("maxM", mm, pol, est, costo, mov))
        print(f"maxM={mm:<6} pol={pol} estado={est} costo={costo} movs={mov}")

    with open(RAIZ / "pruebas" / "sensibilidad.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["variable", "valor", "polarizacion", "estado", "costo", "movimientos"])
        w.writerows(filas)

    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib no está instalado: no se generan gráficas")
        return
    fig_dir = RAIZ / "informe" / "figuras"
    fig_dir.mkdir(parents=True, exist_ok=True)
    for var, etiqueta, ref, archivo in (
            ("ct", "Presupuesto ct", base.ct, "sensibilidad_ct.png"),
            ("maxM", "MaxMovs", base.maxM, "sensibilidad_maxmovs.png")):
        pts = [(f[1], f[2]) for f in filas if f[0] == var and f[2] is not None]
        fig, ax = plt.subplots(figsize=(6, 4))
        ax.plot(*zip(*pts), marker="o")
        ax.axvline(ref, color="gray", linestyle="--", label=f"valor original ({ref})")
        ax.set_xlabel(etiqueta)
        ax.set_ylabel("Polarización óptima")
        ax.set_title(f"{nombre}: polarización óptima vs {etiqueta}")
        ax.grid(True, alpha=0.3)
        ax.legend()
        fig.tight_layout()
        fig.savefig(fig_dir / archivo, dpi=150)
        plt.close(fig)
    print(f"\nGuardado pruebas/sensibilidad.csv y figuras en {fig_dir}")


if __name__ == "__main__":
    main()
