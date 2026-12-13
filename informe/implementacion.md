# 3. Detalles de implementación

*Sección escrita por el Integrante 2 (Sebastián Saldaña). Implementación: `ProyectoGUIFuentes/`.*

La solución que se entrega al cliente tiene dos partes: el modelo genérico `Proyecto.mzn` (sección 1) y una interfaz gráfica de escritorio que permite a un operario cargar o escribir una instancia, ejecutar el modelo y ver la solución sin usar la terminal ni conocer MiniZinc.

## 3.1 Tecnología

- **Python 3 con tkinter.** tkinter viene incluido en el instalador oficial de Python, así que la interfaz no necesita librerías adicionales y funciona igual en Windows, Linux y macOS.
- **MiniZinc 2.x** como motor. La interfaz no resuelve nada por su cuenta: escribe los datos en formato `.dzn` y llama al ejecutable `minizinc` con el modelo del proyecto.
- **Solvers disponibles en la interfaz:** HiGHS (por defecto), COIN-BC y Gecode. HiGHS y COIN-BC son solvers MIP que aplican Branch and Bound. Gecode es un solver de restricciones y se dejó para comparar.

## 3.2 Arquitectura

El código está separado en dos módulos con responsabilidades distintas:

| Módulo | Responsabilidad |
|---|---|
| `minpol_io.py` | Lógica sin interfaz: representación de una instancia, validación, lectura y escritura de archivos `.mpl` y `.dzn`, búsqueda del ejecutable de MiniZinc, ejecución del modelo e interpretación de su salida. |
| `app.py` | Ventana, captura de datos, validación visual, ejecución en segundo plano y presentación de resultados. |

Esta separación tiene dos ventajas. Los scripts de pruebas del grupo (`pruebas/`) usan el mismo `minpol_io.py` que la interfaz, de modo que las pruebas ejercitan exactamente el mismo camino de lectura, escritura y ejecución que usa el operario. Además, la interfaz se puede modificar sin tocar la lógica, y al revés.

## 3.3 Flujo del botón «Resolver»

1. **Lectura de la pantalla.** Los datos se toman de la tabla de casillas (o del cuadro de texto, ver 3.5) y se convierten en una *instancia* con los campos de la sección 2.3 del enunciado: n, m, p, v, ce, la matriz de costos, ct y MaxMovs. El valor de n no se escribe: se calcula como la suma de p, lo que evita una fuente de inconsistencias.
2. **Validación.** Se revisa la instancia (ver 3.4). Si hay errores, no se ejecuta nada.
3. **Escritura de `DatosProyecto.dzn`.** Se crea siempre junto a `Proyecto.mzn`, en la raíz del proyecto, con los nombres de parámetros que espera el modelo. Los números reales se escriben siempre con punto decimal y sin notación científica, porque MiniZinc no acepta otros formatos.
4. **Ejecución de MiniZinc.** Se lanza `minizinc` con el solver elegido, el límite de tiempo indicado por el operario y la opción de estadísticas, sobre `Proyecto.mzn` y `DatosProyecto.dzn`.
5. **Interpretación de la salida.** El modelo imprime una salida con formato fijo (polarización, costo, movimientos, mediana, distribuciones inicial y final, y la matriz x). La interfaz la recorre y también reconoce los marcadores estándar de MiniZinc para saber si la solución es óptima, solo factible o si no existe.
6. **Presentación.** Se muestran los indicadores principales, la lista de movimientos, un gráfico de barras y la salida completa de MiniZinc (ver 3.6).

## 3.4 Validación de datos

Antes de ejecutar el modelo, cada casilla se valida contra la regla que le corresponde según el enunciado:

- p: entero mayor o igual que 0, con al menos una persona en total.
- v: número real en [0, 1].
- ce, costos, ct: números reales mayores o iguales que 0.
- Diagonal de la matriz de costos: debe ser 0, porque c(i,i) = 0.
- MaxMovs: entero mayor o igual que 0.

Las casillas inválidas se **pintan de rojo** a medida que el operario escribe, y debajo de la tabla aparece la lista de errores con la casilla exacta (por ejemplo, «v[3]: debe ser un número entre 0 y 1»). Se acepta coma o punto como separador decimal. Con esto se evita enviar a MiniZinc datos que terminarían en un mensaje de error poco comprensible para el operario.

