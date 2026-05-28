import tkinter as tk
import math
import datetime
import random

# ============================================================
# PALETAS DE COLOR POR HORA Y LUGAR
# ============================================================
PALETAS = {
    "outside": {
        "dawn":      {"sky": ["#1a1035", "#c0392b", "#f39c12"], "ground": ["#5a7a3a", "#3d5a28"]},
        "day":       {"sky": ["#cfe8ff", "#a8dadc", "#e8f8ff"], "ground": ["#b7e4c7", "#95d5b2"]},
        "afternoon": {"sky": ["#fcbf49", "#f77f00", "#c44b00"], "ground": ["#8db87a", "#6b9a58"]},
        "night":     {"sky": ["#0d1b2a", "#1b2a4a", "#0a0f1e"], "ground": ["#1e3010", "#142208"]},
    },
    "inside": {
        "dawn":      {"sky": ["#2c1810", "#4a2c1a", "#6b3010"], "ground": ["#8b6020", "#6b4810"]},
        "day":       {"sky": ["#f5e6d3", "#ede0c4", "#d4c4a8"], "ground": ["#c8a870", "#b09050"]},
        "afternoon": {"sky": ["#c8780a", "#a06010", "#804820"], "ground": ["#a07828", "#806018"]},
        "night":     {"sky": ["#050508", "#10101e", "#18182e"], "ground": ["#181808", "#101005"]},
    },
}

# ============================================================
# UTILIDADES
# ============================================================
def get_hora_real():
    h = datetime.datetime.now().hour
    if 5 <= h < 9:   return "dawn"
    if 9 <= h < 17:  return "day"
    if 17 <= h < 20: return "afternoon"
    return "night"

def hex_to_rgb(hex_color):
    hex_color = hex_color.lstrip("#")
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))

def rgb_to_hex(r, g, b):
    return f"#{int(r):02x}{int(g):02x}{int(b):02x}"

def lerp_color(c1, c2, t):
    r1, g1, b1 = hex_to_rgb(c1)
    r2, g2, b2 = hex_to_rgb(c2)
    return rgb_to_hex(r1 + (r2-r1)*t, g1 + (g2-g1)*t, b1 + (b2-b1)*t)

def lerp(a, b, t):
    return a + (b - a) * t

# ============================================================
# ESTRELLAS Y NUBES (generadas una sola vez)
# ============================================================
def make_stars(n, w, h):
    stars = []
    for i in range(n):
        s = i * 997 + 13
        stars.append({
            "x": (s * 7919) % w,
            "y": (s * 6271) % int(h * 0.65),
            "r": 1 + (s % 3),
            "phase": (s % 100) / 16.0,
        })
    return stars

def make_clouds(n, w, h):
    clouds = []
    for i in range(n):
        s = i * 1231 + 77
        clouds.append({
            "x": float((s * 4523) % w),
            "y": 30 + (s * 3317) % int(h * 0.28),
            "scale": 0.55 + (s % 6) * 0.16,
            "speed": 0.4 + (s % 4) * 0.2,
        })
    return clouds

