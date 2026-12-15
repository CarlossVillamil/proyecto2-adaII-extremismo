# 1. Modelo de minimización

El programa lineal entero mixto elige cuántas personas cambian de opinión para minimizar la suma de las distancias a la mediana final. El presupuesto limita el costo de los cambios y el número de movimientos limita el recorrido entre posiciones.

## 1.1 Conjuntos y parámetros

La población se distribuye entre opiniones con valores en el intervalo [0, 1]. Los índices fijan el orden de las posiciones. Los valores de opinión pueden estar desordenados o repetidos.

| Símbolo | Dominio | Significado |
|---|---|---|
| $n$ | $\mathbb{N}_{>0}$ | número total de personas |
| $m$ | $\mathbb{N}_{>0}$ | número de opiniones posibles |
| $O = \{1,\dots,m\}$ | | conjunto de opiniones |
| $p_i$ | $\{0,\dots,n\}$, con $\sum_i p_i = n$ | personas con opinión inicial $i \in O$ |
| $v_i$ | $[0,1]$ | valor de la opinión $i$ |
| $c_{i,j}$ | $\mathbb{R}_{\ge 0}$, con $c_{i,i} = 0$ | costo de mover una persona de la opinión $i$ a la $j$ |
| $ce_j$ | $\mathbb{R}_{\ge 0}$ | costo extra por persona que llega a $j$ si $j$ estaba inicialmente vacía ($p_j = 0$) |
| $ct$ | $\mathbb{R}_{\ge 0}$ | costo total máximo permitido |
| $maxM$ | $\mathbb{Z}_{\ge 0}$ | número máximo de movimientos |

El costo unitario depende de la población inicial. El recargo se aplica a cada persona que llega a una opinión inicialmente vacía.

$$cu_{i,j} = c_{i,j}\left(1 + \frac{p_i}{n}\right) + \begin{cases} ce_j & \text{si } p_j = 0\\ 0 & \text{si } p_j > 0\end{cases}$$

La distancia entre dos opiniones es $d_{i,k} = |v_i - v_k|$. La constante de linealización es $M = n\,(\max_i v_i - \min_i v_i)$.

Como la distribución inicial es conocida, todos los costos unitarios son constantes.

## 1.2 Variables

| Variable | Dominio | Significado |
|---|---|---|
| $x_{i,j}$ | $\{0,\dots,n\}$, $i,j \in O$ | personas que pasan de la opinión $i$ a la $j$ (**decisión**, es la salida que pide el enunciado) |
| $pf_j$ | $\{0,\dots,n\}$, $j \in O$ | personas con opinión $j$ al final (auxiliar) |
| $y_k$ | $\{0,1\}$, $k \in O$ | vale 1 si la opinión $k$ se toma como referencia de la distribución final (auxiliar) |
| $pol$ | $[0, M]$ | polarización de la distribución final (objetivo) |


<!-- página -->

## 1.3 Restricciones y objetivo

Los índices $i$, $j$ y $k$ recorren $O$. Cada persona puede cambiar de opinión una sola vez. Las personas que permanecen en su posición se cuentan en la distribución final y se omiten de la matriz de traslados.

**R1 y R2. Origen de los traslados.** La diagonal es cero y de cada origen salen, a lo sumo, las personas asignadas inicialmente.

$$x_{i,i}=0,\qquad \sum_{j\in O}x_{i,j}\le p_i\qquad \forall i\in O.$$

**R3 y R4. Conservación de la población.** A cada grupo se le restan las salidas y se le suman las llegadas. Al sumar estos balances, cada traslado aparece con ambos signos. El total queda explícito en R4.

$$pf_j=p_j-\sum_{k\in O}x_{j,k}+\sum_{i\in O}x_{i,j}\qquad\forall j\in O.$$

$$\sum_{j\in O}pf_j=n.$$

**R5. Presupuesto.** El costo conjunto de los traslados debe caber en el presupuesto.

$$\sum_{i,j\in O} cu_{i,j}\,x_{i,j}\le ct.$$

Con hasta tres decimales, la versión entera de R5 conserva la desigualdad original. **Con más de tres decimales**, redondear los costos hacia arriba y el presupuesto hacia abajo puede excluir planes válidos. Si la escala excede el rango de 32 bits, el modelo usa la desigualdad real. El anexo A detalla ambas variantes.

**R6. Movimientos.** Cada traslado consume tantos pasos como posiciones separan el origen del destino, independientemente de sus valores.

$$\sum_{i,j\in O}|j-i|\,x_{i,j}\le maxM.$$

**R7 y R8. Referencia y polarización.** Se escoge exactamente una referencia y se activa la desigualdad correspondiente.

$$\sum_{k\in O} y_k=1.$$

$$pol\ge\sum_{i\in O}d_{i,k}\,pf_i-M(1-y_k)\qquad\forall k\in O.$$

**Objetivo.** Se minimiza la suma de desviaciones respecto a la referencia elegida.

$$\min\quad pol.$$

<!-- página -->

## 1.4 Por qué basta elegir una opinión de referencia

Para una distribución final fija, sea $f(t)$ la suma de distancias a un valor real $t$. Si $w_1\le\dots\le w_n$ son los valores de las personas ordenados con sus repeticiones, entonces

$$f(t)=\sum_i pf_i\,|v_i-t|=\sum_{r=1}^{n}|w_r-t|.$$

Emparejemos el menor valor con el mayor, el segundo con el penúltimo y así sucesivamente. Para cada par $a\le b$ se cumple

