# 5. Pruebas

*Sección escrita por el Integrante 3 (Sebastián Marulanda).*

## 5.1 Qué se probó

Probamos el modelo con 37 instancias en total.

- **Las 31 instancias del profesor** (MinPol1 a MinPol30 y Prueba31), tomadas de la batería compartida en el campus. Para 30 de ellas el profesor dio el valor de la polarización esperada. Para Prueba31 no.
- **El ejemplo de la sección 2.4 del enunciado**, que sabemos que tiene polarización óptima 0.5.
- **Nuestras 5 instancias propias** (inst1 a inst5), que hicimos para retar a otros grupos. Se describen en la sección 5.3.

Las instancias van desde 5 personas y 3 opiniones hasta 2500 personas y 45 opiniones.

## 5.2 Cómo se probó

Cada instancia se resolvió con tres solvers distintos que trae MiniZinc.

- **HiGHS** y **COIN-BC** son solvers de programación entera. Resuelven el problema con Branch and Bound, apoyándose en la versión "relajada" del problema (la misma pero dejando que las variables tomen valores con decimales) para saber qué ramas del árbol no vale la pena revisar.
- **Gecode** es un solver de otro tipo, de programación por restricciones. No usa esa versión relajada, sino que va probando valores para las variables y descartando los que no cumplen las restricciones.

A cada solver le dimos un límite de 60 segundos por instancia. Si en ese tiempo no terminaba, nos quedamos con la mejor solución que había encontrado hasta ese momento.

Las pruebas se hicieron con MiniZinc 2.11 en Windows, en un portátil con procesador Intel Core Ultra 5 125H y 24 GB de memoria RAM.

Para cada corrida guardamos la polarización obtenida, el costo, el número de movimientos, el tiempo, el número de nodos que exploró el solver y si llegó a probar que la solución era la óptima. Luego comparamos la polarización con el valor esperado. Si la diferencia era de 0.002 o menos, la contamos como igual, porque la tabla del profesor está redondeada a tres decimales.

## 5.3 Nuestras 5 instancias

Cada una busca poner a prueba al modelo por una razón distinta.

| Instancia | n | m | Polarización óptima | Por qué es retadora |
|---|---|---|---|---|
| inst1 | 2500 | 45 | 476.384 | Es la más grande. Tiene muchas personas y 45 × 45 posibles movimientos entre opiniones. |
| inst2 | 400 | 12 | 109.914 | El presupuesto y el máximo de movimientos son muy pequeños. Solo se puede mover a unos pocos y hay que escoger muy bien a quién. |
| inst3 | 600 | 15 | 214.714 | Toda la gente está en los dos extremos y las opiniones del medio están vacías, con un costo extra alto para llegar a ellas. |
| inst4 | 250 | 10 | 12.45 | Los valores de las opiniones están desordenados y algunos se repiten. Un modelo que suponga que la opinión 1 es la de menor valor se equivoca. |
| inst5 | 180 | 9 | 37.5 | Todo es simétrico, así que hay varias soluciones distintas con la misma polarización. |

El valor óptimo de las cinco se comprobó con HiGHS y con COIN-BC, que llegaron al mismo número y probaron que era el óptimo.

## 5.4 Resultados

La siguiente tabla muestra, para cada instancia, la polarización que obtuvo cada solver y cuánto se demoró. HiGHS y COIN-BC dieron siempre la misma polarización, por eso van en una sola columna. El asterisco (*) en Gecode indica que llegó al límite de 60 segundos sin terminar, y el valor es la mejor solución que alcanzó a encontrar.

