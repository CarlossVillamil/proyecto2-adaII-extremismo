"""Desde la raíz: python informe/exportar.py (requiere pypandoc_binary y typst)."""
import csv
import os
import re
from pathlib import Path

import pypandoc
import typst

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
partes = [r'''
#set document(title: "MinPol · Informe del proyecto II")
#let azul = rgb("153953")
#let verde = rgb("00776d")
#set page(paper: "a4", margin: (x: 18mm, y: 20mm),
 header: context if counter(page).get().first() > 1 {
 text(size: 8pt, fill: verde, weight: "bold")[MINPOL   /   ANÁLISIS DE ALGORITMOS II #h(1fr) PROYECTO II    ·    2026-II]
 line(length: 100%,stroke: 0.6pt + verde)
 }, footer: context text(size: 8pt, fill: azul)[BORRADOR   /   VIDEO PENDIENTE #h(1fr) #counter(page).display("1 / 1", both:true)])
#set text(font: "Noto Sans", size: 10pt, lang: "es", fill: rgb("213447"))
#set par(leading: .6em)
#show heading: set text(fill: azul)
#show heading.where(level:1): set text(size: 20pt)
#show heading.where(level:2): set text(size: 13pt,fill: verde)
#set table(stroke: none, inset: 4pt, fill: (x,y)=> if y==0 {azul} else if calc.odd(y) {rgb("eaf3f5")})
#show table.cell.where(y:0): set text(fill:white, weight:"bold")
#show table: set text(size: 8.7pt)
#show raw: set text(size: 9pt)
#let salto = pagebreak(weak:true)
#v(20mm)
#text(fill:verde,weight:"bold",size:13pt)[ANÁLISIS DE ALGORITMOS II    /    2026-II]
#v(10mm)
#text(size:56pt,fill:azul,weight:"bold")[MinPol]
#v(3mm)
#text(size:25pt,fill:azul)[Minimización de la polarización\ en una población]
#v(8mm)
#line(length:100%, stroke:2pt + verde)
#v(8mm)
#text(size:14pt)[Proyecto II · Informe técnico]
#v(25mm)
#table(columns:(1fr,30mm), [Integrantes],[Código],
[Carlos Manuel Villamil Grisales],[2257751],
[Sebastián Saldaña],[2410214],
[Sebastián Marulanda],[2410241],
[Mateo Noguera],[2342673])
#v(1fr)
Escuela de Ingeniería de Sistemas y Computación
#salto
#outline(title:[Índice],depth:1)
#v(10mm)
== Síntesis
El modelo minimiza la suma de distancias a la mediana con dos recursos limitados, el presupuesto y los movimientos. En el ejemplo 2.4 se trasladan ocho personas y la polarización baja de 4 a 0.5. La búsqueda didáctica demuestra el mínimo en 51 nodos.
#v(4mm)
La batería de 37 instancias permite comparar los tres solvers. Los anexos reúnen la traza completa del ejemplo y los resultados por instancia.
''']


def leer(nombre):
    return Path('informe', nombre + '.md').read_text(encoding='utf8')


def pagina(md, salto=True):
    t = pypandoc.convert_text(md, 'typst', format='markdown',
                              extra_args=['--wrap=none'])
    t = re.sub(r'#scale\(x: 180%, y: 180%\)\[(.*?)\]', r'\1', t)
    t = t.replace('table.hline(),', '').replace('33.33%, 33.33%, 33.33%', '17%, 28%, 55%')
    t = t.replace('14.29%, 14.29%, 14.29%, 19.05%, 19.05%, 19.05%', '13%, 23%, 19%, 11%, 17%, 17%')
    t = t.replace('16.67%, 22.22%, 22.22%, 22.22%, 16.67%', '13%, 10%, 10%, 16%, 51%')
    if 'Condición evaluada' in t:
        t = t.replace('17%, 28%, 55%', '12%, 60%, 28%')
    if 'Módulo' in t:
        t = t.replace('50%, 50%', '23%, 77%')
    if 'Otras estadísticas' in t:
        t = t.replace('17.65%, 17.65%, 23.53%, 23.53%, 17.65%', '18%, 23%, 16%, 10%, 33%')
    if '## 1.4' in md or '## 3.4' in md:
        t = '#[\n#set text(size:9.4pt)\n#set par(leading:.5em)\n' + t + '\n]\n'
    partes.append(('\n#salto\n' if salto else '\n') + t)


def imagen(nombre, ancho=100):
    partes.append(f'\n#align(center,image("informe/figuras/{nombre}.png",width:{ancho}%))\n')


def dividir(s, patrones):
    for patron in patrones:
        a, s = s.split(patron, 1)
        pagina(a)
        s = patron + s
    pagina(s)


