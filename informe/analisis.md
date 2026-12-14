# 5. Pruebas y análisis

La batería de Sebastián Marulanda abarca 37 instancias con tres solvers en la revisión `0ba4a6a`. Las 111 ejecuciones de `pruebas/resultados.csv` corresponden al mismo modelo con R5 que la sección 4. La batería incluye MinPol1 a MinPol30, Prueba31, el ejemplo 2.4 y cinco instancias propias. Se asignaron 60 segundos por ejecución. El tiempo observado incluye el lanzamiento y la comunicación con MiniZinc, por lo que puede superar ligeramente ese límite.

## 5.1 Comparación de solvers

| Solver | Media (s) | Desv. (s) | Máximo (s) | Óptimos | Coinciden | Mejoran |
|---|---:|---:|---:|---:|---:|---:|
| HiGHS | 0.465 | 0.515 | 3.328 | 37/37 | 34 | 2 |
| COIN-BC | 0.629 | 1.488 | 9.054 | 37/37 | 34 | 2 |
| Gecode | 21.826 | 27.821 | 60.237 | 25/37 | 26 | 2 |

La media y la desviación poblacional incluyen las 37 ejecuciones por solver, incluso las interrumpidas. Se compara la polarización con una tolerancia de 0.002. Prueba31 carece de referencia externa. Las mejoras corresponden a MinPol28 y MinPol29. Gecode obtuvo ocho valores superiores a la referencia sin probar optimalidad. En inst5 llegó a 37.5, igual que los otros dos solvers, pero agotó el tiempo sin certificar el mínimo.

El anexo C presenta las mediciones por instancia. Para el ejemplo 2.4 la batería registró 0 nodos de HiGHS y 708 de Gecode. La repetición local produjo 1 y 459. Ambas obtuvieron 0.5. Se conservan las series separadas porque el CSV no identifica todas las versiones y opciones de ejecución.

## 5.2 Instancias propias

| Caso | n | m | Óptimo | Característica |
|---|---:|---:|---:|---|
| inst1 | 2500 | 45 | 476.3844 | 2025 variables de traslado |
| inst2 | 400 | 12 | 109.9143 | Presupuesto y movimientos limitados |
| inst3 | 600 | 15 | 214.7143 | Población en los extremos y recargos altos |
| inst4 | 250 | 10 | 12.45 | Valores repetidos y desordenados |
| inst5 | 180 | 9 | 37.5 | Costos y población simétricos |

HiGHS y COIN-BC certificaron los cinco mínimos. En inst1 obtuvieron el mismo objetivo con costos distintos, 9099.2239 y 9099.2719. El criterio de optimización admite varios planes con igual polarización.

En los 18 casos de borde, los tres solvers probaron los resultados esperados. Las 54 verificaciones pasaron. El anexo A recoge el efecto del presupuesto en los casos 12 a 14 y 16 a 18.

<!-- página -->

## 5.3 Tiempo, población y número de opiniones

Al aumentar m crece el número de traslados posibles de forma cuadrática. Al aumentar n cambian los dominios y los coeficientes. Las medidas mezclan ambos cambios con diferencias en costos y distribución. Por ejemplo, con n = 100 y m = 5, Gecode tardó 2.175 s en MinPol28 y 47.484 s en MinPol15.

![Tiempo según el número de opiniones. El eje vertical usa una escala logarítmica.](figuras/tiempo_vs_m.png)

![Tiempo según la población. Los puntos próximos a 60 s incluyen búsquedas interrumpidas.](figuras/tiempo_vs_n.png)

El anexo C detalla los tiempos por instancia y la relación entre el tamaño de la entrada y el número de nodos.

<!-- página -->

## 5.4 Sensibilidad de MinPol15

Los 26 ensayos de `pruebas/sensibilidad.csv` alcanzaron el óptimo. Con 35 movimientos permitidos, elevar el presupuesto de 0 a 26.21 redujo la polarización de 19.756 a 10.325. Aumentarlo hasta 104.84 solo redujo otras 0.033 unidades. Con presupuesto fijo de 52.42, el mínimo pasó de 10.313 con 35 movimientos a 8.125 con 47. En todos los puntos medidos de 47 a 70 se usaron 46 movimientos y se mantuvo 8.125.

![Polarización mínima al variar el presupuesto con un máximo de 35 movimientos.](figuras/sensibilidad_ct.png)

![Polarización mínima al variar los movimientos con presupuesto fijo de 52.42.](figuras/sensibilidad_maxmovs.png)

<!-- página -->

## 5.5 Contraste con los valores de referencia

En 28 de las 30 instancias MinPol con referencia, HiGHS y COIN-BC coincidieron con el valor esperado dentro de la tolerancia. En las dos restantes, ambos probaron valores menores. El verificador independiente confirmó los planes de la tabla a partir de las instancias originales.

| Instancia | Referencia | Óptimo | Costo y tope | Pasos y tope | Mediana |
|---|---:|---:|---|---|---:|
| MinPol28 | 14.683 | 10.468 | 35.4204 ≤ 40.44 | 31 ≤ 31 | 0.683 |
| MinPol29 | 29.999 | 22.5 | 59.04 ≤ 60.02 | 30 ≤ 30 | 0.5 |

**MinPol28.** Se trasladan 13 personas de la opinión 1 a la 3 y cinco de la 5 a la 4. La distribución final es [7, 20, 33, 25, 15]. Gecode también probó este óptimo.

**MinPol29.** Pasan 20 personas de 1 a 2, una de 5 a 3 y ocho de 5 a 4. La distribución resultante es [0, 40, 21, 28, 11]. Los valores de opinión son múltiplos de 0.25. Como se puede elegir una mediana observada, la suma también es múltiplo de 0.25. Esto descarta 29.999. La distribución inicial ya tenía polarización 30.

# 6. Video de la interfaz

Enlace pendiente de incorporación tras la grabación.

# 7. Conclusiones

- En el ejemplo 2.4, la polarización bajó de 4 a 0.5, una reducción del 87.5 %. La solución dejó disponibles 0.8 unidades de presupuesto y cuatro movimientos. Agotar ambos recursos no era necesario para alcanzar el mínimo.
- HiGHS obtuvo la menor media observada y certificó los 37 óptimos. COIN-BC también certificó los 37. Gecode certificó 25, lo que respalda la elección de HiGHS como opción inicial de la interfaz para esta batería.
- El análisis de MinPol15 muestra que ampliar el presupuesto aporta poco cuando se agotan los movimientos. La utilidad de relajar un límite depende del otro y de la instancia.
- Las referencias de MinPol28 y MinPol29 admitían mejoras. Distinguir el valor de referencia, la factibilidad de la matriz y la prueba de optimalidad permitió interpretar las diferencias sin descartar soluciones válidas.
