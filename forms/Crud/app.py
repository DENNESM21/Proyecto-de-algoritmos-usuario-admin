import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from collections import deque
from random import randint, choice, shuffle, uniform
import os
import sys
import time

# --- Rutas de persistencia ---
RUTA_NINJAS      = "ninjas.txt"
RUTA_COMBATES    = "combates.txt"
RUTA_HABILIDADES = "habilidades_ninja.txt"

# --- 1. MODELO ---
class Ninja:
    def __init__(self, nombre, fuerza, agilidad, resistencia, estilo, puntos=0):
        self.nombre      = nombre
        self.fuerza      = int(fuerza) if fuerza != "" else 0
        self.agilidad    = int(agilidad) if agilidad != "" else 0
        self.resistencia = int(resistencia) if resistencia != "" else 0
        self.estilo      = estilo
        self.puntos      = int(puntos)

    def stat_total(self):
        return self.fuerza + self.agilidad + self.resistencia

    def __repr__(self):
        return f"{self.nombre} ({self.estilo}) – Pts:{self.puntos}"

# --- 2. ÁRBOL DE HABILIDADES ---
class NodoHabilidad:
    def __init__(self, nombre, puntos):
        self.nombre = nombre
        self.puntos = puntos
        self.left = None
        self.right = None

def suma_habilidades(nodo):
    if nodo is None:
        return 0
    return nodo.puntos + suma_habilidades(nodo.left) + suma_habilidades(nodo.right)

def recorrido(nodo, modo, acc):
    if nodo is None:
        return
    if modo == "pre":
        acc.append(nodo.nombre)
    recorrido(nodo.left, modo, acc)
    if modo == "in":
        acc.append(nodo.nombre)
    recorrido(nodo.right, modo, acc)
    if modo == "post":
        acc.append(nodo.nombre)

# --- 3. SERIALIZACIÓN / DESERIALIZACIÓN ---
def serializar_arbol(nodo, salida):
    if nodo is None:
        salida.append("#")
        return
    salida.append(f"{nodo.nombre}|{nodo.puntos}")
    serializar_arbol(nodo.left, salida)
    serializar_arbol(nodo.right, salida)

def deserializar_lista(tokens):
    if not tokens:
        return None
    token = tokens.pop(0)
    if token == "#":
        return None
    try:
        nombre, puntos = token.split("|")
    except ValueError:
        return None
    nodo = NodoHabilidad(nombre, int(puntos))
    nodo.left = deserializar_lista(tokens)
    nodo.right = deserializar_lista(tokens)
    return nodo

def cargar_todos_los_arboles(ruta=RUTA_HABILIDADES):
    arboles = {}
    if not os.path.isfile(ruta):
        return arboles
    with open(ruta, encoding="utf-8") as f:
        for linea in f:
            if not linea.strip():
                continue
            if ":" not in linea:
                continue
            nombre_ninja, data = linea.strip().split(":", 1)
            tokens = data.split(",")
            arbol = deserializar_lista(tokens)
            if arbol:
                arboles[nombre_ninja] = arbol
    return arboles

def guardar_todos_los_arboles(arboles, ruta=RUTA_HABILIDADES):
    with open(ruta, "w", encoding="utf-8") as f:
        for nombre, raiz in arboles.items():
            linea = []
            serializar_arbol(raiz, linea)
            f.write(f"{nombre}:" + ",".join(linea) + "\n")

# --- 4. ORDEN Y BÚSQUEDA ---
def quicksort(lista):
    if len(lista) <= 1:
        return lista
    pivote = lista[0]
    menores = [n for n in lista[1:] if n.puntos <= pivote.puntos]
    mayores = [n for n in lista[1:] if n.puntos > pivote.puntos]
    return quicksort(mayores) + [pivote] + quicksort(menores)

def busqueda_lineal(ninjas, nombre):
    for n in ninjas:
        if n.nombre.lower() == nombre.lower():
            return n
    return None

