import tkinter as tk
from tkinter import ttk
import math
import datetime
import random
import json
import os

# ============================================================
# DATOS DE HUEVOS
# ============================================================
HUEVOS = [
    {
        "id":          "bosque",
        "nombre":      "Huevo del Bosque",
        "descripcion": "Tranquilo y sabio.",
        "personalidad":"Tranquilo",
        "color1":      "#7bbf6a",
        "color2":      "#4a8a3a",
        "manchas":     "#3d6b2a",
        "nombre_dino": "Fern",
        "stats_bonus": {"energia": 10, "confianza": 5},
    },
    {
        "id":          "tierra",
        "nombre":      "Huevo de la Tierra",
        "descripcion": "Curioso y aventurero.",
        "personalidad":"Curioso",
        "color1":      "#c8a870",
        "color2":      "#8b6020",
        "manchas":     "#6b4010",
        "nombre_dino": "Rex",
        "stats_bonus": {"alegria": 10, "hambre": 5},
    },
    {
        "id":          "alba",
        "nombre":      "Huevo del Alba",
        "descripcion": "Jugueton y energico.",
        "personalidad":"Jugueton",
        "color1":      "#f0a060",
        "color2":      "#c06020",
        "manchas":     "#a04010",
        "nombre_dino": "Sol",
        "stats_bonus": {"alegria": 15},
    },
]

# ============================================================
# PALETAS
# ============================================================
PALETAS = {
    "outside": {
        "dawn":      {"sky": ["#1a1035","#c0392b","#f39c12"], "ground": ["#5a7a3a","#3d5a28"]},
        "day":       {"sky": ["#cfe8ff","#a8dadc","#e8f8ff"], "ground": ["#b7e4c7","#95d5b2"]},
        "afternoon": {"sky": ["#fcbf49","#f77f00","#c44b00"], "ground": ["#8db87a","#6b9a58"]},
        "night":     {"sky": ["#0d1b2a","#1b2a4a","#0a0f1e"], "ground": ["#1e3010","#142208"]},
    },
    "inside": {
        "dawn":      {"sky": ["#2c1810","#4a2c1a","#6b3010"], "ground": ["#8b6020","#6b4810"]},
        "day":       {"sky": ["#f5e6d3","#ede0c4","#d4c4a8"], "ground": ["#c8a870","#b09050"]},
        "afternoon": {"sky": ["#c8780a","#a06010","#804820"], "ground": ["#a07828","#806018"]},
        "night":     {"sky": ["#050508","#10101e","#18182e"], "ground": ["#181808","#101005"]},
    },
}

# ============================================================
# UTILIDADES
# ============================================================
def get_hora_real():
    h = datetime.datetime.now().hour
    if 5  <= h < 9:  return "dawn"
    if 9  <= h < 17: return "day"
    if 17 <= h < 20: return "afternoon"
    return "night"

def hex_to_rgb(hex_color):
    hex_color = hex_color.lstrip("#")
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))

def rgb_to_hex(r, g, b):
    return f"#{int(r):02x}{int(g):02x}{int(b):02x}"

def lerp_color(c1, c2, t):
    r1,g1,b1 = hex_to_rgb(c1)
    r2,g2,b2 = hex_to_rgb(c2)
    return rgb_to_hex(r1+(r2-r1)*t, g1+(g2-g1)*t, b1+(b2-b1)*t)

def make_stars(n, w, h):
    return [{"x":(i*7919*997+13)%w, "y":(i*6271*997+13)%int(h*0.65),
             "r":1+(i%3), "phase":(i%100)/16.0} for i in range(n)]

def make_clouds(n, w, h):
    return [{"x":float((i*1231+77)*4523%w), "y":30+(i*1231+77)*3317%int(h*0.28),
             "scale":0.55+(i%6)*0.16, "speed":0.4+(i%4)*0.2} for i in range(n)]

# ============================================================
# SISTEMA DE GUARDADO
# ============================================================
import hashlib

SAVE_FILE    = os.path.join(os.path.dirname(os.path.abspath(__file__)), "save.json")
SAVE_VERSION = 1
# Salt interno — cuando migres a servidor cambia este valor y fuerza re-sync
_SALT = "dinopet_v1_local"