| Instancia | n | m | Valor esperado | Polarización HiGHS y COIN-BC | Tiempo HiGHS (s) | Tiempo COIN-BC (s) | Polarización Gecode | Tiempo Gecode (s) |
|---|---|---|---|---|---|---|---|---|
| MinPol1 | 5 | 5 | 0.09 | 0.09 | 0.24 | 0.21 | 0.09 | 0.21 |
| MinPol2 | 5 | 5 | 0 | 0 | 0.20 | 0.20 | 0 | 0.18 |
| MinPol3 | 5 | 10 | 0 | 0 | 0.29 | 0.26 | 0 | 0.28 |
| MinPol4 | 10 | 5 | 0 | 0 | 0.28 | 0.27 | 0 | 0.26 |
| MinPol5 | 10 | 5 | 0.482 | 0.482 | 0.32 | 0.28 | 0.482 | 0.26 |
| MinPol6 | 20 | 5 | 0.003 | 0.003 | 0.33 | 0.28 | 0.003 | 0.28 |
| MinPol7 | 35 | 5 | 3.085 | 3.085 | 0.32 | 0.30 | 3.085 | 0.29 |
| MinPol8 | 35 | 5 | 4.323 | 4.323 | 0.25 | 0.27 | 4.323 | 0.27 |
| MinPol9 | 50 | 5 | 5.373 | 5.373 | 0.33 | 0.30 | 5.373 | 0.28 |
| MinPol10 | 50 | 5 | 9.686 | 9.687 | 0.23 | 0.19 | 9.687 | 0.21 |
| MinPol11 | 50 | 10 | 10.349 | 10.349 | 0.56 | 0.41 | 11.331 * | 60.07 |
| MinPol12 | 50 | 10 | 3.721 | 3.721 | 0.62 | 0.43 | 3.721 * | 60.07 |
| MinPol13 | 75 | 10 | 12.417 | 12.417 | 1.14 | 0.43 | 14.948 * | 60.08 |
| MinPol14 | 75 | 10 | 6.549 | 6.55 | 0.56 | 0.34 | 9.162 * | 60.06 |
| MinPol15 | 100 | 5 | 10.313 | 10.313 | 0.24 | 0.25 | 10.313 | 47.48 |
| MinPol16 | 100 | 5 | 18.786 | 18.786 | 0.31 | 0.30 | 18.786 | 0.27 |
| MinPol17 | 100 | 10 | 14.171 | 14.172 | 0.46 | 0.54 | 14.172 | 6.27 |
| MinPol18 | 100 | 10 | 17.897 | 17.898 | 0.62 | 0.42 | 17.898 | 25.19 |
| MinPol19 | 100 | 20 | 19.603 | 19.603 | 0.50 | 0.48 | 20.51 * | 60.12 |
| MinPol20 | 100 | 20 | 23.566 | 23.567 | 0.31 | 0.51 | 23.567 | 0.25 |
| MinPol21 | 120 | 3 | 24.175 | 24.176 | 0.22 | 0.19 | 24.176 | 0.21 |
| MinPol22 | 150 | 3 | 31.135 | 31.135 | 0.24 | 0.18 | 31.135 | 0.23 |
| MinPol23 | 150 | 3 | 3.822 | 3.822 | 0.22 | 0.22 | 3.822 | 0.20 |
| MinPol24 | 200 | 3 | 29.902 | 29.902 | 0.23 | 0.23 | 29.902 | 0.21 |
| MinPol25 | 180 | 3 | 24.775 | 24.775 | 0.22 | 0.25 | 24.775 | 0.38 |
| MinPol26 | 100 | 5 | 30.748 | 30.748 | 0.40 | 0.33 | 30.748 | 0.24 |
| MinPol27 | 100 | 5 | 25.021 | 25.021 | 0.25 | 0.31 | 25.021 | 0.25 |
| MinPol28 | 100 | 5 | 14.683 | 10.468 | 0.32 | 0.29 | 10.468 | 2.17 |
| MinPol29 | 100 | 5 | 29.999 | 22.5 | 0.31 | 0.23 | 22.5 * | 60.08 |
| MinPol30 | 100 | 5 | 0 | 0 | 0.29 | 0.29 | 0 | 0.41 |
| Prueba31 | 1000 | 20 | no dado | 104.379 | 0.81 | 3.30 | 199.543 * | 60.08 |
| inst1 | 2500 | 45 | 476.384 | 476.384 | 3.33 | 9.05 | 643.072 * | 60.24 |
| inst2 | 400 | 12 | 109.914 | 109.914 | 0.40 | 0.35 | 111.37 * | 60.08 |
| inst3 | 600 | 15 | 214.714 | 214.714 | 0.45 | 0.41 | 272.213 * | 60.07 |
| inst4 | 250 | 10 | 12.45 | 12.45 | 0.70 | 0.31 | 23.85 * | 60.06 |
| inst5 | 180 | 9 | 37.5 | 37.5 | 0.45 | 0.44 | 37.5 * | 60.06 |
| ejemplo_2_4 | 20 | 5 | 0.5 | 0.5 | 0.29 | 0.21 | 0.5 | 0.21 |

Resumen por solver.

