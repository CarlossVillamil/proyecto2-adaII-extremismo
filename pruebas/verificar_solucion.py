"""Verifica una matriz de traslados JSON sin ejecutar MiniZinc."""
import argparse
import json
import sys
from fractions import Fraction
from pathlib import Path
from statistics import median

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ProyectoGUIFuentes"))
from minpol_io import Instancia, leer_mpl


def verificar(inst: Instancia, x: list[list[int]]) -> dict:
    errores = inst.validar()
    if errores or inst.n <= 0:
        raise ValueError("; ".join(errores) or "n debe ser positivo")
    m = inst.m
    if (not isinstance(x, list) or len(x) != m
            or any(not isinstance(f, list) or len(f) != m for f in x)):
        raise ValueError(f"x debe ser una matriz {m}x{m}")

    pf = inst.p.copy()
    costo = Fraction(0)
    movimientos = 0
    for i, fila in enumerate(x):
        if any(type(k) is not int or k < 0 for k in fila):
            raise ValueError(f"Fila {i+1} de x: se requieren enteros no negativos")
        if fila[i]:
            raise ValueError("La diagonal de x debe ser cero")
        if sum(fila) > inst.p[i]:
            raise ValueError(f"El origen {i+1} supera su población inicial")
        factor = Fraction(inst.n + inst.p[i], inst.n)
        for j, cantidad in enumerate(fila):
            if not cantidad:
                continue
            pf[i] -= cantidad
            pf[j] += cantidad
            movimientos += cantidad * abs(j - i)
            # Comparar con ct sin errores de redondeo en el límite.
            unitario = Fraction(str(inst.c[i][j])) * factor
            if inst.p[j] == 0:
                unitario += Fraction(str(inst.ce[j]))
            costo += cantidad * unitario

    valores = sorted(Fraction(str(v)) for v, k in zip(inst.v, pf) for _ in range(k))
    centro = median(valores)
    pol = sum(abs(v - centro) for v in valores)
    cumple_ct = costo <= Fraction(str(inst.ct))
    cumple_movs = movimientos <= inst.maxM
    return dict(costo=float(costo), movimientos=movimientos, pf=pf,
                mediana=float(centro), polarizacion=float(pol),
                cumple_ct=cumple_ct, cumple_MaxMovs=cumple_movs,
                factible=cumple_ct and cumple_movs)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("instancia", type=Path, help="Archivo .mpl")
    parser.add_argument("matriz", help="Matriz JSON o @ruta al archivo JSON")
    args = parser.parse_args()
    try:
        texto = args.matriz
        if texto.startswith("@"):
            texto = Path(texto[1:]).read_text(encoding="utf-8-sig")
        resultado = verificar(leer_mpl(args.instancia), json.loads(texto))
    except (OSError, ValueError, IndexError, OverflowError) as exc:
        parser.error(str(exc))
    print(json.dumps(resultado))
    return 0 if resultado["factible"] else 1


if __name__ == "__main__":
    sys.exit(main())
