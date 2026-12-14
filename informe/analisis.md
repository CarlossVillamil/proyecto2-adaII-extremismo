# 5. Pruebas y resultados

Sebastián Marulanda registró 37 instancias con tres solvers en la revisión `0ba4a6a`. Las 111 ejecuciones de `pruebas/resultados.csv` corresponden al mismo modelo con R5 que la sección 4. La batería incluye MinPol1 a MinPol30, Prueba31, el ejemplo 2.4 y cinco instancias propias. Se asignaron 60 segundos por ejecución. El tiempo observado incluye el lanzamiento y la comunicación con MiniZinc, por lo que puede superar ligeramente ese límite.

## 5.1 Comparación de solvers

| Solver | Media (s) | Desv. (s) | Máximo (s) | Óptimos | Coinciden | Mejoran |
|---|---:|---:|---:|---:|---:|---:|
| HiGHS | 0.465 | 0.515 | 3.328 | 37/37 | 34 | 2 |
| COIN-BC | 0.629 | 1.488 | 9.054 | 37/37 | 34 | 2 |
| Gecode | 21.826 | 27.821 | 60.237 | 25/37 | 26 | 2 |

La media y la desviación poblacional incluyen las 37 ejecuciones por solver, incluso las interrumpidas. Se compara la polarización con una tolerancia de 0.002. Prueba31 carece de referencia externa. Las mejoras corresponden a MinPol28 y MinPol29. Gecode obtuvo ocho valores superiores a la referencia sin probar optimalidad. En inst5 llegó a 37.5, igual que los otros dos solvers, pero agotó el tiempo sin certificar el mínimo.

El anexo B presenta las mediciones por instancia. Para el ejemplo 2.4 la batería registró 0 nodos de HiGHS y 708 de Gecode. La repetición local produjo 1 y 459. Ambas obtuvieron 0.5. Se conservan las series separadas porque el CSV no identifica todas las versiones y opciones de ejecución.

## 5.2 Cinco instancias propias

| Caso | n | m | Óptimo | Característica |
|---|---:|---:|---:|---|
| inst1 | 2500 | 45 | 476.3844 | 2025 variables de traslado |
| inst2 | 400 | 12 | 109.9143 | Presupuesto y movimientos limitados |
| inst3 | 600 | 15 | 214.7143 | Población en los extremos y recargos altos |
| inst4 | 250 | 10 | 12.45 | Valores repetidos y desordenados |
| inst5 | 180 | 9 | 37.5 | Costos y población simétricos |

HiGHS y COIN-BC certificaron los cinco mínimos. En inst1 obtuvieron el mismo objetivo con costos distintos, 9099.2239 y 9099.2719. El criterio de optimización admite varios planes con igual polarización.

# 6. Análisis experimental

## 6.1 Tiempo por instancia

En inst1, la mayor instancia, HiGHS tardó 3.328 s y COIN-BC 9.054 s. Gecode terminó con una solución de 643.0719 tras 60.237 s. La acumulación de barras alrededor de 60 s refleja el límite de ejecución. El tiempo necesario para probar esos óptimos sigue siendo desconocido.

## 6.2 Población y opiniones

Al aumentar m crece el número de traslados posibles de forma cuadrática. Al aumentar n cambian los dominios y los coeficientes. Las medidas mezclan ambos cambios con diferencias en costos y distribución. Por ejemplo, con n = 100 y m = 5, Gecode tardó 2.175 s en MinPol28 y 47.484 s en MinPol15.

## 6.3 Tamaño y nodos

El producto n × m sirve como indicador de tamaño de la entrada. Dos instancias con igual producto pueden tener distinta cantidad de variables. Los puntos de Gecode sujetos al límite representan búsquedas incompletas. En la gráfica logarítmica de nodos, los recuentos de cero se representan en uno. El CSV conserva el valor original.

## 6.4 Sensibilidad en MinPol15

Los 26 ensayos de `pruebas/sensibilidad.csv` alcanzaron el óptimo. Con 35 movimientos permitidos, elevar el presupuesto de 0 a 26.21 redujo la polarización de 19.756 a 10.325. Aumentarlo hasta 104.84 solo redujo otras 0.033 unidades. Con presupuesto fijo de 52.42, el mínimo pasó de 10.313 con 35 movimientos a 8.125 con 47. En todos los puntos medidos de 47 a 70 se usaron 46 movimientos y se mantuvo 8.125.

# 7. Video de la interfaz

**Pendiente de entrega.** Falta incorporar el enlace al video explicativo de la interfaz. Esta versión se presenta como borrador para revisión del equipo.

# 8. Conclusiones

- En el ejemplo 2.4, la polarización bajó de 4 a 0.5, una reducción del 87.5 %. La solución dejó disponibles 0.8 unidades de presupuesto y cuatro movimientos. Agotar ambos recursos no era necesario para alcanzar el mínimo.
- HiGHS obtuvo la menor media observada y certificó los 37 óptimos. COIN-BC también certificó los 37. Gecode certificó 25, lo que respalda la elección de HiGHS como opción inicial de la interfaz para esta batería.
- El análisis de MinPol15 muestra que ampliar el presupuesto aporta poco cuando se agotan los movimientos. La utilidad de relajar un límite depende del otro y de la instancia.
- Las referencias de MinPol28 y MinPol29 admitían mejoras. Distinguir el valor de referencia, la factibilidad de la matriz y la prueba de optimalidad permitió interpretar las diferencias sin descartar soluciones válidas.
