"""Importa la batería de pruebas del profesor a DatosProyecto/.

Uso (desde la raíz del repositorio):
    python pruebas/importar_bateria.py RUTA/pruebas_dzn.zip
    python pruebas/importar_bateria.py RUTA/carpeta_con_los_dzn

Por cada MinPolK.dzn (o Prueba31.dzn) escribe en DatosProyecto/:
    MinPolK.mpl       entrada en el formato del enunciado (sección 3.1)
    MinPolK.dzn       datos normalizados para Proyecto.mzn (costo / MaxMovs)
    MinPolK.esperado  valor de la tabla "Batería de Pruebas Proyecto 2 - ADA II" del profesor

Los .dzn originales usan nombres distintos (costo / c / C, MaxMovs / maxM);
minpol_io.parse_dzn los acepta todos.
"""
from __future__ import annotations

import re
import sys
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "ProyectoGUIFuentes"))
import minpol_io as io  # noqa: E402

DESTINO = RAIZ / "DatosProyecto"

# Tabla publicada por el profesor junto con la batería (valor óptimo de la polarización)
ESPERADO = {
    "MinPol1": "0.09", "MinPol2": "0.000", "MinPol3": "0.000", "MinPol4": "0.000", "MinPol5": "0.482",
    "MinPol6": "0.003", "MinPol7": "3.085", "MinPol8": "4.323", "MinPol9": "5.373", "MinPol10": "9.686",
    "MinPol11": "10.349", "MinPol12": "3.721", "MinPol13": "12.417", "MinPol14": "6.549", "MinPol15": "10.313",
    "MinPol16": "18.786", "MinPol17": "14.171", "MinPol18": "17.897", "MinPol19": "19.603", "MinPol20": "23.566",
    "MinPol21": "24.175", "MinPol22": "31.135", "MinPol23": "3.822", "MinPol24": "29.902", "MinPol25": "24.775",
    "MinPol26": "30.748", "MinPol27": "25.021", "MinPol28": "14.683", "MinPol29": "29.999", "MinPol30": "0",
}


def fuentes(origen: Path):
    """Devuelve pares (nombre_sin_extension, texto) de los .dzn del origen."""
    if origen.is_dir():
        for f in origen.glob("*.dzn"):
            yield f.stem, f.read_text(encoding="utf-8-sig")
        return
    with zipfile.ZipFile(origen) as z:
        for info in z.infolist():
            nombre = info.filename
            if info.is_dir() or "__MACOSX" in nombre or not nombre.endswith(".dzn"):
                continue
            yield Path(nombre).stem, z.read(info).decode("utf-8-sig")


def orden(nombre: str) -> int:
    mt = re.search(r"\d+", nombre)
    return int(mt.group()) if mt else 0


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    origen = Path(sys.argv[1])
    if not origen.exists():
        sys.exit(f"No existe: {origen}")
    DESTINO.mkdir(exist_ok=True)
    total = 0
    for nombre, texto in sorted(fuentes(origen), key=lambda t: orden(t[0])):
        inst = io.parse_dzn(texto)
        errores = inst.validar()
        if errores:
            print(f"[x] {nombre}: {'; '.join(errores)}")
            continue
        io.escribir_mpl(inst, DESTINO / f"{nombre}.mpl")
        io.escribir_dzn(inst, DESTINO / f"{nombre}.dzn")
        esperado = ESPERADO.get(nombre)
        if esperado is not None:
            (DESTINO / f"{nombre}.esperado").write_text(
                f"{esperado}\n# Valor de la tabla de la batería del profesor\n", encoding="utf-8")
        total += 1
        print(f"{nombre:<10} n={inst.n:<5} m={inst.m:<3} esperado={esperado}")
    print(f"\n{total} instancias importadas en {DESTINO}")


if __name__ == "__main__":
    main()