def _checksum(wallet_data: dict) -> str:
    """Checksum del bloque de monedas para detectar edición manual."""
    raw = json.dumps(wallet_data, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(f"{_SALT}:{raw}".encode()).hexdigest()[:16]

def _wallet_valida(wallet: dict) -> bool:
    esperado = _checksum({k: v for k, v in wallet.items() if k != "checksum"})
    return wallet.get("checksum") == esperado

def _nuevo_perfil() -> dict:
    """Estructura base de un perfil limpio (sin dino aún)."""
    ahora = datetime.datetime.now().isoformat()
    wallet = {
        "monedas":          0,
        "monedas_totales":  0,   # historial acumulado (para analytics)
        "ultimo_ingreso":   None,
        "racha_dias":       0,
        "checksum":         "",
    }
    wallet["checksum"] = _checksum({k: v for k, v in wallet.items() if k != "checksum"})
    return {
        "version":      SAVE_VERSION,
        "creado":       ahora,
        "ultima_sesion": ahora,
        # Dino (None = todavía no existe)
        "dino": None,
        # Wallet separada — bloque blindado
        "wallet": wallet,
    }

# ---------- API pública ----------

def hay_guardado() -> bool:
    return os.path.exists(SAVE_FILE)

def cargar_perfil() -> dict:
    """Carga el perfil completo. Si no existe o está corrupto, devuelve perfil nuevo."""
    if not os.path.exists(SAVE_FILE):
        return _nuevo_perfil()
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        # Migración futura: if data.get("version", 0) < SAVE_VERSION: ...
        # Verificar wallet
        if not _wallet_valida(data.get("wallet", {})):
            # Wallet adulterada → resetear solo monedas, no el dino
            print("[DinoPet] Wallet adulterada detectada. Reseteando monedas.")
            data["wallet"] = _nuevo_perfil()["wallet"]
        return data
    except Exception:
        return _nuevo_perfil()

def guardar_perfil(perfil: dict):
    """Escribe el perfil al disco de forma atómica (tmp → rename)."""
    # Recalcular checksum antes de guardar
    w = perfil["wallet"]
    w["checksum"] = _checksum({k: v for k, v in w.items() if k != "checksum"})
    tmp = SAVE_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(perfil, f, ensure_ascii=False, indent=2)
    os.replace(tmp, SAVE_FILE)   # atómico en macOS/Linux

def perfil_desde_app(app, perfil_base: dict) -> dict:
    """Actualiza el bloque 'dino' del perfil con el estado actual del juego."""
    perfil_base["ultima_sesion"] = datetime.datetime.now().isoformat()
    if app.huevo_elegido and app.nombre_dino:
        perfil_base["dino"] = {
            "nombre":      app.nombre_dino,
            "personalidad": app.personalidad,
            "huevo_id":    app.huevo_elegido["id"],
            "stats":       app.stats,
        }
    return perfil_base

def app_desde_perfil(app, perfil: dict):
    """Carga el bloque 'dino' del perfil en el estado de la app."""
    dino = perfil.get("dino")
    if not dino:
        return False
    app.huevo_elegido = next((h for h in HUEVOS if h["id"] == dino.get("huevo_id")), HUEVOS[0])
    app.nombre_dino   = dino.get("nombre", "Dino")
    app.personalidad  = dino.get("personalidad", "")
    for k in app.stats:
        if k in dino.get("stats", {}):
            app.stats[k] = float(dino["stats"][k])
    return True

# ---------- Economía ----------

INGRESO_DIARIO_BASE = 50   # monedas por abrir el juego cada día
RACHA_BONUS        = 10    # monedas extra por cada día consecutivo (máx 7)

def verificar_ingreso_diario(perfil: dict) -> int:
    """Revisa si corresponde ingreso diario. Devuelve monedas otorgadas (0 si no aplica)."""
    w     = perfil["wallet"]
    ahora = datetime.datetime.now()
    ul    = w.get("ultimo_ingreso")

    if ul is None:
        # Primera vez
        dias_racha = 1
    else:
        ultimo = datetime.datetime.fromisoformat(ul)
        delta  = (ahora.date() - ultimo.date()).days
        if delta == 0:
            return 0          # ya cobró hoy
        elif delta == 1:
            dias_racha = min(w.get("racha_dias", 0) + 1, 7)
        else:
            dias_racha = 1    # racha rota

    bonus   = RACHA_BONUS * (dias_racha - 1)
    ganadas = INGRESO_DIARIO_BASE + bonus

    w["monedas"]         = w.get("monedas", 0) + ganadas
    w["monedas_totales"] = w.get("monedas_totales", 0) + ganadas
    w["ultimo_ingreso"]  = ahora.isoformat()
    w["racha_dias"]      = dias_racha
    return ganadas

def ganar_monedas(perfil: dict, cantidad: int, razon: str = ""):
    """Suma monedas y recalcula checksum. Usar para recompensas en juegos, etc."""
    w = perfil["wallet"]
    w["monedas"]         = w.get("monedas", 0) + cantidad
    w["monedas_totales"] = w.get("monedas_totales", 0) + cantidad

def gastar_monedas(perfil: dict, cantidad: int) -> bool:
    """Intenta gastar monedas. Devuelve True si hay saldo suficiente."""
    w = perfil["wallet"]
    if w.get("monedas", 0) < cantidad:
        return False
    w["monedas"] = w["monedas"] - cantidad
    return True

# ============================================================
# COLORES UI
# ============================================================
BG    = "#f7f2ea"
PANEL = "#eee5d4"
TEXT  = "#5c4a38"
MUTED = "#9a8a78"
GREEN = "#88b04b"

# ============================================================
# APP PRINCIPAL — CONTROLADOR DE PANTALLAS
# ============================================================
class DinoPetApp:
    def __init__(self, root):
        self.root = root
        self.root.title("🌿 Dino Pet")
        self.root.configure(bg=BG)
        self.root.resizable(False, False)

        # Estado global del juego
        self.huevo_elegido = None
        self.nombre_dino   = ""
        self.personalidad  = ""
        self.stats = {"hambre":80.0, "alegria":85.0, "energia":60.0, "confianza":35.0}

        # Perfil persistente (siempre existe, nunca se borra)
        self.perfil = cargar_perfil()

        # Guardar al cerrar
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        # Contenedor principal
        self.container = tk.Frame(self.root, bg=BG)
        self.container.pack(fill="both", expand=True)

        self.pantalla_actual = None

        # Si el perfil tiene dino, ir a inicio; si no, crear uno nuevo
        if self.perfil.get("dino"):
            self.ir_a("inicio")
        else:
            self.ir_a("seleccion")

    def _on_close(self):
        self.perfil = perfil_desde_app(self, self.perfil)
        guardar_perfil(self.perfil)
        self.root.destroy()

    def ir_a(self, pantalla, **kwargs):
        # Limpiar pantalla actual
        for w in self.container.winfo_children():
            w.destroy()

        if pantalla == "inicio":
            PantallaInicio(self.container, self)
        elif pantalla == "seleccion":
            PantallaSeleccion(self.container, self)
        elif pantalla == "eclusion":
            PantallaEclusion(self.container, self)
        elif pantalla == "nacimiento":
            PantallaNacimiento(self.container, self)
        elif pantalla == "refugio":
            PantallaRefugio(self.container, self)

# ============================================================
# PANTALLA 0 — INICIO
# ============================================================
class PantallaInicio:
    def __init__(self, parent, app):
        self.parent   = parent
        self.app      = app
        self.perfil   = app.perfil
        # Verificar ingreso diario ANTES de construir UI
        self.monedas_ganadas = verificar_ingreso_diario(self.perfil)
        # Si ganó monedas hoy, guardar inmediatamente (seguro)
        if self.monedas_ganadas > 0:
            guardar_perfil(self.perfil)
        self._build()

    def _build(self):
        outer = tk.Frame(self.parent, bg=BG)
        outer.pack(expand=True, fill="both", pady=40)

        tk.Label(outer, text="🌿 Dino Pet", bg=BG, fg=TEXT,
                 font=("Georgia", 28, "bold")).pack(pady=(0, 2))
        tk.Label(outer, text="Tu refugio te espera.", bg=BG, fg=MUTED,
                 font=("Georgia", 11, "italic")).pack()

        # Tarjeta del dino
        dino  = self.perfil.get("dino", {})
        nombre = dino.get("nombre", "???")
        ul = self.perfil.get("ultima_sesion")
        try:
            fecha_str = datetime.datetime.fromisoformat(ul).strftime("%d/%m/%Y %H:%M")
        except Exception:
            fecha_str = "primera vez"

        stats = dino.get("stats", {})
        h = int(stats.get("hambre",    0))
        a = int(stats.get("alegria",   0))
        e = int(stats.get("energia",   0))
        c = int(stats.get("confianza", 0))

        card = tk.Frame(outer, bg=PANEL,
                        highlightbackground="#d4bc94", highlightthickness=1)
        card.pack(pady=16, padx=60, fill="x")

        tk.Label(card, text=f"🦕  {nombre}", bg=PANEL, fg=TEXT,
                 font=("Georgia", 16, "bold")).pack(pady=(14, 2))
        tk.Label(card, text=f"Última sesión: {fecha_str}", bg=PANEL, fg=MUTED,
                 font=("Georgia", 9)).pack()
        tk.Label(card, text=f"🍖 {h}   😊 {a}   ⚡ {e}   💖 {c}",
                 bg=PANEL, fg=TEXT, font=("Georgia", 10)).pack(pady=(4, 0))

        # Wallet
        w       = self.perfil["wallet"]
        monedas = w.get("monedas", 0)
        racha   = w.get("racha_dias", 0)
        wallet_row = tk.Frame(card, bg=PANEL)
        wallet_row.pack(pady=(6, 14))
        tk.Label(wallet_row, text=f"🪙 {monedas} dinomonedas",
                 bg=PANEL, fg="#c8860a", font=("Georgia", 11, "bold")).pack(side="left", padx=12)
        if racha > 1:
            tk.Label(wallet_row, text=f"🔥 Racha: {racha} días",
                     bg=PANEL, fg="#d96060", font=("Georgia", 9)).pack(side="left")

        # Ingreso diario (si aplica)
        if self.monedas_ganadas > 0:
            racha_txt = f" (+{RACHA_BONUS*(racha-1)} racha)" if racha > 1 else ""
            banner = tk.Frame(outer, bg="#fff3cd",
                              highlightbackground="#f0c040", highlightthickness=1)
            banner.pack(pady=(0, 10), padx=60, fill="x")
            tk.Label(banner,
                     text=f"🎁  ¡Ingreso diario!  +{self.monedas_ganadas} 🪙{racha_txt}",
                     bg="#fff3cd", fg="#856404",
                     font=("Georgia", 11, "bold")).pack(pady=8)

        tk.Button(outer, text=f"▶  Continuar con {nombre}",
                 bg=GREEN, fg="white", font=("Georgia", 13, "bold"),
                 relief="flat", padx=28, pady=12, cursor="hand2",
                 command=self._continuar).pack(pady=(4, 6))

        # "Nuevo dino" — NO borra monedas
        tk.Label(outer, text="¿Quieres un dino nuevo?", bg=BG, fg=MUTED,
                 font=("Georgia", 8)).pack()
        tk.Button(outer, text="Adoptar nuevo dino (reinicia solo al dino)",
                 bg=BG, fg=MUTED, font=("Georgia", 8),
                 relief="flat", cursor="hand2",
                 command=self._nuevo_dino).pack()

    def _continuar(self):
        app_desde_perfil(self.app, self.perfil)
        self.app.ir_a("refugio")

    def _nuevo_dino(self):
        # Borra solo el bloque dino, las monedas se conservan íntegras
        self.perfil["dino"] = None
        guardar_perfil(self.perfil)
        self.app.ir_a("seleccion")


# ============================================================
# PANTALLA 1 — SELECCION DE HUEVO
# ============================================================
class PantallaSeleccion:
    def __init__(self, parent, app):
        self.parent = parent
        self.app    = app
        self.seleccionado = None
        self.frame  = 0
        self.anim_id = None
        self.W, self.H = 680, 460

        self._build()
        self._animate()

    def _build(self):
        # Titulo
        tk.Label(self.parent, text="🌿 Dino Pet", bg=BG, fg=TEXT,
                 font=("Georgia", 22)).pack(pady=(24,2))
        tk.Label(self.parent, text="Elige un huevo. Cada uno guarda un companero diferente.",
                 bg=BG, fg=MUTED, font=("Georgia", 10)).pack(pady=(0,16))

        # Canvas de huevos
        self.canvas = tk.Canvas(self.parent, width=self.W, height=self.H,
                                bg=BG, highlightthickness=0)
        self.canvas.pack()
        self.canvas.bind("<Button-1>", self._on_click)

        # Boton abrir
        self.btn = tk.Button(self.parent, text="✨  Abrir este huevo",
                            bg=GREEN, fg="white", font=("Georgia", 12, "bold"),
                            relief="flat", padx=30, pady=10, cursor="hand2",
                            command=self._abrir, state="disabled")
        self.btn.pack(pady=16)

    def _animate(self):
        self.frame += 1
        self._draw()
        self.anim_id = self.parent.after(40, self._animate)

    def _draw(self):
        c = self.canvas
        c.delete("all")
        f = self.frame
        W, H = self.W, self.H

        # Fondo suave
        c.create_rectangle(0, 0, W, H, fill=BG, outline="")

        # Dibujar los 3 huevos
        positions = [W//4, W//2, 3*W//4]
        for i, huevo in enumerate(HUEVOS):
            cx = positions[i]
            cy = H // 2 - 20
            selected = self.seleccionado == i
            self._draw_huevo(c, cx, cy, huevo, selected, f, i)

    def _draw_huevo(self, c, cx, cy, huevo, selected, f, idx):
        # Borde si seleccionado
        if selected:
            c.create_oval(cx-68, cy-88, cx+68, cy+88,
                         fill="", outline=GREEN, width=3)

        # Sombra
        bob = math.sin(f/30.0 + idx) * 4
        c.create_oval(cx-40, cy+70, cx+40, cy+82,
                     fill="#ccbbaa", outline="")

        # Cuerpo del huevo
        c.create_oval(cx-55, cy-75+bob, cx+55, cy+75+bob,
                     fill=huevo["color1"], outline=huevo["color2"], width=2)

        # Manchas
        manchas = [(-15,-20), (10,10), (-5,30), (20,-10)]
        for mx, my in manchas:
            c.create_oval(cx+mx-8, cy+my+bob-6,
                         cx+mx+8, cy+my+bob+6,
                         fill=huevo["manchas"], outline="")

        # Brillo
        c.create_oval(cx-25, cy-55+bob, cx-5, cy-35+bob,
                     fill="white", outline="")

        # Nombre y descripcion
        c.create_text(cx, cy+95, text=huevo["nombre"],
                     fill=TEXT, font=("Georgia", 11, "bold"))
        icon = {"Tranquilo":"🌿","Curioso":"🔍","Jugueton":"🎾"}.get(huevo["personalidad"],"✨")
        c.create_text(cx, cy+115, text=f"{icon} {huevo['personalidad']}",
                     fill=MUTED, font=("Georgia", 9))

        # Nido
        nido_pts = []
        for a in range(20):
            angle = a / 20 * math.pi
            nx = cx + math.cos(angle) * 55
            ny = cy + 75 + bob + math.sin(angle) * 12
            nido_pts.extend([nx, ny])
        if len(nido_pts) >= 4:
            c.create_line(nido_pts, fill="#8b6020", width=3, smooth=True)

    def _on_click(self, event):
        W, H = self.W, self.H
        positions = [W//4, W//2, 3*W//4]
        for i, cx in enumerate(positions):
            cy = H // 2 - 20
            if abs(event.x - cx) < 65 and abs(event.y - cy) < 85:
                self.seleccionado = i
                self.btn.config(state="normal")
                break

    def _abrir(self):
        if self.seleccionado is None:
            return
        if self.anim_id:
            self.parent.after_cancel(self.anim_id)
        huevo = HUEVOS[self.seleccionado]
        self.app.huevo_elegido  = huevo
        self.app.nombre_dino    = huevo["nombre_dino"]
        self.app.personalidad   = huevo["personalidad"]
        # Aplicar bonus de stats
        for key, val in huevo.get("stats_bonus", {}).items():
            self.app.stats[key] = min(100, self.app.stats[key] + val)
        self.app.ir_a("eclusion")

# ============================================================
# PANTALLA 2 — ECLUSION
# ============================================================
class PantallaEclusion:
    def __init__(self, parent, app):
        self.parent  = parent
        self.app     = app
        self.huevo   = app.huevo_elegido
        self.frame   = 0
        self.fase    = 0   # 0=quieto, 1=temblor, 2=grietas, 3=rompiendo, 4=listo
        self.anim_id = None
        self.W, self.H = 680, 460

        self._build()
        self._animate()

    def _build(self):
        tk.Label(self.parent, text="2. Eclusion", bg=BG, fg=MUTED,
                 font=("Georgia", 9)).pack(pady=(16,0))

        self.canvas = tk.Canvas(self.parent, width=self.W, height=self.H,
                               bg=BG, highlightthickness=0)
        self.canvas.pack()

        self.msg_lbl = tk.Label(self.parent, text="Se escucha un sonido pequeno desde adentro...",
                               bg=BG, fg=MUTED, font=("Georgia", 11, "italic"))
        self.msg_lbl.pack(pady=8)

        # Miniaturas de fases
        self.fase_frame = tk.Frame(self.parent, bg=BG)
        self.fase_frame.pack()
        self.fase_canvas = []
        for i in range(4):
            fc = tk.Canvas(self.fase_frame, width=48, height=60,
                          bg=BG, highlightthickness=0)
            fc.pack(side="left", padx=8)
            self.fase_canvas.append(fc)

        self.btn = tk.Button(self.parent, text="Continuar  →",
                            bg=GREEN, fg="white", font=("Georgia", 12, "bold"),
                            relief="flat", padx=24, pady=8, cursor="hand2",
                            command=self._continuar, state="disabled")
        self.btn.pack(pady=12)

        # Avanzar fases automaticamente
        self.parent.after(1200, lambda: self._set_fase(1))
        self.parent.after(2800, lambda: self._set_fase(2))
        self.parent.after(4500, lambda: self._set_fase(3))
        self.parent.after(6500, lambda: self._set_fase(4))

    def _set_fase(self, fase):
        self.fase = fase
        msgs = {
            1: "El huevo se mueve...",
            2: "Aparecen grietas en la superficie...",
            3: "Algo esta saliendo...",
            4: "iHa nacido tu companero!",
        }
        self.msg_lbl.config(text=msgs.get(fase, ""))
        if fase == 4:
            self.btn.config(state="normal")

    def _animate(self):
        self.frame += 1
        self._draw()
        self._draw_fases()
        self.anim_id = self.parent.after(40, self._animate)

    def _draw(self):
        c = self.canvas
        c.delete("all")
        f    = self.frame
        fase = self.fase
        W, H = self.W, self.H
        cx, cy = W//2, H//2 - 20
        huevo = self.huevo

        c.create_rectangle(0, 0, W, H, fill="#fdf5e8", outline="")

        # Particulas de luz si fase 4
        if fase >= 4:
            for i in range(12):
                angle = i / 12 * math.pi * 2 + f/20.0
                px = cx + math.cos(angle) * (60 + math.sin(f/10.0+i)*20)
                py = cy + math.sin(angle) * (60 + math.cos(f/10.0+i)*20)
                c.create_oval(px-3, py-3, px+3, py+3, fill="#fff9a0", outline="")

        # Temblor
        shake_x = math.sin(f * 0.8) * (4 if fase == 1 else 8 if fase == 2 else 12 if fase == 3 else 0)
        shake_y = math.cos(f * 1.1) * (2 if fase >= 1 else 0) if fase < 4 else 0

        if fase < 4:
            # Nido
            for a in range(20):
                angle = a / 20 * math.pi
                nx = cx + math.cos(angle) * 75
                ny = cy + 95 + math.sin(angle) * 15
                c.create_oval(nx-4, ny-3, nx+4, ny+3, fill="#8b6020", outline="")

            # Huevo
            ex, ey = cx + shake_x, cy + shake_y
            c.create_oval(ex-70, ey-95, ex+70, ey+95,
                         fill=huevo["color1"], outline=huevo["color2"], width=2)

            # Manchas
            for mx, my in [(-15,-20),(10,10),(-5,30),(20,-10)]:
                c.create_oval(ex+mx-8, ey+my-6, ex+mx+8, ey+my+6,
                             fill=huevo["manchas"], outline="")

            # Grietas
            if fase >= 2:
                grietas = [
                    [(ex-10,ey-40),(ex+5,ey-20),(ex-5,ey+5)],
                    [(ex+20,ey-10),(ex+35,ey+10),(ex+15,ey+30)],
                    [(ex-25,ey+20),(ex-10,ey+40),(ex+5,ey+55)],
                ]
                for grieta in grietas:
                    pts = [p for point in grieta for p in point]
                    c.create_line(pts, fill="#3d2a10", width=2, smooth=True)

            # Brillo
            c.create_oval(ex-30, ey-75, ex-10, ey-50, fill="white", outline="")

        else:
            # Fase 4: dino bebe aparece
            self._draw_bebe(c, cx, cy, f)

    def _draw_bebe(self, c, cx, cy, f):
        bob = math.sin(f/20.0) * 5
        # Cuerpo
        c.create_oval(cx-35, cy-25+bob, cx+35, cy+25+bob,
                     fill="#9fdc8a", outline="#7bbf6a", width=2)
        # Cabeza
        c.create_oval(cx+10, cy-50+bob, cx+55, cy-15+bob,
                     fill="#9fdc8a", outline="#7bbf6a", width=2)
        # Ojos
        blink = (f%6)/6.0 if f%90 < 6 else 1.0
        ey2 = int(4*blink)
        c.create_oval(cx+22, cy-40+bob-ey2, cx+30, cy-40+bob+ey2,
                     fill="#1a1a1a", outline="")
        c.create_oval(cx+37, cy-38+bob-ey2, cx+44, cy-38+bob+ey2,
                     fill="#1a1a1a", outline="")
        # Boca feliz
        c.create_arc(cx+20, cy-30+bob, cx+45, cy-15+bob,
                    start=180, extent=180, style="arc",
                    outline="#4a8a3a", width=2)
        # Patas
        c.create_oval(cx-20, cy+18+bob, cx-8, cy+38+bob, fill="#7bbf6a", outline="")
        c.create_oval(cx+8,  cy+18+bob, cx+20, cy+38+bob, fill="#7bbf6a", outline="")
        # Particulas de estrellas
        for i in range(6):
            angle = i/6*math.pi*2 + f/15.0
            px = cx + math.cos(angle)*55
            py = cy + math.sin(angle)*55 + bob
            c.create_text(px, py, text="✨", font=("Arial", 8))

    def _draw_fases(self):
        iconos = ["🥚","🥚","🐣","🦕"]
        labels = ["Quieto","Temblor","Grietas","Nacido"]
        for i, (fc, icon, label) in enumerate(zip(self.fase_canvas, iconos, labels)):
            fc.delete("all")
            activo = i < self.fase
            color = GREEN if activo else MUTED
            fc.create_text(24, 20, text=icon, font=("Arial", 18))
            fc.create_text(24, 45, text=label, fill=color,
                          font=("Georgia", 7))

    def _continuar(self):
        if self.anim_id:
            self.parent.after_cancel(self.anim_id)
        self.app.ir_a("nacimiento")

# ============================================================
# PANTALLA 3 — NACIMIENTO
# ============================================================
class PantallaNacimiento:
    def __init__(self, parent, app):
        self.parent = parent
        self.app    = app
        self.huevo  = app.huevo_elegido
        self.frame  = 0
        self.anim_id = None
        self.W, self.H = 680, 320

        self._build()
        self._animate()

    def _build(self):
        tk.Label(self.parent, text="3. Nacimiento del companero", bg=BG, fg=MUTED,
                 font=("Georgia", 9)).pack(pady=(16,0))
        tk.Label(self.parent, text="iTu companero ha llegado!", bg=BG, fg=TEXT,
                 font=("Georgia", 18, "bold")).pack(pady=(8,2))
        tk.Label(self.parent, text="Bienvenido al refugio.", bg=BG, fg=MUTED,
                 font=("Georgia", 11)).pack()

        self.canvas = tk.Canvas(self.parent, width=self.W, height=self.H,
                               bg=BG, highlightthickness=0)
        self.canvas.pack(pady=8)

        # Nombre
        nombre_frame = tk.Frame(self.parent, bg=PANEL,
                               highlightbackground="#d4bc94", highlightthickness=1)
        nombre_frame.pack(pady=4)

        tk.Label(nombre_frame, text="Nombre de tu companero:",
                bg=PANEL, fg=MUTED, font=("Georgia", 9)).pack(padx=16, pady=(10,2))

        self.nombre_var = tk.StringVar(value=self.huevo["nombre_dino"])
        entry = tk.Entry(nombre_frame, textvariable=self.nombre_var,
                        font=("Georgia", 14, "bold"), bg="white", fg=TEXT,
                        relief="flat", justify="center", width=16,
                        highlightbackground="#d4bc94", highlightthickness=1)
        entry.pack(padx=16, pady=(0,4))

        tk.Label(nombre_frame,
                text=f"Personalidad: {self.huevo['personalidad']}",
                bg=PANEL, fg=TEXT, font=("Georgia", 10)).pack(padx=16, pady=(0,10))

        tk.Button(self.parent, text="Comenzar aventura  →",
                 bg=GREEN, fg="white", font=("Georgia", 12, "bold"),
                 relief="flat", padx=24, pady=10, cursor="hand2",
                 command=self._comenzar).pack(pady=12)

    def _animate(self):
        self.frame += 1
        self._draw()
        self.anim_id = self.parent.after(40, self._animate)

    def _draw(self):
        c = self.canvas
        c.delete("all")
        f = self.frame
        W, H = self.W, self.H
        cx, cy = W//2, H//2

        c.create_rectangle(0, 0, W, H, fill="#fdf5e8", outline="")

        # Estrellas de fondo
        for i in range(8):
            angle = i/8*math.pi*2 + f/30.0
            px = cx + math.cos(angle) * 110
            py = cy + math.sin(angle) * 80
            c.create_text(px, py, text="✨", font=("Arial", 10))

        # Dino bebe mas grande
        bob = math.sin(f/18.0) * 5
        blink = (f%6)/6.0 if f%90 < 6 else 1.0

        # Cuerpo
        c.create_oval(cx-45, cy-30+bob, cx+45, cy+30+bob,
                     fill="#9fdc8a", outline="#7bbf6a", width=2)
        # Barriga
        c.create_oval(cx-28, cy-15+bob, cx+28, cy+22+bob,
                     fill="#f9eac3", outline="")
        # Cabeza
        c.create_oval(cx+15, cy-60+bob, cx+65, cy-20+bob,
                     fill="#9fdc8a", outline="#7bbf6a", width=2)
        # Hocico
        c.create_oval(cx+50, cy-48+bob, cx+75, cy-30+bob,
                     fill="#8ed07a", outline="")
        # Ojos
        ey2 = int(4*blink)
        c.create_oval(cx+25, cy-52+bob-ey2, cx+34, cy-52+bob+ey2,
                     fill="#1a1a1a", outline="")
        c.create_oval(cx+41, cy-50+bob-ey2, cx+49, cy-50+bob+ey2,
                     fill="#1a1a1a", outline="")
        c.create_oval(cx+26, cy-53+bob, cx+29, cy-50+bob, fill="white", outline="")
        c.create_oval(cx+42, cy-51+bob, cx+45, cy-48+bob, fill="white", outline="")
        # Boca
        c.create_arc(cx+48, cy-44+bob, cx+70, cy-32+bob,
                    start=180, extent=180, style="arc",
                    outline="#4a8a3a", width=2)
        # Cola
        c.create_polygon(cx-45, cy+5+bob, cx-75, cy+20+bob,
                        cx-65, cy+35+bob, cx-40, cy+20+bob,
                        fill="#7bbf6a", outline="")
        # Patas
        c.create_oval(cx-25, cy+22+bob, cx-10, cy+45+bob, fill="#7bbf6a", outline="")
        c.create_oval(cx+10, cy+22+bob, cx+25, cy+45+bob, fill="#7bbf6a", outline="")
        # Puas
        for px, py, in [(cx-15,cy-18),(cx-2,cy-24),(cx+10,cy-22)]:
            c.create_polygon(px-5, py+bob, px, py-12+bob, px+5, py+bob,
                           fill="#b8eeaa", outline="")

    def _comenzar(self):
        nombre = self.nombre_var.get().strip()
        self.app.nombre_dino = nombre if nombre else self.huevo["nombre_dino"]
        if self.anim_id:
            self.parent.after_cancel(self.anim_id)
        # Guardar perfil inmediatamente al crear el dino
        self.app.perfil = perfil_desde_app(self.app, self.app.perfil)
        guardar_perfil(self.app.perfil)
        self.app.ir_a("refugio")

# ============================================================
# PANTALLA 4 — REFUGIO PRINCIPAL
# ============================================================
class PantallaRefugio:
    def __init__(self, parent, app):
        self.parent  = parent
        self.app     = app
        self.frame   = 0
        self.anim_id = None
        self.W, self.H = 700, 420

        self.location   = "outside"
        self.time_auto  = True
        self.time_of_day = get_hora_real()
        self.weather    = "clear"
        self.emotion    = "happy"

        self.stars  = make_stars(120, self.W, self.H)
        self.clouds = make_clouds(6, self.W, self.H)

        self._build()
        self._update_stats()
        self._animate()
        self._autosave()

    def _build(self):
        # Header
        header = tk.Frame(self.parent, bg=BG)
        header.pack(fill="x", padx=20, pady=(12,4))
        tk.Label(header, text=f"🌿 {self.app.nombre_dino}",
                bg=BG, fg=TEXT, font=("Georgia", 16, "bold")).pack(side="left")
        tk.Label(header, text=self.app.personalidad,
                bg=BG, fg=MUTED, font=("Georgia", 10)).pack(side="left", padx=8)
        # Monedas en esquina derecha
        monedas = self.app.perfil["wallet"].get("monedas", 0)
        self.monedas_lbl = tk.Label(header, text=f"🪙 {int(monedas)}",
                bg=BG, fg="#c8860a", font=("Georgia", 11, "bold"))
        self.monedas_lbl.pack(side="right")

        # Canvas
        self.canvas = tk.Canvas(self.parent, width=self.W, height=self.H,
                               highlightthickness=0, bd=0)
        self.canvas.pack(padx=20, pady=(0,6))

        # Stats
        stats_frame = tk.Frame(self.parent, bg=PANEL,
                              highlightbackground="#d4bc94", highlightthickness=1)
        stats_frame.pack(fill="x", padx=20, pady=2)
        tk.Label(stats_frame, text=f"ESTADO DE {self.app.nombre_dino.upper()}",
                bg=PANEL, fg=MUTED, font=("Georgia", 8, "bold")).pack(anchor="w", padx=12, pady=(6,2))

        bars_frame = tk.Frame(stats_frame, bg=PANEL)
        bars_frame.pack(fill="x", padx=12, pady=(0,8))
        self.stat_bars = {}
        for i, (key, label) in enumerate([("hambre","🍖 Hambre"),("alegria","😊 Alegria"),
                                           ("energia","⚡ Energia"),("confianza","💖 Confianza")]):
            row, col = i//2, i%2
            f = tk.Frame(bars_frame, bg=PANEL)
            f.grid(row=row, column=col, padx=8, pady=2, sticky="ew")
            bars_frame.columnconfigure(col, weight=1)
            hdr = tk.Frame(f, bg=PANEL); hdr.pack(fill="x")
            tk.Label(hdr, text=label, bg=PANEL, fg=TEXT,
                    font=("Georgia", 9)).pack(side="left")
            val_lbl = tk.Label(hdr, text="80/100", bg=PANEL, fg=TEXT,
                              font=("Georgia", 9, "bold"))
            val_lbl.pack(side="right")
            bar_bg = tk.Frame(f, bg="#ddd", height=6, bd=0)
            bar_bg.pack(fill="x", pady=(1,0))
            bar_fill = tk.Frame(bar_bg, bg="#7bbf6a", height=6, bd=0)
            bar_fill.place(x=0, y=0, relheight=1.0, relwidth=0.8)
            self.stat_bars[key] = {"fill":bar_fill, "label":val_lbl, "bg":bar_bg}

        # Dock acciones
        dock = tk.Frame(self.parent, bg=BG); dock.pack(pady=4)
        for key, icon, label, color in [
            ("alimentar","🍎","Alimentar","#d96060"),
            ("jugar",    "🎾","Jugar",    "#88b04b"),
            ("dormir",   "💤","Dormir",   "#7080c8"),
            ("acariciar","🤗","Acariciar","#c8824a"),
        ]:
            btn = tk.Button(dock, text=f"{icon}\n{label}", bg="white", fg=TEXT,
                           font=("Georgia", 9,"bold"), relief="flat", bd=0,
                           width=8, height=3, cursor="hand2",
                           command=lambda k=key: self._accion(k))
            btn.pack(side="left", padx=5)
            btn.bind("<Enter>", lambda e, b=btn, clr=color: b.config(bg=clr))
            btn.bind("<Leave>", lambda e, b=btn: b.config(bg="white"))

        # Controles
        ctrl = tk.Frame(self.parent, bg=BG); ctrl.pack(pady=(2,8))
        self.all_btns = []

        def section(title):
            f = tk.Frame(ctrl, bg=PANEL,
                        highlightbackground="#d4bc94", highlightthickness=1)
            f.pack(side="left", padx=4, fill="y")
            tk.Label(f, text=title, bg=PANEL, fg=MUTED,
                    font=("Georgia", 7,"bold")).pack(anchor="w", padx=6, pady=(4,1))
            return f

        def cbtn(parent, text, cmd, getter, val):
            def toggle():
                cmd(val); update_btns()
            b = tk.Button(parent, text=text, font=("Georgia", 8),
                         relief="flat", bd=0, padx=6, pady=3,
                         cursor="hand2", command=toggle)
            b.pack(side="left", padx=2, pady=(0,4))
            return b

        def update_btns():
            for b, getter, val in self.all_btns:
                active = getter() == val
                b.config(bg=GREEN if active else PANEL,
                        fg="white" if active else TEXT)

        sf = section("LUGAR")
        bf = tk.Frame(sf, bg=PANEL); bf.pack(padx=4)
        for v,l in [("outside","🌳"),("inside","🏠")]:
            b = cbtn(bf, l, lambda x: setattr(self,"location",x), lambda: self.location, v)
            self.all_btns.append((b, lambda: self.location, v))

        cf = section("CLIMA")
        wf = tk.Frame(cf, bg=PANEL); wf.pack(padx=4)
        for v,l in [("clear","☀️"),("rain","🌧"),("storm","⛈")]:
            b = cbtn(wf, l, lambda x: setattr(self,"weather",x), lambda: self.weather, v)
            self.all_btns.append((b, lambda: self.weather, v))

        hf = section("HORA")
        hbf = tk.Frame(hf, bg=PANEL); hbf.pack(padx=4)
        for v,l in [("dawn","🌅"),("day","☀"),("afternoon","🌇"),("night","🌙")]:
            def set_time(x):
                self.time_of_day = x; self.time_auto = False
            b = cbtn(hbf, l, set_time, lambda: self.time_of_day, v)
            self.all_btns.append((b, lambda: self.time_of_day, v))

        def toggle_auto():
            self.time_auto = not self.time_auto
            if self.time_auto: self.time_of_day = get_hora_real()
            update_btns()
        tk.Button(hbf, text="Auto", font=("Georgia",8), relief="flat",
                 bd=0, padx=6, pady=3, bg=PANEL, fg=TEXT,
                 cursor="hand2", command=toggle_auto).pack(side="left", padx=2, pady=(0,4))

        ef = section("DINO")
        ebf = tk.Frame(ef, bg=PANEL); ebf.pack(padx=4)
        for v,l in [("happy","😄"),("sleepy","😴"),("curious","🤔"),("neutral","😐")]:
            b = cbtn(ebf, l, lambda x: setattr(self,"emotion",x), lambda: self.emotion, v)
            self.all_btns.append((b, lambda: self.emotion, v))

        update_btns()

    def _autosave(self):
        self.app.perfil = perfil_desde_app(self.app, self.app.perfil)
        guardar_perfil(self.app.perfil)
        # Actualizar display de monedas
        if hasattr(self, "monedas_lbl"):
            m = self.app.perfil["wallet"].get("monedas", 0)
            self.monedas_lbl.config(text=f"🪙 {int(m)}")
        self.parent.after(60_000, self._autosave)

    def _accion(self, key):
        s = self.app.stats
        if key == "alimentar":  s["hambre"]    = min(100, s["hambre"]    + 20)
        elif key == "jugar":    s["alegria"]   = min(100, s["alegria"]   + 15); s["confianza"] = min(100, s["confianza"] + 10)
        elif key == "dormir":   s["energia"]   = min(100, s["energia"]   + 25); s["alegria"]   = min(100, s["alegria"]   + 5)
        elif key == "acariciar":s["confianza"] = min(100, s["confianza"] + 20); s["alegria"]   = min(100, s["alegria"]   + 10)
        self._refresh_stats()

    def _update_stats(self):
        s = self.app.stats
        s["hambre"]    = max(0, s["hambre"]    - 1.0)
        s["alegria"]   = max(0, s["alegria"]   - 0.5)
        s["energia"]   = max(0, s["energia"]   - 0.3)
        s["confianza"] = max(0, s["confianza"] - 0.2)
        self._refresh_stats()
        self.parent.after(3000, self._update_stats)

    def _refresh_stats(self):
        for key, widgets in self.stat_bars.items():
            val = self.app.stats[key]
            color = "#7bbf6a" if val > 60 else "#e8b450" if val > 30 else "#d96060"
            bg_w = widgets["bg"].winfo_width() or 200
            widgets["fill"].place(x=0, y=0, relheight=1.0, width=max(4, bg_w*(val/100)))
            widgets["fill"].config(bg=color)
            widgets["label"].config(text=f"{int(val)}/100", fg=color)

    def _animate(self):
        if self.time_auto:
            self.time_of_day = get_hora_real()
        self.frame += 1
        self._draw()
        self.anim_id = self.parent.after(33, self._animate)

    def _draw(self):
        c = self.canvas
        c.delete("all")
        f   = self.frame
        W,H = self.W, self.H
        tod = self.time_of_day
        loc = self.location
        wth = self.weather
        emo = self.emotion
        pal = PALETAS[loc][tod]

        # Cielo
        sky = pal["sky"]
        gy  = int(H*0.76)
        bands = 60
        for i in range(bands):
            t = i/bands
            color = lerp_color(sky[0],sky[1],t*2) if t<0.5 else lerp_color(sky[1],sky[2],(t-0.5)*2)
            y0 = int(i*gy/bands); y1 = int((i+1)*gy/bands)
            c.create_rectangle(0, y0, W, y1, fill=color, outline="")

        # Estrellas
        if loc == "outside":
            sv = 1.0 if tod=="night" else 0.45 if tod=="dawn" else 0.0
            if sv > 0:
                for s in self.stars:
                    if abs(math.sin(f/60.0+s["phase"])) * sv > 0.2:
                        c.create_oval(s["x"]-s["r"],s["y"]-s["r"],
                                     s["x"]+s["r"],s["y"]+s["r"],
                                     fill="#dce8ff", outline="")

        # Sol
        if loc=="outside" and tod!="night":
            pos  = {"dawn":(W*0.12,H*0.55),"day":(W*0.55,H*0.16),"afternoon":(W*0.85,H*0.5)}
            cols = {"dawn":"#ff8c42","day":"#fff9a0","afternoon":"#ff7040"}
            sx,sy = pos.get(tod,(W*0.5,H*0.2))
            sc = cols.get(tod,"#fff9a0")
            bob = math.sin(f/200.0)*3
            for r in [60,45,30]:
                c.create_oval(sx-r,sy+bob-r,sx+r,sy+bob+r, fill="",outline=sc,width=1)
            c.create_oval(sx-18,sy+bob-18,sx+18,sy+bob+18, fill=sc,outline="")

        # Luna
        if loc=="outside" and tod=="night":
            mx,my = W*0.82, H*0.16
            bob = math.sin(f/250.0)*4
            for r in [50,38,26]:
                c.create_oval(mx-r,my+bob-r,mx+r,my+bob+r, fill="",outline="#dce8ff",width=1)
            c.create_oval(mx-20,my+bob-20,mx+20,my+bob+20, fill="#dce8ff",outline="")
            c.create_oval(mx-8,my+bob-21,mx+18,my+bob-3,
                         fill=PALETAS["outside"]["night"]["sky"][1],outline="")

        # Nubes
        if loc=="outside" and tod!="night":
            for cl in self.clouds:
                cl["x"] = (cl["x"]+cl["speed"]) % (W+200)
                self._draw_cloud(c, cl["x"]-100, cl["y"], cl["scale"])

        # Interior
        if loc=="inside":
            self._draw_indoor(c, tod, W, H)

        # Suelo
        pts = [0,H]
        for x in range(0,W+1,40):
            pts += [x, int(H*0.72+math.sin(x/80)*10+math.sin(x/30+1)*5)]
        pts += [W,H]
        c.create_polygon(pts, fill=pal["ground"][0], outline="")

        # Lluvia
        if wth in ("rain","storm"):
            intensity = 2.2 if wth=="storm" else 1.0
            for i in range(int(80*intensity)):
                rx = int((i*137.5+f*3.5)%(W+80))-40
                ry = int((i*97.3+f*5.0)%H)
                c.create_line(rx,ry,rx-5,ry+16, fill="#a8d8f0",width=1)

        # Dino
        self._draw_dino(c, f, emo, W, H)

    def _draw_cloud(self, c, x, y, sc):
        for cx,cy,r in [(x,y,22*sc),(x+28*sc,y-8*sc,28*sc),(x+58*sc,y,20*sc),
                        (x+20*sc,y+8*sc,18*sc),(x+42*sc,y+8*sc,16*sc)]:
            c.create_oval(cx-r,cy-r,cx+r,cy+r, fill="white",outline="")

    def _draw_indoor(self, c, tod, W, H):
        gy = int(H*0.72)
        wx,wy,ww,wh = int(W*0.67),int(H*0.09),118,148
        win_col = {"dawn":"#ff9060","day":"#b8e8ff","afternoon":"#ffb050","night":"#08082a"}
        c.create_rectangle(wx,wy,wx+ww,wy+wh, fill=win_col.get(tod,"#b8e8ff"),
                          outline="#8b5e20",width=8)
        c.create_line(wx+ww//2,wy,wx+ww//2,wy+wh, fill="#8b5e20",width=4)
        c.create_line(wx,wy+wh//2,wx+ww,wy+wh//2, fill="#8b5e20",width=4)
        lx,ly = int(W*0.15),gy-90
        c.create_rectangle(lx-4,ly,lx+4,gy, fill="#8b5e20",outline="")
        c.create_oval(lx-32,ly-19,lx+32,ly+19, fill="#e8c060",outline="")

    def _draw_dino(self, c, f, emo, W, H):
        x,y = int(W*0.44), int(H*0.70)
        bob = math.sin(f/22.0)*(4 if emo=="happy" else 1.5)
        ls  = math.sin(f/10.0)*(5 if emo=="happy" else 2)
        blink = (f%6)/6.0 if f%120 < 6 else 1.0
        b = bob
        BC,BL = "#7bbf6a","#9fdc8a"

        c.create_oval(x-35,y+16,x+35,y+30, fill="#333333",outline="")
        c.create_polygon(x-22,y+5+b,x-54,y+24+b,x-46,y+38+b,
                        x-34,y+28+b,x-14,y+12+b, fill=BC,outline="")
        c.create_oval(x-33,y-23+b,x+33,y+23+b, fill=BC,outline="")
        c.create_oval(x-18,y-8+b,x+18,y+18+b, fill=BL,outline="")
        c.create_oval(x-21,y-8+b,x+21,y+20+b, fill="#f9eac3",outline="")
        c.create_oval(x-19,y+11+b+ls,x-3,y+33+b+ls, fill=BC,outline="")
        c.create_oval(x+3,y+11+b-ls,x+19,y+33+b-ls, fill=BC,outline="")
        c.create_oval(x+21,y-6+b,x+33,y+12+b, fill=BC,outline="")
        c.create_polygon(x+14,y-8+b,x+22,y-42+b,x+40,y-42+b,
                        x+40,y-8+b,x+25,y+b, fill=BC,outline="")
        hx,hy = x+27, y-52+int(b)
        c.create_oval(hx-19,hy-14,hx+19,hy+14, fill=BC,outline="")
        c.create_oval(hx+4,hy-3,hx+24,hy+11, fill="#8ed07a",outline="")
        ey2 = int(5*blink)
        c.create_oval(hx-1,hy-5-ey2,hx+9,hy-5+ey2, fill="#1a1a1a",outline="")
        c.create_oval(hx+11,hy-4-ey2,hx+20,hy-4+ey2, fill="#1a1a1a",outline="")
        if blink > 0.3:
            c.create_oval(hx,hy-6,hx+4,hy-2, fill="white",outline="")
            c.create_oval(hx+12,hy-5,hx+15,hy-2, fill="white",outline="")
        if emo=="happy":
            c.create_arc(hx+4,hy+1,hx+24,hy+15, start=180,extent=180,
                        style="arc",outline="#4a8a3a",width=2)
        elif emo=="sleepy":
            c.create_line(hx+4,hy+8,hx+22,hy+8, fill="#4a8a3a",width=2)
            c.create_arc(hx-1,hy-10,hx+9,hy, start=0,extent=180,
                        style="arc",outline="#1a1a1a",width=3)
            c.create_arc(hx+11,hy-9,hx+20,hy, start=0,extent=180,
                        style="arc",outline="#1a1a1a",width=3)
        elif emo=="curious":
            c.create_arc(hx+4,hy+3,hx+24,hy+15, start=0,extent=180,
                        style="arc",outline="#4a8a3a",width=2)
        else:
            c.create_line(hx+5,hy+8,hx+22,hy+8, fill="#4a8a3a",width=2)
        for px,py in [(x-18,y-10),(x-6,y-18),(x+5,y-21),(x+15,y-17)]:
            c.create_polygon(px-6,py+b,px,py-14+b,px+6,py+b,
                           fill="#b8eeaa",outline="")

# ============================================================
# ARRANCAR
# ============================================================
if __name__ == "__main__":
    root = tk.Tk()
    app  = DinoPetApp(root)
    root.mainloop()

