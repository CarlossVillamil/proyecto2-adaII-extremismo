# MisInstancias (Integrante 3)

Las 5 instancias propias para retar a otros grupos. Cada una tiene `instN.mpl`,
`instN.dzn` y `instN.esperado` (polarización óptima probada con HiGHS).
Se vuelven a crear con `python pruebas/crear_mis_instancias.py`.

| Instancia | n | m | Óptimo | Por qué es retadora |
|---|---|---|---|---|
| inst1 | 2500 | 45 | 476.3844 | Es grande: 45x45 variables de movimiento y muchas personas. HiGHS tarda unos 2 s y COIN-BC unos 6 s; un modelo menos cuidadoso o un solver de restricciones puede no terminar. |
| inst2 | 400 | 12 | 109.9143 | El presupuesto y el máximo de movimientos son muy pequeños, así que solo se puede mover a unos pocos y hay que escoger muy bien a quién. |
| inst3 | 600 | 15 | 214.7143 | La gente está toda en los dos extremos y las opiniones del medio están vacías con costo extra alto. Llevar gente al centro sale caro. |
| inst4 | 250 | 10 | 12.45 | Los valores de las opiniones están desordenados y hay valores repetidos. Un modelo que suponga que la opinión 1 es la de menor valor se equivoca. |
| inst5 | 180 | 9 | 37.5 | Todo es simétrico (costos y población), así que hay varias soluciones con la misma polarización. Sirve para ver que el modelo acepta cualquiera de ellas. |

Este archivo se borra antes de armar el .zip.