| Solver | Óptimos probados | Coincide con lo esperado | Mejor que lo esperado | No terminó a tiempo | Tiempo promedio (s) | Desviación estándar (s) | Tiempo máximo (s) |
|---|---|---|---|---|---|---|---|
| HiGHS | 37 de 37 (100 %) | 34 | 2 | 0 | 0.47 | 0.52 | 3.33 |
| COIN-BC | 37 de 37 (100 %) | 34 | 2 | 0 | 0.63 | 1.49 | 9.05 |
| Gecode | 25 de 37 (68 %) | 26 | 2 | 12 | 21.83 | 27.82 | 60.24 |

En las columnas de comparación no cuenta Prueba31, porque no tiene valor esperado. En ningún caso un solver probó como óptima una solución peor que la esperada.

# 6. Análisis de resultados

## 6.1 El modelo da la respuesta correcta

HiGHS y COIN-BC resolvieron las 37 instancias y probaron que la solución era la óptima. En 34 de las 36 instancias que tienen valor esperado, el resultado es igual al de la tabla del profesor o al del enunciado. Las diferencias de una milésima (por ejemplo 9.686 contra 9.687) son solo por redondeo.

Que tres solvers que funcionan de forma muy distinta lleguen al mismo número cuando sí alcanzan a terminar nos da bastante confianza en que el modelo está bien escrito.

## 6.2 MinPol28 y MinPol29, donde encontramos algo mejor

En estas dos instancias nuestro modelo encontró una polarización **más baja** que la de la tabla del profesor.

- En **MinPol28** obtuvimos 10.468 en vez de 14.683, con un costo de 35.42 (el límite es 40.44) y 31 movimientos (el límite es 31).
- En **MinPol29** obtuvimos 22.5 en vez de 29.999, con un costo de 59.04 (el límite es 60.02) y 30 movimientos (el límite es 30).

Revisamos estas soluciones por fuera del modelo, con un programa aparte que solo toma la solución y verifica que cumpla todas las reglas del problema. Las dos las cumplen. Además, los tres solvers llegaron al mismo valor.

En MinPol29 hay una razón extra para pensar que el valor de la tabla no es el óptimo. Ahí todos los valores de las opiniones son múltiplos de 0.25 y las personas se cuentan en números enteros, así que cualquier polarización posible también es múltiplo de 0.25. Un valor como 29.999 no se puede obtener. Si no se mueve a nadie, la polarización da 30, así que lo más probable es que el solver del profesor se haya detenido antes de llegar al óptimo.

## 6.3 Varias soluciones con la misma polarización

En algunas instancias los solvers dieron la misma polarización pero con costos diferentes. Por ejemplo, en MinPol30 los tres llegan a polarización 0, pero HiGHS gasta 837.35, COIN-BC 255.83 y Gecode 184.58. En inst5 pasa lo mismo, con 70 y 130.

Esto no es un error. El problema solo pide que la polarización sea la menor posible y que el costo no pase del límite. Entre varias soluciones igual de buenas, cada solver devuelve la primera que encuentra. Si al cliente le interesara además gastar lo menos posible, habría que agregarlo como un segundo objetivo.

## 6.4 Tiempo de solución

![Tiempo de solución por instancia y solver](figuras/tiempo_por_instancia.png)

Esta gráfica muestra el tiempo de cada solver en cada instancia. El eje del tiempo está en escala logarítmica, es decir que cada marca vale diez veces la anterior. Así se pueden ver en la misma gráfica tiempos de 0.2 segundos y de 60 segundos.

Lo que más se nota es la diferencia entre los solvers. HiGHS y COIN-BC resuelven casi todo en menos de un segundo, mientras que Gecode llega al límite de 60 segundos en 12 instancias. Gecode es tan rápido como los otros en las instancias con 3 opiniones, pero desde 5 opiniones su tiempo varía mucho de una instancia a otra. MinPol15 y MinPol29, con solo 5 opiniones, ya le tomaron 47 y 60 segundos.

![Tiempo vs número de opiniones](figuras/tiempo_vs_m.png)

![Tiempo vs número de personas](figuras/tiempo_vs_n.png)

En estas dos gráficas cada punto es una corrida. La primera pone el tiempo contra el número de opiniones (m) y la segunda contra el número de personas (n).

