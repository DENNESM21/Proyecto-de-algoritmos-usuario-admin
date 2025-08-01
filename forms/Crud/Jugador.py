import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from collections import deque, defaultdict
from random import randint, choice, shuffle, uniform
import os
import time

# --- Rutas ---
RUTA_NINJAS = "ninjas.txt"
RUTA_HABILIDADES = "habilidades_ninja.txt"
RUTA_COMBATES = "combates.txt"

# --- Modelo ---
class Ninja:
    def __init__(self, nombre, fuerza, agilidad, resistencia, estilo, puntos=0):
        self.nombre = nombre
        self.fuerza = int(fuerza) if fuerza != "" else 0
        self.agilidad = int(agilidad) if agilidad != "" else 0
        self.resistencia = int(resistencia) if resistencia != "" else 0
        self.estilo = estilo
        self.puntos = int(puntos)

    def stat_total(self):
        return self.fuerza + self.agilidad + self.resistencia

    def __repr__(self):
        return f"{self.nombre} ({self.estilo}) Pts:{self.puntos}"

# --- Árbol de habilidades ---
class NodoHabilidad:
    def __init__(self, nombre, puntos):
        self.nombre = nombre
        self.puntos = puntos
        self.left = None
        self.right = None

def crear_arbol_habilidades():
    root = NodoHabilidad("Ataque rápido", randint(5,10))
    root.left = NodoHabilidad("Golpe fuerte", randint(5,10))
    root.right = NodoHabilidad("Esquiva veloz", randint(5,10))
    root.left.left = NodoHabilidad("Barrido bajo", randint(5,10))
    root.right.right = NodoHabilidad("Bloqueo alto", randint(5,10))
    return root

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

# --- Serialización de árboles ---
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
    nombre, puntos = token.split("|")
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
            if ":" not in linea.strip():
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

# --- Carga / guardado ninjas ---
def cargar_ninjas(ruta=RUTA_NINJAS):
    ninjas = []
    if not os.path.isfile(ruta):
        open(ruta, "a", encoding="utf-8").close()
        return ninjas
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

# --- Registro de combates ---
def registrar_combate(texto):
    with open(RUTA_COMBATES, "a", encoding="utf-8") as f:
        f.write(texto + "\n")

def leer_historial_personal(nickname):
    if not os.path.isfile(RUTA_COMBATES):
        return []
    lineas = []
    with open(RUTA_COMBATES, encoding="utf-8") as f:
        for linea in f:
            if nickname.lower() in linea.lower():
                lineas.append(linea.strip())
    return lineas

# --- Simulación ---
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

        def buscar_puntos(nodo, nombre_objetivo):
            if nodo is None:
                return 0
            if nodo.nombre == nombre_objetivo:
                return nodo.puntos
            izq = buscar_puntos(nodo.left, nombre_objetivo)
            if izq:
                return izq
            return buscar_puntos(nodo.right, nombre_objetivo)

        suma_tecnicas = sum(buscar_puntos(arboles[ninja.nombre], t) for t in primeras)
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
        ganador, perdedor, modo, techs = n1, n2, modo1, techs1
    elif puntaje2 > puntaje1:
        ganador, perdedor, modo, techs = n2, n1, modo2, techs2
    else:
        ganador = choice([n1, n2])
        perdedor = n2 if ganador == n1 else n1
        modo = "in"
        techs = []
        recorrido(arboles[ganador.nombre], modo, techs)
        techs = techs[:3]

    ganador.puntos += 1
    resumen = (f"{ganador.nombre} venció a {perdedor.nombre} usando estrategia {modo.upper()} "
               f"({'/'.join(techs)}), total stats: {ganador.stat_total()} vs {perdedor.stat_total()}.")
    registrar_combate(resumen)
    return resumen

def torneo(ninjas, arboles):
    participantes = ninjas[:]
    shuffle(participantes)
    ronda_num = 1
    historial = []
    while len(participantes) > 1:
        cola = deque(participantes)
        ganadores = []
        while len(cola) > 1:
            a = cola.popleft()
            b = cola.popleft()
            res = simular_combate(a, b, arboles)
            ganador = a if a.puntos > b.puntos else b
            ganadores.append(ganador)
            historial.append(res)
            time.sleep(0.05)
        participantes = ganadores
        ronda_num += 1
    campeon = participantes[0] if participantes else None
    if campeon:
        historial.append(f"🏆 Campeón del torneo: {campeon.nombre}")
    return campeon, historial

def ranking_global(ninjas):
    return sorted(ninjas, key=lambda x: x.puntos, reverse=True)