modelo = leer('modelo').split('## 1.9')[0]
modelo = modelo.replace('\\Big','').replace('1.4999999$)', '1.4999999$ y $1.499999999$, respectivamente)')
modelo = modelo.replace('El big-M de (R8) es el menor valor válido que no depende de $k$. Una $M$ más pequeña da una relajación más ajustada y, por lo tanto, menos nodos.', 'El big-M de (R8) acota todas las sumas de distancias. Una cota válida más ajustada puede fortalecer la relajación.')
modelo = modelo.split('En pruebas con $n = 2000$')[0] + '\n\n## 1.8' + modelo.split('## 1.8')[1]
modelo = modelo.replace('pruebas/casos_borde/verificar_casos.py', 'pruebas/verificar_solucion.py')
modelo = modelo.replace('35.42 ≤','35.4204 ≤').replace('Los valores posibles más cercanos a 29.999 son 29.875 y 30.', 'Con un número par de personas se puede elegir una mediana observada y la suma es múltiplo de 0.25.')
modelo = modelo.replace('Con este cambio, la batería del profesor da los mismos valores que antes con HiGHS y CBC, y Gecode la corre completa sin errores.', 'La sección 5 distingue las soluciones factibles de los óptimos certificados.')
dividir(modelo, ['## 1.3','## 1.4','## 1.6','## 1.7'])
pagina(leer('validacion'))
pagina(leer('ejercicio_2_4').split('Desde la raíz')[0].replace('# Ejercicio 2.4 — Minimización de la polarización', '# 2. Ejercicio 2.4') +
       'HiGHS y Gecode certificaron que ninguna matriz factible mejora la solución D. La sección 4 detalla la prueba y la verificación independiente.')
gui = leer('implementacion').split('## 3.9')[0].split('Con instancias donde n·ct')[0]
dividir(gui + 'La versión integrada de R5 cambia a reales si el tope o un coeficiente escalado supera el límite. La interfaz mantiene una advertencia para otros errores de rango.', ['## 3.4'])
pagina('## 3.9 Capturas de la interfaz\n\nEntrada del ejemplo 2.4 con HiGHS seleccionado.')
imagen('gui_entrada',90)
pagina('Resultado óptimo y desglose de los tres traslados.',False)
imagen('gui_resultado',90)

bnb, tabla = leer('bnb').split('### Registro')
inicio, resto = bnb.split('## Árbol didáctico completo')
pagina(inicio.split('Corrida local')[0].replace('# Ejercicio 2.4 · Análisis de Branch and Bound','# 4. Branch and Bound') +
       'Modelo de la revisión integrada `9cce65f`, idéntico al de `c9edcbc`.\n\n| Solver' +
       inicio.split('| Solver')[1].split('![')[0])
imagen('gecode_perfilador')
pagina('La captura' + inicio.split('La captura')[1],False)
pagina('## Relajación lineal del ejemplo\n\nSe minimiza' + resto.split('Se minimiza')[1].split('### Recorrido')[0])
pagina('## Recorrido' + resto.split('### Recorrido')[1])
pagina('## Árbol completo de la búsqueda didáctica\n\nLas 51 etiquetas muestran el nodo y su cota, la decisión de entrada y el paso siguiente. El anexo A reproduce los valores en formato tabular.')
imagen('arbol_bnb')
analisis = leer('analisis')
pagina(analisis.split('# 6.')[0])
for i, figuras in enumerate([['tiempo_por_instancia'],['tiempo_vs_m','tiempo_vs_n'],
                            ['tiempo_vs_tamano','nodos_vs_tamano'],['sensibilidad_ct','sensibilidad_maxmovs']],1):
    seccion = analisis.split(f'## 6.{i}')[1].split('## 6.')[0].split('# 7.')[0]
    pagina(('# 6. Análisis experimental\n\n' if i==1 else '') + f'## 6.{i}' + seccion)
    for fig in figuras:
        imagen(fig,75 if i==1 else 82)
pagina('# 7.' + analisis.split('# 7.')[1])

def cuadro(titulos, anchos, filas):
    def fila(datos):
        return ','.join('[' + v.replace('[',r'\[').replace(']',r'\]') + ']' for v in datos)
    partes.append('\n#table(columns: ('+anchos+'),table.header('+fila(titulos)+'),\n'+
                  ',\n'.join(map(fila,filas))+')\n')

datos = [[x.strip() for x in l.strip('|').split('|')] for l in tabla.splitlines() if l.startswith('| ')]
for i in (0,26):
    pagina('# Anexo A · Registro del árbol\n\nEl incumbente se indica tras procesar el nodo. Un guion indica que no hay cota o incumbente disponible.' if not i else '## Registro del árbol · Nodos 27 a 51')
    cuadro(datos[0], '8%,9%,17%,14%,32%,20%',datos[i+1:i+27])
with open('pruebas/resultados.csv',encoding='utf-8-sig') as f:
    resultados=list(csv.DictReader(f))
for j, solver in enumerate(['highs','cbc','gecode']):
    pagina(('# Anexo B · Batería experimental\n\n' if j==0 else '') +
           '## '+['HiGHS','COIN-BC','Gecode'][j]+' · 37 instancias\n\nO = óptimo probado. F = solución factible sin certificado. El tiempo se expresa en segundos. Mov. cuenta pasos entre opiniones.')
    filas = [[r[k] if k!='estado' else r[k][0] for k in
              ['instancia','n','m','estado','polarizacion','costo','movimientos','tiempo_s','nodos']]
             for r in resultados if r['solver']==solver]
    partes.append('#set table(inset: 3.8pt)\n')
    cuadro(['Instancia','n','m','Est.','Pol.','Costo','Mov.','Tiempo','Nodos'],
           '18%,8%,6%,7%,12%,14%,8%,11%,16%',filas)

pdf = typst.compile('\n'.join(partes).encode(),root=str(ROOT))
(ROOT/'Informe.pdf').write_bytes(pdf)