def busqueda_binaria(ninjas_ordenados, nombre):
    lo, hi = 0, len(ninjas_ordenados) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if ninjas_ordenados[mid].nombre.lower() == nombre.lower():
            return ninjas_ordenados[mid]
        elif ninjas_ordenados[mid].nombre.lower() < nombre.lower():
            lo = mid + 1
        else:
            hi = mid - 1
    return None

# --- 5. PERSISTENCIA ---
def cargar_ninjas(ruta):
    if not os.path.isfile(ruta):
        open(ruta, "a", encoding="utf-8").close()
        return []
    ninjas = []
    with open(ruta, encoding="utf-8") as f:
        for linea in f:
            if not linea.strip():
                continue
            partes = linea.strip().split(",")
            while len(partes) < 6:
                partes.insert(len(partes)-1, "0")
            ninjas.append(Ninja(*partes))
    return ninjas

def guardar_ninjas(ruta, ninjas):
    with open(ruta, "w", encoding="utf-8") as f:
        for n in ninjas:
            f.write(",".join([n.nombre, str(n.fuerza), str(n.agilidad),
                              str(n.resistencia), n.estilo, str(n.puntos)]) + "\n")

def completar_atributos_faltantes(ninja):
    changed = False
    if ninja.fuerza == 0:
        ninja.fuerza = randint(5, 10)
        changed = True
    if ninja.agilidad == 0:
        ninja.agilidad = randint(5, 10)
        changed = True
    if ninja.resistencia == 0:
        ninja.resistencia = randint(5, 10)
        changed = True
    return changed

def reiniciar_atributos(ninjas):
    for n in ninjas:
        n.fuerza = 0
        n.agilidad = 0
        n.resistencia = 0

def registrar_combate(texto):
    with open(RUTA_COMBATES, "a", encoding="utf-8") as f:
        f.write(texto + "\n")

# --- 6. SIMULACIÓN ---
def simular_combate(n1, n2, arboles):
    base1 = suma_habilidades(arboles[n1.nombre]) + n1.stat_total()
    base2 = suma_habilidades(arboles[n2.nombre]) + n2.stat_total()

    if base1 > base2:
        estado1, estado2 = "ganando", "perdiendo"
    elif base2 > base1:
        estado1, estado2 = "perdiendo", "ganando"
    else:
        estado1 = estado2 = "empatado"

    def calcular_puntaje(ninja, estado):
        modo = {"ganando": "pre", "empatado": "in", "perdiendo": "post"}[estado]
        tech = []
        recorrido(arboles[ninja.nombre], modo, tech)
        primeras = tech[:3]

        suma_tecnicas = 0

        def buscar_puntos(nodo, nombre_objetivo):
            if nodo is None:
                return 0
            if nodo.nombre == nombre_objetivo:
                return nodo.puntos
            izq = buscar_puntos(nodo.left, nombre_objetivo)
            if izq:
                return izq
            return buscar_puntos(nodo.right, nombre_objetivo)

        for t in primeras:
            suma_tecnicas += buscar_puntos(arboles[ninja.nombre], t)

        bonus_factor = 1.0
        if estado == "ganando":
            bonus_factor = 1.10
        elif estado == "perdiendo":
            bonus_factor = 1.15

        base = suma_habilidades(arboles[ninja.nombre]) + ninja.stat_total()
        bonus = suma_tecnicas * (bonus_factor - 1)
        puntaje = base + bonus
        puntaje *= uniform(0.90, 1.10)
        return puntaje, modo, primeras

    puntaje1, modo1, techs1 = calcular_puntaje(n1, estado1)
    puntaje2, modo2, techs2 = calcular_puntaje(n2, estado2)

    if puntaje1 > puntaje2:
        ganador, perdedor = n1, n2
        modo, techs = modo1, techs1
    elif puntaje2 > puntaje1:
        ganador, perdedor = n2, n1
        modo, techs = modo2, techs2
    else:
        ganador = choice([n1, n2])
        perdedor = n2 if ganador == n1 else n1
        modo = "in"
        techs = []
        recorrido(arboles[ganador.nombre], modo, techs)
        techs = techs[:3]

    ganador.puntos += 1
    resumen = (f"{ganador.nombre} venció a {perdedor.nombre} usando estrategia {modo.upper()} "
               f"({'/'.join(techs)}.) con aleatoriedad y bonus.")
    registrar_combate(resumen)
    return resumen

