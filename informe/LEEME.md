# Informe (Integrante 4 arma, todos escriben)

Esquema según la sección 3.2 del enunciado:

1. **El modelo** (Int. 1): parámetros, variables, restricciones, función objetivo y justificación.
   - Idea clave: Pol = Σ pf_i·|v_i − mediana| = min_k Σ pf_i·|v_i − v_k|, porque la mediana minimiza
     la suma de desviaciones absolutas y ese mínimo se alcanza en el valor de alguna opinión.
     Como |v_i − v_k| es un dato, cada término es lineal y la elección de k se hace con binarias y big-M
     → MIP puro, válido para n par o impar y sin ordenar v.
   - (R4) Σ pf = n es redundante con (R3), pero se deja explícita porque la pide el enunciado.
2. **Ejercicio 2.4** (Int. 4): tres salidas factibles con su polarización y una óptima.
   - Óptimo verificado con HiGHS, COIN-BC, Gecode y una fuerza bruta: **Pol = 0.5**
     (mover 4 de op2→op1, 2 de op4→op1 y 2 de op4→op2; costo 19.2 ≤ 20; 14 movimientos ≤ 18).
3. **Detalles de implementación** (Int. 2): flujo mpl → dzn → minizinc → pantalla, sin código.
4. **Árbol de Branch and Bound del ejemplo** (Int. 4): CP-Profiler del MiniZinc IDE / estadísticas de nodos.
5. **Pruebas** (Int. 3): `pruebas/resultados.md`.
6. **Análisis** (Int. 3): tablas, gráficas (`informe/figuras/`), promedio, desviación, máximo.
7. **Link al video**.
8. **Conclusiones** (todos).
