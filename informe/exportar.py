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
#set text(font: ("Times New Roman", "Liberation Serif"), size: 11.5pt, lang: "es", fill: rgb("192f40"))
#set page(paper: "a4", margin: (x: 19mm, y: 19mm),
 header: context if counter(page).get().first() > 2 {
 text(size: 9pt, fill: verde)[MINPOL #h(1fr) ANÁLISIS DE ALGORITMOS II]
 line(length: 100%,stroke: 0.5pt + verde)
 }, footer: context if counter(page).get().first() > 1 {
 align(center, counter(page).display("1"))
 })
#set par(leading: .58em, justify:true)
#show heading: set text(fill: azul)
#show heading.where(level:1): set text(size: 18pt)
#show heading.where(level:2): set text(size: 14pt,fill: verde)
#set table(stroke: none, inset: 4pt, fill: (x,y)=> if y==0 {azul} else if calc.odd(y) {rgb("eaf3f5")})
#show table.cell.where(y:0): set text(fill:white, weight:"bold")
#show table: set text(size: 10.5pt)
#show table: set par(justify:false)
#show outline.entry.where(level: 1): set text(weight:"bold",fill:azul)
#show raw: set text(font:"Liberation Serif",size:11pt)
#show figure.caption: set text(size:10.5pt, style:"italic")
#show figure.caption: set par(justify:false)
#set figure(gap: 5pt)
#let salto = pagebreak(weak:true)
#align(center)[
#v(13mm)
#text(size:18pt, weight:"bold")[Universidad del Valle]
#v(3mm)
#text(size:14pt)[Escuela de Ingeniería de Sistemas y Computación]
#v(3mm)
#text(size:13pt)[Análisis de Algoritmos II]
#v(1fr)
#text(size:13pt,fill:verde,weight:"bold")[PROYECTO II]
#v(6mm)
#text(size:25pt,fill:azul,weight:"bold")[Minimización de la polarización\ en una población]
#v(4mm)
#text(size:16pt)[MinPol]
#v(1fr)
#text(size:13pt,weight:"bold")[Integrantes]
#v(5mm)
#grid(columns: (auto,auto), column-gutter: 12mm, row-gutter: 3mm, align: (left,center),
[Carlos Manuel Villamil Grisales],[2257751],
[Sebastián Saldaña],[2410214],
[Sebastián Marulanda],[2410241],
[Mateo Noguera],[2342673])
#v(1fr)
#text(size:13pt)[Periodo académico 2026-II]
#v(10mm)
]
#salto
#outline(title:[Índice],depth:2)
''']


def leer(nombre):
    return Path('informe', nombre + '.md').read_text(encoding='utf8')


# Anchos relativos según el encabezado de cada tabla.
ANCHOS = {
    'Símbolo': (15, 29, 56), 'Variable': (15, 29, 56),
    'Entradas no nulas': (13, 23, 18, 10, 18, 18),
    'Condición evaluada': (12, 60, 28),
    'Característica': (13, 10, 10, 16, 51),
    'Estado final': (30, 20, 20, 30),
    'Referencia': (15, 16, 13, 23, 18, 15),
    'Media (s)': (15, 13, 13, 14, 13, 16, 16),
}
ANCHO_FIGURA = {
    'gui_entrada': 95, 'gui_resultado': 92, 'gecode_perfilador': 78,
    'arbol_bnb': 97, 'tiempo_por_instancia': 78,
}


def texto(md):
    if not md.strip():
        return
    t = pypandoc.convert_text(md, 'typst', format='markdown',
                              extra_args=['--wrap=none'])
    def ajustar(match):
        for titulo, anchos in ANCHOS.items():
            if f'[{titulo}]' in match.group():
                columnas = ', '.join(f'{a}%' for a in anchos)
                return match.group().replace(match[1], columnas, 1)
        return match.group()

    t = re.sub(r'columns: \(([^)]+)\),.*?table.header\(.*?\),', ajustar, t, flags=re.S)
    partes.append(t.replace('table.hline(),', ''))


def seccion(md):
    """Conserva las leyendas Markdown y numera todas las figuras en Typst."""
    for pagina in md.split('<!-- página -->'):
        partes.append('#salto')
        for bloque in re.split(r'(^!\[.*?\]\(figuras/.*?\.png\)$)', pagina, flags=re.M):
            figura = re.fullmatch(r'!\[(.*?)\]\(figuras/(.*?)\.png\)', bloque)
            if not figura:
                texto(bloque)
                continue
            pie, nombre = figura.groups()
            ancho = ANCHO_FIGURA.get(nombre, 77)
            partes.append(f'#figure(image("informe/figuras/{nombre}.png", '
                          f'width: {ancho}%), caption: [{pie}])')


for nombre in ('modelo', 'ejercicio_2_4', 'implementacion', 'bnb', 'analisis', 'validacion'):
    seccion(leer(nombre).split('<!-- reproducción -->')[0])

anexo_b, tabla = leer('bnb').split('<!-- anexo -->')[1].split('### Registro de los nodos')
seccion(anexo_b)


def cuadro(titulos, anchos, filas):
    def fila(datos):
        return ','.join('[' + v.replace('[',r'\[').replace(']',r'\]') + ']' for v in datos)
    partes.append('\n#table(columns: ('+anchos+'),table.header('+fila(titulos)+'),\n'+
                  ',\n'.join(map(fila,filas))+')\n')

datos = [[x.strip() for x in l.strip('|').split('|')] for l in tabla.splitlines() if l.startswith('| ')]
if [fila[0] for fila in datos[1:]] != [str(n) for n in range(1, 52)]:
    raise ValueError('Se esperaban los nodos 1 a 51 en orden')
partes.append('#set table(inset: 5.5pt)')
for i, fin in ((0, 26), (26, 51)):
    seccion(f"## B.{2 + i // 26} Registro de los nodos {i+1} a {fin}\n\n"
            "La cota LP es el mínimo de la relajación. La última columna muestra el incumbente tras procesar el nodo. Un guion indica ausencia de valor.")
    cuadro(datos[0], '8%,9%,18%,13%,32%,20%', datos[i+1:fin+1])

seccion(leer('bateria'))
with open('pruebas/resultados.csv',encoding='utf-8-sig') as f:
    resultados=list(csv.DictReader(f))
def orden(fila):
    nombre = fila['instancia']
    if nombre == 'ejemplo_2_4':
        return 0, 0
    for grupo, prefijo in enumerate(('MinPol', 'Prueba', 'inst'), 1):
        if nombre.startswith(prefijo):
            return grupo, int(nombre[len(prefijo):])
    return 4, nombre


campos = ['instancia', 'n', 'm', 'estado', 'polarizacion', 'costo',
          'movimientos', 'tiempo_s', 'nodos']
partes.append('#set table(inset: 4.5pt)')
for j, (solver, titulo) in enumerate([('highs', 'HiGHS'), ('cbc', 'COIN-BC'),
                                       ('gecode', 'Gecode')], 3):
    serie = sorted((r for r in resultados if r['solver'] == solver), key=orden)
    if len(serie) != 37 or len({r['instancia'] for r in serie}) != 37:
        raise ValueError(f'Se esperaban 37 instancias distintas para {titulo}')
    seccion(f'## C.{j} {titulo} · 37 instancias\n\n'
            'O indica óptimo probado y F, solución factible sin certificado. '
            'El tiempo se expresa en segundos. Mov. cuenta pasos entre opiniones.')
    filas = [[r[k] if k != 'estado' else r[k][0] for k in campos] for r in serie]
    cuadro(['Instancia', 'n', 'm', 'Est.', 'Pol.', 'Costo', 'Mov.', 'Tiempo', 'Nodos'],
           '18%,8%,6%,7%,12%,14%,8%,11%,16%', filas)

pdf = typst.compile('\n'.join(partes).encode(),root=str(ROOT))
(ROOT/'Informe.pdf').write_bytes(pdf)
