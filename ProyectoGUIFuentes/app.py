"""Interfaz gráfica MinPol (Python + tkinter).

Ejecutar desde la raíz del repositorio:
    python ProyectoGUIFuentes/app.py

Flujo del botón "Resolver":
    datos de la pantalla -> DatosProyecto.dzn -> minizinc Proyecto.mzn -> resultados en pantalla
"""
from __future__ import annotations

import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import minpol_io as io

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

COLOR_INI = "#9AA5B1"
COLOR_FIN = "#B3141B"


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


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("MinPol - Minimizar la polarización")
        self.geometry("1250x760")
        self.minsize(1000, 600)
        self.cola: queue.Queue = queue.Queue()
        self.m = tk.IntVar(value=EJEMPLO.m)
        self.ct = tk.StringVar()
        self.maxM = tk.StringVar()
        self.solver = tk.StringVar(value="highs")
        self.limite = tk.StringVar(value="60")
        self.n_txt = tk.StringVar()
        self.estado = tk.StringVar(value="Listo.")
        self._construir()
        self.cargar_instancia(EJEMPLO)

    # ------------------------------------------------------------------ UI
    def _construir(self):
        estilo = ttk.Style(self)
        if "vista" in estilo.theme_names():
            estilo.theme_use("vista")
        estilo.configure("Big.TButton", font=("Segoe UI", 10, "bold"), padding=6)
        estilo.configure("Val.TLabel", font=("Segoe UI", 15, "bold"))

        barra = ttk.Frame(self, padding=6)
        barra.pack(fill="x")
        ttk.Button(barra, text="Abrir .mpl", command=self.abrir).pack(side="left")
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
        self.btn.pack(side="left", padx=10)

        cuerpo = ttk.PanedWindow(self, orient="horizontal")
        cuerpo.pack(fill="both", expand=True, padx=6, pady=(0, 6))

        # ---------------- Entrada
        izq = ttk.LabelFrame(cuerpo, text="Entrada", padding=6)
        cuerpo.add(izq, weight=1)
        fila = ttk.Frame(izq)
        fila.pack(fill="x")
        ttk.Label(fila, text="m (opiniones):").pack(side="left")
        ttk.Spinbox(fila, from_=1, to=200, textvariable=self.m, width=5).pack(side="left", padx=4)
        ttk.Button(fila, text="Cambiar m", command=self.redimensionar).pack(side="left")
        ttk.Label(fila, textvariable=self.n_txt, foreground="#555").pack(side="left", padx=12)
        fila2 = ttk.Frame(izq)
        fila2.pack(fill="x", pady=4)
        ttk.Label(fila2, text="Costo máximo ct:").pack(side="left")
        ttk.Entry(fila2, textvariable=self.ct, width=10).pack(side="left", padx=4)
        ttk.Label(fila2, text="Movimientos máx. maxM:").pack(side="left", padx=(12, 0))
        ttk.Entry(fila2, textvariable=self.maxM, width=8).pack(side="left", padx=4)
        self.tabla = ScrollFrame(izq)
        self.tabla.pack(fill="both", expand=True, pady=4)
        ttk.Label(izq, foreground="#666", wraplength=520, justify="left",
                  text="p: personas por opinión · v: valor de la opinión en [0,1] · "
                       "ce: costo extra si la opinión destino estaba vacía · "
                       "c[i][j]: costo de mover una persona de i a j").pack(fill="x")

        # ---------------- Resultados
        der = ttk.LabelFrame(cuerpo, text="Resultados", padding=6)
        cuerpo.add(der, weight=1)
        tarjetas = ttk.Frame(der)
        tarjetas.pack(fill="x")
        self.val = {}
        for i, (k, t) in enumerate([("pol", "Polarización"), ("costo", "Costo / ct"),
                                    ("movs", "Movimientos / maxM"), ("med", "Mediana"),
                                    ("est", "Estado")]):
            f = ttk.Frame(tarjetas, padding=(8, 2))
            f.grid(row=0, column=i, sticky="w")
            ttk.Label(f, text=t, foreground="#666").pack(anchor="w")
            self.val[k] = ttk.Label(f, text="-", style="Val.TLabel")
            self.val[k].pack(anchor="w")

        nb = ttk.Notebook(der)
        nb.pack(fill="both", expand=True, pady=6)
        # Pestaña: movimientos
        f_mov = ttk.Frame(nb, padding=4)
        nb.add(f_mov, text="Movimientos")
        self.arbol = ttk.Treeview(f_mov, columns=("de", "a", "cant", "costo", "movs"),
                                  show="headings", height=8)
        for col, txt, w in [("de", "De opinión", 90), ("a", "A opinión", 90),
                            ("cant", "Personas", 80), ("costo", "Costo", 90),
                            ("movs", "Movimientos", 90)]:
            self.arbol.heading(col, text=txt)
            self.arbol.column(col, width=w, anchor="center")
        self.arbol.pack(fill="both", expand=True)
        # Pestaña: gráfico
        f_graf = ttk.Frame(nb, padding=4)
        nb.add(f_graf, text="Distribución")
        self.lienzo = tk.Canvas(f_graf, bg="white", highlightthickness=0)
        self.lienzo.pack(fill="both", expand=True)
        self.lienzo.bind("<Configure>", lambda e: self.dibujar_barras())
        # Pestaña: matriz x
        f_x = ttk.Frame(nb, padding=4)
        nb.add(f_x, text="Matriz x[i,j]")
        self.txt_x = tk.Text(f_x, font=("Consolas", 10), height=10)
        self.txt_x.pack(fill="both", expand=True)
        # Pestaña: salida cruda
        f_raw = ttk.Frame(nb, padding=4)
        nb.add(f_raw, text="Salida MiniZinc")
        self.txt_raw = tk.Text(f_raw, font=("Consolas", 9), height=10)
        self.txt_raw.pack(fill="both", expand=True)
        self.nb = nb

        ttk.Label(self, textvariable=self.estado, relief="sunken", anchor="w",
                  padding=(6, 2)).pack(fill="x", side="bottom")
        self.ultimo: io.Resultado | None = None

    # ------------------------------------------------------- tabla de datos
    def _crear_grilla(self, m: int):
        for w in self.tabla.interior.winfo_children():
            w.destroy()
        g = self.tabla.interior
        self.e_p, self.e_v, self.e_ce = [], [], []
        self.e_c = [[None] * m for _ in range(m)]

        def entry(r, c, lista=None):
            e = ttk.Entry(g, width=7, justify="center")
            e.grid(row=r, column=c, padx=1, pady=1)
            if lista is not None:
                lista.append(e)
            return e

        ttk.Label(g, text="").grid(row=0, column=0)
        for j in range(m):
            ttk.Label(g, text=f"op {j + 1}", font=("Segoe UI", 9, "bold")).grid(row=0, column=j + 1)
        for r, (nombre, lista) in enumerate([("p", self.e_p), ("v", self.e_v), ("ce", self.e_ce)], 1):
            ttk.Label(g, text=nombre, font=("Segoe UI", 9, "bold")).grid(row=r, column=0, sticky="e", padx=4)
            for j in range(m):
                e = entry(r, j + 1, lista)
                if nombre == "p":
                    e.bind("<KeyRelease>", lambda ev: self._actualizar_n())
        ttk.Label(g, text="c[i][j]", font=("Segoe UI", 9, "bold")).grid(row=4, column=0, sticky="e",
                                                                        padx=4, pady=(8, 0))
        for i in range(m):
            ttk.Label(g, text=f"op {i + 1}", font=("Segoe UI", 9, "bold")).grid(row=5 + i, column=0,
                                                                                sticky="e", padx=4)
            for j in range(m):
                self.e_c[i][j] = entry(5 + i, j + 1)

    @staticmethod
    def _set(e: ttk.Entry, val):
        e.delete(0, "end")
        e.insert(0, f"{val:g}" if isinstance(val, float) else str(val))

    def cargar_instancia(self, inst: io.Instancia):
        self.m.set(inst.m)
        self._crear_grilla(inst.m)
        for j in range(inst.m):
            self._set(self.e_p[j], inst.p[j])
            self._set(self.e_v[j], inst.v[j])
            self._set(self.e_ce[j], inst.ce[j])
            for i in range(inst.m):
                self._set(self.e_c[i][j], inst.c[i][j])
        self.ct.set(f"{inst.ct:g}")
        self.maxM.set(str(inst.maxM))
        self._actualizar_n()
        self.limpiar_resultados()

    def redimensionar(self):
        """Cambia m conservando los datos que ya estaban escritos."""
        try:
            nuevo = int(self.m.get())
            assert nuevo >= 1
        except Exception:
            messagebox.showerror("m inválido", "m debe ser un entero >= 1")
            return
        viejo = len(self.e_p)
        datos = {
            "p": [e.get() for e in self.e_p], "v": [e.get() for e in self.e_v],
            "ce": [e.get() for e in self.e_ce],
            "c": [[self.e_c[i][j].get() for j in range(viejo)] for i in range(viejo)],
        }
        self._crear_grilla(nuevo)
        for j in range(nuevo):
            for k, lista in (("p", self.e_p), ("v", self.e_v), ("ce", self.e_ce)):
                lista[j].insert(0, datos[k][j] if j < viejo else "0")
            for i in range(nuevo):
                val = datos["c"][i][j] if i < viejo and j < viejo else "0"
                self.e_c[i][j].insert(0, val)
        self._actualizar_n()

    def _actualizar_n(self):
        try:
            self.n_txt.set(f"n = suma(p) = {sum(int(e.get()) for e in self.e_p)}")
        except ValueError:
            self.n_txt.set("n = ?")

    def leer_pantalla(self) -> io.Instancia:
        def num(e, tipo, nombre):
            try:
                return tipo(e.get().strip().replace(",", "."))
            except ValueError:
                raise ValueError(f"valor inválido en {nombre}: '{e.get()}'") from None

        m = len(self.e_p)
        p = [num(e, int, f"p[{j + 1}]") for j, e in enumerate(self.e_p)]
        v = [num(e, float, f"v[{j + 1}]") for j, e in enumerate(self.e_v)]
        ce = [num(e, float, f"ce[{j + 1}]") for j, e in enumerate(self.e_ce)]
        c = [[num(self.e_c[i][j], float, f"c[{i + 1}][{j + 1}]") for j in range(m)] for i in range(m)]
        try:
            ct = float(self.ct.get().replace(",", "."))
            maxM = int(self.maxM.get())
        except ValueError:
            raise ValueError("ct debe ser un número y maxM un entero") from None
        self._actualizar_n()
        return io.Instancia(sum(p), m, p, v, ce, c, ct, maxM)

    # ------------------------------------------------------------ archivos
    def abrir(self):
        ruta = filedialog.askopenfilename(
            title="Abrir instancia", initialdir=io.RAIZ / "DatosProyecto",
            filetypes=[("Instancias MinPol", "*.mpl"), ("Todos", "*.*")])
        if not ruta:
            return
        try:
            inst = io.leer_mpl(ruta)
        except Exception as ex:
            messagebox.showerror("No se pudo leer el archivo", str(ex))
            return
        errores = inst.validar()
        if errores:
            messagebox.showwarning("Instancia con problemas", "\n".join(errores))
        self.cargar_instancia(inst)
        self.estado.set(f"Cargado: {ruta}")

    def guardar(self):
        try:
            inst = self.leer_pantalla()
        except ValueError as ex:
            messagebox.showerror("Datos inválidos", str(ex))
            return
        ruta = filedialog.asksaveasfilename(
            title="Guardar instancia", defaultextension=".mpl",
            initialdir=io.RAIZ / "MisInstancias", filetypes=[("Instancias MinPol", "*.mpl")])
        if ruta:
            io.escribir_mpl(inst, ruta)
            self.estado.set(f"Guardado: {ruta}")

    # ------------------------------------------------------------ resolver
    def resolver(self):
        try:
            inst = self.leer_pantalla()
            limite = float(self.limite.get())
        except ValueError as ex:
            messagebox.showerror("Datos inválidos", str(ex))
            return
        errores = inst.validar()
        if errores:
            messagebox.showerror("Datos inválidos", "\n".join(errores))
            return
        self.limpiar_resultados()
        self.btn.state(["disabled"])
        self.estado.set(f"Creando {io.DZN_SALIDA.name} y ejecutando {io.MODELO.name} "
                        f"con {self.solver.get()}...")
        self.inst_actual = inst
        solver = self.solver.get()   # leer variables tkinter solo en el hilo principal
        threading.Thread(target=lambda: self.cola.put(io.resolver(inst, solver, limite)),
                         daemon=True).start()
        self.after(150, self._esperar)

    def _esperar(self):
        try:
            r = self.cola.get_nowait()
        except queue.Empty:
            self.after(150, self._esperar)
            return
        self.btn.state(["!disabled"])
        self.mostrar(r)

    def limpiar_resultados(self):
        self.ultimo = None
        for k in self.val:
            self.val[k].configure(text="-", foreground="")
        self.arbol.delete(*self.arbol.get_children())
        self.txt_x.delete("1.0", "end")
        self.txt_raw.delete("1.0", "end")
        self.dibujar_barras()

    def mostrar(self, r: io.Resultado):
        self.ultimo = r
        self.txt_raw.insert("1.0", r.salida or r.error)
        textos = {"OPTIMO": ("Óptimo", "#1B7F3B"), "FACTIBLE": ("Factible (no probado óptimo)", "#B26B00"),
                  "INSATISFACTIBLE": ("Sin solución", COLOR_FIN), "DESCONOCIDO": ("Sin respuesta", COLOR_FIN),
                  "ERROR": ("Error", COLOR_FIN)}
        t, col = textos.get(r.estado, (r.estado, ""))
        self.val["est"].configure(text=t, foreground=col)
        if r.polarizacion is None:
            self.estado.set(f"{t} ({r.tiempo:.2f} s)")
            if r.error:
                messagebox.showerror("MiniZinc", r.error[:1500])
            elif r.estado == "INSATISFACTIBLE":
                messagebox.showinfo("Sin solución", "No existe una solución que cumpla las restricciones.")
            self.nb.select(3)
            return
        inst = self.inst_actual
        self.val["pol"].configure(text=f"{r.polarizacion:.4f}")
        self.val["costo"].configure(text=f"{r.costo:.2f} / {inst.ct:g}")
        self.val["movs"].configure(text=f"{r.movimientos} / {inst.maxM}")
        self.val["med"].configure(text=f"{r.mediana:g}")
        for i, fila in enumerate(r.x):
            for j, q in enumerate(fila):
                if q:
                    cu = inst.c[i][j] * (1 + inst.p[i] / inst.n) + (inst.ce[j] if inst.p[j] == 0 else 0)
                    self.arbol.insert("", "end", values=(i + 1, j + 1, q, f"{cu * q:.2f}", abs(j - i) * q))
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
            if m <= 30:
                cv.create_text(cx, y1 + 12, text=f"op{j + 1}", font=("Segoe UI", 8))
        cv.create_rectangle(x0, 8, x0 + 12, 18, fill=COLOR_INI, outline="")
        cv.create_text(x0 + 16, 13, text="Inicial", anchor="w", font=("Segoe UI", 9))
        cv.create_rectangle(x0 + 80, 8, x0 + 92, 18, fill=COLOR_FIN, outline="")
        cv.create_text(x0 + 96, 13, text="Final", anchor="w", font=("Segoe UI", 9))


if __name__ == "__main__":
    App().mainloop()
