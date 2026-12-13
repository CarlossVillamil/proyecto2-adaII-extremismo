"""Interfaz gráfica MinPol (Python + tkinter).

Ejecutar (desde cualquier carpeta):
    python ProyectoGUIFuentes/app.py        (en Windows también: py ProyectoGUIFuentes/app.py)

Flujo del botón "Resolver":
    datos de la pantalla -> DatosProyecto.dzn -> minizinc Proyecto.mzn -> resultados en pantalla

Atajos: F5 = Resolver, Esc = Cancelar.
"""
from __future__ import annotations

import datetime
import queue
import sys
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import minpol_io as io

# En Windows con zoom 125-150 %: pedir píxeles reales para que el texto no se vea
# borroso; tkinter escala las fuentes según los DPI del monitor.
if sys.platform == "win32":
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

EJEMPLO = io.parse_mpl("""20
5
12,4,0,4,0
0,0.25,0.5,0.75,1
1,2,1,1,3
0,2,4,5,7
1,0,3,4,6
3,2,0,2,4
4,2,1,0,2
8,5,3,2,0
20
18
""")

GRID_MAX = 25            # con m mayor la tabla de casillas se vuelve lenta: se usa el modo texto
COLOR_INI = "#9AA5B1"
COLOR_FIN = "#B3141B"
COLOR_OK = "#1B7F3B"
COLOR_AVISO = "#B26B00"
BG_OK = "white"
BG_MAL = "#F8D0D3"

ESTADOS = {
    "OPTIMO": ("Óptimo", COLOR_OK),
    "FACTIBLE": ("Factible (no probado óptimo)", COLOR_AVISO),
    "INSATISFACTIBLE": ("Sin solución", COLOR_FIN),
    "DESCONOCIDO": ("Sin respuesta del solver", COLOR_FIN),
    "ERROR": ("Error", COLOR_FIN),
    "CANCELADO": ("Cancelado", COLOR_AVISO),
}


def _num(texto: str, tipo):
    """Convierte el texto de una casilla (acepta coma decimal). Lanza ValueError."""
    t = texto.strip().replace(",", ".")
    if tipo is int:
        x = float(t)
        if x != int(x):
            raise ValueError
        return int(x)
    return float(t)


# Reglas por casilla: (tipo, condición, mensaje si falla)
REGLAS = {
    "p": (int, lambda x: x >= 0, "debe ser un entero ≥ 0"),
    "v": (float, lambda x: 0 <= x <= 1, "debe ser un número entre 0 y 1"),
    "ce": (float, lambda x: x >= 0, "debe ser un número ≥ 0"),
    "c": (float, lambda x: x >= 0, "debe ser un número ≥ 0"),
    "cdiag": (float, lambda x: x == 0, "la diagonal debe ser 0"),
    "ct": (float, lambda x: x >= 0, "debe ser un número ≥ 0"),
    "maxM": (int, lambda x: x >= 0, "debe ser un entero ≥ 0"),
}