## 3.5 Entrada de datos y archivos

- **Archivos `.mpl`** (formato de la sección 3.1 del enunciado): se pueden abrir y guardar.
- **Archivos `.dzn`**: se pueden abrir directamente. El lector acepta las variantes de nombres que aparecen en la batería de pruebas del curso (por ejemplo, la matriz llamada `costo`, `c` o `C`, y el máximo de movimientos llamado `MaxMovs` o `maxM`).
- **Modo tabla y modo texto.** Para instancias pequeñas, los datos se editan en una tabla con una casilla por valor. Con muchas opiniones (m > 25) la matriz de costos supera las 600 casillas y la tabla se vuelve incómoda. Por eso existe un modo texto en el que la instancia se ve y se edita en el formato `.mpl`, por ejemplo pegando filas copiadas de una hoja de cálculo. Las instancias grandes se abren directamente en este modo, y se puede pasar de un modo al otro sin perder datos.

## 3.6 Presentación de resultados

- **Indicadores:** polarización, costo usado frente a ct, movimientos usados frente a MaxMovs, mediana, tiempo de ejecución y número de nodos explorados por el Branch and Bound (cuando el solver lo reporta).
- **Estado de la solución:** *Óptimo* (el solver probó que no hay una mejor), *Factible (no probado óptimo)* (se alcanzó el límite de tiempo con una solución), *Sin solución*, *Cancelado* o *Error*.
- **Pestañas:** tabla de movimientos (de qué opinión a cuál, cuántas personas, su costo y los movimientos que consumen), gráfico de barras de la distribución inicial frente a la final, la matriz x completa y la salida original de MiniZinc, útil para auditar el resultado.
- **Guardar resultado:** genera un archivo de texto con el resumen, los movimientos, la instancia usada y la salida completa de MiniZinc.

## 3.7 Ejecución en segundo plano y cancelación

MiniZinc se ejecuta en un **hilo aparte**, de modo que la ventana sigue respondiendo mientras el solver trabaja. La barra de estado muestra el tiempo transcurrido. Mientras se resuelve, el botón «Resolver» queda deshabilitado para evitar ejecuciones simultáneas.

El botón **«Cancelar»** (o la tecla Esc) detiene MiniZinc y también el proceso del solver que este haya lanzado, de modo que no quedan procesos ejecutándose en segundo plano. Esto es importante con Gecode en instancias grandes, que puede tardar varios minutos.

## 3.8 Decisiones de implementación

- **Un solo punto de escritura del `.dzn`.** Ninguna parte del código arma el archivo de datos a mano. Todo pasa por una función común de `minpol_io.py`, así que un cambio en los nombres de los parámetros del modelo se corrige en un solo lugar.
- **Búsqueda automática de MiniZinc.** En Windows, el instalador de MiniZinc no siempre agrega el programa al PATH. La interfaz lo busca en el PATH y en las carpetas de instalación habituales. Si no lo encuentra, ofrece al operario elegir el ejecutable con un diálogo y recuerda esa elección mientras la ventana esté abierta.
- **Rutas relativas al proyecto.** La interfaz ubica el modelo y escribe `DatosProyecto.dzn` respecto a la carpeta del proyecto, no a la carpeta desde la que se ejecuta. Así funciona igual sin importar desde dónde se lance.
- **Pantallas con escalado.** En Windows con zoom de 125 % o 150 %, la ventana ajusta su tamaño inicial a la resolución real del monitor para que el texto no se vea borroso ni se corte.
- **Límite de Gecode.** Durante las pruebas se observó que Gecode trabaja con enteros de 32 bits. Con instancias donde n·ct es muy grande, los coeficientes enteros del modelo superan ese rango y Gecode rechaza el problema. HiGHS y COIN-BC no tienen esa limitación. La interfaz detecta ese error y le sugiere al operario cambiar de solver.

## 3.9 Capturas

![Interfaz con la instancia de la sección 2.4 cargada](figuras/gui_entrada.png)

![Resultado óptimo de la instancia 2.4: polarización 0.5](figuras/gui_resultado.png)
