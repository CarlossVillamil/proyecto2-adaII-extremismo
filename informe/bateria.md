# Anexo C. Resultados por instancia

## C.1 Tiempo por instancia

En inst1, la mayor instancia, HiGHS tardó 3.328 s y COIN-BC 9.054 s. Gecode terminó con una solución de 643.0719 tras 60.237 s. La acumulación de barras alrededor de 60 s refleja el límite de ejecución. El tiempo necesario para probar esos óptimos sigue siendo desconocido.

![Tiempos de los tres solvers en las 37 instancias. Las barras se leen en escala logarítmica.](figuras/tiempo_por_instancia.png)

<!-- página -->

## C.2 Tamaño de entrada y búsqueda

El producto n × m sirve como indicador de tamaño de la entrada. Dos instancias con igual producto pueden tener distinta cantidad de variables. Los puntos de Gecode sujetos al límite representan búsquedas incompletas. En la gráfica logarítmica de nodos, los recuentos de cero se representan en uno. El CSV conserva el valor original.

![Tiempo de ejecución frente al producto de población y número de opiniones.](figuras/tiempo_vs_tamano.png)

![Nodos registrados por cada solver según el tamaño de la instancia.](figuras/nodos_vs_tamano.png)
