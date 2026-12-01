import os
import subprocess
import threading
import tkinter as tk
from PIL import Image, ImageTk

# ================= CONFIGURACIÓN =================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
COMANDOS_DIR = os.path.join(BASE_DIR, "COMANDOS")

PINES = {
    1: {"nombre": "PIN 7", "pin": "7"},
    2: {"nombre": "PIN 8", "pin": "8"},
    3: {"nombre": "PIN 9", "pin": "9"},
    4: {"nombre": "TODO",  "pin": ""}
}

# (Carpeta, Sufijo, Extensión)
LENGUAJES = {
    "Bash": ("SH",  "",    ".sh"),
    "C":    ("C",   "c",   ""),
    "ASM":  ("ASM", "ASM", "")
}

estados_actuales = {"7": "0", "8": "0", "9": "0"}
arduino_conectado = False

# ================= MONITOREO EN TIEMPO REAL =================
def consultar_arduino_loop():
    global estados_actuales, arduino_conectado
    bin_lectura = os.path.join(COMANDOS_DIR, "C", "lecturaArduino")

    while True:
        try:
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

def guardar_timer(opcion, mi, hi, mf, hf):
    pin = PINES[opcion]["pin"]
    etiqueta = pin if pin else "todo"

    ruta_on = os.path.join(COMANDOS_DIR, "SH", f"onremoto{pin}.sh")
    ruta_off = os.path.join(COMANDOS_DIR, "SH", f"offremoto{pin}.sh")

    linea_on = f"{mi} {hi} * * * root bash {ruta_on}\n"
    linea_off = f"{mf} {hf} * * * root bash {ruta_off}\n"

    archivos = [
        (f"/etc/cron.d/arduino_{etiqueta}_on", linea_on),
        (f"/etc/cron.d/arduino_{etiqueta}_off", linea_off)
    ]

    for archivo, linea in archivos:
        subprocess.run(f'echo "{linea.strip()}" | sudo tee {archivo} > /dev/null', shell=True)
        subprocess.run(["sudo", "chmod", "644", archivo])

    subprocess.run(["sudo", "systemctl", "restart", "cron"])

# ================= INTERFAZ GRÁFICA =================
root = tk.Tk()
root.title("Control Arduino R4 WiFi - Tiempo Real")

IMG_OFF = ImageTk.PhotoImage(Image.open(os.path.join(BASE_DIR, "IMG", "on.png")).resize((34, 34)))
IMG_ON = ImageTk.PhotoImage(Image.open(os.path.join(BASE_DIR, "IMG", "off.png")).resize((34, 34)))

barra_estado = tk.Label(root, text="Conectando con Arduino...", bg="#f0ad4e", fg="white", font=("Helvetica", 10, "bold"), pady=4)
barra_estado.pack(fill="x")

labels_iconos = {}

def abrir_timer(opcion):
    ventana = tk.Toplevel(root)
    ventana.title(f"Timer {PINES[opcion]['nombre']}")
    ventana.resizable(False, False)

    ancho, alto = 260, 250
    x = (ventana.winfo_screenwidth() // 2) - (ancho // 2)
    y = (ventana.winfo_screenheight() // 2) - (alto // 2)
    ventana.geometry(f"{ancho}x{alto}+{x}+{y}")

    def crear_selector_hora(titulo):
        tk.Label(ventana, text=titulo, font=("Helvetica", 12, "bold")).pack(pady=5)
        frame = tk.Frame(ventana)
        frame.pack(pady=5)

        tk.Label(frame, text="Hora:").grid(row=0, column=0)
        spin_h = tk.Spinbox(frame, from_=0, to=23, width=5)
        spin_h.grid(row=0, column=1, padx=5)

        tk.Label(frame, text="Minuto:").grid(row=0, column=2)
        spin_m = tk.Spinbox(frame, from_=0, to=59, width=5)
        spin_m.grid(row=0, column=3, padx=5)
        return spin_h, spin_m

    spin_hi, spin_mi = crear_selector_hora("Inicio")
    spin_hf, spin_mf = crear_selector_hora("Fin")

    def confirmar():
        guardar_timer(opcion, spin_mi.get(), spin_hi.get(), spin_mf.get(), spin_hf.get())
        ventana.destroy()

    tk.Button(ventana, text="GUARDAR", width=15, command=confirmar).pack(pady=15)

def crear_paquete(opcion):
    info = PINES[opcion]
    frame = tk.LabelFrame(root, text=info["nombre"], font=("Helvetica", 14), padx=10, pady=10)
    frame.pack(fill="x", padx=10, pady=5)

    contenido = tk.Frame(frame)
    contenido.pack(side=tk.LEFT)

    for lenguaje in LENGUAJES:
        sub = tk.Frame(contenido, bd=1, relief="solid", padx=10, pady=5)
        sub.pack(side=tk.LEFT, padx=5)
        tk.Label(sub, text=lenguaje).pack()
        tk.Button(sub, text="ON", width=8, command=lambda l=lenguaje: ejecutar_comando("off", opcion, l)).pack(pady=2)
        tk.Button(sub, text="OFF", width=8, command=lambda l=lenguaje: ejecutar_comando("on", opcion, l)).pack(pady=2)

    timer_frame = tk.Frame(contenido, bd=1, relief="solid", padx=10, pady=5)
    timer_frame.pack(side=tk.LEFT, padx=5)
    tk.Label(timer_frame, text="Timer").pack()
    tk.Button(timer_frame, text="TIMER", width=8, height=3, command=lambda: abrir_timer(opcion)).pack(pady=2)

    if opcion != 4:
        lbl_estado = tk.Label(frame, image=IMG_OFF)
        lbl_estado.pack(side=tk.RIGHT, padx=10)
        labels_iconos[info["pin"]] = lbl_estado

def refrescar_ui():
    if arduino_conectado:
        barra_estado.configure(text="Arduino R4 WiFi Conectado (Tiempo Real)", bg="#28a745")
    else:
        barra_estado.configure(text="Sin conexión con Arduino", bg="#dc3545")

    for pin, lbl in labels_iconos.items():
        lbl.configure(image=IMG_ON if estados_actuales[pin] == "1" else IMG_OFF)

    root.after(250, refrescar_ui)

# =============== INICIO ===============
for id_opcion in PINES:
    crear_paquete(id_opcion)

threading.Thread(target=consultar_arduino_loop, daemon=True).start()
refrescar_ui()

root.mainloop()