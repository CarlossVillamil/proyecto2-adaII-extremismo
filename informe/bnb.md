# 4. Branch and Bound

## 4.1 Búsqueda observada en MiniZinc

MiniZinc 2.9.4 confirmó el mismo mínimo con dos solvers en la revisión integrada 9cce65f. HiGHS igualó objetivo y cota en 0.5. Gecode registró 1261 propagaciones, 75 fallos, ocho soluciones, profundidad máxima 70 y ningún reinicio.

| Solver | Óptimo | Nodos | Estado final |
|---|---:|---:|---|
| HiGHS 1.11.0 | 0.5 | 1 | Óptimo probado |
| Gecode 6.3.0 | 0.5 | 459 | Óptimo probado |

![Perfil de otra ejecución de Gecode. El triángulo rojo indica un subárbol contraído. El perfilador muestra profundidad 71 y ocho soluciones.](figuras/gecode_perfilador.png)

![Árbol de búsqueda de Gecode para MinPol28 en el visualizador de MiniZinc. Tiene profundidad 105, 53 soluciones y 191587 fallos.](figuras/gecode_minpol28.png)

La Figura 4 muestra la búsqueda de Gecode en MinPol28, con 100 personas y 5 opiniones. El árbol tiene profundidad 105, 53 soluciones y 191587 fallos, frente a profundidad 70, ocho soluciones y 75 fallos en el ejemplo 2.4. Gecode no usa la relajación lineal para podar, así que recorre muchos más nodos. HiGHS resolvió la misma instancia con 1 nodo, porque la relajación lineal poda las ramas, y tardó 0.316 s frente a 2.175 s de Gecode.

El número de nodos depende del tipo de búsqueda y de cómo se registra. Un nodo de HiGHS, por sí solo, no permite identificar qué cortes, heurísticas o técnicas de preprocesamiento utilizó.

## 4.2 Cómo se obtiene y se prueba el mínimo

La reproducción didáctica resuelve una relajación lineal por nodo. Su valor acota por debajo cualquier solución entera de esa rama. La mejor solución entera conocida, el incumbente, aporta una cota superior. Los números siguientes corresponden al árbol del anexo B.

**Raíz.** Los indicadores fraccionarios relajan R8 y permiten una cota de 0. El valor x[1,4] = 0.1 divide la búsqueda entre el nodo 2, con x[1,4] = 0, y el 43, con x[1,4] ≥ 1. Al explorar en profundidad, los nodos 11, 17 y 30 mejoran el incumbente a 9, 6.25 y 2.25.

**Nodos 40–42.** En el nodo 40 se fija y[1] = 1. La cota es 0.416667 y x[4,1] = 2.333333. Con x[4,1] ≤ 2, el nodo 41 produce el plan D de valor **0.5**. Con x[4,1] ≥ 3, el nodo 42 tiene cota **0.583333**. Se poda porque incluso su relajación supera 0.5.

El nodo 43 conserva cota 0. En su subárbol, el nodo 49 es infactible y las cotas de 47, 48, 50 y 51 permiten podarlos. Las 25 bifurcaciones dejan 26 hojas cerradas por cuatro mejoras, 19 podas por cota y tres infactibilidades. Al cerrar la última rama queda probado el mínimo de 0.5.

<!-- reproducción -->

Corrida local de la revisión integrada `9cce65f`. El modelo coincide con `origin/main` en `c9edcbc`. Los comandos se ejecutaron desde la raíz del repositorio.

- `/tmp/int4-mzn/bin/minizinc --statistics --solver highs Proyecto.mzn DatosProyecto/ejemplo_2_4.dzn`
- `/tmp/int4-mzn/bin/minizinc --statistics --solver gecode Proyecto.mzn DatosProyecto/ejemplo_2_4.dzn`

La ejecución de `python3 pruebas/bnb_didactico.py` con SciPy 1.18.1 y Matplotlib 3.11.2 genera la figura e imprime una línea JSON por nodo y un resumen final. Los empates entre óptimos lineales pueden dar árboles diferentes según la versión. La figura incluye todas las ramas.

Se minimiza la variable continua pol. Se fijan a cero la diagonal y las filas 3 y 5 por falta de población inicial. Quedan 12 traslados enteros y cinco indicadores binarios cuya suma es uno. Al sustituir cada población final por su población inicial menos las salidas más las entradas, se conserva el total de 20 personas. Los límites por origen garantizan poblaciones finales no negativas. Se mantiene el presupuesto de 20 con la escala entera del modelo, incluido el recargo por destinos vacíos, y el máximo de 18 movimientos ponderados por distancia.

Para cada referencia k se exige que pol sea al menos la suma de distancias a su valor, ponderadas por la población final, menos **20 × (1 − y[k])**. El Big-M es 20 × (1 − 0) = 20. Al escoger una referencia entera, la expresión correspondiente queda activa. La mejor referencia global minimiza las desviaciones absolutas y puede elegirse en una mediana.

