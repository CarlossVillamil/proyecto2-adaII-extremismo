# 1. El modelo

*Sección escrita por el Integrante 1 (Carlos Manuel Villamil Grisales). Implementación: `Proyecto.mzn`.*

El modelo es un **programa lineal entero mixto (MIP)**. Las variables de decisión son enteras: cuántas personas pasan de cada opinión a cada otra. La función objetivo, que es la polarización con la mediana, se escribe de forma lineal gracias a una propiedad de la mediana (sección 1.4). Por eso solvers como HiGHS y COIN-BC lo resuelven con **Branch and Bound**.

## 1.1 Conjuntos y parámetros

Se usa la notación de la sección 2.3 del enunciado.

| Símbolo | Dominio | Significado |
|---|---|---|
| $n$ | $\mathbb{N}$ | número total de personas |
| $m$ | $\mathbb{N}$ | número de opiniones posibles |
| $O = \{1,\dots,m\}$ | | conjunto de opiniones |
| $p_i$ | $\{0,\dots,n\}$, con $\sum_i p_i = n$ | personas con opinión inicial $i \in O$ |
| $v_i$ | $[0,1]$ | valor de la opinión $i$ |
| $c_{i,j}$ | $\mathbb{R}^+$, con $c_{i,i} = 0$ | costo de mover una persona de la opinión $i$ a la $j$ |
| $ce_j$ | $\mathbb{R}^+$ | costo extra por persona que llega a $j$ si $j$ estaba inicialmente vacía ($p_j = 0$) |
| $ct$ | $\mathbb{R}^+$ | costo total máximo permitido |
| $maxM$ | $\mathbb{N}$ | número máximo de movimientos |

**Parámetros derivados.** Son constantes que se calculan a partir de los datos antes de resolver.

- Costo unitario real de mover una persona de $i$ a $j$, según el enunciado:
$$cu_{i,j} = c_{i,j}\left(1 + \frac{p_i}{n}\right) + \begin{cases} ce_j & \text{si } p_j = 0\\ 0 & \text{si } p_j > 0\end{cases}$$
- Distancia entre los valores de dos opiniones: $d_{i,k} = |v_i - v_k|$.
- Cota para la linealización: $M = n\,(\max_i v_i - \min_i v_i)$.

Como $p$ es dato, $cu_{i,j}$ también es constante. Por eso el costo de una solución, $\sum cu_{i,j}\,x_{i,j}$, es lineal.

## 1.2 Variables

| Variable | Dominio | Significado |
|---|---|---|
| $x_{i,j}$ | $\{0,\dots,n\}$, $i,j \in O$ | personas que pasan de la opinión $i$ a la $j$ (**decisión**, es la salida que pide el enunciado) |
| $pf_j$ | $\{0,\dots,n\}$, $j \in O$ | personas con opinión $j$ al final (auxiliar) |
| $y_k$ | $\{0,1\}$, $k \in O$ | vale 1 si la opinión $k$ se toma como referencia (mediana) de la distribución final (auxiliar) |
| $pol$ | $[0, M]$ | polarización de la distribución final (objetivo) |

## 1.3 Restricciones

**(R1) Nadie se mueve a su propia opinión.**
$$x_{i,i} = 0 \qquad \forall i \in O$$

**(R2) No salen más personas de las que había.** Solo se mueven personas de la distribución inicial.
$$\sum_{j \in O} x_{i,j} \le p_i \qquad \forall i \in O$$

**(R3) Conservación.** La distribución final es la inicial, menos los que salen, más los que llegan.
$$pf_j = p_j - \sum_{k \in O} x_{j,k} + \sum_{i \in O} x_{i,j} \qquad \forall j \in O$$

**(R4) Cada persona tiene exactamente una opinión al final.**
$$\sum_{j \in O} pf_j = n$$
Esta restricción ya se deduce de (R3) y de $\sum_i p_i = n$. Se deja explícita porque el enunciado la pide.

**(R5) Presupuesto.** El costo total de los movimientos no supera $ct$.
$$\sum_{i \in O}\sum_{j \in O} cu_{i,j}\,x_{i,j} \le ct$$

**(R6) Movimientos.** Mover una persona de $i$ a $j$ cuenta como $|j - i|$ movimientos.
$$\sum_{i \in O}\sum_{j \in O} |j - i|\,x_{i,j} \le maxM$$