# ============================================================
# APP PRINCIPAL
# ============================================================
class DinoPet:
    def __init__(self, root):
        self.root = root
        self.root.title("🌿 Dino Pet — Refugio")
        self.root.configure(bg="#f7f2ea")
        self.root.resizable(False, False)

        self.W = 700
        self.H = 420
        self.frame = 0

        # Estado
        self.location  = "outside"
        self.time_auto = True
        self.time_of_day = get_hora_real()
        self.weather   = "clear"
        self.emotion   = "happy"

        # Stats
        self.stats = {"hambre": 80.0, "alegria": 85.0, "energia": 60.0, "confianza": 35.0}

        # Generar estrellas y nubes una sola vez
        self.stars  = make_stars(120, self.W, self.H)
        self.clouds = make_clouds(6, self.W, self.H)

        self._build_ui()
        self._update_stats()
        self._animate()

    # ── UI ──────────────────────────────────────────────────
    def _build_ui(self):
        BG = "#f7f2ea"
        PANEL = "#eee5d4"
        TEXT  = "#5c4a38"
        MUTED = "#9a8a78"

        # Canvas principal
        self.canvas = tk.Canvas(self.root, width=self.W, height=self.H,
                                highlightthickness=0, bd=0)
        self.canvas.pack(padx=20, pady=(20, 8))

        # ── Stats ──
        stats_frame = tk.Frame(self.root, bg=PANEL, bd=0, relief="flat",
                               highlightbackground="#d4bc94", highlightthickness=1)
        stats_frame.pack(fill="x", padx=20, pady=4)

        tk.Label(stats_frame, text="ESTADO DE FERN", bg=PANEL, fg=MUTED,
                 font=("Georgia", 8, "bold")).pack(anchor="w", padx=12, pady=(8,2))

        bars_frame = tk.Frame(stats_frame, bg=PANEL)
        bars_frame.pack(fill="x", padx=12, pady=(0,10))

        self.stat_bars = {}
        stat_meta = [
            ("hambre",    "🍖 Hambre"),
            ("alegria",   "😊 Alegria"),
            ("energia",   "⚡ Energia"),
            ("confianza", "💖 Confianza"),
        ]
        for i, (key, label) in enumerate(stat_meta):
            row = i // 2
            col = i % 2
            f = tk.Frame(bars_frame, bg=PANEL)
            f.grid(row=row, column=col, padx=8, pady=3, sticky="ew")
            bars_frame.columnconfigure(col, weight=1)

            header = tk.Frame(f, bg=PANEL)
            header.pack(fill="x")
            tk.Label(header, text=label, bg=PANEL, fg=TEXT,
                     font=("Georgia", 9)).pack(side="left")
            val_lbl = tk.Label(header, text="80/100", bg=PANEL, fg=TEXT,
                               font=("Georgia", 9, "bold"))
            val_lbl.pack(side="right")

            bar_bg = tk.Frame(f, bg="#ddd", height=7, bd=0)
            bar_bg.pack(fill="x", pady=(2,0))
            bar_fill = tk.Frame(bar_bg, bg="#7bbf6a", height=7, bd=0)
            bar_fill.place(x=0, y=0, relheight=1.0, relwidth=0.8)

            self.stat_bars[key] = {"fill": bar_fill, "label": val_lbl, "bg": bar_bg}

        # ── Acciones (Dock) ──
        dock_frame = tk.Frame(self.root, bg=BG)
        dock_frame.pack(pady=6)

        dock_meta = [
            ("alimentar",  "🍎", "Alimentar",  "#d96060"),
            ("jugar",      "🎾", "Jugar",      "#88b04b"),
            ("dormir",     "💤", "Dormir",     "#7080c8"),
            ("acariciar",  "🤗", "Acariciar",  "#c8824a"),
        ]
        for key, icon, label, color in dock_meta:
            btn = tk.Button(dock_frame, text=f"{icon}\n{label}",
                           bg="white", fg=TEXT, font=("Georgia", 9, "bold"),
                           relief="flat", bd=0, width=8, height=3,
                           cursor="hand2",
                           command=lambda k=key: self._accion(k))
            btn.pack(side="left", padx=6)
            btn.bind("<Enter>", lambda e, b=btn, c=color: b.config(bg=c))
            btn.bind("<Leave>", lambda e, b=btn: b.config(bg="white"))

        # ── Controles ──
        ctrl_frame = tk.Frame(self.root, bg=BG)
        ctrl_frame.pack(pady=(2,10))

        def section(parent, title):
            f = tk.Frame(parent, bg=PANEL, bd=0,
                        highlightbackground="#d4bc94", highlightthickness=1)
            f.pack(side="left", padx=5, pady=4, fill="y")
            tk.Label(f, text=title, bg=PANEL, fg=MUTED,
                    font=("Georgia", 7, "bold")).pack(anchor="w", padx=8, pady=(6,2))
            return f

        def cozy_btn(parent, text, cmd, var_getter, val):
            def toggle():
                cmd(val)
                update_all_btns()
            b = tk.Button(parent, text=text, font=("Georgia", 8),
                         relief="flat", bd=0, padx=8, pady=4,
                         cursor="hand2", command=toggle)
            b.pack(side="left", padx=3, pady=(0,6))
            return b

        self.all_btns = []

        def update_all_btns():
            for b, getter, val in self.all_btns:
                active = getter() == val
                b.config(bg="#88b04b" if active else PANEL,
                         fg="white"   if active else TEXT)

        # Lugar
        sf = section(ctrl_frame, "LUGAR")
        bf = tk.Frame(sf, bg=PANEL); bf.pack(padx=6)
        for v, l in [("outside","🌳 Afuera"), ("inside","🏠 Adentro")]:
            b = cozy_btn(bf, l, lambda x: setattr(self, "location", x), lambda: self.location, v)
            self.all_btns.append((b, lambda: self.location, v))

        # Clima
        cf = section(ctrl_frame, "CLIMA")
        wf = tk.Frame(cf, bg=PANEL); wf.pack(padx=6)
        for v, l in [("clear","Despejado"), ("rain","🌧 Lluvia"), ("storm","Tormenta")]:
            b = cozy_btn(wf, l, lambda x: setattr(self, "weather", x), lambda: self.weather, v)
            self.all_btns.append((b, lambda: self.weather, v))

        # Hora
        hf = section(ctrl_frame, "HORA")
        hbf = tk.Frame(hf, bg=PANEL); hbf.pack(padx=6)
        for v, l in [("dawn","🌅"), ("day","☀️"), ("afternoon","🌇"), ("night","🌙")]:
            def set_time(x):
                self.time_of_day = x
                self.time_auto = False
            b = cozy_btn(hbf, l, set_time, lambda: self.time_of_day, v)
            self.all_btns.append((b, lambda: self.time_of_day, v))

        def toggle_auto():
            self.time_auto = not self.time_auto
            if self.time_auto:
                self.time_of_day = get_hora_real()
            update_all_btns()

        tk.Button(hbf, text="Auto", font=("Georgia", 8), relief="flat",
                 bd=0, padx=8, pady=4, bg=PANEL, fg=TEXT,
                 cursor="hand2", command=toggle_auto).pack(side="left", padx=3, pady=(0,6))

        # Emocion
        ef = section(ctrl_frame, "DINO")
        ebf = tk.Frame(ef, bg=PANEL); ebf.pack(padx=6)
        for v, l in [("happy","😄"), ("sleepy","😴"), ("curious","🤔"), ("neutral","😐")]:
            b = cozy_btn(ebf, l, lambda x: setattr(self, "emotion", x), lambda: self.emotion, v)
            self.all_btns.append((b, lambda: self.emotion, v))

        update_all_btns()
        self.update_all_btns = update_all_btns

    # ── ACCIONES ────────────────────────────────────────────
    def _accion(self, key):
        s = self.stats
        if key == "alimentar":
            s["hambre"]    = min(100, s["hambre"]    + 20)
        elif key == "jugar":
            s["alegria"]   = min(100, s["alegria"]   + 15)
            s["confianza"] = min(100, s["confianza"] + 10)
        elif key == "dormir":
            s["energia"]   = min(100, s["energia"]   + 25)
            s["alegria"]   = min(100, s["alegria"]   + 5)
        elif key == "acariciar":
            s["confianza"] = min(100, s["confianza"] + 20)
            s["alegria"]   = min(100, s["alegria"]   + 10)
        self._refresh_stats()

    def _update_stats(self):
        s = self.stats
        s["hambre"]    = max(0, s["hambre"]    - 1.0)
        s["alegria"]   = max(0, s["alegria"]   - 0.5)
        s["energia"]   = max(0, s["energia"]   - 0.3)
        s["confianza"] = max(0, s["confianza"] - 0.2)
        self._refresh_stats()
        self.root.after(3000, self._update_stats)

    def _refresh_stats(self):
        for key, widgets in self.stat_bars.items():
            val = self.stats[key]
            color = "#7bbf6a" if val > 60 else "#e8b450" if val > 30 else "#d96060"
            pct = val / 100.0
            bg_w = widgets["bg"].winfo_width() or 200
            widgets["fill"].place(x=0, y=0, relheight=1.0, width=max(4, bg_w * pct))
            widgets["fill"].config(bg=color)
            widgets["label"].config(text=f"{int(val)}/100", fg=color)

    # ── ANIMACION ───────────────────────────────────────────
    def _animate(self):
        if self.time_auto:
            self.time_of_day = get_hora_real()
        self.frame += 1
        self._draw()
        self.root.after(33, self._animate)  # ~30fps

    # ── DIBUJO PRINCIPAL ────────────────────────────────────
    def _draw(self):
        c = self.canvas
        c.delete("all")
        f  = self.frame
        W, H = self.W, self.H
        tod = self.time_of_day
        loc = self.location
        wth = self.weather
        emo = self.emotion
        pal = PALETAS[loc][tod]

        # ── Cielo (gradiente simulado con franjas) ──
        sky = pal["sky"]
        bands = 60
        gy = int(H * 0.76)
        for i in range(bands):
            t = i / bands
            if t < 0.5:
                color = lerp_color(sky[0], sky[1], t * 2)
            else:
                color = lerp_color(sky[1], sky[2], (t - 0.5) * 2)
            y0 = int(i * gy / bands)
            y1 = int((i+1) * gy / bands)
            c.create_rectangle(0, y0, W, y1, fill=color, outline="")

        # ── Estrellas ──
        if loc == "outside":
            star_vis = 1.0 if tod == "night" else 0.45 if tod == "dawn" else 0.0
            if star_vis > 0:
                for s in self.stars:
                    alpha_t = abs(math.sin(f / 60.0 + s["phase"]))
                    if alpha_t * star_vis > 0.2:
                        c.create_oval(
                            s["x"]-s["r"], s["y"]-s["r"],
                            s["x"]+s["r"], s["y"]+s["r"],
                            fill="#dce8ff", outline=""
                        )

        # ── Sol ──
        if loc == "outside" and tod != "night":
            pos  = {"dawn": (W*0.12, H*0.55), "day": (W*0.55, H*0.16), "afternoon": (W*0.85, H*0.5)}
            cols = {"dawn": "#ff8c42",         "day": "#fff9a0",         "afternoon": "#ff7040"}
            sx, sy = pos.get(tod, (W*0.5, H*0.2))
            sc = cols.get(tod, "#fff9a0")
            bob = math.sin(f / 200.0) * 3
            # Glow
            for r in [60, 45, 30]:
                c.create_oval(sx-r, sy+bob-r, sx+r, sy+bob+r,
                             fill="", outline=sc, width=1)
            c.create_oval(sx-18, sy+bob-18, sx+18, sy+bob+18, fill=sc, outline="")

        # ── Luna ──
        if loc == "outside" and tod == "night":
            mx, my = W*0.82, H*0.16
            bob = math.sin(f / 250.0) * 4
            for r in [50, 38, 26]:
                c.create_oval(mx-r, my+bob-r, mx+r, my+bob+r,
                             fill="", outline="#dce8ff", width=1)
            c.create_oval(mx-20, my+bob-20, mx+20, my+bob+20, fill="#dce8ff", outline="")
            # Sombra luna
            night_sky = PALETAS["outside"]["night"]["sky"][1]
            c.create_oval(mx-17+9, my+bob-17-4, mx+17+9, my+bob+17-4,
                         fill=night_sky, outline="")

        # ── Nubes ──
        if loc == "outside" and tod != "night":
            for cl in self.clouds:
                cl["x"] = (cl["x"] + cl["speed"]) % (W + 200)
                cx = cl["x"] - 100
                cy = cl["y"]
                sc = cl["scale"]
                alpha = 0.5 if wth in ("rain", "storm") else 0.85
                self._draw_cloud(c, cx, cy, sc)

        # ── Interior ──
        if loc == "inside":
            self._draw_indoor(c, tod, W, H)

        # ── Suelo ──
        ground = pal["ground"]
        pts = [0, H]
        for x in range(0, W+1, 40):
            bump = math.sin(x/80.0)*10 + math.sin(x/30.0+1)*5
            pts += [x, int(H*0.72 + bump)]
        pts += [W, H]
        c.create_polygon(pts, fill=ground[0], outline="")

        # ── Lluvia ──
        if wth in ("rain", "storm"):
            intensity = 2.2 if wth == "storm" else 1.0
            for i in range(int(80 * intensity)):
                rx = int((i * 137.5 + f * 3.5) % (W + 80)) - 40
                ry = int((i * 97.3  + f * 5.0) % H)
                c.create_line(rx, ry, rx-5, ry+16, fill="#a8d8f0", width=1)

        # ── Dino ──
        self._draw_dino(c, f, emo, W, H)

    # ── NUBE ────────────────────────────────────────────────
    def _draw_cloud(self, c, x, y, sc):
        parts = [
            (x,        y,        22*sc),
            (x+28*sc,  y-8*sc,   28*sc),
            (x+58*sc,  y,        20*sc),
            (x+20*sc,  y+8*sc,   18*sc),
            (x+42*sc,  y+8*sc,   16*sc),
        ]
        for cx, cy, r in parts:
            c.create_oval(cx-r, cy-r, cx+r, cy+r, fill="white", outline="")

    # ── INTERIOR ────────────────────────────────────────────
    def _draw_indoor(self, c, tod, W, H):
        gy = int(H * 0.72)
        wx, wy, ww, wh = int(W*0.67), int(H*0.09), 118, 148
        win_col = {"dawn":"#ff9060","day":"#b8e8ff","afternoon":"#ffb050","night":"#08082a"}
        c.create_rectangle(wx, wy, wx+ww, wy+wh, fill=win_col.get(tod,"#b8e8ff"), outline="#8b5e20", width=8)
        c.create_line(wx+ww//2, wy, wx+ww//2, wy+wh, fill="#8b5e20", width=4)
        c.create_line(wx, wy+wh//2, wx+ww, wy+wh//2, fill="#8b5e20", width=4)
        # Lampara
        lx, ly = int(W*0.15), gy-90
        c.create_rectangle(lx-4, ly, lx+4, gy, fill="#8b5e20", outline="")
        c.create_oval(lx-32, ly-19, lx+32, ly+19, fill="#e8c060", outline="")
        if tod in ("night", "dawn"):
            for r in [100, 75, 50]:
                c.create_oval(lx-r, ly-r+28, lx+r, ly+r+28,
                             fill="", outline="#ffe87022", width=2)

    # ── DINO ────────────────────────────────────────────────
    def _draw_dino(self, c, f, emo, W, H):
        x, y = int(W*0.44), int(H*0.70)
        bob      = math.sin(f / 22.0) * (4 if emo == "happy" else 1.5)
        leg_swing = math.sin(f / 10.0) * (5 if emo == "happy" else 2)
        blink    = (f % 6) / 6.0 if f % 120 < 6 else 1.0

        body_color  = "#7bbf6a"
        body_light  = "#9fdc8a"
        belly_color = "#f9eac3"
        snout_color = "#8ed07a"
        spike_color = "#b8eeaa"
        dark_color  = "#1a1a1a"

        b = bob  # shortcut

        # Sombra
        c.create_oval(x-35, y+16, x+35, y+32, fill="#222222", outline="")

        # Cola
        c.create_polygon(
            x-22, y+5+b,
            x-54, y+24+b,
            x-46, y+38+b,
            x-34, y+28+b,
            x-14, y+12+b,
            fill=body_color, outline=""
        )

        # Cuerpo
        c.create_oval(x-33, y-23+b, x+33, y+23+b, fill=body_color, outline="")
        c.create_oval(x-18, y-8+b,  x+18, y+18+b, fill=body_light, outline="")

        # Barriga
        c.create_oval(x-21, y-8+b, x+21, y+20+b, fill=belly_color, outline="")

        # Patas
        c.create_oval(x-19, y+11+b+leg_swing,  x-3,  y+33+b+leg_swing,  fill=body_color, outline="")
        c.create_oval(x+3,  y+11+b-leg_swing, x+19, y+33+b-leg_swing, fill=body_color, outline="")

        # Brazo
        c.create_oval(x+21, y-6+b, x+33, y+12+b, fill=body_color, outline="")

        # Cuello
        c.create_polygon(
            x+14, y-8+b,
            x+22, y-42+b,
            x+40, y-42+b,
            x+40, y-8+b,
            x+25, y+b,
            fill=body_color, outline=""
        )

        # Cabeza
        hx, hy = x+27, y-52+int(b)
        c.create_oval(hx-19, hy-14, hx+19, hy+14, fill=body_color, outline="")

        # Hocico
        c.create_oval(hx+4, hy-3, hx+24, hy+11, fill=snout_color, outline="")

        # Ojos
        ey = int(5 * blink)
        c.create_oval(hx-1,  hy-5-ey, hx+9,  hy-5+ey, fill=dark_color, outline="")
        c.create_oval(hx+11, hy-4-ey, hx+20, hy-4+ey, fill=dark_color, outline="")
        if blink > 0.3:
            c.create_oval(hx,   hy-6, hx+4,  hy-2,  fill="white", outline="")
            c.create_oval(hx+12, hy-5, hx+15, hy-2, fill="white", outline="")

        # Boca
        if emo == "happy":
            c.create_arc(hx+4, hy+1, hx+24, hy+15, start=180, extent=180,
                        style="arc", outline="#4a8a3a", width=2)
        elif emo == "sleepy":
            c.create_line(hx+4, hy+8, hx+22, hy+8, fill="#4a8a3a", width=2)
            # Ojos semicerrados
            c.create_arc(hx-1, hy-10, hx+9, hy, start=0, extent=180,
                        style="arc", outline=dark_color, width=3)
            c.create_arc(hx+11, hy-9, hx+20, hy, start=0, extent=180,
                        style="arc", outline=dark_color, width=3)
        elif emo == "curious":
            c.create_arc(hx+4, hy+3, hx+24, hy+15, start=0, extent=180,
                        style="arc", outline="#4a8a3a", width=2)
        else:
            c.create_line(hx+5, hy+8, hx+22, hy+8, fill="#4a8a3a", width=2)

        # Puas dorsales
        spikes = [(x-18,y-10),(x-6,y-18),(x+5,y-21),(x+15,y-17)]
        for px, py in spikes:
            c.create_polygon(
                px-6, py+b,
                px,   py-14+b,
                px+6, py+b,
                fill=spike_color, outline=""
            )

# ============================================================
# ARRANCAR
# ============================================================
if __name__ == "__main__":
    root = tk.Tk()
    app = DinoPet(root)
    root.mainloop()