Hay que leerlas con cuidado, porque las instancias no cambian una sola cosa a la vez. Una instancia con muchas opiniones también puede tener muchas personas. Aun así se ve una tendencia clara. Con m de 10 o más Gecode se queda sin tiempo en la mayoría de las instancias (hay excepciones, como MinPol20, que resolvió en 0.25 segundos), mientras que HiGHS y COIN-BC solo pasan de un segundo en las dos instancias más grandes, Prueba31 (1000 personas, 20 opiniones) e inst1 (2500 personas, 45 opiniones). Incluso en inst1, HiGHS terminó en 3.3 segundos y COIN-BC en 9.1.

El tiempo depende más del número de opiniones que del número de personas. Esto tiene sentido, porque el número de variables del modelo crece con m × m (una por cada par de opiniones), mientras que n solo cambia qué tan grandes pueden ser los valores.

## 6.5 Nodos explorados

![Nodos explorados vs tamaño de la instancia](figuras/nodos_vs_tamano.png)

Un nodo es cada punto del árbol de búsqueda donde el solver se detiene a tomar una decisión. Mientras menos nodos necesite, mejor está descartando caminos que no llevan a nada.

La diferencia aquí es enorme. HiGHS y COIN-BC casi siempre usan menos de 100 nodos, y muchas veces solo 0 o 1, es decir que resuelven el problema prácticamente sin ramificar. Gecode, en cambio, llega a explorar entre 1 y 14 millones de nodos en las instancias difíciles.

Esto explica por qué los solvers de programación entera le ganan a Gecode en este problema. La versión relajada del problema les da muy rápido una buena estimación de qué tan baja puede llegar a ser la polarización, y con eso pueden descartar ramas enteras del árbol sin revisarlas. Ese es justamente el mecanismo de Branch and Bound. Gecode no tiene esa estimación, así que tiene que revisar muchas más combinaciones.

Un caso que lo muestra bien es inst1. En 60 segundos Gecode solo encontró la solución de no mover a nadie (polarización 643.07), mientras que HiGHS encontró y probó el óptimo, 476.38, en 3.3 segundos y con 332 nodos.

## 6.6 Efecto del presupuesto y del máximo de movimientos

Para ver cómo cambia la respuesta cuando cambian los límites, tomamos la instancia MinPol15 (100 personas, 5 opiniones) y la resolvimos varias veces, cambiando un límite a la vez y dejando todo lo demás igual. Las 26 corridas terminaron con óptimo probado.

![Polarización óptima vs presupuesto](figuras/sensibilidad_ct.png)

**Cambiando el presupuesto (ct)**, con el máximo de movimientos fijo en 35. Sin presupuesto no se puede mover a nadie y la polarización es 19.76. Al subir el presupuesto la polarización baja rápido, hasta 10.33 cuando el presupuesto llega a unos 26. De ahí en adelante casi no cambia, y con el doble del presupuesto original (104.84) apenas llega a 10.29. Lo que pasa es que a partir de ese punto el límite que frena la solución ya no es el dinero sino los movimientos, porque todas las soluciones usan los 35 permitidos.

![Polarización óptima vs máximo de movimientos](figuras/sensibilidad_maxmovs.png)

**Cambiando el máximo de movimientos (MaxMovs)**, con el presupuesto fijo en 52.42. La polarización baja de 19.76 a 8.13 y se queda ahí desde unos 47 movimientos. Por más que se permitan más movimientos, la solución usa solo 46, porque ya se acabó el presupuesto.

La conclusión es que siempre hay un punto a partir del cual gastar más, o permitir más movimientos, ya no ayuda, porque el otro límite es el que manda. Para quien tome la decisión esto es útil, porque le dice cuál de los dos recursos vale la pena aumentar.

## 6.7 Resumen

- El modelo dio la respuesta correcta en todas las instancias con valor conocido, y en dos de ellas encontró una mejor que la de referencia.
- Con HiGHS el modelo resolvió todas las instancias en menos de 3.4 segundos, incluida una de 2500 personas y 45 opiniones. Por eso es el solver que usa por defecto la interfaz.
- Gecode no es una buena opción para este problema. Se quedó sin tiempo en 12 de 37 instancias porque no aprovecha la versión relajada del problema para descartar caminos.
- Lo que más hace crecer la dificultad es el número de opiniones, más que el número de personas.
- Subir el presupuesto o los movimientos solo ayuda hasta cierto punto, después el otro límite es el que manda.