# --- Interfaz de Jugador ---
class CrudJugador:
    def __init__(self, parent=None, usuario_email=None):
        self.usuario = usuario_email or "Invitado"
        self.root = tk.Toplevel(parent) if parent else tk.Tk()
        self.root.title(f"Panel Jugador: {self.usuario}")
        self.ninjas = []
        self.arboles = {}
        self.load_data()
        self.build_jugador()
        self._refresh_tree()

    def load_data(self):
        self.ninjas = cargar_ninjas(RUTA_NINJAS)
        self.arboles = cargar_todos_los_arboles(RUTA_HABILIDADES)
        # Completar y sincronizar
        cambios = False
        for n in self.ninjas:
            if completar_atributos_faltantes(n):
                cambios = True
        if cambios:
            guardar_ninjas(RUTA_NINJAS, self.ninjas)
        updated = False
        for n in self.ninjas:
            if n.nombre not in self.arboles:
                self.arboles[n.nombre] = crear_arbol_habilidades()
                updated = True
        if updated:
            guardar_todos_los_arboles(self.arboles)

    def build_jugador(self):
        for w in self.root.winfo_children():
            w.destroy()
        frame = ttk.Frame(self.root, padding=10)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text=f"Jugador: {self.usuario}", font=("Segoe UI", 14, "bold")).pack(pady=6)

        botones = ttk.Frame(frame)
        botones.pack(fill="x", pady=4)
        ttk.Button(botones, text="Ver Árbol Ninja", command=self.ver_arbol).pack(fill="x", pady=2)
        ttk.Button(botones, text="Combate 1v1", command=self.combate).pack(fill="x", pady=2)
        ttk.Button(botones, text="Torneo", command=self.torneo).pack(fill="x", pady=2)
        ttk.Button(botones, text="Ranking", command=self.ranking).pack(fill="x", pady=2)
        ttk.Button(botones, text="Historial", command=self.historial).pack(fill="x", pady=2)
        ttk.Button(botones, text="Salir", command=self.root.destroy).pack(fill="x", pady=2)

        cols = ("Nombre", "Fuerza", "Agilidad", "Resistencia", "Estilo", "Puntos", "Total")
        self.tree = ttk.Treeview(frame, columns=cols, show="headings", height=6)
        for c in cols:
            self.tree.heading(c, text=c)
            self.tree.column(c, anchor="center", width=90)
        self.tree.pack(fill="both", expand=False, pady=4)

        self.log = tk.Text(frame, height=10)
        self.log.pack(fill="both", expand=True, pady=4)

    def _refresh_tree(self):
        for it in self.tree.get_children():
            self.tree.delete(it)
        for n in sorted(self.ninjas, key=lambda x: x.nombre.lower()):
            total = n.stat_total()
            self.tree.insert("", "end", values=(
                n.nombre, n.fuerza, n.agilidad, n.resistencia, n.estilo, n.puntos, total
            ))

    def ver_arbol(self):
        seleccionado = self._seleccionar_ninja()
        if not seleccionado:
            return
        nombres = []
        recorrido(self.arboles[seleccionado.nombre], "in", nombres)
        texto = f"Árbol de {seleccionado.nombre} (recorrido IN):\n" + " > ".join(nombres)
        messagebox.showinfo("Árbol Ninja", texto)
        self.log.insert("end", f"Mostrado árbol de {seleccionado.nombre}.\n")
        self.log.see("end")

    def combate(self):
        n1 = self._seleccionar_ninja(prompt="Selecciona tu ninja (jugador)")
        if not n1:
            return
        oponentes = [n for n in self.ninjas if n.nombre != n1.nombre]
        if not oponentes:
            messagebox.showwarning("Advertencia", "No hay oponentes disponibles.")
            return
        n2 = choice(oponentes)
        res = simular_combate(n1, n2, self.arboles)
        messagebox.showinfo("Resultado 1v1", res)
        self.log.insert("end", res + "\n")
        self.log.see("end")
        self._refresh_tree()

    def torneo(self):
        if len(self.ninjas) < 2:
            messagebox.showwarning("Advertencia", "Se necesitan al menos 2 ninjas para torneo.")
            return
        campeon, historial_t = torneo(self.ninjas, self.arboles)
        texto = "\n".join(historial_t[-5:])  # últimas rondas
        messagebox.showinfo("Torneo", f"Campeón: {campeon.nombre}\n\nÚltimos enfrentamientos:\n{texto}")
        self.log.insert("end", f"Torneo completado. Campeón: {campeon.nombre}\n")
        self.log.see("end")
        self._refresh_tree()

    def ranking(self):
        r = ranking_global(self.ninjas)
        salida = "Ranking global (por puntos):\n"
        for i, n in enumerate(r, 1):
            salida += f"{i}. {n.nombre} - Puntos: {n.puntos}\n"
        messagebox.showinfo("Ranking", salida)
        self.log.insert("end", "Se mostró ranking global.\n")
        self.log.see("end")

    def historial(self):
        historial = leer_historial_personal(self.usuario)
        if not historial:
            messagebox.showinfo("Historial", "No hay registros de combates para este jugador.")
        else:
            texto = "\n".join(historial[-10:])
            messagebox.showinfo("Historial", texto)
        self.log.insert("end", f"Se consultó historial de {self.usuario}.\n")
        self.log.see("end")

    def _seleccionar_ninja(self, prompt="Selecciona un ninja"):
        nombres = [n.nombre for n in self.ninjas]
        if not nombres:
            messagebox.showwarning("Advertencia", "No hay ninjas disponibles.")
            return None
        nombre = simpledialog.askstring("Seleccionar Ninja", prompt + ":\n" + ", ".join(nombres), parent=self.root)
        if not nombre:
            return None
        for n in self.ninjas:
            if n.nombre.lower() == nombre.strip().lower():
                return n
        messagebox.showinfo("No encontrado", f"No existe ninja con nombre '{nombre}'.")
        return None

    def run_jugador(self):
        self.root.deiconify()
        self.root.mainloop()

# --- Ejecución directa para pruebas ---
if __name__ == "__main__":
    # Asegura existencia mínima
    ninjas = cargar_ninjas(RUTA_NINJAS)
    if not ninjas:
        # crea algunos de ejemplo
        sample = [
            Ninja("Ryu", 8, 7, 6, "Taijutsu"),
            Ninja("Kaze", 5, 9, 5, "Ninjutsu"),
            Ninja("Hana", 6, 6, 8, "Genjutsu"),
        ]
        for n in sample:
            completar_atributos_faltantes(n)
        guardar_ninjas(RUTA_NINJAS, sample)
    # Lanzar GUI
    app = CrudJugador(usuario_email="player@example.com")
    app.run_jugador()
