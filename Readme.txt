PROYECTO II - ANALISIS Y DISENO DE ALGORITMOS II - 2026-II
El Problema de Minimizar la Polarizacion en una Poblacion (MinPol)
====================================================================

Integrantes:
    1. Carlos Manuel Villamil Grisales - 2257751
    2. Sebastian Saldana - 2410214
    3. Sebastian Marulanda - 2410241
    4. Mateo Noguera - 2342673

Video explicativo: https://drive.google.com/file/d/1oPfuFq0C5QSF0IqxGi6Ah0iwLFahxLv0/view?usp=sharing


1. CONTENIDO
------------
Proyecto.mzn            Modelo generico en MiniZinc (MIP: parametros, variables,
                        restricciones y funcion objetivo).
Informe.pdf             Informe del proyecto (incluye el link al video).
DatosProyecto/          Instancias con que se probo el modelo (.mpl, .dzn y,
                        si existe, .esperado con la polarizacion optima).
MisInstancias/          Las 5 instancias creadas por el grupo (.mpl, .dzn,
                        .esperado).
ProyectoGUIFuentes/     Codigo fuente de la interfaz grafica (Python + tkinter):
    app.py              Ventana principal.
    minpol_io.py        Lectura/escritura .mpl y .dzn, ejecucion de MiniZinc
                        y lectura de su salida.
pruebas/                Scripts de pruebas (no son parte del entregable al
                        cliente):
    ejecutar_pruebas.py Corre todas las instancias con varios solvers y genera
                        resultados.csv, resultados.md y las graficas.
    generar_instancia.py Genera instancias aleatorias.
informe/                Material del informe (figuras, borradores).


2. REQUISITOS
-------------
- MiniZinc 2.8 o superior (probado con 2.11, incluye los solvers HiGHS,
  COIN-BC y Gecode): https://www.minizinc.org/downloads/
  En Windows:   winget install MiniZinc.MiniZincIDE
- Python 3.10 o superior con tkinter (viene con el instalador oficial de
  Python en Windows).
- Solo para las graficas de pruebas: python -m pip install matplotlib

La interfaz busca el ejecutable "minizinc" en el PATH y, si no esta, en las
rutas de instalacion tipicas (%LOCALAPPDATA%\Programs\MiniZinc,
C:\Program Files\MiniZinc, /Applications/MiniZincIDE.app).


3. EJECUCION
------------
Interfaz grafica (desde esta carpeta):
    python ProyectoGUIFuentes/app.py

  1. "Abrir .mpl" para cargar una instancia, o escribir los datos en la tabla
     ("Cambiar m" ajusta el numero de opiniones).
  2. Elegir solver (highs recomendado) y limite de tiempo.
  3. Boton "Resolver": crea DatosProyecto.dzn en esta carpeta, ejecuta
     Proyecto.mzn sobre esos datos y muestra polarizacion, costo,
     movimientos, mediana, movimientos x[i,j], grafico de la distribucion
     inicial vs final y la salida completa de MiniZinc.

Modelo por linea de comandos:
    minizinc --solver highs Proyecto.mzn DatosProyecto.dzn

Pruebas:
    python pruebas/ejecutar_pruebas.py
    python pruebas/ejecutar_pruebas.py --solvers highs cbc --limite 120


4. FORMATO DE ENTRADA (.mpl)
----------------------------
    n
    m
    p1,...,pm            personas por opinion
    v1,...,vm            valor de cada opinion en [0,1]
    ce1,...,cem          costo extra si la opinion destino estaba vacia
    c11,...,c1m          m lineas con la matriz de costos c[i][j]
    ...
    ct                   costo total maximo
    maxMovs              numero maximo de movimientos