**(R7) Se escoge exactamente una opinión de referencia.**
$$\sum_{k \in O} y_k = 1$$

**(R8) La polarización es al menos la suma de distancias a la referencia escogida** (linealización con big-M).
$$pol \;\ge\; \sum_{i \in O} d_{i,k}\,pf_i \;-\; M\,(1 - y_k) \qquad \forall k \in O$$

## 1.4 Función objetivo y justificación

$$\min\; pol$$

El enunciado define $Pol(pf, v) = \sum_i pf_i\,|v_i - \mathrm{mediana}(pf, v)|$. Calcular la mediana dentro del modelo exigiría ordenar a las personas, y eso no es lineal. El modelo usa en cambio la siguiente propiedad.

**Proposición.** Para cualquier distribución $pf$ con $\sum_i pf_i = n \ge 1$:
$$Pol(pf, v) \;=\; \min_{k \in O}\; D_k, \qquad D_k = \sum_{i \in O} pf_i\,|v_i - v_k|.$$

**Demostración.**

Sea $f(t) = \sum_i pf_i\,|v_i - t|$ para $t \in \mathbb{R}$. Se ve como la suma de las distancias de las $n$ personas a un punto $t$.

1. *$f$ es convexa y lineal a trozos.* Es una suma, con pesos $pf_i \ge 0$, de funciones $|v_i - t|$, que son convexas. Solo cambia de pendiente en los valores $v_i$ de las opiniones que tienen gente.
2. *Pendiente.* Si $t$ no es ninguno de los $v_i$, la pendiente es
$$f'(t) = L(t) - R(t),$$
donde $L(t)$ es el número de personas con valor menor que $t$ y $R(t)$ el número con valor mayor que $t$. Al mover $t$ hacia la derecha, se acerca a $R(t)$ personas y se aleja de $L(t)$.
3. *La mediana minimiza $f$.* Se ordenan los valores de las $n$ personas como $w_1 \le \dots \le w_n$.
   - **$n$ impar.** Si $t < w_{(n+1)/2}$, hay más personas a la derecha que a la izquierda, así que $f' < 0$. Si $t > w_{(n+1)/2}$, ocurre lo contrario y $f' > 0$. El mínimo está en $t = w_{(n+1)/2}$, que es la mediana.
   - **$n$ par.** Para $t$ entre $a = w_{n/2}$ y $b = w_{n/2+1}$ hay $n/2$ personas a cada lado, así que $f' = 0$ y $f$ es constante en $[a, b]$. A la izquierda de $a$, $f' < 0$; a la derecha de $b$, $f' > 0$. Todo punto de $[a,b]$ es mínimo. En particular lo es la mediana $(a+b)/2$, y también lo son $a$ y $b$.
   
   En ambos casos $Pol(pf, v) = f(\mathrm{mediana}) = \min_t f(t)$.
4. *El mínimo se alcanza en el valor de una opinión.* En los dos casos, $f$ alcanza su mínimo en algún $w_r$, es decir, en el valor $v_k$ de una opinión $k$ con $pf_k > 0$. Además $f(v_k) \ge \min_t f(t)$ para todo $k$. Por lo tanto
$$\min_t f(t) = \min_{k \in O} f(v_k) = \min_{k \in O} D_k. \qquad\blacksquare$$

**Consecuencias para el modelo.**

- **Linealidad.** $d_{i,k} = |v_i - v_k|$ es un dato, así que cada $D_k = \sum_i d_{i,k}\,pf_i$ es una expresión lineal en las variables $pf$. El valor absoluto queda solo en los parámetros.
- **Corrección de (R7) y (R8).**
  - Si $y_k = 1$, (R8) exige $pol \ge D_k$.
  - Si $y_k = 0$, (R8) queda $pol \ge D_k - M$. Esto se cumple siempre, porque $D_k \le \sum_i pf_i(\max v - \min v) = M$ y $pol \ge 0$.
  
  Como se minimiza $pol$, el solver escoge la $k$ con menor $D_k$, y en el óptimo $pol = \min_k D_k = Pol(pf, v)$.
- **Sin suposiciones extra.** La propiedad vale para $n$ par o impar. Tampoco requiere que $v$ venga ordenado, porque nunca se ordena nada dentro del modelo.
- **Mediana de la salida.** El valor que se muestra como "Mediana" se calcula después de resolver, sobre la distribución final. Para $n$ par es el promedio de los dos valores centrales; por el punto 3, eso no cambia $Pol$.

