# 3. Implementación de la interfaz

## 3.1 Entrada y validación

La aplicación de escritorio utiliza Python y tkinter. Permite abrir archivos MPL y DZN, editar los parámetros y guardar la instancia en MPL. El lector reconoce las variantes de nombres de la batería y escribe los parámetros del modelo como costo y MaxMovs.

En el ejemplo 2.4, la tabla muestra la población, los valores, los recargos y los costos entre las cinco opiniones. Con más de 25 opiniones la aplicación abre el modo de texto para facilitar la edición de matrices grandes. El usuario puede cambiar de modo sin perder los datos.

La interfaz recalcula la población total, comprueba que sea positiva y exige cantidades enteras de personas y movimientos. También revisa el intervalo de los valores de opinión, la diagonal nula y los costos no negativos. Las celdas inválidas se resaltan en rojo y se indica qué dato corregir.

![Entrada del ejemplo 2.4 con 20 personas, presupuesto de 20 y un máximo de 18 movimientos.](figuras/gui_entrada.png)

<!-- página -->

## 3.2 Ejecución y cancelación

El módulo de entrada y salida, compartido con las pruebas, valida la instancia y genera el archivo DZN. La interfaz localiza MiniZinc y permite seleccionar el ejecutable si no lo encuentra. El usuario elige HiGHS, COIN-BC o Gecode y fija el tiempo máximo. HiGHS es la opción inicial.

Al pulsar «Resolver», un hilo independiente ejecuta el modelo y la ventana sigue respondiendo. Se deshabilita el inicio de otra búsqueda hasta que termine la actual. «Cancelar» o la tecla Esc detienen MiniZinc y el proceso del solver.

## 3.3 Lectura y conservación de los resultados

El estado distingue un óptimo probado de una solución factible al vencer el plazo. La interfaz también informa si no hubo solución, si se canceló la búsqueda o si ocurrió un error.

![Resultado de HiGHS para el ejemplo 2.4. Los tres traslados cuestan 19.2 y consumen 14 movimientos.](figuras/gui_resultado.png)

Las pestañas permiten comparar las distribuciones, revisar la matriz completa y consultar la salida de MiniZinc. Al guardar el resultado, el archivo de texto reúne la instancia, los indicadores, los traslados y la salida original.