**Presupuesto y tolerancia.** R5 escala costos y presupuesto por 1000, redondea los costos hacia arriba y el tope hacia abajo con la corrección de ruido de Proyecto.mzn. Si el tope multiplicado por n o algún coeficiente escalado supera 2 147 483 646, se usa la desigualdad real. En 2.4 el tope escalado es 400 000 y los datos son enteros. La relajación anterior redondeaba al entero más próximo y aquí daba exactamente la misma matriz de restricciones. Se repitió la búsqueda y coincidieron los 51 registros.

El verificador de T4.1 compara el costo original con ct mediante fracciones. En los casos 13 y 14 rechazó el costo 1.5 con topes 1.4999999 y 1.499999999. Con más de tres decimales la rama entera puede ser más restrictiva. En una prueba de dos personas con una por origen, costo base 1.0004 y tope 1.5006, el traslado cuesta exactamente 1.5006. El verificador lo acepta y R5 entera lo excluye porque compara 3003 con 3000.

En cada nodo, linprog con el método HiGHS permite valores continuos para los traslados y los indicadores. Su mínimo es una cota inferior porque toda solución entera del nodo sigue siendo admisible. El incumbente es el mejor objetivo entero conocido y proporciona una cota superior global. Se usa una tolerancia de 10⁻⁷ para comparar cotas y detectar integridad.

### Recorrido en profundidad

- **Raíz 1.** La cota es 0. Los indicadores fraccionarios pueden relajar varias desigualdades simultáneamente. El traslado más alejado de un entero es x[1,4] = 0.1. Los hijos 2 y 43 cubren todos los valores enteros posibles al exigir, respectivamente, como máximo 0 o al menos 1. Se agota primero el subárbol de 2.
- **Nodos 2 a 14.** En 2 se divide y[1] = 0.25 entre 0 (nodo 3) y 1 (nodo 40). En la primera rama, el nodo 11 da el primer incumbente de 9. Las cotas de 12 y 13 lo superan y la de 14 lo iguala. Ninguna de esas ramas puede mejorarlo.
- **Nodos 15 a 39.** El nodo 17 reduce el incumbente a 6.25 y el 30 a 2.25. Son valores del MIP para la referencia elegida en cada rama. Una referencia fijada puede diferir de la mediana de esa distribución. Los nodos 36 y 38 son infactibles incluso con variables continuas. En 38, mover al menos siete personas de 1 a 2 costaría como mínimo 7 × 3.2 = 22.4.
- **Nodos 40 a 42.** Con y[1] = 1, la cota sube a 0.416667. El LP propone x[4,1] = 2.333333. Al imponer como máximo 2, el nodo 41 obtiene una solución entera de **0.5**. Con al menos 3, la cota de 42 es 0.583333, suficiente para podar.
- **Nodos 43 a 51.** La otra rama de la raíz todavía tiene cota 0. Se descarta 49 por infactibilidad y se podan 47, 48, 50 y 51 con cotas 1.5, 6.5, 2.25 y 3.0625. Al vaciarse la pila, las 25 bifurcaciones dejan 26 hojas cerradas por 4 mejoras, 19 podas por cota y 3 infactibilidades. Queda probado el mínimo de 0.5.

### Verificación independiente

La matriz del nodo 41 mueve cuatro personas de 2 a 1, dos de 4 a 1 y dos de 4 a 2. El verificador de T4.1 recibió la matriz del resumen final y el archivo `DatosProyecto/ejemplo_2_4.mpl`. Confirmó costo **19.2**, **14 movimientos**, distribución **[18, 2, 0, 0, 0]**, mediana **0** y polarización **0.5**. Ambos topes se cumplen.

<!-- anexo -->

# Anexo B. Árbol didáctico y registro

## B.1 Árbol completo

La búsqueda en profundidad con SciPy 1.18.1 resuelve cada relajación con HiGHS. Se fijan la diagonal y las filas 3 y 5 en cero. Quedan 12 traslados, cinco indicadores y la polarización continua. Se usa M = 20 y una tolerancia de 10⁻⁷ para integridad y cotas.

![Los 51 nodos de la búsqueda. Cada recuadro indica la cota, la decisión de entrada y el paso siguiente.](figuras/arbol_bnb.png)

### Registro de los nodos

La última columna muestra el incumbente después de procesar el nodo. Un guion indica ausencia de cota factible o de incumbente. Cada bifurcación queda resuelta al cerrar sus dos subárboles.