## 1.5 ¿Por qué es un MIP y por qué aplica Branch and Bound?

- La función objetivo y todas las restricciones (R1–R8) son **lineales** en las variables.
- $x_{i,j}$ y $pf_j$ son **enteras**, porque las personas no se dividen. $y_k$ son **binarias**. $pol$ es **real**.

Por lo tanto el problema es un programa lineal entero mixto. Los solvers MIP (HiGHS, COIN-BC) lo resuelven con **Branch and Bound**:

1. Resuelven la relajación lineal, en la que $x$, $pf$ e $y$ pueden tomar valores fraccionarios. Esa relajación da una cota inferior de $pol$.
2. Si una variable entera sale fraccionaria, ramifican creando dos subproblemas ($x \le \lfloor x^* \rfloor$ y $x \ge \lceil x^* \rceil$).
3. Podan los nodos cuya cota no puede mejorar la mejor solución entera encontrada.

El big-M de (R8) es el menor valor válido que no depende de $k$. Una $M$ más pequeña da una relajación más ajustada y, por lo tanto, menos nodos.

## 1.6 Decisiones de interpretación

| Decisión | Justificación |
|---|---|
| Solo se mueven personas de la distribución inicial (R2) y cada una se mueve a lo sumo una vez | El enunciado define la salida como $x_{i,j}$ = personas que pasan de su opinión $i$ a la $j$. Pasar por una opinión intermedia sería otro esfuerzo que no aparece en la salida. |
| $x_{i,i} = 0$ | Moverse a la misma opinión no cambia nada y $c_{i,i} = 0$. Fijarlo en 0 evita soluciones repetidas. |
| $(1 + p_i/n)$ y la condición $p_j = 0$ del costo extra usan la distribución **inicial** | El enunciado dice "si dicha posición estaba **inicialmente** sin personas". Además, así el costo es lineal. |
| $ce_j$ se cobra por cada persona que llega a $j$ | La fórmula del enunciado es "a ese costo se le suma $ce_j \cdot x$". |
| Los movimientos se cuentan por índice, $\lvert j - i\rvert$ | Así lo dice el enunciado, y no depende del valor $v$. |
| Mediana con $n$ par: promedio de los dos valores centrales | No afecta a $Pol$ (sección 1.4, punto 3). Solo se usa para mostrarla. |

**Detalle de implementación de (R5).** Los solvers MIP aceptan violaciones de restricciones de hasta ~$10^{-7}$. En los casos de prueba `pruebas/casos_borde/13` y `14` (una jugada que cuesta 1.5 con $ct = 1.4999999$), CBC y HiGHS la aceptaban aunque cuesta más que $ct$. Por eso, en `Proyecto.mzn`, (R5) se escribe con coeficientes enteros, multiplicando ambos lados por $n \cdot 10^3$:
$$\sum_{i,j} \Big\lceil c_{i,j}\,10^3 \Big\rceil (n + p_i)\,x_{i,j} \;+\; \sum_{i,j:\,p_j = 0} n \Big\lceil ce_j\,10^3 \Big\rceil x_{i,j} \;\le\; n \Big\lfloor ct\,10^3 \Big\rfloor$$

- Con datos de hasta 3 decimales, que es el caso de toda la batería, esta desigualdad es exactamente (R5).
- Con más decimales es conservadora: nunca acepta una solución que supere $ct$.
- Una violación vale ahora al menos una unidad entera, así que el solver ya no la acepta por tolerancia.

Esta forma entera tiene un límite: **Gecode**, el solver por defecto del MiniZinc IDE, solo acepta enteros de 32 bits (hasta 2 147 483 646). En instancias grandes, $n \cdot 10^3 \cdot ct$ no cabe; por ejemplo, Prueba31 ($n = 1000$) necesita 5 000 540 000. En ese caso el modelo escribe (R5) en reales, como al principio, para que la instancia corra con cualquier solver.

Con este cambio, la batería del profesor da los mismos valores que antes con HiGHS y CBC, y Gecode la corre completa sin errores.

## 1.7 Tamaño del modelo

