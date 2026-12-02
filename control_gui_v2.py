import os
import subprocess
import threading
import tkinter as tk
from PIL import Image, ImageTk

# ================= CONFIGURACIÓN =================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
COMANDOS_DIR = os.path.join(BASE_DIR, "COMANDOS")
SENSOR_DIR = os.path.join(BASE_DIR, "SENSOR")

PINES = {
    1: {"nombre": "Luz Piloto 1",  "sub": "Salida PIN 7", "pin": "7"},
    2: {"nombre": "Luz Piloto 2",  "sub": "Salida PIN 8", "pin": "8"},
    3: {"nombre": "Luz Piloto 3",  "sub": "Salida PIN 9", "pin": "9"},
    4: {"nombre": "Control Total", "sub": "Todas las luces", "pin": ""}
}

# (Carpeta, Sufijo, Extensión)
LENGUAJES = {
    "Bash": ("SH",  "",    ".sh"),
    "C":    ("C",   "c",   ""),
    "ASM":  ("ASM", "ASM", "")
}

# ================= PALETA DE COLORES (TEMA MODERNO) =================
COLOR_BG           = "#0f172a"  # Fondo principal oscuro
COLOR_CARD         = "#1e293b"  # Fondo de tarjetas
COLOR_SUBCARD      = "#273549"  # Contenedor interno
COLOR_TEXT         = "#f8fafc"  # Texto principal blanco suave
COLOR_MUTED        = "#94a3b8"  # Texto secundario gris azulado
COLOR_ON           = "#10b981"  # Verde esmeralda (Encendido / Activo)
COLOR_ON_HOVER     = "#059669"
COLOR_OFF          = "#ef4444"  # Rojo coral (Apagado / Alerta)
COLOR_OFF_HOVER    = "#dc2626"
COLOR_ACCENT       = "#3b82f6"  # Azul primario (Timer / Sensor)
COLOR_WARN         = "#f59e0b"  # Ámbar (Conectando)
COLOR_PILL_OFF     = "#334155"  # Estado apagado neutro
COLOR_BTN_DISABLED = "#1e293b"  # Fondo apagado para botón deshabilitado

estados_actuales = {"7": "1", "8": "1", "9": "1"}
estado_pir = {"supervision": "0", "alerta": "0"}
arduino_conectado = False

# ================= MONITOREO EN TIEMPO REAL =================
def consultar_arduino_loop():
    global estados_actuales, estado_pir, arduino_conectado
    bin_lectura = os.path.join(COMANDOS_DIR, "C", "lecturaArduino")
    sh_pir_estado = os.path.join(SENSOR_DIR, "pir_estado.sh")

    while True:
        try:
            # 1. Consultar pines 7, 8 y 9 (binario C existente)
            res = subprocess.run([bin_lectura], capture_output=True, text=True, timeout=4)
            if res.returncode == 0:
                partes = res.stdout.strip().split(",")
                if len(partes) == 3:
                    estados_actuales["7"] = partes[0]
                    estados_actuales["8"] = partes[1]
                    estados_actuales["9"] = partes[2]
                    arduino_conectado = True
                else:
                    arduino_conectado = False
            else:
                arduino_conectado = False

            # 2. Consultar estado del PIR y su alerta/buzzer (script SH en SENSOR/)
            if arduino_conectado and os.path.exists(sh_pir_estado):
                res_pir = subprocess.run(["bash", sh_pir_estado], capture_output=True, text=True, timeout=4)
                if res_pir.returncode == 0:
                    partes_pir = res_pir.stdout.strip().split(",")
                    if len(partes_pir) == 2:
                        estado_pir["supervision"] = partes_pir[0]
                        estado_pir["alerta"] = partes_pir[1]
        except Exception:
            arduino_conectado = False

        threading.Event().wait(0.5)

# ================= LÓGICA DE CONTROL =================
def ejecutar_comando(accion, opcion, lenguaje):
    pin = PINES[opcion]["pin"]
    carpeta, sufijo, ext = LENGUAJES[lenguaje]
    ruta = os.path.join(COMANDOS_DIR, carpeta, f"{accion}remoto{pin}{sufijo}{ext}")

    def tarea():
        if os.path.exists(ruta):
            cmd = ["bash", ruta] if ext == ".sh" else [ruta]
            subprocess.run(cmd)
        else:
            print(f"Error: No se encontró {ruta}")

    threading.Thread(target=tarea, daemon=True).start()

