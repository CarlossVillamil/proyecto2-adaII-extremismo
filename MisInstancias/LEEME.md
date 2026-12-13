# MisInstancias (Integrante 3)

Aquí van las **5 instancias propias** para retar a otros grupos. Por cada una:

- `instN.mpl` – entrada en el formato del enunciado
- `instN.dzn` – la misma entrada para MiniZinc
- `instN.esperado` – la polarización óptima (o la mejor encontrada) y cómo se obtuvo

Para generar una base y luego ajustarla a mano:

```
python pruebas/generar_instancia.py --n 200 --m 12 --semilla 1 --vacias 3 --salida MisInstancias/inst1
python pruebas/ejecutar_pruebas.py --carpetas MisInstancias
```

Ideas para que sean retadoras: presupuesto `ct` muy ajustado, `maxM` restrictivo,
población polarizada en los extremos, opiniones vacías con `ce` alto, `m` grande
(en las pruebas, n=2000 y m=40 ya hizo que COIN-BC y Gecode no terminaran en 60 s).

Este archivo se puede borrar antes de armar el .zip.