| | Cantidad |
|---|---|
| Variables enteras $x_{i,j}$ | $m^2$ (de ellas $m$ fijas en 0 por R1, así que quedan $m^2 - m$ libres) |
| Variables enteras $pf_j$ | $m$ |
| Variables binarias $y_k$ | $m$ |
| Variable real $pol$ | 1 |
| **Total de variables** | $m^2 + 2m + 1$ |
| Restricciones R1, R2, R3, R8 | $m$ cada una, es decir $4m$ |
| Restricciones R4, R5, R6, R7 | 1 cada una, es decir 4 |
| **Total de restricciones** | $4m + 4$ |

El tamaño depende solo de $m$, no de $n$: $n$ solo aparece en los dominios de las variables y en los coeficientes. Por ejemplo:

- Una instancia con $m = 5$ tiene 36 variables y 24 restricciones, sea $n = 20$ o $n = 2000$.
- Con $m = 40$ hay 1681 variables. En pruebas con $n = 2000$ y $m = 40$, HiGHS demostró el óptimo en menos de 10 s.

## 1.8 Evidencia de optimalidad: MinPol28 y MinPol29

El modelo dio el óptimo con HiGHS y CBC en las 31 instancias de la batería. En 28 de las 30 instancias con valor de referencia coincide con la tabla del profesor (redondeada a 3 decimales). En **MinPol28** y **MinPol29** encuentra una polarización **menor** que la de la tabla. Cada solución se revisó por fuera del modelo con `pruebas/casos_borde/verificar_casos.py`:

- **MinPol28** ($n = 100$, $m = 5$, $ct = 40.44$, $maxM = 31$). Tabla: 14.683. Modelo: **10.468**.
  - Solución: mover 13 personas de la opinión 1 a la 3 y 5 de la 5 a la 4.
  - Distribución final: $(7, 20, 33, 25, 15)$.
  - Costo 35.42 ≤ 40.44 y 31 ≤ 31 movimientos.
  - HiGHS, CBC y Gecode llegan al mismo óptimo y lo demuestran.
- **MinPol29** ($n = 100$, $m = 5$, $v = (0, 0.25, 0.5, 0.75, 1)$, $ct = 60.02$, $maxM = 30$). Tabla: 29.999. Modelo: **22.5**.
  - Una solución óptima: mover 20 personas de la opinión 1 a la 2, 1 de la 5 a la 3 y 8 de la 5 a la 4.
  - Distribución final: $(0, 40, 21, 28, 11)$.
  - Costo 59.04 ≤ 60.02 y 30 ≤ 30 movimientos.
  - HiGHS y CBC demuestran el óptimo.
  - El valor 29.999 no puede ser una polarización de esta instancia. Todos los $v_i$ son múltiplos de 0.25 y $n$ es par, así que la mediana es múltiplo de 0.125. Entonces $Pol$ es siempre múltiplo de 0.125. Los valores posibles más cercanos a 29.999 son 29.875 y 30. Además, sin mover a nadie ya se tiene $Pol = 30$.

Estas diferencias son evidencia a favor del modelo: Branch and Bound demuestra el óptimo, y cada solución cumple todas las restricciones del enunciado cuando se revisa por fuera del modelo.

## 1.9 Validación del modelo

- **Ejercicio 2.4.** HiGHS, CBC, Gecode y una búsqueda exhaustiva independiente dan $Pol = 0.5$.
  - Solución: 4 personas de la opinión 2 a la 1, 2 de la 4 a la 1 y 2 de la 4 a la 2.
  - Costo 19.2 ≤ 20 y 14 ≤ 18 movimientos.
  - La polarización inicial era 4.
- **Batería del profesor.** Las 31 instancias se resuelven al óptimo con HiGHS y CBC, cada una en menos de 2 s. Los 23 `.dzn` del profesor que usan los nombres `costo` y `MaxMovs` corren directamente con `Proyecto.mzn`.
- **Casos borde** (`pruebas/casos_borde/`, 18 casos). Todos pasan con los tres solvers y coinciden con el valor calculado a mano y con la búsqueda exhaustiva. Cubren:
  - $m = 1$;
  - $ct = 0$ y $maxM = 0$;
  - $v$ desordenado y con valores repetidos;
  - opiniones vacías con $ce$ alto;
  - $n$ par e impar;
  - presupuesto exacto o apenas insuficiente;
  - una instancia con $n = 3000$ cuyo presupuesto escalado no cabe en 32 bits;
  - todas las opiniones con el mismo valor.
