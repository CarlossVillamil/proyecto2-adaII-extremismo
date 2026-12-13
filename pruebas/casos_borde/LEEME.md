# Casos borde del modelo (T1.3)

Casos pequeños para revisar `Proyecto.mzn` en situaciones límite. **No van en el .zip de entrega.**

```
python pruebas/casos_borde/verificar_casos.py            # highs, cbc y gecode
python pruebas/casos_borde/verificar_casos.py --solvers highs
```

El script resuelve cada `X.mpl` y revisa la solución **por fuera del modelo**, a partir de la matriz `x`:

- recalcula `pf`;
- revisa costo ≤ ct sin tolerancia y movimientos ≤ MaxMovs;
- calcula Pol con la mediana de libro.

Después compara Pol con `X.esperado`, que está calculado a mano, y con una búsqueda exhaustiva independiente que prueba todas las matrices `x` posibles.

| Caso | Qué prueba | Pol esperada |
|---|---|---|
| 01_m1 | m = 1: ya hay consenso | 0 |
| 02_ct0 | ejemplo 2.4 con ct = 0: no se mueve nadie | 4 (polarización inicial) |
| 03_maxmovs0 | ejemplo 2.4 con MaxMovs = 0 | 4 |
| 04_ct0_maxmovs0 | ambos en 0 | 4 |
| 05_v_desordenado_ct0 | ejemplo 2.4 con las opiniones permutadas (v desordenado) | 4 |
| 06_v_desordenado | v = (1, 0, 0.5) con una jugada posible | 0.5 |
| 07_v_repetidos | v con valores repetidos (0.2, 0.2, 0.8, 0.8) | 0.6 |
| 08_vacia_ce_alto | la única jugada posible lleva a una opinión vacía con ce = 1000 | 1 |
| 09_vacia_ce_cero | el mismo caso con ce = 0 | 0.5 |
| 10_n_impar | n = 5 | 1.5 |
| 11_n_par_ct0 | n = 4: la mediana impresa es un promedio (0.5) y Pol no cambia | 1.5 |
| 12_ct_exacto | la jugada cuesta exactamente ct = 1.5: se permite | 0 |
| 13_ct_menos_1e-7 | ct = 1.5 − 1e-7: no se permite | 1 |
| 14_ct_menos_1e-9 | ct = 1.5 − 1e-9: no se permite | 1 |
| 15_v_iguales | todas las opiniones valen lo mismo (bigM = 0) | 0 |
| 16_ct_grande_un_milesimo | n = 1000; a ct le falta 0.001 para la jugada número 300 | 201 |
| 17_ct_grande_exacto | el mismo caso con ct exacto | 200 |
| 18_gecode_32bits | n = 3000: n·10³·ct no cabe en 32 bits, así que R5 se escribe en reales y Gecode no falla | 834 |

## Hallazgos y decisiones

1. **Tolerancia numérica en el presupuesto (corregido).**
   - **Problema:** con la restricción `costo_total <= ct` en números reales, CBC aceptaba una jugada de costo 1.5 con ct = 1.4999999 (caso 13), y CBC y HiGHS la aceptaban con ct = 1.499999999 (caso 14). Los MIP admiten violaciones de ~1e-7, así que el modelo devolvía un costo mayor que ct.
   - **Corrección:** la restricción R5 ahora se escribe en enteros: n·cu[i,j] = costo[i,j]·(n + p[i]) + n·ce[j], y todo se escala por 10^DEC (DEC = 3, porque la batería usa 3 decimales).
     - `ct` se redondea hacia abajo y los costos hacia arriba.
     - Un exceso de presupuesto vale al menos 1 unidad entera, así que el solver ya no puede aceptarlo por tolerancia.
     - Con datos de hasta 3 decimales el modelo es exacto.
     - Con más decimales el redondeo es conservador: nunca acepta una solución que supere ct.
   - **Verificación:**
     - Batería del profesor: mismos valores que antes.
     - Instancias aleatorias de n = 2000, m = 40 y n = 500, m = 15: mismos óptimos, en tiempos iguales o menores.
2. **Gecode y enteros de 32 bits (corregido).**
   - **Problema:** la versión entera de R5 multiplica todo por n·10³. En Prueba31 el presupuesto escalado vale 5 000 540 000, que no cabe en los enteros de 32 bits de Gecode, y Gecode terminaba con error. HiGHS y CBC usan 64 bits y no tenían el problema.
   - **Corrección:** si el presupuesto escalado o algún coeficiente pasa de 2 147 483 646, R5 se escribe en reales (`costo_total <= ct`). Caso 18.
3. **"-0.0000" en la salida (corregido).** HiGHS devolvía pol = −0.0. Ahora la salida imprime 0.
4. **bigM ajustado por k (evaluado, no adoptado).**
   - Se probó n·max_i |v_i − v_k| en lugar de n·(max v − min v).
   - Da los mismos óptimos, pero el tiempo y los nodos mejoran en unas instancias y empeoran en otras. Se deja el bigM global porque es más simple.
5. **Sin cambios necesarios** en estos casos:
   - m = 1;
   - ct = 0 o MaxMovs = 0;
   - v desordenado o con valores repetidos;
   - n par e impar;
   - opiniones vacías con ce alto;
   - todas las opiniones con el mismo valor.