$$|a-t|+|b-t|\ge b-a,$$

con igualdad exactamente cuando $a\le t\le b$. Los intervalos de los pares están anidados. Cualquier punto del intervalo más pequeño minimiza a la vez la contribución de cada par.

**Población par.** El intervalo interior es $[w_{n/2},w_{n/2+1}]$. La mediana que se muestra al usuario es el promedio de sus extremos. Elegir cualquiera de los dos extremos produce exactamente la misma suma.

**Población impar.** Queda sin pareja el valor central $w_{(n+1)/2}$. Este pertenece a todos los intervalos y anula el término restante. Por tanto, también minimiza la suma total.

En ambos casos hay al menos una opinión observada cuyo valor alcanza el mínimo, incluso cuando los valores se repiten o los índices están desordenados. En consecuencia,

$$Pol(pf,v)=\min_{t\in\mathbb{R}}f(t)=\min_{k\in O}\sum_{i\in O}pf_i\,d_{i,k}.$$

## 1.5 Linealización y tamaño

Para cada referencia $k$, la suma $D_k=\sum_i pf_i\,d_{i,k}$ es lineal porque las distancias son constantes. Si $y_k=1$, R8 exige $pol\ge D_k$. Si $y_k=0$, basta que $pol\ge D_k-M$. Cada distancia es como máximo el rango de los valores y hay $n$ personas, de modo que $D_k\le M$. La segunda desigualdad se cumple para cualquier polarización no negativa.

Así, para cada distribución, R7 y R8 permiten escoger el menor $D_k$. Al minimizar también sobre los traslados se obtiene la menor polarización factible.

El modelo tiene $m^2+2m+1$ variables y $4m+4$ restricciones antes de simplificar. Hay $m^2$ traslados, $m$ poblaciones finales, $m$ indicadores y una variable continua. Con cinco opiniones se obtienen 36 variables y 24 restricciones. Cambiar $n$ modifica los dominios y los coeficientes, mientras que el número de traslados crece cuadráticamente con $m$.

## 1.6 Bondades y falencias del modelo

### Bondades

- **Es exacto.** La función objetivo es la polarización del enunciado, no una aproximación. La sección 1.4 demuestra que el menor $D_k$ coincide con la suma de distancias a la mediana. Cuando el solver termina, el valor que entrega es el óptimo: HiGHS y COIN-BC probaron el óptimo en las 37 instancias de la batería.
- **Es genérico.** Sirve para $n$ par o impar, valores de opinión desordenados o repetidos, opiniones vacías y una sola opinión. Ninguno de esos casos requiere ordenar personas dentro del modelo. Los 18 casos de borde de `pruebas/casos_borde/` lo comprueban con los tres solvers.
- **Su tamaño depende de $m$ y no de $n$.** Tiene $m^2+2m+1$ variables y $4m+4$ restricciones. Con HiGHS, la instancia más grande (inst1, con 2500 personas y 45 opiniones) se resolvió en 3.3 s.
- **Es lineal, así que Branch and Bound puede podar.** La relajación lineal da una cota inferior de la polarización en cada nodo. Por eso HiGHS y COIN-BC usan menos de 100 nodos en casi todas las instancias.
- **El presupuesto no se viola por redondeo.** R5 se escribe con coeficientes enteros. Así, el solver no puede aceptar por tolerancia numérica un plan que cueste un poco más que $ct$ (casos de borde 12 a 17).
- **Encontró soluciones mejores que la referencia.** En MinPol28 y MinPol29 obtuvo polarizaciones menores que las de la tabla del profesor. Las dos soluciones se verificaron por fuera del modelo.

### Falencias

- **Depende de un solver de programación entera.** Gecode no usa la relajación lineal y explora millones de nodos. Con 60 s no terminó en 12 de las 37 instancias. En inst1 no pasó de la solución de no mover a nadie.
- **La cota big-M es débil.** $M=n(\max v-\min v)$ es válida para toda $k$, pero cuando $y$ toma valores fraccionarios la relajación permite cotas muy bajas. En el ejemplo 2.4 la cota de la raíz es 0, de modo que el trabajo recae en ramificar. Se probó una cota distinta para cada $k$, $n\max_i|v_i-v_k|$: dio los mismos óptimos, pero el tiempo mejoró en unas instancias y empeoró en otras.
- **No desempata entre soluciones igual de buenas.** El modelo solo minimiza la polarización. Si varios planes la alcanzan, el solver entrega cualquiera, sin preferir el más barato. Por ejemplo, en MinPol30 los tres solvers llegan a polarización 0 con costos de 837.35, 255.83 y 184.58. Para preferir el más barato habría que resolver una segunda vez, fijando la polarización óptima y minimizando el costo.
- **La forma entera de R5 tiene límites.** Es exacta con datos de hasta tres decimales. Con más decimales, el redondeo conservador puede excluir planes válidos. Si los números escalados no caben en 32 bits, el modelo vuelve a la desigualdad real y reaparece la tolerancia de $10^{-7}$. Esa tolerancia solo afecta planes que superan $ct$ por menos de esa cantidad.
- **Cada persona se mueve a lo sumo una vez y directamente.** No se modelan cadenas de cambios ($i\to j\to k$). Los costos usan la distribución inicial, como indica el enunciado.
- **Crece con $m^2$.** Las pruebas llegan hasta $m=45$, con 2025 variables de traslado. No se probaron instancias con cientos de opiniones.
