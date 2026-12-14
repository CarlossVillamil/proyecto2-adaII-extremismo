# 2. Ejercicio 2.4

## 2.1 Cuatro planes factibles

Partimos de 20 personas distribuidas en [12, 4, 0, 4, 0]. Las opiniones
1 a 5 valen 0, 0.25, 0.5, 0.75 y 1. El presupuesto es 20 y se permiten
18 movimientos. Cada persona que pasa de i a j consume |j − i| movimientos.

En la tabla, x[i,j] cuenta personas que pasan de i a j. Las entradas omitidas
son cero. En los cuatro casos la mediana es 0 porque al menos 12 personas
conservan la opinión 1. Por tanto, la polarización es la suma de los valores
finales de las 20 personas.

| Caso | Entradas no nulas | Distribución final | Costo | Movimientos | Polarización |
|---|---|---|---:|---:|---:|
| A | Ninguna | [12, 4, 0, 4, 0] | 0 | 0 | 4 |
| B | x[2,1] = 4 | [16, 0, 0, 4, 0] | 4.8 | 4 | 3 |
| C | x[4,3] = 4 | [12, 4, 4, 0, 0] | 8.8 | 4 | 3 |
| D (óptima) | x[2,1] = 4, x[4,1] = 2, x[4,2] = 2 | [18, 2, 0, 0, 0] | 19.2 | 14 | 0.5 |

En C se paga el recargo de la opinión 3, inicialmente vacía. Cada traslado
cuesta 1 × (1 + 4/20) + 1 = 2.2. En D los dos destinos tenían población
inicial. El costo es 4 × 1.2 + 2 × 4.8 + 2 × 2.4 = 19.2 y los movimientos
suman 4 × 1 + 2 × 3 + 2 × 2 = 14. Solo dos personas quedan a distancia
0.25 de la mediana, de modo que la polarización es 2 × 0.25 = 0.5.

## 2.2 Verificación del mínimo

El plan D traslada ocho personas. Las cuatro que salen de la opinión 2 llegan a la 1. De las cuatro que salen de la opinión 4, dos llegan a la 1 y dos a la 2. Los 14 pasos consumidos dependen de la distancia entre índices.

El verificador independiente reconstruyó la distribución desde la matriz y comprobó los límites por origen, la diagonal nula y los dos topes. Quedaron 0.8 unidades de presupuesto y cuatro movimientos disponibles. Frente al plan A, la reducción de la polarización fue del 87.5 %.

HiGHS y Gecode certificaron el mínimo de 0.5. La sección 4 explica cómo se cierra la búsqueda en una reproducción independiente de Branch and Bound.

<!-- reproducción -->

## Prueba de optimalidad

Desde la raíz, con MiniZinc 2.9.4 y HiGHS, ejecutamos

```sh
minizinc --solver highs Proyecto.mzn DatosProyecto/ejemplo_2_4.dzn
```

El modelo minimiza la polarización. HiGHS devolvió la matriz D con
`Polarizacion: 0.5000` y terminó con `==========`, que certifica que
ninguna solución factible tiene un valor menor. A, B y C son subóptimas.

## Verificación independiente

Estos comandos recalculan los cuatro casos en orden desde el archivo .mpl.
Cada fila de la matriz JSON representa un origen y cada columna un destino.

```sh
mpl=DatosProyecto/ejemplo_2_4.mpl
python3 pruebas/verificar_solucion.py "$mpl" '[[0,0,0,0,0],[0,0,0,0,0],[0,0,0,0,0],[0,0,0,0,0],[0,0,0,0,0]]'
python3 pruebas/verificar_solucion.py "$mpl" '[[0,0,0,0,0],[4,0,0,0,0],[0,0,0,0,0],[0,0,0,0,0],[0,0,0,0,0]]'
python3 pruebas/verificar_solucion.py "$mpl" '[[0,0,0,0,0],[0,0,0,0,0],[0,0,0,0,0],[0,0,4,0,0],[0,0,0,0,0]]'
python3 pruebas/verificar_solucion.py "$mpl" '[[0,0,0,0,0],[4,0,0,0,0],[0,0,0,0,0],[2,2,0,0,0],[0,0,0,0,0]]'
```
