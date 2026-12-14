"""Crea las 5 instancias propias del grupo en MisInstancias/ (reproducible).

Uso (desde la raíz del repositorio):
    python pruebas/crear_mis_instancias.py

Cada instancia parte de generar_instancia.generar(...) y luego se ajusta a mano
para que sea retadora por una razón distinta (ver MisInstancias/LEEME.md).
Escribe instN.mpl e instN.dzn. El .esperado lo escribe este mismo script
después de resolver con HiGHS (límite 300 s).
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "ProyectoGUIFuentes"))
sys.path.insert(0, str(RAIZ / "pruebas"))
import minpol_io as io  # noqa: E402
from generar_instancia import generar  # noqa: E402

SALIDA = RAIZ / "MisInstancias"


def inst1_grande() -> io.Instancia:
    """Grande: n=2500, m=45. Muchas variables x[i,j] (45x45) y un rango de personas amplio."""
    return generar(2500, 45, semilla=11, vacias=8, polarizada=False, ct_frac=0.25, movs_frac=0.25)


def inst2_presupuesto_ajustado() -> io.Instancia:
    """Presupuesto y movimientos muy ajustados: solo se puede mover a unos pocos."""
    return generar(400, 12, semilla=22, vacias=2, polarizada=False, ct_frac=0.04, movs_frac=0.05)


def inst3_polarizada() -> io.Instancia:
    """Población partida en los dos extremos, opiniones del medio vacías y con costo extra alto."""
    inst = generar(600, 15, semilla=33, vacias=0, polarizada=True, ct_frac=0.35, movs_frac=0.35)
    # dejamos vacías todas las opiniones intermedias (las pocas personas pasan al extremo más cercano)
    m = inst.m
    for i in range(1, m - 1):
        destino = 0 if i < m / 2 else m - 1
        inst.p[destino] += inst.p[i]
        inst.p[i] = 0
    # costo extra alto en las opiniones vacías: llegar a ellas es caro
    inst.ce = [1.0 if inst.p[i] > 0 else round(8 + 0.5 * i, 2) for i in range(m)]
    return inst


def inst4_v_desordenado() -> io.Instancia:
    """Valores v sin ordenar y repetidos: el índice ya no dice qué tan 'lejos' está una opinión."""
    inst = generar(250, 10, semilla=44, vacias=2, polarizada=False, ct_frac=0.4, movs_frac=0.3)
    rnd = random.Random(44)
    v = [0.0, 0.9, 0.3, 0.9, 0.6, 0.1, 1.0, 0.3, 0.45, 0.75]  # repetidos: 0.9 y 0.3
    rnd.shuffle(v)
    inst.v = v
    return inst


def inst5_empates() -> io.Instancia:
    """Muchos empates: costos y población simétricos, varias soluciones con el mismo óptimo."""
    m, n = 9, 180
    p = [30, 0, 30, 0, 0, 0, 30, 0, 30]
    p[4] = n - sum(p)  # 60 personas en el centro
    v = [round(i / (m - 1), 4) for i in range(m)]
    c = [[0.0 if i == j else 1.0 * abs(i - j) for j in range(m)] for i in range(m)]
    ce = [1.0] * m
    return io.Instancia(n, m, p, v, ce, c, ct=150.0, maxM=60)


INSTANCIAS = [inst1_grande, inst2_presupuesto_ajustado, inst3_polarizada,
              inst4_v_desordenado, inst5_empates]


def main():
    SALIDA.mkdir(exist_ok=True)
    for k, f in enumerate(INSTANCIAS, 1):
        inst = f()
        errores = inst.validar()
        if errores:
            sys.exit(f"inst{k}: {errores}")
        base = SALIDA / f"inst{k}"
        io.escribir_mpl(inst, base.with_suffix(".mpl"))
        io.escribir_dzn(inst, base.with_suffix(".dzn"))
        r = io.resolver(inst, "highs", 300, ruta_dzn=base.with_suffix(".dzn"))
        if r.estado == "OPTIMO":
            nota = f"optimo probado con HiGHS en {r.tiempo:.2f} s"
        else:
            nota = f"mejor encontrado con HiGHS en {r.tiempo:.0f} s (estado {r.estado})"
        base.with_suffix(".esperado").write_text(
            f"Polarizacion: {r.polarizacion}\n# {nota}; costo {r.costo}, movimientos {r.movimientos}\n",
            encoding="utf-8")
        print(f"inst{k}: n={inst.n} m={inst.m} ct={inst.ct} maxM={inst.maxM} -> "
              f"pol={r.polarizacion} ({nota})")


if __name__ == "__main__":
    main()