def ejecutar_comando_pir(accion):
    """Ejecuta pir_on.sh o pir_off.sh desde la carpeta SENSOR"""
    script = "pir_on.sh" if accion == "on" else "pir_off.sh"
    ruta = os.path.join(SENSOR_DIR, script)

    def tarea():
        if os.path.exists(ruta):
            subprocess.run(["bash", ruta])
        else:
            print(f"Error: No se encontró {ruta}")

    threading.Thread(target=tarea, daemon=True).start()

def guardar_timer(opcion, mi, hi, mf, hf):
    PASSWORD_SUDO = "20202001284"
    
    pin = PINES[opcion]["pin"]
    etiqueta = pin if pin else "todo"

    ruta_on = os.path.join(COMANDOS_DIR, "SH", f"offremoto{pin}.sh")
    ruta_off = os.path.join(COMANDOS_DIR, "SH", f"onremoto{pin}.sh")

    linea_on = f"{mi} {hi} * * * root bash {ruta_on}\n"
    linea_off = f"{mf} {hf} * * * root bash {ruta_off}\n"

    archivos = [
        (f"/etc/cron.d/arduino_{etiqueta}_on", linea_on),
        (f"/etc/cron.d/arduino_{etiqueta}_off", linea_off)
    ]

    for archivo, linea in archivos:
        subprocess.run(
            ["sudo", "-k", "-S", "tee", archivo],
            input=f"{PASSWORD_SUDO}\n{linea}",
            text=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        subprocess.run(
            ["sudo", "-k", "-S", "chmod", "644", archivo],
            input=f"{PASSWORD_SUDO}\n",
            text=True,
            stderr=subprocess.DEVNULL
        )

    subprocess.run(
        ["sudo", "-k", "-S", "systemctl", "restart", "cron"],
        input=f"{PASSWORD_SUDO}\n",
        text=True,
        stderr=subprocess.DEVNULL
    )

# ================= INTERFAZ GRÁFICA =================
root = tk.Tk()
root.title("Smart Control · Arduino R4 WiFi")
root.configure(bg=COLOR_BG)
root.resizable(False, False)

# Imágenes luces principales y estado sensor
IMG_OFF = ImageTk.PhotoImage(Image.open(os.path.join(BASE_DIR, "IMG", "on.png")).resize((34, 34)))
IMG_ON = ImageTk.PhotoImage(Image.open(os.path.join(BASE_DIR, "IMG", "off.png")).resize((34, 34)))

# Imagen para el botón del Timer
IMG_TIMER = ImageTk.PhotoImage(Image.open(os.path.join(BASE_DIR, "IMG", "timer.png")).resize((32, 32)))

# Imágenes exclusivas para señal de alerta (Buzzer)
IMG_ALERTA_ON = ImageTk.PhotoImage(Image.open(os.path.join(BASE_DIR, "IMG", "alerta_on.png")).resize((48, 48)))
IMG_ALERTA_OFF = ImageTk.PhotoImage(Image.open(os.path.join(BASE_DIR, "IMG", "alerta_off.png")).resize((48, 48)))

# --- ENCABEZADO SUPERIOR ---
header = tk.Frame(root, bg=COLOR_CARD, padx=20, pady=14)
header.pack(fill="x")

titulo_box = tk.Frame(header, bg=COLOR_CARD)
titulo_box.pack(side=tk.LEFT)

tk.Label(
    titulo_box, text="Panel de Control y Seguridad",
    bg=COLOR_CARD, fg=COLOR_TEXT, font=("Segoe UI", 16, "bold")
).pack(anchor="w")

tk.Label(
    titulo_box, text="Iluminación remota y alarma por movimiento en tiempo real",
    bg=COLOR_CARD, fg=COLOR_MUTED, font=("Segoe UI", 9)
).pack(anchor="w")

badge_conexion = tk.Label(
    header, text="● Conectando...", bg=COLOR_WARN, fg="white",
    font=("Segoe UI", 9, "bold"), padx=12, pady=5
)
badge_conexion.pack(side=tk.RIGHT, pady=4)

main_container = tk.Frame(root, bg=COLOR_BG, padx=16, pady=12)
main_container.pack(fill="both", expand=True)

labels_iconos = {}
labels_badges = {}
botones_pines = {
    "7":    {"on": [], "off": []},
    "8":    {"on": [], "off": []},
    "9":    {"on": [], "off": []},
    "todo": {"on": [], "off": []}
}

# Referencias visuales y botones del módulo PIR
lbl_icono_sensor_pir = None
lbl_badge_sensor_pir = None
lbl_icono_alerta_pir = None
btn_pir_on = None
btn_pir_off = None

def estilizar_boton(btn, bg_normal, bg_hover):
    btn.configure(
        bg=bg_normal, fg="white", activebackground=bg_hover, activeforeground="white",
        disabledforeground="#64748b", relief="flat", bd=0, cursor="hand2"
    )
    btn.bind("<Enter>", lambda e: btn.configure(bg=bg_hover) if str(btn["state"]) == "normal" else None)
    btn.bind("<Leave>", lambda e: btn.configure(bg=bg_normal) if str(btn["state"]) == "normal" else None)

def actualizar_estado_boton(btn, habilitado, bg_normal):
    if habilitado:
        btn.configure(state="normal", bg=bg_normal, cursor="hand2")
    else:
        btn.configure(state="disabled", bg=COLOR_BTN_DISABLED, cursor="arrow")

# --- VENTANA (TIMER) ---
def abrir_timer(opcion):
    ventana = tk.Toplevel(root)
    ventana.title("Timer")
    ventana.configure(bg=COLOR_BG)
    ventana.resizable(False, False)
    ventana.grab_set()

    contenedor = tk.Frame(ventana, bg=COLOR_BG, padx=28, pady=22)
    contenedor.pack(fill="both", expand=True)

    tk.Label(
        contenedor, text=f"Horario Automático · {PINES[opcion]['nombre']}",
        bg=COLOR_BG, fg=COLOR_TEXT, font=("Segoe UI", 14, "bold")
    ).pack(pady=(0, 16))

    def crear_selector_hora(titulo, color_etiqueta):
        card = tk.Frame(contenedor, bg=COLOR_CARD, padx=18, pady=12)
        card.pack(fill="x", pady=6)

        tk.Label(
            card, text=titulo, bg=COLOR_CARD, fg=color_etiqueta,
            font=("Segoe UI", 11, "bold"), width=13, anchor="w"
        ).pack(side=tk.LEFT, padx=(0, 10))

        spin_h = tk.Spinbox(
            card, from_=0, to=23, width=4, format="%02.0f",
            font=("Segoe UI", 12, "bold"), bg=COLOR_SUBCARD, fg=COLOR_TEXT,
            buttonbackground=COLOR_SUBCARD, relief="flat", justify="center"
        )
        spin_h.pack(side=tk.LEFT, padx=4)

        tk.Label(card, text=":", bg=COLOR_CARD, fg=COLOR_TEXT, font=("Segoe UI", 13, "bold")).pack(side=tk.LEFT, padx=2)

        spin_m = tk.Spinbox(
            card, from_=0, to=59, width=4, format="%02.0f",
            font=("Segoe UI", 12, "bold"), bg=COLOR_SUBCARD, fg=COLOR_TEXT,
            buttonbackground=COLOR_SUBCARD, relief="flat", justify="center"
        )
        spin_m.pack(side=tk.LEFT, padx=4)
        return spin_h, spin_m

    spin_hi, spin_mi = crear_selector_hora("Encender a las", COLOR_ON)
    spin_hf, spin_mf = crear_selector_hora("Apagar a las", COLOR_OFF)

    def confirmar():
        guardar_timer(opcion, spin_mi.get(), spin_hi.get(), spin_mf.get(), spin_hf.get())
        ventana.destroy()

    btn_guardar = tk.Button(
        contenedor, text="Guardar Programación", font=("Segoe UI", 11, "bold"),
        pady=10, padx=20, command=confirmar
    )
    estilizar_boton(btn_guardar, COLOR_ACCENT, "#2563eb")
    btn_guardar.pack(fill="x", pady=(18, 0))

    ventana.update_idletasks()
    ancho = ventana.winfo_reqwidth()
    alto = ventana.winfo_reqheight()
    x = (ventana.winfo_screenwidth() // 2) - (ancho // 2)
    y = (ventana.winfo_screenheight() // 2) - (alto // 2)
    ventana.geometry(f"{ancho}x{alto}+{x}+{y}")

# --- CONTROL DE LUCES ---
def crear_paquete(opcion):
    info = PINES[opcion]
    card = tk.Frame(main_container, bg=COLOR_CARD, padx=16, pady=12)
    card.pack(fill="x", pady=6)

    info_col = tk.Frame(card, bg=COLOR_CARD, width=155)
    info_col.pack(side=tk.LEFT, fill="y")
    info_col.pack_propagate(False)

    tk.Label(info_col, text=info["nombre"], bg=COLOR_CARD, fg=COLOR_TEXT, font=("Segoe UI", 12, "bold")).pack(anchor="w")
    tk.Label(info_col, text=info["sub"], bg=COLOR_CARD, fg=COLOR_MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(0, 8))

    if opcion != 4:
        estado_row = tk.Frame(info_col, bg=COLOR_CARD)
        estado_row.pack(anchor="w")

        lbl_icono = tk.Label(estado_row, image=IMG_ON, bg=COLOR_CARD)
        lbl_icono.pack(side=tk.LEFT, padx=(0, 8))
        labels_iconos[info["pin"]] = lbl_icono

        lbl_badge = tk.Label(
            estado_row, text="APAGADO", bg=COLOR_PILL_OFF, fg=COLOR_MUTED,
            font=("Segoe UI", 8, "bold"), padx=8, pady=2
        )
        lbl_badge.pack(side=tk.LEFT)
        labels_badges[info["pin"]] = lbl_badge
    else:
        tk.Label(
            info_col, text="Acción simultánea", bg=COLOR_SUBCARD, fg=COLOR_MUTED,
            font=("Segoe UI", 8), padx=8, pady=3
        ).pack(anchor="w")

    controles_col = tk.Frame(card, bg=COLOR_CARD)
    controles_col.pack(side=tk.LEFT, padx=10)

    clave_botones = info["pin"] if opcion != 4 else "todo"

    for lenguaje in LENGUAJES:
        sub = tk.Frame(controles_col, bg=COLOR_SUBCARD, padx=8, pady=6)
        sub.pack(side=tk.LEFT, padx=4)

        tk.Label(sub, text=lenguaje, bg=COLOR_SUBCARD, fg=COLOR_MUTED, font=("Segoe UI", 8, "bold")).pack(pady=(0, 4))

        btn_on = tk.Button(sub, text="Encender", font=("Segoe UI", 8, "bold"), width=9, pady=3,
                           command=lambda l=lenguaje: ejecutar_comando("off", opcion, l))
        estilizar_boton(btn_on, COLOR_ON, COLOR_ON_HOVER)
        btn_on.pack(pady=2)

        btn_off = tk.Button(sub, text="Apagar", font=("Segoe UI", 8, "bold"), width=9, pady=3,
                            command=lambda l=lenguaje: ejecutar_comando("on", opcion, l))
        estilizar_boton(btn_off, COLOR_OFF, COLOR_OFF_HOVER)
        btn_off.pack(pady=2)

        botones_pines[clave_botones]["on"].append(btn_on)
        botones_pines[clave_botones]["off"].append(btn_off)

    # Columna Derecha: Botón Timer
    timer_col = tk.Frame(card, bg=COLOR_CARD)
    timer_col.pack(side=tk.RIGHT, padx=(8, 0))

    btn_timer = tk.Button(
        timer_col, image=IMG_TIMER, width=54, height=54,
        command=lambda: abrir_timer(opcion)
    )
    estilizar_boton(btn_timer, COLOR_SUBCARD, COLOR_ACCENT)
    btn_timer.pack()

# ---SENSOR PIR  ---
def crear_paquete_pir():
    global lbl_icono_sensor_pir, lbl_badge_sensor_pir, lbl_icono_alerta_pir, btn_pir_on, btn_pir_off
    card = tk.Frame(main_container, bg=COLOR_CARD, padx=16, pady=12)
    card.pack(fill="x", pady=(10, 4))

    # 1. Columna Izquierda: Título y botones de control
    left_col = tk.Frame(card, bg=COLOR_CARD)
    left_col.pack(side=tk.LEFT, fill="y")

    tk.Label(left_col, text="Sensor Movimiento PIR", bg=COLOR_CARD, fg=COLOR_TEXT, font=("Segoe UI", 12, "bold")).pack(anchor="w")
    tk.Label(left_col, text="Sensor (D10) · Buzzer 7s (D11)", bg=COLOR_CARD, fg=COLOR_MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(0, 8))

    fila_btns = tk.Frame(left_col, bg=COLOR_CARD)
    fila_btns.pack(anchor="w")

    btn_pir_on = tk.Button(fila_btns, text="Encender Sensor", font=("Segoe UI", 9, "bold"), width=14, pady=5,
                           command=lambda: ejecutar_comando_pir("on"))
    estilizar_boton(btn_pir_on, COLOR_ON, COLOR_ON_HOVER)
    btn_pir_on.pack(side=tk.LEFT, padx=(0, 6))

    btn_pir_off = tk.Button(fila_btns, text="Apagar Sensor", font=("Segoe UI", 9, "bold"), width=13, pady=5,
                            command=lambda: ejecutar_comando_pir("off"))
    estilizar_boton(btn_pir_off, COLOR_OFF, COLOR_OFF_HOVER)
    btn_pir_off.pack(side=tk.LEFT)

    # 2. Columna Derecha: Panel de 2 Señales
    senales_col = tk.Frame(card, bg=COLOR_CARD)
    senales_col.pack(side=tk.RIGHT)

    # --- SEÑAL 1: ESTADO DEL SENSOR ---
    box_sensor = tk.Frame(senales_col, bg=COLOR_SUBCARD, padx=12, pady=8)
    box_sensor.pack(side=tk.LEFT, padx=5, fill="y")

    tk.Label(box_sensor, text="ESTADO SENSOR", bg=COLOR_SUBCARD, fg=COLOR_MUTED, font=("Segoe UI", 7, "bold")).pack()
    lbl_icono_sensor_pir = tk.Label(box_sensor, image=IMG_ON, bg=COLOR_SUBCARD)
    lbl_icono_sensor_pir.pack(pady=3)
    lbl_badge_sensor_pir = tk.Label(
        box_sensor, text="APAGADO", bg=COLOR_PILL_OFF, fg=COLOR_MUTED,
        font=("Segoe UI", 8, "bold"), padx=8, pady=2
    )
    lbl_badge_sensor_pir.pack()

    # --- SEÑAL 2: ALERTA DE MOVIMIENTO ---
    box_alerta = tk.Frame(senales_col, bg=COLOR_SUBCARD, padx=16, pady=8)
    box_alerta.pack(side=tk.LEFT, padx=(5, 0), fill="y")

    lbl_icono_alerta_pir = tk.Label(box_alerta, image=IMG_ALERTA_OFF, bg=COLOR_SUBCARD)
    lbl_icono_alerta_pir.pack(expand=True, pady=6)

# --- REFRESCO EN TIEMPO REAL ---
def refrescar_ui():
    if arduino_conectado:
        badge_conexion.configure(text="● En línea", bg=COLOR_ON)
    else:
        badge_conexion.configure(text="● Desconectado", bg=COLOR_OFF)

    # Luces Piloto (Pines 7, 8 y 9):
    total_encendidas = 0
    for pin, lbl_icono in labels_iconos.items():
        encendido = (estados_actuales[pin] == "0")
        if encendido:
            total_encendidas += 1

        lbl_icono.configure(image=IMG_OFF if encendido else IMG_ON)

        badge = labels_badges[pin]
        if encendido:
            badge.configure(text="ENCENDIDO", bg=COLOR_ON, fg="white")
        else:
            badge.configure(text="APAGADO", bg=COLOR_PILL_OFF, fg=COLOR_MUTED)

        # Condicional de los botones
        for btn in botones_pines[pin]["on"]:
            actualizar_estado_boton(btn, not encendido, COLOR_ON)
        for btn in botones_pines[pin]["off"]:
            actualizar_estado_boton(btn, encendido, COLOR_OFF)

    # Control Total:
    # - Si todas están apagadas: deshabilita Apagar, habilita Encender
    # - Si todas están encendidas: deshabilita Encender, habilita Apagar
    # - Si hay 1 o 2 encendidas: ambos botones habilitados
    todas_encendidas = (total_encendidas == len(labels_iconos))
    hay_encendidas = (total_encendidas > 0)

    for btn in botones_pines["todo"]["on"]:
        actualizar_estado_boton(btn, not todas_encendidas, COLOR_ON)
    for btn in botones_pines["todo"]["off"]:
        actualizar_estado_boton(btn, hay_encendidas, COLOR_OFF)

    # Módulo PIR
    if lbl_icono_sensor_pir and lbl_icono_alerta_pir:
        sensor_activo = (estado_pir["supervision"] == "1")
        lbl_icono_sensor_pir.configure(image=IMG_OFF if sensor_activo else IMG_ON)
        if sensor_activo:
            lbl_badge_sensor_pir.configure(text="ENCENDIDO", bg=COLOR_ON, fg="white")
        else:
            lbl_badge_sensor_pir.configure(text="APAGADO", bg=COLOR_PILL_OFF, fg=COLOR_MUTED)

        # Condicionsl del PIR
        actualizar_estado_boton(btn_pir_on, not sensor_activo, COLOR_ON)
        actualizar_estado_boton(btn_pir_off, sensor_activo, COLOR_OFF)

        # Señal 2: Alerta / Buzzer
        alerta_activa = (estado_pir["alerta"] == "1")
        lbl_icono_alerta_pir.configure(image=IMG_ALERTA_ON if alerta_activa else IMG_ALERTA_OFF)

    root.after(250, refrescar_ui)

# Arranque
for id_opcion in PINES:
    crear_paquete(id_opcion)

crear_paquete_pir()

threading.Thread(target=consultar_arduino_loop, daemon=True).start()
refrescar_ui()

root.mainloop()