def torneo(ninjas, arboles):
    print("\n⚔ INICIA TORNEO ⚔")
    participantes = ninjas[:]
    shuffle(participantes)
    ronda_num = 1
    while len(participantes) > 1:
        print(f"\n— Ronda {ronda_num} ({len(participantes)} ninjas) —")
        cola = deque(participantes)
        ganadores = []
        enfrentados = set()
        while len(cola) > 1:
            a = cola.popleft()
            b = cola.popleft()
            key = tuple(sorted([a.nombre, b.nombre]))
            if key in enfrentados:
                cola.append(a)
                cola.append(b)
                shuffle(list(cola))
                continue
            enfrentados.add(key)
            print(f"{a.nombre} vs {b.nombre}")
            res = simular_combate(a, b, arboles)
            print("  ", res)
            ganador = a if a.puntos > b.puntos else b
            ganadores.append(ganador)
            time.sleep(0.1)
        participantes = ganadores
        ronda_num += 1
    if participantes:
        print(f"\n🏆 Campeón: {participantes[0].nombre} 🏆")
        return participantes[0]
    return None

# --- 7. INTERFAZ GRÁFICA (CRUD) ---
class CrudAdmin:
    def __init__(self, parent=None):
        self.root = tk.Toplevel(parent) if parent else tk.Tk()
        self.root.title("Panel Administrador")
        self.ninjas = []
        self.arboles = {}
        self.load_data()
        self.build_admin()
        self._populate_treeview()
    

        

    def load_data(self):
        self.ninjas = cargar_ninjas(RUTA_NINJAS)
        self.arboles = cargar_todos_los_arboles(RUTA_HABILIDADES)

        cambios = False
        for n in self.ninjas:
            if completar_atributos_faltantes(n):
                cambios = True
        if cambios:
            guardar_ninjas(RUTA_NINJAS, self.ninjas)

        changed = False
        for n in self.ninjas:
            if n.nombre not in self.arboles:
                self.arboles[n.nombre] = crear_arbol_habilidades_interactivo()
                changed = True
        if changed:
            guardar_todos_los_arboles(self.arboles)

    def build_admin(self):
        for w in self.root.winfo_children():
            w.destroy()
        frame = ttk.Frame(self.root, padding=10)
        frame.pack(fill="both", expand=True)

        header = ttk.Frame(frame)
        header.pack(fill="x")
        ttk.Label(header, text="Administrador - CRUD de Ninjas", font=("Segoe UI", 14, "bold")).pack(side="left", pady=8)

        botones = ttk.Frame(frame)
        botones.pack(fill="x", pady=5)
        ttk.Button(botones, text="Agregar Ninja", command=self.agregar_ninja).pack(side="left", padx=2)
        ttk.Button(botones, text="Buscar Ninja", command=self.buscar_ninja).pack(side="left", padx=2)
        ttk.Button(botones, text="Refrescar", command=self._populate_treeview).pack(side="left", padx=2)
        ttk.Button(botones, text="Guardar", command=self.guardar_todo).pack(side="left", padx=2)
        ttk.Button(botones, text="Salir", command=self.root.destroy).pack(side="right", padx=2)
        ttk.Button(botones, text="Eliminar Ninja", command=self.eliminar_ninja).pack(side="left", padx=2)
        

        cols = ("Nombre", "Fuerza", "Agilidad", "Resistencia", "Estilo", "Puntos", "Total")
        self.tree = ttk.Treeview(frame, columns=cols, show="headings", height=10)
        for c in cols:
            self.tree.heading(c, text=c)
            self.tree.column(c, anchor="center", width=100)
        self.tree.pack(fill="both", expand=True, pady=5)
        self.tree.bind("<Double-1>", self._on_double_click)

        self.log = tk.Text(frame, height=6, state="normal")
        self.log.pack(fill="both", expand=False, pady=5)
        self.log.insert("end", "Panel cargado. Lista de ninjas disponible.\n")
        self.log.see("end")

    def _populate_treeview(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for n in sorted(self.ninjas, key=lambda x: x.nombre.lower()):
            total = n.stat_total()
            self.tree.insert("", "end", values=(
                n.nombre, n.fuerza, n.agilidad, n.resistencia, n.estilo, n.puntos, total
            ))
        self.log.insert("end", f"Se listaron {len(self.ninjas)} ninjas.\n")
        self.log.see("end")

    def eliminar_ninja(self):
        item = self.tree.selection()
        if not item:
            messagebox.showwarning("Atención", "Seleccione un ninja para eliminar.")
            return
        vals = self.tree.item(item, "values")
        nombre = vals[0]
        for n in self.ninjas:
            if n.nombre == nombre:
                self.ninjas.remove(n)
                del self.arboles[nombre]
                self._populate_treeview()
                self.log.insert("end", f"Ninja '{nombre}' eliminado.\n")
                self.log.see("end")
                return
        messagebox.showerror("Error", f"No se encontró ninja con nombre '{nombre}'.")

    def agregar_ninja(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Agregar Ninja")
        ttk.Label(dialog, text="Nombre:").grid(row=0, column=0, sticky="e", padx=4, pady=2)
        nombre_var = tk.StringVar()
        ttk.Entry(dialog, textvariable=nombre_var).grid(row=0, column=1, padx=4, pady=2)

        ttk.Label(dialog, text="Fuerza:").grid(row=1, column=0, sticky="e", padx=4, pady=2)
        fuerza_var = tk.StringVar(value="0")
        ttk.Entry(dialog, textvariable=fuerza_var).grid(row=1, column=1, padx=4, pady=2)

        ttk.Label(dialog, text="Agilidad:").grid(row=2, column=0, sticky="e", padx=4, pady=2)
        agilidad_var = tk.StringVar(value="0")
        ttk.Entry(dialog, textvariable=agilidad_var).grid(row=2, column=1, padx=4, pady=2)

        ttk.Label(dialog, text="Resistencia:").grid(row=3, column=0, sticky="e", padx=4, pady=2)
        resistencia_var = tk.StringVar(value="0")
        ttk.Entry(dialog, textvariable=resistencia_var).grid(row=3, column=1, padx=4, pady=2)

        ttk.Label(dialog, text="Estilo:").grid(row=4, column=0, sticky="e", padx=4, pady=2)
        estilo_var = tk.StringVar()
        ttk.Entry(dialog, textvariable=estilo_var).grid(row=4, column=1, padx=4, pady=2)

        def on_submit():
            nombre = nombre_var.get().strip()
            estilo = estilo_var.get().strip() or "Desconocido"
            if not nombre:
                messagebox.showerror("Error", "El nombre es obligatorio.")
                return
            if any(n.nombre.lower() == nombre.lower() for n in self.ninjas):
                messagebox.showwarning("Atención", "Ya existe un ninja con ese nombre.")
                return
            ninja = Ninja(nombre, fuerza_var.get(), agilidad_var.get(), resistencia_var.get(), estilo, puntos=0)
            completar_atributos_faltantes(ninja)
            self.ninjas.append(ninja)
            if ninja.nombre not in self.arboles:
              arbol = self.crear_arbol_habilidades_interactivo()
              if arbol:
                 self.arboles[ninja.nombre] = arbol
              else:
                  self.log.insert("end", f"No se pudo crear árbol para {ninja.nombre}.\n")

            self._populate_treeview()
            self.log.insert("end", f"Se agregó ninja {nombre}.\n")
            self.log.see("end")
            dialog.destroy()

        ttk.Button(dialog, text="Agregar", command=on_submit).grid(row=5, column=0, columnspan=2, pady=8)

    def buscar_ninja(self):
        nombre = simpledialog.askstring("Buscar Ninja", "Nombre a buscar:", parent=self.root)
        if not nombre:
            return
        encontrado = None
        for n in self.ninjas:
            if n.nombre.lower() == nombre.strip().lower():
                encontrado = n
                break
        if encontrado:
            total = encontrado.stat_total()
            info = (f"Nombre: {encontrado.nombre}\n"
                    f"Estilo: {encontrado.estilo}\n"
                    f"Fuerza: {encontrado.fuerza}\n"
                    f"Agilidad: {encontrado.agilidad}\n"
                    f"Resistencia: {encontrado.resistencia}\n"
                    f"Puntos: {encontrado.puntos}\n"
                    f"Total stats: {total}")
            messagebox.showinfo("Ninja encontrado", info)
            self.log.insert("end", f"Se buscó ninja '{nombre}' y fue encontrado.\n")
        else:
            messagebox.showinfo("No encontrado", f"No existe ninja con nombre '{nombre}'.")
            self.log.insert("end", f"Se buscó ninja '{nombre}' y no se encontró.\n")
        self.log.see("end")

    def guardar_todo(self):
        guardar_ninjas(RUTA_NINJAS, self.ninjas)
        guardar_todos_los_arboles(self.arboles)
        self.log.insert("end", "Datos guardados correctamente.\n")
        self.log.see("end")

    def _on_double_click(self, event):
        item = self.tree.selection()
        if not item:
            return
        vals = self.tree.item(item, "values")
        nombre = vals[0]
        for n in self.ninjas:
            if n.nombre == nombre:
                total = n.stat_total()
                info = (f"Nombre: {n.nombre}\n"
                        f"Estilo: {n.estilo}\n"
                        f"Fuerza: {n.fuerza}\n"
                        f"Agilidad: {n.agilidad}\n"
                        f"Resistencia: {n.resistencia}\n"
                        f"Puntos: {n.puntos}\n"
                        f"Total stats: {total}")
                messagebox.showinfo("Detalle del Ninja", info)
                break
    def crear_arbol_habilidades_interactivo(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Árbol de Habilidades")
        etiquetas = ["Raíz", "Izquierda", "Derecha", "Izq. Izq.", "Der. Der."]
        entradas = []

        for i, etiqueta in enumerate(etiquetas):
            ttk.Label(dialog, text=f"{etiqueta} - Nombre:").grid(row=i, column=0)
            nombre = tk.StringVar()
            ttk.Entry(dialog, textvariable=nombre).grid(row=i, column=1)

            ttk.Label(dialog, text="Puntos:").grid(row=i, column=2)
            puntos = tk.StringVar()
            ttk.Entry(dialog, textvariable=puntos).grid(row=i, column=3)

            entradas.append((nombre, puntos))

        def construir():
            try:
                nodos = [NodoHabilidad(n.get() or "Habilidad", int(p.get() or 5)) for n, p in entradas]
                root = nodos[0]
                root.left = nodos[1]
                root.right = nodos[2]
                root.left.left = nodos[3]
                root.right.right = nodos[4]
                dialog.destroy()
                self._arbol_creado = root
            except:
                messagebox.showerror("Error", "Datos inválidos")

        ttk.Button(dialog, text="Crear", command=construir).grid(row=6, column=0, columnspan=4)
        dialog.wait_window()
        return getattr(self, "_arbol_creado", NodoHabilidad("Default", 5))

    def run_admin(self):
        self.root.deiconify()
        self.root.mainloop()

# --- EJECUCIÓN DIRECTA ---
if __name__ == "__main__":
    app = CrudAdmin()
    app.run_admin()
