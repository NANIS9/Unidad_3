"""Versión Ana: cuaderno de despacho guiado, papel crema y acentos coral."""
import queue
import threading
import tkinter as tk
from tkinter import messagebox, ttk

import numpy as np
import motor
import visuales


P = {
    "bg": "#f7f0e8", "surface": "#fffaf5", "sidebar": "#fffaf5",
    "main": "#c65445", "accent": "#e18a63", "green": "#52866a",
    "text": "#433b37", "muted": "#8a7d75", "grid": "#eaded4",
}
STEPS = [
    ("home", "Resumen", "Lectura de turno"),
    ("data", "01 · Datos", "Muestra sintética"),
    ("rf", "02 · Bosque", "Predicción"),
    ("km", "03 · Segmentos", "K-Means + PCA"),
    ("cnn", "04 · Visión", "MNIST / CNN"),
    ("verify", "05 · Revisión", "Aserciones"),
    ("sim", "Prueba", "Simular envío"),
]


class AnaNotebook:
    """Interfaz por pasos: el contexto actual ocupa una hoja de trabajo central."""
    def __init__(self, root):
        self.root = root
        root.title("ANA · Cuaderno de despacho")
        root.geometry("1440x930")
        root.minsize(1120, 740)
        root.configure(bg=P["bg"])
        self.state = motor.load_state() or {}
        self.events = queue.Queue()
        self.busy = False
        self.step = "home"
        self.mode = "2d"
        self.variable = tk.StringVar(value="distancia_km")
        self.total = tk.StringVar(value="1,000,000")
        self.epochs = tk.StringVar(value="5")
        self.cnn_enabled = tk.BooleanVar(value=True)
        self._shell()
        self.show("home")
        root.after(130, self.poll)

    def _shell(self):
        mast = tk.Frame(self.root, bg=P["main"], height=96)
        mast.pack(fill="x")
        mast.pack_propagate(False)
        title = tk.Frame(mast, bg=P["main"])
        title.pack(side="left", padx=24, pady=15)
        tk.Label(title, text="ANA", bg=P["main"], fg="white",
                 font=("Georgia", 24, "bold")).pack(anchor="w")
        tk.Label(title, text="CUADERNO DE DESPACHO   /   LOGÍSTICA MEXICANA",
                 bg=P["main"], fg="#ffe8dc", font=("Segoe UI", 8, "bold")).pack(anchor="w")
        ctrl = tk.Frame(mast, bg=P["main"])
        ctrl.pack(side="right", padx=18, pady=21)
        ttk.Combobox(ctrl, textvariable=self.total, values=["10,000", "50,000", "250,000", "1,000,000"],
                     state="readonly", width=13).pack(side="left", padx=4)
        ttk.Combobox(ctrl, textvariable=self.epochs, values=["1", "3", "5"],
                     state="readonly", width=4).pack(side="left", padx=4)
        tk.Checkbutton(ctrl, text="CNN", variable=self.cnn_enabled, bg=P["main"], fg="white",
                       selectcolor=P["main"], activebackground=P["main"]).pack(side="left", padx=4)
        self.run_btn = tk.Button(ctrl, text="INICIAR", command=self.start, bg="#433b37", fg="white",
                                 bd=0, padx=15, pady=9, font=("Segoe UI", 9, "bold"))
        self.run_btn.pack(side="left", padx=6)
        self.progress = ttk.Progressbar(self.root, maximum=100)
        self.progress.pack(fill="x")

        self.stepsbar = tk.Frame(self.root, bg=P["bg"], padx=18, pady=10)
        self.stepsbar.pack(fill="x")
        self.step_buttons = {}
        for key, label, _ in STEPS:
            b = tk.Button(self.stepsbar, text=label, command=lambda k=key: self.show(k),
                          bg=P["surface"], fg=P["muted"], activebackground="#f1ded1",
                          bd=0, padx=10, pady=7, font=("Segoe UI", 8, "bold"))
            b.pack(side="left", padx=3)
            self.step_buttons[key] = b
        self.status = tk.Label(self.stepsbar, text="PREPARADA", bg="#e6eee3", fg=P["green"],
                               font=("Segoe UI", 8, "bold"), padx=9, pady=6)
        self.status.pack(side="right")

        self.sheet = tk.Frame(self.root, bg=P["surface"], highlightthickness=1,
                              highlightbackground=P["grid"])
        self.sheet.pack(fill="both", expand=True, padx=20, pady=(2, 8))
        self.heading = tk.Frame(self.sheet, bg=P["surface"])
        self.heading.pack(fill="x", padx=20, pady=(15, 4))
        self.title_label = tk.Label(self.heading, text="", bg=P["surface"], fg=P["text"],
                                    font=("Georgia", 17, "bold"))
        self.title_label.pack(anchor="w")
        self.sub_label = tk.Label(self.heading, text="", bg=P["surface"], fg=P["muted"],
                                  font=("Segoe UI", 9))
        self.sub_label.pack(anchor="w", pady=(2, 0))
        self.content = tk.Frame(self.sheet, bg=P["surface"])
        self.content.pack(fill="both", expand=True, padx=15, pady=8)
        bottom = tk.Frame(self.root, bg="#efe5dc", height=67)
        bottom.pack(fill="x", padx=20, pady=(0, 9))
        bottom.pack_propagate(False)
        tk.Label(bottom, text="CUADERNO DE ACTIVIDAD", bg="#efe5dc", fg=P["main"],
                 font=("Consolas", 8, "bold")).pack(anchor="w", padx=10, pady=(4, 0))
        self.log = tk.Text(bottom, bg="#efe5dc", fg=P["text"], bd=0, height=2,
                           font=("Consolas", 8), wrap="word")
        self.log.pack(fill="both", expand=True, padx=10, pady=(0, 3))
        self.log.insert("end", "Elige una actividad. La ejecución completa conserva el orden indicado en la práctica.")
        self.log.configure(state="disabled")

    def _card(self, title, note=None):
        c = tk.Frame(self.content, bg=P["surface"], highlightthickness=1, highlightbackground=P["grid"])
        tk.Label(c, text=title, bg=P["surface"], fg=P["text"],
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=12, pady=(10, 1))
        if note:
            tk.Label(c, text=note, bg=P["surface"], fg=P["muted"],
                     font=("Segoe UI", 8)).pack(anchor="w", padx=12)
        body = tk.Frame(c, bg=P["surface"])
        body.pack(fill="both", expand=True, padx=8, pady=7)
        return c, body

    def show(self, step):
        self.step = step
        for key, b in self.step_buttons.items():
            b.configure(bg=P["main"] if key == step else P["surface"],
                        fg="white" if key == step else P["muted"])
        labels = {
            "home": ("Lectura de turno", "Resumen de la operación sintética y salud de los modelos."),
            "data": ("01 · Formar la muestra", "Variables operativas, puntuación z y etiqueta logística."),
            "rf": ("02 · Anticipar retrasos", "Clasificador Random Forest y evaluación sobre datos de prueba."),
            "km": ("03 · Ordenar territorios", "K-Means agrupa envíos sin recibir la etiqueta retraso."),
            "cnn": ("04 · Leer cifras", "Red convolucional PyTorch para clasificación de dígitos MNIST."),
            "verify": ("05 · Cerrar la corrida", "Aserciones e inventario de artefactos."),
            "sim": ("Prueba de envío", "Combina inferencia RF, cluster y probabilidad logística."),
        }
        self.title_label.configure(text=labels[step][0])
        self.sub_label.configure(text=labels[step][1])
        for child in self.content.winfo_children():
            child.destroy()
        getattr(self, f"_view_{step}")()

    def _view_home(self):
        d, rf, km, cnn = (self.state.get(k) for k in ("datos", "random_forest", "kmeans", "cnn"))
        cards = tk.Frame(self.content, bg=P["surface"])
        cards.pack(fill="x", pady=(0, 8))
        values = [
            ("REGISTROS", f"{d['total_registros']:,}" if d else "—"),
            ("RETRASO", f"{d['porcentaje_retraso']}%" if d else "—"),
            ("F1 RANDOM FOREST", f"{rf['metricas']['f1']*100:.2f}%" if rf else "—"),
            ("CNN", f"{cnn['accuracy']:.2f}%" if cnn and cnn.get("ejecutado") else "—"),
        ]
        for name, value in values:
            tile = tk.Frame(cards, bg="#f4e9df", padx=12, pady=8)
            tile.pack(side="left", fill="x", expand=True, padx=4)
            tk.Label(tile, text=name, bg="#f4e9df", fg=P["muted"],
                     font=("Segoe UI", 8, "bold")).pack(anchor="w")
            tk.Label(tile, text=value, bg="#f4e9df", fg=P["main"],
                     font=("Georgia", 19, "bold")).pack(anchor="w", pady=2)
        c, body = self._card("Pulso logístico", "Balance de entregas y tasa de retraso en cada cluster.")
        c.pack(fill="both", expand=True)
        visuales.draw(body, self.state, "overview", P)

    def _view_data(self):
        bar = tk.Frame(self.content, bg=P["surface"])
        bar.pack(fill="x", pady=(0, 5))
        tk.Label(bar, text="Consultar", bg=P["surface"], fg=P["muted"],
                 font=("Segoe UI", 8, "bold")).pack(side="left", padx=5)
        combo = ttk.Combobox(bar, textvariable=self.variable, state="readonly", width=23,
                             values=["distancia_km", "peso_kg", "trafico", "preparacion_horas",
                                     "paquetes", "sigmoide", "correlacion"])
        combo.pack(side="left")
        card, body = self._card("Análisis exploratorio", "Histograma y tasa de retraso; sigmoide o matriz Pearson.")
        card.pack(fill="both", expand=True)
        visuales.draw(body, self.state, "data", P, variable=self.variable.get())
        stats = self.state.get("datos", {}).get("stats", {})
        tk.Label(self.content, text="   ·   ".join(f"{k}: μ={stats[k]['mean']:.2f}" for k in motor.FEATURES) if stats else "Sin datos",
                 bg=P["surface"], fg=P["text"], font=("Consolas", 8)).pack(anchor="w", pady=6)
        combo.bind("<<ComboboxSelected>>", lambda _e: self.show("data"))

    def _view_rf(self):
        rf = self.state.get("random_forest")
        line = tk.Frame(self.content, bg=P["surface"])
        line.pack(fill="x", pady=4)
        if rf:
            for k, v in rf["metricas"].items():
                f = tk.Frame(line, bg="#f4e9df", padx=8, pady=7)
                f.pack(side="left", fill="x", expand=True, padx=3)
                tk.Label(f, text=k.upper(), bg="#f4e9df", fg=P["muted"],
                         font=("Segoe UI", 7, "bold")).pack(anchor="w")
                tk.Label(f, text=f"{v*100:.2f}%" if k != "roc_auc" else f"{v:.4f}",
                         bg="#f4e9df", fg=P["main"], font=("Georgia", 15, "bold")).pack(anchor="w")
        card, body = self._card("Matriz e importancia", "Errores de clasificación y valor relativo de predictores.")
        card.pack(fill="both", expand=True, pady=5)
        visuales.draw(body, self.state, "rf", P)
        if rf:
            tk.Label(self.content, text=f"Entrenamiento: {rf['n_train']:,} · Prueba: {rf['n_test']:,} · class_weight=balanced · 100 árboles",
                     bg=P["surface"], fg=P["muted"], font=("Consolas", 8)).pack(anchor="w", pady=4)

    def _view_km(self):
        bar = tk.Frame(self.content, bg=P["surface"])
        bar.pack(fill="x", pady=4)
        for mode, title in [("2d", "PLANO 2D"), ("3d", "VOLUMEN 3D")]:
            tk.Button(bar, text=title, command=lambda m=mode: self._set_mode(m),
                      bg=P["main"] if self.mode == mode else "#f4e9df",
                      fg="white" if self.mode == mode else P["text"],
                      bd=0, padx=11, pady=6).pack(side="left", padx=3)
        card, body = self._card("Segmentos y centroides", "StandardScaler antes de la distancia euclidiana.")
        card.pack(fill="both", expand=True)
        visuales.draw(body, self.state, "kmeans", P, mode=self.mode)
        row = tk.Frame(self.content, bg=P["surface"])
        row.pack(fill="x", pady=6)
        elbow, ebody = self._card("Método del codo")
        elbow.pack(side="left", fill="both", expand=True, padx=3)
        visuales.draw(ebody, self.state, "elbow", P)
        profiles, pbody = self._card("Ficha de grupos")
        profiles.pack(side="left", fill="both", expand=True, padx=3)
        for p in self.state.get("kmeans", {}).get("perfiles", []):
            tk.Label(pbody, text=f"G{p['cluster']} · {p['nombre']} · {p['porcentaje_retrasos']}% retraso · {p['cantidad']:,} envíos",
                     bg=P["surface"], fg=p["color"], anchor="w", font=("Segoe UI", 8, "bold")).pack(fill="x", pady=2)

    def _set_mode(self, mode):
        self.mode = mode
        self.show("km")

    def _view_cnn(self):
        cnn = self.state.get("cnn", {})
        tk.Label(self.content, text=(
            f"PyTorch · {cnn['epocas']} épocas · {cnn['dispositivo']} · {cnn['accuracy']:.2f}%"
            if cnn and cnn.get("ejecutado") else "CNN pendiente · se entrena al ejecutar con la casilla activada."
        ), bg="#f4e9df", fg=P["text"], padx=11, pady=7,
                 font=("Segoe UI", 9, "bold")).pack(fill="x", pady=4)
        pair = tk.Frame(self.content, bg=P["surface"])
        pair.pack(fill="both", expand=True)
        a, abody = self._card("Curva de aprendizaje")
        a.pack(side="left", fill="both", expand=True, padx=3)
        visuales.draw(abody, self.state, "cnn", P)
        b, bbody = self._card("Exactitud por cifra")
        b.pack(side="left", fill="both", expand=True, padx=3)
        visuales.draw(bbody, self.state, "digits", P)
        lab = tk.Frame(self.content, bg=P["surface"], padx=10, pady=8)
        lab.pack(fill="both", expand=True, pady=6)
        tk.Label(lab, text="Escribe una cifra o prueba una muestra", bg=P["surface"],
                 fg=P["text"], font=("Segoe UI", 9, "bold")).pack(anchor="w")
        self.pixels = np.zeros((28, 28), dtype=np.uint8)
        self.digit_canvas = tk.Canvas(lab, width=168, height=168, bg="#101a20", highlightthickness=0)
        self.digit_canvas.pack(side="left", pady=7)
        self.digit_canvas.bind("<B1-Motion>", self._paint)
        self.digit_canvas.bind("<Button-1>", self._paint)
        buttons = tk.Frame(lab, bg=P["surface"], padx=9)
        buttons.pack(side="left", fill="y")
        tk.Button(buttons, text="RECONOCER", command=self._recognize, bg=P["main"], fg="white",
                  bd=0, padx=10, pady=7).pack(anchor="w", pady=3)
        tk.Button(buttons, text="LIMPIAR", command=self._clear, bg="#f4e9df", fg=P["text"],
                  bd=0, padx=10, pady=7).pack(anchor="w", pady=3)
        self.digit_text = tk.Label(buttons, text="Dígito —", bg=P["surface"], fg=P["main"],
                                   font=("Georgia", 15, "bold"))
        self.digit_text.pack(anchor="w", pady=8)
        self.maps = tk.Frame(lab, bg=P["surface"])
        self.maps.pack(side="left", fill="both", expand=True)

    def _paint(self, event):
        x, y = min(27, max(0, event.x // 6)), min(27, max(0, event.y // 6))
        self.pixels[max(0, y-1):min(28, y+2), max(0, x-1):min(28, x+2)] = 255
        self.digit_canvas.create_oval(event.x-7, event.y-7, event.x+7, event.y+7, fill="white", outline="white")

    def _clear(self):
        self.pixels.fill(0)
        self.digit_canvas.delete("all")
        self.digit_text.configure(text="Dígito —")
        visuales.clear(self.maps)

    def _recognize(self):
        try:
            model = motor.load_cnn()
            if model is None:
                raise FileNotFoundError("Entrena la CNN primero.")
            res = motor.predict_digit(model, self.pixels)
            self.digit_text.configure(text=f"{res['predicho']} · {res['confianza']:.1f}%")
            visuales.draw_feature_maps(self.maps, res, P)
        except Exception as exc:
            messagebox.showwarning("Reconocimiento", str(exc))

    def _view_verify(self):
        result = self.state.get("verificacion")
        card, body = self._card("Firma de la corrida", "Validación ejecutable; cada criterio debe aparecer aprobado.")
        card.pack(fill="both", expand=True, pady=5)
        if not result:
            tk.Label(body, text="Todavía no se ejecuta la fase de auditoría.",
                     bg=P["surface"], fg=P["muted"]).pack(anchor="w")
            return
        for check in result["pruebas"]:
            tk.Label(body, text=f"{'✓' if check['ok'] else '×'}   {check['nombre']} — {check['regla']}",
                     bg=P["surface"], fg=P["green"] if check["ok"] else P["main"],
                     anchor="w", font=("Segoe UI", 9, "bold"), pady=5).pack(fill="x")
        files, fb = self._card("Inventario")
        files.pack(fill="both", expand=True, pady=5)
        for item in result["artefactos"]:
            tk.Label(fb, text=f"{item['archivo']}  ·  {item['bytes']/1024:.1f} KB",
                     bg=P["surface"], fg=P["muted"], anchor="w", font=("Consolas", 8)).pack(fill="x")

    def _view_sim(self):
        left, lb = self._card("Datos del paquete")
        left.pack(side="left", fill="y", padx=4)
        right, rb = self._card("Respuesta del sistema", "RF por mayoría · K-Means por distancia · sigmoide explicativa.")
        right.pack(side="left", fill="both", expand=True, padx=4)
        self.sim_vars = {f: tk.DoubleVar(value=v) for f, v in {
            "distancia_km": 620, "peso_kg": 14, "trafico": 6, "preparacion_horas": 3, "paquetes": 7
        }.items()}
        for f, var in self.sim_vars.items():
            lo, hi = (1, 1500) if f == "distancia_km" else (.1, 40) if f == "peso_kg" else (1, 10) if f == "trafico" else (.1, 12) if f == "preparacion_horas" else (1, 20)
            tk.Label(lb, text=motor.LABELS[f], bg=P["surface"], fg=P["text"],
                     font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(5, 0))
            tk.Scale(lb, from_=lo, to=hi, resolution=1 if f in ("trafico", "paquetes") else .1,
                     variable=var, orient="horizontal", length=260, showvalue=True, bg=P["surface"],
                     troughcolor="#eaded4", highlightthickness=0).pack(fill="x")
        tk.Button(lb, text="CALCULAR", command=self._simulate, bg=P["main"], fg="white",
                  bd=0, padx=11, pady=7).pack(anchor="w", pady=8)
        self.sim_label = tk.Label(rb, text="Sin predicción", bg=P["surface"], fg=P["text"],
                                  font=("Georgia", 13, "bold"), justify="left")
        self.sim_label.pack(anchor="w")

    def _simulate(self):
        try:
            values = {k: v.get() for k, v in self.sim_vars.items()}
            values["trafico"], values["paquetes"] = int(values["trafico"]), int(values["paquetes"])
            res = motor.predict_shipment(values)
            self.sim_label.configure(text=f"{res['etiqueta']} · RF {res['probabilidad']:.1f}%\n"
                                     f"Votos {res['votos_retraso']} retraso / {res['votos_a_tiempo']} a tiempo\n"
                                     f"Cluster {res['cluster']} · Riesgo teórico {res['probabilidad_teorica']:.1f}%")
        except Exception as exc:
            messagebox.showwarning("Prueba", str(exc))

    def start(self):
        if self.busy:
            return
        self.busy = True
        self.run_btn.configure(state="disabled", text="EN PROCESO")
        args = (int(self.total.get().replace(",", "")), self.cnn_enabled.get(), int(self.epochs.get()))

        def worker():
            try:
                result = motor.run_pipeline(*args,
                    log=lambda s: self.events.put(("log", s)),
                    progress=lambda p, s: self.events.put(("progress", p, s)))
                self.events.put(("done", result))
            except Exception as exc:
                self.events.put(("error", str(exc)))
        threading.Thread(target=worker, daemon=True).start()
        self._append_log(f"Se abrió la corrida para {args[0]:,} registros.")

    def _append_log(self, text):
        self.log.configure(state="normal")
        self.log.insert("end", "\n" + text)
        self.log.see("end")
        self.log.configure(state="disabled")

    def poll(self):
        try:
            while True:
                item = self.events.get_nowait()
                if item[0] == "log":
                    self._append_log(item[1])
                elif item[0] == "progress":
                    self.progress["value"] = item[1]
                    self.status.configure(text=f"{item[1]}% · {item[2].upper()}")
                elif item[0] == "done":
                    self.state = item[1]
                    self.busy = False
                    self.run_btn.configure(state="normal", text="INICIAR")
                    self.progress["value"] = 100
                    self.status.configure(text="LISTA PARA REVISIÓN")
                    self.show(self.step)
                    self._append_log("Corrida cerrada. Las vistas utilizan el estado recién guardado.")
                elif item[0] == "error":
                    self.busy = False
                    self.run_btn.configure(state="normal", text="INICIAR")
                    self._append_log("ERROR · " + item[1])
                    messagebox.showerror("Ejecución", item[1])
        except queue.Empty:
            pass
        self.root.after(130, self.poll)


if __name__ == "__main__":
    window = tk.Tk()
    app = AnaNotebook(window)
    window.mainloop()