class ScrollFrame(ttk.Frame):
    """Frame con barras de desplazamiento (para matrices grandes)."""

    def __init__(self, master, **kw):
        super().__init__(master, **kw)
        self.canvas = tk.Canvas(self, highlightthickness=0)
        sy = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        sx = ttk.Scrollbar(self, orient="horizontal", command=self.canvas.xview)
        self.interior = ttk.Frame(self.canvas)
        self.interior.bind("<Configure>",
                           lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.create_window((0, 0), window=self.interior, anchor="nw")
        self.canvas.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        sy.grid(row=0, column=1, sticky="ns")
        sx.grid(row=1, column=0, sticky="ew")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        # rueda del mouse (Shift + rueda = horizontal) cuando el puntero está encima
        self.bind("<Enter>", lambda e: self.bind_all("<MouseWheel>", self._rueda))
        self.bind("<Leave>", lambda e: self.unbind_all("<MouseWheel>"))

    def _rueda(self, e):
        paso = -1 if e.delta > 0 else 1
        if e.state & 0x0001:
            self.canvas.xview_scroll(paso, "units")
        else:
            self.canvas.yview_scroll(paso, "units")


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("MinPol - Minimizar la polarización")
        esc = max(1.0, self.winfo_fpixels("1i") / 96)           # 1.25 / 1.5 con zoom de Windows
        w = min(int(1250 * esc), int(self.winfo_screenwidth() * 0.95))
        h = min(int(760 * esc), int(self.winfo_screenheight() * 0.88))
        self.geometry(f"{w}x{h}")
        self.minsize(min(int(1000 * esc), w), min(int(600 * esc), h))

        self.cola: queue.Queue = queue.Queue()
        self.m = tk.IntVar(value=EJEMPLO.m)
        self.solver = tk.StringVar(value="highs")
        self.limite = tk.StringVar(value="60")
        self.n_txt = tk.StringVar()
        self.estado = tk.StringVar(value="Listo.")
        self.modo = tk.StringVar(value="tabla")      # "tabla" o "texto"
        self.ultimo: io.Resultado | None = None
        self.inst_actual: io.Instancia | None = None
        self.proc = None                              # proceso de MiniZinc en curso
        self.cancelar_pedido = False
        self.t_inicio = 0.0
        self.e_p, self.e_v, self.e_ce, self.e_c = [], [], [], []

        self._construir()
        self.cargar_instancia(EJEMPLO)
        self.bind("<F5>", lambda e: self.resolver())
        self.bind("<Escape>", lambda e: self.cancelar())
        self.protocol("WM_DELETE_WINDOW", self.cerrar)

    # ------------------------------------------------------------------ UI
    def _construir(self):
        estilo = ttk.Style(self)
        if "vista" in estilo.theme_names():
            estilo.theme_use("vista")
        estilo.configure("Big.TButton", font=("Segoe UI", 10, "bold"), padding=6)
        estilo.configure("Val.TLabel", font=("Segoe UI", 14, "bold"))
        estilo.configure("Est.TLabel", font=("Segoe UI", 12, "bold"))

        barra = ttk.Frame(self, padding=6)
        barra.pack(fill="x")
        ttk.Button(barra, text="Abrir .mpl / .dzn", command=self.abrir).pack(side="left")
        ttk.Button(barra, text="Guardar .mpl", command=self.guardar).pack(side="left", padx=4)
        ttk.Button(barra, text="Cargar ejemplo 2.4",
                   command=lambda: self.cargar_instancia(EJEMPLO)).pack(side="left")
        ttk.Separator(barra, orient="vertical").pack(side="left", fill="y", padx=10)
        ttk.Label(barra, text="Solver:").pack(side="left")
        ttk.Combobox(barra, textvariable=self.solver, values=io.SOLVERS, width=8,
                     state="readonly").pack(side="left", padx=4)
        ttk.Label(barra, text="Límite (s):").pack(side="left")
        ttk.Entry(barra, textvariable=self.limite, width=6).pack(side="left", padx=4)
        self.btn = ttk.Button(barra, text="▶  Resolver", style="Big.TButton", command=self.resolver)
        self.btn.pack(side="left", padx=(10, 4))
        self.btn_cancelar = ttk.Button(barra, text="■  Cancelar", command=self.cancelar)
        self.btn_cancelar.pack(side="left")
        self.btn_cancelar.state(["disabled"])
        ttk.Separator(barra, orient="vertical").pack(side="left", fill="y", padx=10)
        self.btn_guardar_res = ttk.Button(barra, text="Guardar resultado", command=self.guardar_resultado)
        self.btn_guardar_res.pack(side="left")
        self.btn_guardar_res.state(["disabled"])

        cuerpo = ttk.PanedWindow(self, orient="horizontal")
        cuerpo.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        self.cuerpo = cuerpo
        # mitad y mitad al abrir, cuando la ventana ya tenga su tamaño real
        self.after(100, self._centrar_divisor)

        # ---------------- Entrada
        izq = ttk.LabelFrame(cuerpo, text="Entrada", padding=6)
        cuerpo.add(izq, weight=1)
        self.izq = izq

        fila0 = ttk.Frame(izq)
        fila0.pack(fill="x")
        ttk.Label(fila0, text="Editar como:").pack(side="left")
        ttk.Radiobutton(fila0, text="Tabla", value="tabla", variable=self.modo,
                        command=self._cambiar_modo).pack(side="left", padx=4)
        ttk.Radiobutton(fila0, text="Texto (.mpl)", value="texto", variable=self.modo,
                        command=self._cambiar_modo).pack(side="left")

        self.fila_m = ttk.Frame(izq)
        ttk.Label(self.fila_m, text="m (opiniones):").pack(side="left")
        ttk.Spinbox(self.fila_m, from_=1, to=200, textvariable=self.m, width=5).pack(side="left", padx=4)
        ttk.Button(self.fila_m, text="Cambiar m", command=self.redimensionar).pack(side="left")
        ttk.Label(self.fila_m, textvariable=self.n_txt, foreground="#555").pack(side="left", padx=12)

        self.fila_ct = ttk.Frame(izq)
        ttk.Label(self.fila_ct, text="Costo máximo ct:").pack(side="left")
        self.e_ct = self._entry(self.fila_ct, "ct", width=10)
        self.e_ct.pack(side="left", padx=4)
        ttk.Label(self.fila_ct, text="Movimientos máx. MaxMovs:").pack(side="left", padx=(12, 0))
        self.e_maxM = self._entry(self.fila_ct, "maxM", width=8)
        self.e_maxM.pack(side="left", padx=4)

        self.contenedor = ttk.Frame(izq)
        self.tabla = ScrollFrame(self.contenedor)
        self.marco_texto = ttk.Frame(self.contenedor)
        ttk.Label(self.marco_texto, foreground="#555", justify="left",
                  text="Formato del enunciado (sección 3.1): n, m, p, v, ce, las m filas de costos, "
                       "ct y MaxMovs; valores separados por comas.").pack(fill="x")
        self.txt_mpl = tk.Text(self.marco_texto, font=("Consolas", 10), wrap="none", undo=True)
        sy = ttk.Scrollbar(self.marco_texto, orient="vertical", command=self.txt_mpl.yview)
        sx = ttk.Scrollbar(self.marco_texto, orient="horizontal", command=self.txt_mpl.xview)
        self.txt_mpl.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
        sx.pack(side="bottom", fill="x")
        sy.pack(side="right", fill="y")
        self.txt_mpl.pack(fill="both", expand=True)

        self.lbl_errores = tk.Label(izq, fg=COLOR_FIN, justify="left", anchor="w",
                                    font=("Segoe UI", 9))
        self.lbl_ayuda = ttk.Label(izq, foreground="#666", justify="left",
                                   text="p: personas por opinión · v: valor de la opinión en [0,1] · "
                                        "ce: costo extra si la opinión destino estaba vacía · "
                                        "c[i][j]: costo de mover una persona de i a j")
        izq.bind("<Configure>", lambda e: self._ajustar_textos(e.width))

        # ---------------- Resultados
        der = ttk.LabelFrame(cuerpo, text="Resultados", padding=6)
        cuerpo.add(der, weight=1)
        tarjetas = ttk.Frame(der)
        tarjetas.pack(fill="x")
        self.val = {}
        celdas = [("pol", "Polarización"), ("costo", "Costo (usado / ct)"), ("movs", "Movimientos (/ máx.)"),
                  ("med", "Mediana"), ("tiempo", "Tiempo"), ("nodos", "Nodos B&B")]
        for i, (k, t) in enumerate(celdas):
            f = ttk.Frame(tarjetas, padding=(8, 2))
            f.grid(row=i // 3, column=i % 3, sticky="w")
            ttk.Label(f, text=t, foreground="#666").pack(anchor="w")
            self.val[k] = ttk.Label(f, text="-", style="Val.TLabel")
            self.val[k].pack(anchor="w")
        for col in range(3):
            tarjetas.columnconfigure(col, weight=1, uniform="tarjetas")
        f = ttk.Frame(tarjetas, padding=(8, 4))
        f.grid(row=2, column=0, columnspan=3, sticky="w")
        ttk.Label(f, text="Estado:", foreground="#666").pack(side="left")
        self.val["est"] = ttk.Label(f, text="-", style="Est.TLabel")
        self.val["est"].pack(side="left", padx=6)

        nb = ttk.Notebook(der)
        nb.pack(fill="both", expand=True, pady=6)
        f_mov = ttk.Frame(nb, padding=4)
        nb.add(f_mov, text="Movimientos")
        self.arbol = ttk.Treeview(f_mov, columns=("de", "a", "cant", "costo", "movs"),
                                  show="headings", height=8)
        for col, txt in [("de", "De opinión"), ("a", "A opinión"), ("cant", "Personas"),
                         ("costo", "Costo"), ("movs", "Movimientos")]:
            self.arbol.heading(col, text=txt)
            self.arbol.column(col, width=60, minwidth=50, anchor="center", stretch=True)
        sb = ttk.Scrollbar(f_mov, orient="vertical", command=self.arbol.yview)
        self.arbol.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.arbol.pack(fill="both", expand=True)
        f_graf = ttk.Frame(nb, padding=4)
        nb.add(f_graf, text="Distribución")
        self.lienzo = tk.Canvas(f_graf, bg="white", highlightthickness=0)
        self.lienzo.pack(fill="both", expand=True)
        self.lienzo.bind("<Configure>", lambda e: self.dibujar_barras())
        f_x = ttk.Frame(nb, padding=4)
        nb.add(f_x, text="Matriz x[i,j]")
        self.txt_x = tk.Text(f_x, font=("Consolas", 10), height=10, wrap="none")
        self.txt_x.pack(fill="both", expand=True)
        f_raw = ttk.Frame(nb, padding=4)
        nb.add(f_raw, text="Salida MiniZinc")
        self.txt_raw = tk.Text(f_raw, font=("Consolas", 9), height=10)
        self.txt_raw.pack(fill="both", expand=True)
        self.nb = nb

        ttk.Label(self, textvariable=self.estado, relief="sunken", anchor="w",
                  padding=(6, 2)).pack(fill="x", side="bottom")

    def _centrar_divisor(self, intento: int = 0):
        """Pone el divisor Entrada/Resultados a la mitad. Si Windows todavía no ha
        dibujado la ventana (ancho ~0), reintenta: nunca deja un panel con ancho 0."""
        ancho = self.cuerpo.winfo_width()
        if ancho < 400:
            if intento < 50:
                self.after(100, lambda: self._centrar_divisor(intento + 1))
            return
        self.cuerpo.sashpos(0, ancho // 2)

    def _ajustar_textos(self, ancho: int):
        self.lbl_errores.configure(wraplength=max(200, ancho - 20))
        self.lbl_ayuda.configure(wraplength=max(200, ancho - 20))

    def _entry(self, padre, regla: str, width=7, i=None, j=None) -> tk.Entry:
        """Casilla que se pone roja si su valor no cumple la regla."""
        e = tk.Entry(padre, width=width, justify="center", relief="solid", bd=1, bg=BG_OK)
        e._regla, e._i, e._j = regla, i, j
        e.bind("<KeyRelease>", lambda ev: self._revisar_casilla(e))
        return e

    def _mostrar_layout(self):
        """Muestra los controles de la entrada según el modo (tabla o texto)."""
        for w in (self.fila_m, self.fila_ct, self.contenedor, self.lbl_errores, self.lbl_ayuda):
            w.pack_forget()
        self.tabla.pack_forget()
        self.marco_texto.pack_forget()
        if self.modo.get() == "tabla":
            self.fila_m.pack(fill="x", pady=(4, 0))
            self.fila_ct.pack(fill="x", pady=4)
            self.tabla.pack(fill="both", expand=True)
        else:
            self.marco_texto.pack(fill="both", expand=True)
        self.contenedor.pack(fill="both", expand=True, pady=4)
        self.lbl_errores.pack(fill="x")
        if self.modo.get() == "tabla":
            self.lbl_ayuda.pack(fill="x")

    # ------------------------------------------------------- tabla de datos
    def _crear_grilla(self, m: int):
        for w in self.tabla.interior.winfo_children():
            w.destroy()
        g = self.tabla.interior
        self.e_p, self.e_v, self.e_ce = [], [], []
        self.e_c = [[None] * m for _ in range(m)]
        negrita = ("Segoe UI", 9, "bold")

        ttk.Label(g, text="").grid(row=0, column=0)
        for j in range(m):
            ttk.Label(g, text=f"op {j + 1}", font=negrita).grid(row=0, column=j + 1)
        for r, (nombre, lista) in enumerate([("p", self.e_p), ("v", self.e_v), ("ce", self.e_ce)], 1):
            ttk.Label(g, text=nombre, font=negrita).grid(row=r, column=0, sticky="e", padx=4)
            for j in range(m):
                e = self._entry(g, nombre, j=j)
                e.grid(row=r, column=j + 1, padx=1, pady=1)
                lista.append(e)
        ttk.Label(g, text="c[i][j]", font=negrita).grid(row=4, column=0, sticky="e", padx=4, pady=(8, 0))
        for i in range(m):
            ttk.Label(g, text=f"op {i + 1}", font=negrita).grid(row=5 + i, column=0, sticky="e", padx=4)
            for j in range(m):
                e = self._entry(g, "cdiag" if i == j else "c", i=i, j=j)
                e.grid(row=5 + i, column=j + 1, padx=1, pady=1)
                self.e_c[i][j] = e

    @staticmethod
    def _set(e: tk.Entry, val):
        e.delete(0, "end")
        e.insert(0, f"{val:g}" if isinstance(val, float) else str(val))

    def cargar_instancia(self, inst: io.Instancia):
        self.limpiar_resultados()
        self.m.set(inst.m)
        self._set(self.e_ct, float(inst.ct))
        self._set(self.e_maxM, inst.maxM)
        if inst.m > GRID_MAX:
            self.modo.set("texto")
            self._poner_texto(io.a_mpl(inst))
            self._mostrar_layout()
            self._mostrar_errores(inst.validar())
            self.estado.set(f"m = {inst.m} es grande: los datos se muestran en modo texto.")
            return
        self.modo.set("tabla")
        self._crear_grilla(inst.m)
        for j in range(inst.m):
            self._set(self.e_p[j], inst.p[j])
            self._set(self.e_v[j], float(inst.v[j]))
            self._set(self.e_ce[j], float(inst.ce[j]))
            for i in range(inst.m):
                self._set(self.e_c[i][j], float(inst.c[i][j]))
        self._mostrar_layout()
        self._revisar_tabla()

    def redimensionar(self):
        """Cambia m conservando los datos que ya estaban escritos."""
        try:
            nuevo = int(self.m.get())
            assert nuevo >= 1
        except Exception:
            messagebox.showerror("m inválido", "m debe ser un entero >= 1")
            return
        if nuevo > GRID_MAX and not messagebox.askyesno(
                "m grande", f"Con m = {nuevo} la tabla tendrá {nuevo * nuevo} casillas de costos y "
                            "puede ir lenta.\n\nPara instancias grandes es más cómodo el modo "
                            "Texto o abrir un archivo.\n\n¿Crear la tabla de todos modos?"):
            return
        viejo = len(self.e_p)
        datos = {
            "p": [e.get() for e in self.e_p], "v": [e.get() for e in self.e_v],
            "ce": [e.get() for e in self.e_ce],
            "c": [[self.e_c[i][j].get() for j in range(viejo)] for i in range(viejo)],
        }
        self.config(cursor="watch")
        self.update_idletasks()
        self._crear_grilla(nuevo)
        for j in range(nuevo):
            for k, lista in (("p", self.e_p), ("v", self.e_v), ("ce", self.e_ce)):
                lista[j].insert(0, datos[k][j] if j < viejo else "0")
            for i in range(nuevo):
                val = datos["c"][i][j] if i < viejo and j < viejo else "0"
                self.e_c[i][j].insert(0, val)
        self.config(cursor="")
        self.limpiar_resultados()
        self._revisar_tabla()

    # ------------------------------------------------------- modo texto
    def _poner_texto(self, texto: str):
        self.txt_mpl.delete("1.0", "end")
        self.txt_mpl.insert("1.0", texto)

    def _tabla_a_texto(self) -> str:
        """Texto .mpl con lo que hay escrito en la tabla (aunque tenga errores)."""
        def fila(lista):
            return ",".join(e.get().strip() for e in lista)
        try:
            n = str(sum(_num(e.get(), int) for e in self.e_p))
        except ValueError:
            n = "?"
        lineas = [n, str(len(self.e_p)), fila(self.e_p), fila(self.e_v), fila(self.e_ce)]
        lineas += [fila(f) for f in self.e_c]
        lineas += [self.e_ct.get().strip(), self.e_maxM.get().strip()]
        return "\n".join(lineas) + "\n"

    def _cambiar_modo(self):
        if self.modo.get() == "texto":
            self._poner_texto(self._tabla_a_texto())
            self._mostrar_layout()
            self._mostrar_errores([])
            return
        # texto -> tabla
        try:
            inst = io.parse_mpl(self.txt_mpl.get("1.0", "end"))
        except ValueError as ex:
            self.modo.set("texto")
            self._mostrar_errores([f"No se puede pasar a tabla: {ex}"])
            return
        if inst.m > GRID_MAX and not messagebox.askyesno(
                "m grande", f"m = {inst.m}: la tabla tendrá {inst.m * inst.m} casillas de costos y "
                            "puede ir lenta. ¿Mostrarla de todos modos?"):
            self.modo.set("texto")
            return
        self.config(cursor="watch")
        self.update_idletasks()
        self.m.set(inst.m)
        self._set(self.e_ct, float(inst.ct))
        self._set(self.e_maxM, inst.maxM)
        self._crear_grilla(inst.m)
        for j in range(inst.m):
            self._set(self.e_p[j], inst.p[j])
            self._set(self.e_v[j], float(inst.v[j]))
            self._set(self.e_ce[j], float(inst.ce[j]))
            for i in range(inst.m):
                self._set(self.e_c[i][j], float(inst.c[i][j]))
        self.config(cursor="")
        self._mostrar_layout()
        self._revisar_tabla()

    # ------------------------------------------------------- validación
    @staticmethod
    def _nombre(e: tk.Entry) -> str:
        if e._regla in ("c", "cdiag"):
            return f"c[{e._i + 1}][{e._j + 1}]"
        if e._regla in ("p", "v", "ce"):
            return f"{e._regla}[{e._j + 1}]"
        return "MaxMovs" if e._regla == "maxM" else e._regla

    def _error_casilla(self, e: tk.Entry) -> str | None:
        tipo, ok, msg = REGLAS[e._regla]
        texto = e.get().strip()
        if not texto:
            return f"{self._nombre(e)}: está vacía"
        try:
            x = _num(texto, tipo)
        except ValueError:
            return f"{self._nombre(e)}: '{texto}' no es un número válido" + \
                   (" (debe ser entero)" if tipo is int else "")
        return None if ok(x) else f"{self._nombre(e)}: {msg}"

    def _revisar_casilla(self, e: tk.Entry):
        e.configure(bg=BG_MAL if self._error_casilla(e) else BG_OK)
        if e._regla == "p":
            self._actualizar_n()

    def _todas_las_casillas(self):
        yield from self.e_p
        yield from self.e_v
        yield from self.e_ce
        for f in self.e_c:
            yield from f
        yield self.e_ct
        yield self.e_maxM

    def _revisar_tabla(self) -> list[str]:
        """Pinta de rojo las casillas inválidas y muestra la lista de errores."""
        errores = []
        for e in self._todas_las_casillas():
            err = self._error_casilla(e)
            e.configure(bg=BG_MAL if err else BG_OK)
            if err:
                errores.append(err)
        n = self._actualizar_n()
        if n == 0:
            errores.append("n = suma de p es 0: debe haber al menos una persona")
            for e in self.e_p:
                e.configure(bg=BG_MAL)
        self._mostrar_errores(errores)
        return errores

    def _mostrar_errores(self, errores: list[str]):
        if not errores:
            self.lbl_errores.configure(text="")
            return
        mostrar = errores[:8]
        extra = f"\n… y {len(errores) - 8} errores más" if len(errores) > 8 else ""
        self.lbl_errores.configure(text="⚠ " + "\n⚠ ".join(mostrar) + extra)

    def _actualizar_n(self) -> int | None:
        try:
            n = sum(_num(e.get(), int) for e in self.e_p)
            self.n_txt.set(f"n = suma(p) = {n}")
            return n
        except ValueError:
            self.n_txt.set("n = ?")
            return None

    def leer_pantalla(self) -> io.Instancia:
        """Instancia con los datos de la pantalla. Lanza ValueError (y señala los errores)."""
        if self.modo.get() == "texto":
            try:
                inst = io.parse_mpl(self.txt_mpl.get("1.0", "end"))
            except ValueError as ex:
                self._mostrar_errores([str(ex)])
                raise
        else:
            if self._revisar_tabla():
                raise ValueError("hay casillas inválidas (marcadas en rojo)")
            p = [_num(e.get(), int) for e in self.e_p]
            m = len(p)
            inst = io.Instancia(
                sum(p), m, p, [_num(e.get(), float) for e in self.e_v],
                [_num(e.get(), float) for e in self.e_ce],
                [[_num(self.e_c[i][j].get(), float) for j in range(m)] for i in range(m)],
                _num(self.e_ct.get(), float), _num(self.e_maxM.get(), int))
        errores = inst.validar()
        if inst.n < 1:
            errores.append("n debe ser al menos 1 (hay 0 personas)")
        self._mostrar_errores(errores)
        if errores:
            raise ValueError("; ".join(errores))
        return inst

    # ------------------------------------------------------------ archivos
    def abrir(self):
        ruta = filedialog.askopenfilename(
            title="Abrir instancia", initialdir=io.RAIZ / "DatosProyecto",
            filetypes=[("Instancias MinPol", "*.mpl *.dzn"), ("Entrada del enunciado", "*.mpl"),
                       ("Datos MiniZinc", "*.dzn"), ("Todos", "*.*")])
        if not ruta:
            return
        try:
            if Path(ruta).suffix.lower() == ".dzn":
                inst = io.leer_dzn(ruta, validar=False)
            else:
                inst = io.leer_mpl(ruta)
        except Exception as ex:
            messagebox.showerror("No se pudo leer el archivo", str(ex))
            return
        self.cargar_instancia(inst)
        self.estado.set(f"Cargado: {ruta}  (n = {inst.n}, m = {inst.m})")

    def guardar(self):
        try:
            inst = self.leer_pantalla()
        except ValueError as ex:
            self.estado.set(f"No se guardó: {ex}")
            return
        ruta = filedialog.asksaveasfilename(
            title="Guardar instancia", defaultextension=".mpl",
            initialdir=io.RAIZ / "MisInstancias", filetypes=[("Instancias MinPol", "*.mpl")])
        if ruta:
            io.escribir_mpl(inst, ruta)
            self.estado.set(f"Guardado: {ruta}")

    def guardar_resultado(self):
        r, inst = self.ultimo, self.inst_actual
        if r is None or inst is None:
            return
        ruta = filedialog.asksaveasfilename(
            title="Guardar resultado", defaultextension=".txt", initialdir=io.RAIZ,
            initialfile="resultado_minpol.txt", filetypes=[("Texto", "*.txt")])
        if not ruta:
            return
        est = ESTADOS.get(r.estado, (r.estado, ""))[0]
        lineas = [
            "MinPol - resultado",
            f"Fecha: {datetime.datetime.now():%Y-%m-%d %H:%M:%S}",
            f"Solver: {self.solver_usado} · límite {self.limite_usado:g} s",
            "",
            "== Resumen ==",
            f"Estado: {est}",
        ]
        if r.polarizacion is not None:
            lineas += [
                f"Polarización: {r.polarizacion:.4f}",
                f"Costo: {r.costo:.4f} (máximo ct = {inst.ct:g})",
                f"Movimientos: {r.movimientos} (máximo MaxMovs = {inst.maxM})",
                f"Mediana: {r.mediana:g}",
                f"Distribución inicial: {r.p_inicial}",
                f"Distribución final:   {r.p_final}",
            ]
        lineas += [f"Tiempo: {r.tiempo:.2f} s",
                   f"Nodos: {r.estadisticas.get('nodes', '-')}", ""]
        movs = self._movimientos(r, inst)
        if movs:
            lineas.append("== Movimientos (de -> a: personas, costo, movimientos) ==")
            lineas += [f"op{i} -> op{j}: {q} personas, costo {cu:.2f}, {mv} movimientos"
                       for i, j, q, cu, mv in movs]
            lineas.append("")
        lineas += ["== Instancia (.mpl) ==", io.a_mpl(inst), "== Salida de MiniZinc ==",
                   r.salida or r.error]
        Path(ruta).write_text("\n".join(lineas), encoding="utf-8")
        self.estado.set(f"Resultado guardado en {ruta}")

    # ------------------------------------------------------------ resolver
    def _asegurar_minizinc(self) -> bool:
        if io.buscar_minizinc():
            return True
        if not messagebox.askyesno(
                "MiniZinc no encontrado",
                "No se encontró MiniZinc en el PATH ni en las carpetas de instalación usuales.\n\n"
                "¿Quiere buscar el ejecutable (minizinc.exe) a mano?"):
            return False
        ruta = filedialog.askopenfilename(
            title="Seleccione minizinc.exe",
            filetypes=[("MiniZinc", "minizinc.exe minizinc"), ("Todos", "*.*")])
        if not ruta:
            return False
        io.MINIZINC_RUTA = ruta          # se recuerda mientras la ventana esté abierta
        self.estado.set(f"Usando MiniZinc: {ruta}")
        return True

    def resolver(self):
        if self.proc is not None or "disabled" in self.btn.state():
            return
        try:
            inst = self.leer_pantalla()
        except ValueError as ex:
            self.estado.set(f"Corrija los datos antes de resolver: {ex}")
            self.bell()
            return
        try:
            limite = float(self.limite.get().replace(",", "."))
            assert limite > 0
        except Exception:
            messagebox.showerror("Límite inválido", "El límite de tiempo debe ser un número de segundos > 0.")
            return
        if not self._asegurar_minizinc():
            return
        self.limpiar_resultados()
        self.btn.state(["disabled"])
        self.btn_cancelar.state(["!disabled"])
        self.inst_actual = inst
        self.solver_usado = self.solver.get()   # leer variables tkinter solo en el hilo principal
        self.limite_usado = limite
        self.cancelar_pedido = False
        self.proc = None
        self.t_inicio = time.perf_counter()
        self.val["est"].configure(text="Resolviendo…", foreground="")
        threading.Thread(target=self._trabajo, args=(inst, self.solver_usado, limite),
                         daemon=True).start()
        self.after(150, self._esperar)

    def _trabajo(self, inst, solver, limite):
        """Corre en otro hilo: no toca la interfaz, solo deja el resultado en la cola."""
        try:
            r = io.resolver(inst, solver, limite, al_iniciar=self._al_iniciar)
        except Exception as ex:                       # no dejar la GUI bloqueada
            r = io.Resultado(estado="ERROR", error=f"Error inesperado: {ex}")
        self.cola.put(r)

    def _al_iniciar(self, proc):
        self.proc = proc
        if self.cancelar_pedido:
            io.terminar(proc)

    def cancelar(self):
        if "disabled" in self.btn_cancelar.state():
            return
        self.cancelar_pedido = True
        self.btn_cancelar.state(["disabled"])
        self.estado.set("Cancelando…")
        if self.proc is not None:
            io.terminar(self.proc)

    def _esperar(self):
        try:
            r = self.cola.get_nowait()
        except queue.Empty:
            if not self.cancelar_pedido:
                self.estado.set(f"Resolviendo con {self.solver_usado}… "
                                f"{time.perf_counter() - self.t_inicio:.1f} s "
                                f"(Esc o «Cancelar» para detener)")
            self.after(150, self._esperar)
            return
        self.proc = None
        self.btn.state(["!disabled"])
        self.btn_cancelar.state(["disabled"])
        self.mostrar(r)

    def cerrar(self):
        if self.proc is not None:
            io.terminar(self.proc)
        self.destroy()

    def limpiar_resultados(self):
        self.ultimo = None
        self.btn_guardar_res.state(["disabled"])
        for k in self.val:
            self.val[k].configure(text="-", foreground="")
        self.arbol.delete(*self.arbol.get_children())
        self.txt_x.delete("1.0", "end")
        self.txt_raw.delete("1.0", "end")
        self.dibujar_barras()

    @staticmethod
    def _movimientos(r: io.Resultado, inst: io.Instancia):
        """[(de, a, personas, costo, movimientos)] con índices desde 1."""
        filas = []
        for i, fila in enumerate(r.x):
            for j, q in enumerate(fila):
                if q:
                    cu = inst.c[i][j] * (1 + inst.p[i] / inst.n) + (inst.ce[j] if inst.p[j] == 0 else 0)
                    filas.append((i + 1, j + 1, q, cu * q, abs(j - i) * q))
        return filas

    def mostrar(self, r: io.Resultado):
        self.ultimo = r
        self.btn_guardar_res.state(["!disabled"])
        self.txt_raw.insert("1.0", (r.salida or "") + (("\n" + r.error) if r.error else ""))
        t, col = ESTADOS.get(r.estado, (r.estado, ""))
        if r.estado == "CANCELADO" and r.polarizacion is not None:
            t = "Cancelado (mejor solución encontrada, no probada óptima)"
        self.val["est"].configure(text=t, foreground=col)
        self.val["tiempo"].configure(text=f"{r.tiempo:.2f} s")
        self.val["nodos"].configure(text=str(r.estadisticas.get("nodes", "-")))
        if r.polarizacion is None:
            self.estado.set(f"{t} ({r.tiempo:.2f} s)")
            if r.estado == "ERROR":
                texto = (r.error or "Error desconocido")[:1500]
                if "out of range" in texto and self.solver_usado == "gecode":
                    texto = ("Gecode trabaja con enteros de 32 bits y esta instancia produce números "
                             "más grandes (n·ct es muy grande). Use el solver highs o cbc.\n\n" + texto)
                messagebox.showerror("MiniZinc", texto)
            elif r.estado == "INSATISFACTIBLE":
                messagebox.showinfo("Sin solución", "No existe una solución que cumpla las restricciones.")
            elif r.estado == "DESCONOCIDO":
                messagebox.showwarning(
                    "Sin respuesta", "El solver no encontró ninguna solución dentro del límite de "
                                     "tiempo. Pruebe con un límite mayor o con otro solver.")
            self.nb.select(3)
            return
        inst = self.inst_actual
        self.val["pol"].configure(text=f"{r.polarizacion:.4f}")
        self.val["costo"].configure(text=f"{r.costo:.2f} / {inst.ct:g}")
        self.val["movs"].configure(text=f"{r.movimientos} / {inst.maxM}")
        self.val["med"].configure(text=f"{r.mediana:g}")
        for i, j, q, cu, mv in self._movimientos(r, inst):
            self.arbol.insert("", "end", values=(i, j, q, f"{cu:.2f}", mv))
        if not self.arbol.get_children():
            self.arbol.insert("", "end", values=("-", "-", "No hay que mover a nadie", "", ""))
        ancho = max(3, len(str(max((max(f) for f in r.x), default=0))))
        cab = " " * 6 + "".join(f"op{j + 1}".rjust(ancho + 2) for j in range(len(r.x)))
        filas = [f"op{i + 1}".ljust(6) + "".join(str(q).rjust(ancho + 2) for q in f)
                 for i, f in enumerate(r.x)]
        self.txt_x.insert("1.0", cab + "\n" + "\n".join(filas))
        self.dibujar_barras()
        self.estado.set(f"{t}: polarización {r.polarizacion:.4f} · tiempo {r.tiempo:.2f} s · "
                        f"datos en {io.DZN_SALIDA}")
        self.nb.select(0)

    def dibujar_barras(self):
        cv = self.lienzo
        cv.delete("all")
        r = self.ultimo
        if not r or not r.p_final:
            cv.create_text(20, 20, anchor="nw", fill="#888",
                           text="Resuelva una instancia para ver la distribución inicial y final.")
            return
        W, H = cv.winfo_width(), cv.winfo_height()
        m = len(r.p_final)
        ini = r.p_inicial or [0] * m
        top = max(max(ini), max(r.p_final), 1)
        x0, y0, y1 = 40, 30, H - 40
        grupo = (W - x0 - 20) / m
        bw = max(2, min(30, grupo * 0.35))
        cv.create_line(x0, y1, W - 10, y1, fill="#444")
        for j in range(m):
            cx = x0 + grupo * (j + 0.5)
            for k, (val, col) in enumerate(((ini[j], COLOR_INI), (r.p_final[j], COLOR_FIN))):
                h = (y1 - y0) * val / top
                xa = cx - bw - 1 if k == 0 else cx + 1
                cv.create_rectangle(xa, y1 - h, xa + bw, y1, fill=col, outline="")
                if m <= 30:
                    cv.create_text(xa + bw / 2, y1 - h - 8, text=str(val), font=("Segoe UI", 8))
            if m <= 30 or j % 5 == 4:
                cv.create_text(cx, y1 + 12, text=f"op{j + 1}", font=("Segoe UI", 8))
        cv.create_rectangle(x0, 8, x0 + 12, 18, fill=COLOR_INI, outline="")
        cv.create_text(x0 + 16, 13, text="Inicial", anchor="w", font=("Segoe UI", 9))
        cv.create_rectangle(x0 + 80, 8, x0 + 92, 18, fill=COLOR_FIN, outline="")
        cv.create_text(x0 + 96, 13, text="Final", anchor="w", font=("Segoe UI", 9))


if __name__ == "__main__":
    App().mainloop()
