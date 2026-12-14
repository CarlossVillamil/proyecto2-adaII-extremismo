# Anexo A. Presupuesto y casos de borde

## A.1 Cálculo de R5

La restricción original compara el costo real con $ct$. En las pruebas iniciales, la tolerancia numérica permitió aceptar un costo de 1.5 con un presupuesto ligeramente inferior. Para separar estos valores, el modelo usa $S=1000$ y multiplica por $n$ para eliminar el denominador de la fracción de población.

Para cada traslado se calculan el costo base y el recargo en milésimas. El presupuesto se redondea en sentido contrario.

$$C_{i,j}=\lceil S\,c_{i,j}\rceil,\qquad E_j=\lceil S\,ce_j\rceil,\qquad B=n\lfloor S\,ct\rfloor.$$

El coeficiente del traslado incorpora el recargo solo cuando el destino estaba vacío.

$$A_{i,j}=C_{i,j}(n+p_i)+\begin{cases}n E_j & \text{si }p_j=0\\0 & \text{si }p_j>0.\end{cases}$$

La desigualdad entera resulta entonces

$$\sum_{i,j\in O}A_{i,j}\,x_{i,j}\le B.$$

Antes de aplicar el techo o el piso a un valor escalado $a$, el modelo corrige el ruido numérico en $10^{-12}\max(1,|a|)$. Resta esa cantidad para el techo y la suma para el piso. Si $B$ o algún $A_{i,j}$ supera 2 147 483 646, se usa R5 en reales. Por ejemplo, en Prueba31 el tope sería $1000\times1000\times5000.54=5\,000\,540\,000$.

**Ejemplo 2.4.** El tope escalado es 400 000. Los traslados de 2 a 1, de 4 a 1 y de 4 a 2 tienen coeficientes 24 000, 96 000 y 48 000. El plan óptimo consume

$$4(24\,000)+2(96\,000)+2(48\,000)=384\,000.$$

Al dividir por 20 000 se recupera el costo de 19.2. La actualización de R5 mantuvo los 51 registros del árbol porque los costos de esta instancia son enteros.

**Precisión superior a tres decimales.** Para dos personas, una en cada origen, un costo base de 1.0004 da un costo real de $1.0004\times1.5=1.5006$. Con un tope de 1.5006, el verificador acepta el plan. La formulación entera lo excluye al comparar $1001\times3=3003$ con $2\times1500=3000$. Por eso la verificación independiente usa el presupuesto original y aritmética de fracciones.

<!-- página -->

## A.2 Casos de borde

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