| Nodo | Padre | Entrada | Cota LP | Variable fraccionaria o cierre | Incumbente |
|---:|---:|---|---:|---|---:|
| 1 | — | raíz | 0 | x[1,4] = 0.1 | — |
| 2 | 1 | x[1,4] ≤ 0 | 0 | y[1] = 0.25 | — |
| 3 | 2 | y[1] ≤ 0 | 0 | y[5] = 0.225 | — |
| 4 | 3 | y[5] ≤ 0 | 0 | x[1,2] = 6.25 | — |
| 5 | 4 | x[1,2] ≤ 6 | 0 | x[1,2] = 3.25 | — |
| 6 | 5 | x[1,2] ≤ 3 | 0 | y[2] = 0.8875 | — |
| 7 | 6 | y[2] ≤ 0 | 0 | y[3] = 0.65 | — |
| 8 | 7 | y[3] ≤ 0 | 8.9375 | x[1,2] = 0.25 | — |
| 9 | 8 | x[1,2] ≤ 0 | 8.945946 | x[1,3] = 0.10810811 | — |
| 10 | 9 | x[1,3] ≤ 0 | 8.971831 | x[1,5] = 0.056338028 | — |
| 11 | 10 | x[1,5] ≤ 0 | 9 | incumbente | 9 |
| 12 | 10 | x[1,5] ≥ 1 | 9.895833 | cota | 9 |
| 13 | 9 | x[1,3] ≥ 1 | 9.1875 | cota | 9 |
| 14 | 8 | x[1,2] ≥ 1 | 9 | cota | 9 |
| 15 | 7 | y[3] ≥ 1 | 6.141892 | x[1,3] = 0.21621622 | 9 |
| 16 | 15 | x[1,3] ≤ 0 | 6.163043 | x[2,3] = 0.34782609 | 9 |
| 17 | 16 | x[2,3] ≤ 0 | 6.25 | incumbente | 6.25 |
| 18 | 16 | x[2,3] ≥ 1 | 6.234375 | x[1,2] = 2.0625 | 6.25 |
| 19 | 18 | x[1,2] ≤ 2 | 6.23913 | x[2,3] = 1.0434783 | 6.25 |
| 20 | 19 | x[2,3] ≤ 1 | 6.25 | cota | 6.25 |
| 21 | 19 | x[2,3] ≥ 2 | 6.34375 | cota | 6.25 |
| 22 | 18 | x[1,2] ≥ 3 | 6.340909 | cota | 6.25 |
| 23 | 15 | x[1,3] ≥ 1 | 6.203125 | x[1,2] = 1.1875 | 6.25 |
| 24 | 23 | x[1,2] ≤ 1 | 6.209459 | x[1,3] = 1.0810811 | 6.25 |
| 25 | 24 | x[1,3] ≤ 1 | 6.217391 | x[2,3] = 0.13043478 | 6.25 |
| 26 | 25 | x[2,3] ≤ 0 | 6.25 | cota | 6.25 |
| 27 | 25 | x[2,3] ≥ 1 | 6.340909 | cota | 6.25 |
| 28 | 24 | x[1,3] ≥ 2 | 6.409091 | cota | 6.25 |
| 29 | 23 | x[1,2] ≥ 2 | 6.295455 | cota | 6.25 |
| 30 | 6 | y[2] ≥ 1 | 2.25 | incumbente | 2.25 |
| 31 | 5 | x[1,2] ≥ 4 | 0 | y[2] = 0.5 | 2.25 |
| 32 | 31 | y[2] ≤ 0 | 0 | x[2,3] = 1.5652174 | 2.25 |
| 33 | 32 | x[2,3] ≤ 1 | 0 | y[3] = 0.69090909 | 2.25 |
| 34 | 33 | y[3] ≤ 0 | 9.25 | cota | 2.25 |
| 35 | 33 | y[3] ≥ 1 | 6.181818 | cota | 2.25 |
| 36 | 32 | x[2,3] ≥ 2 | — | infactible | 2.25 |
| 37 | 31 | y[2] ≥ 1 | 2.5 | cota | 2.25 |
| 38 | 4 | x[1,2] ≥ 7 | — | infactible | 2.25 |
| 39 | 3 | y[5] ≥ 1 | 13.9375 | cota | 2.25 |
| 40 | 2 | y[1] ≥ 1 | 0.4166667 | x[4,1] = 2.3333333 | 2.25 |
| 41 | 40 | x[4,1] ≤ 2 | 0.5 | incumbente | 0.5 |
| 42 | 40 | x[4,1] ≥ 3 | 0.5833333 | cota | 0.5 |
| 43 | 1 | x[1,4] ≥ 1 | 0 | y[2] = 0.7375 | 0.5 |
| 44 | 43 | y[2] ≤ 0 | 0 | y[1] = 0.7625 | 0.5 |
| 45 | 44 | y[1] ≤ 0 | 0 | x[1,4] = 2.5 | 0.5 |
| 46 | 45 | x[1,4] ≤ 2 | 0 | y[3] = 0.475 | 0.5 |
| 47 | 46 | y[3] ≤ 0 | 1.5 | cota | 0.5 |
| 48 | 46 | y[3] ≥ 1 | 6.5 | cota | 0.5 |
| 49 | 45 | x[1,4] ≥ 3 | — | infactible | 0.5 |
| 50 | 44 | y[1] ≥ 1 | 2.25 | cota | 0.5 |
| 51 | 43 | y[2] ≥ 1 | 3.0625 | cota | 0.5 |