## 1.9 Validación del modelo integrado

En la revisión local se ejecutaron los 18 casos de borde de Carlos Villamil con HiGHS, COIN-BC y Gecode. Los tres solvers probaron los valores esperados y las 54 matrices pasaron la revisión de factibilidad. La enumeración exhaustiva confirmó los primeros 17 casos. En el caso 18 alcanzó su límite de búsqueda.

| Caso | Condición evaluada | Polarización mínima |
|---|---|---:|
| 01 | Una sola opinión | 0 |
| 02 | Presupuesto cero | 4 |
| 03 | Movimientos cero | 4 |
| 04 | Ambos límites en cero | 4 |
| 05 | Valores desordenados y presupuesto cero | 4 |
| 06 | Valores desordenados | 0.5 |
| 07 | Valores repetidos | 0.6 |
| 08 | Destino vacío con recargo alto | 1 |
| 09 | Destino vacío sin recargo | 0.5 |
| 10 | Población impar | 1.5 |
| 11 | Población par y presupuesto cero | 1.5 |
| 12 | Presupuesto exacto de 1.5 | 0 |
| 13 | Presupuesto de 1.4999999 | 1 |
| 14 | Presupuesto de 1.499999999 | 1 |
| 15 | Todos los valores iguales | 0 |
| 16 | Presupuesto inferior por una milésima | 201 |
| 17 | Presupuesto exacto de 450 | 200 |
| 18 | R5 en reales por límite de 32 bits | 834 |

**Efecto del presupuesto.** En el caso 12 el traslado de una persona cuesta 1.5 y reúne a toda la población en una opinión. En los dos siguientes, una reducción del presupuesto de apenas una diez millonésima o una milmillonésima impide el traslado. En los casos 16 y 17, el presupuesto exacto permite un movimiento adicional y reduce la polarización en una unidad.

**Contraste independiente.** Se recalcularon los dos planes de la sección 1.8 a partir de las matrices y de los archivos de entrada originales. La revisión confirmó los costos, los movimientos y las distribuciones indicadas. Las medianas fueron 0.683 para MinPol28 y 0.5 para MinPol29.
