#!/bin/bash

# ======= CONFIGURA IP Y PUERTO DEL ARDUINO =======
ARDUINO_URL="http://192.168.100.93:3000"
BASE_DIR="$(cd "$(dirname "$0")" && pwd)"

mkdir -p "$BASE_DIR/COMANDOS/SH"
mkdir -p "$BASE_DIR/COMANDOS/C"
mkdir -p "$BASE_DIR/COMANDOS/ASM"
mkdir -p "$BASE_DIR/IMG"

# ==============================================================================
# 1. GENERAR SCRIPTS BASH (COMANDOS/SH)
# ==============================================================================
for PIN in 7 8 9 ""; do
    # --- ON ---
    cat <<EOF > "$BASE_DIR/COMANDOS/SH/onremoto${PIN}.sh"
#!/bin/bash
url="${ARDUINO_URL}/on${PIN}"
resp=\$(curl -fsS --connect-timeout 3 --max-time 5 "\${url}" 2>&1)
if [ \$? -eq 0 ]; then
    echo "Arduino \$resp"
    echo "encendido PIN${PIN:-_TODO}" >> "$BASE_DIR/log.txt"
else
    echo "Error de conexion con arduino: \$resp"
    exit 1
fi
EOF

    # --- OFF ---
    cat <<EOF > "$BASE_DIR/COMANDOS/SH/offremoto${PIN}.sh"
#!/bin/bash
url="${ARDUINO_URL}/off${PIN}"
resp=\$(curl -fsS --connect-timeout 3 --max-time 5 "\${url}" 2>&1)
if [ \$? -eq 0 ]; then
    echo "Arduino \$resp"
    echo "apagado PIN${PIN:-_TODO}" >> "$BASE_DIR/log.txt"
else
    echo "Error de conexion con arduino: \$resp"
    exit 1
fi
EOF
done

# ==============================================================================
# 2. GENERAR CÓDIGOS EN C Y COMPILARLOS (COMANDOS/C)
# ==============================================================================
for PIN in 7 8 9 ""; do
    # --- ON en C ---
    cat <<EOF > "$BASE_DIR/COMANDOS/C/onremoto${PIN}c.c"
#include <stdlib.h>
#include <sys/wait.h>

int main() {
    const char *comando = "/bin/bash -c 'resp=\$(/usr/bin/curl -fsS --connect-timeout 3 --max-time 5 \"${ARDUINO_URL}/on${PIN}\" 2>&1); if [ \$? -eq 0 ]; then echo \"Arduino \$resp\"; else echo \"Error de conexion con Arduino: \$resp\"; exit 1; fi'";
    int resultado = system(comando);
    return WEXITSTATUS(resultado);
}
EOF
    gcc "$BASE_DIR/COMANDOS/C/onremoto${PIN}c.c" -o "$BASE_DIR/COMANDOS/C/onremoto${PIN}c"

    # --- OFF en C ---
    cat <<EOF > "$BASE_DIR/COMANDOS/C/offremoto${PIN}c.c"
#include <stdlib.h>
#include <sys/wait.h>

int main() {
    const char *comando = "/bin/bash -c 'resp=\$(/usr/bin/curl -fsS --connect-timeout 3 --max-time 5 \"${ARDUINO_URL}/off${PIN}\" 2>&1); if [ \$? -eq 0 ]; then echo \"Arduino \$resp\"; else echo \"Error de conexion con Arduino: \$resp\"; exit 1; fi'";
    int resultado = system(comando);
    return WEXITSTATUS(resultado);
}
EOF
    gcc "$BASE_DIR/COMANDOS/C/offremoto${PIN}c.c" -o "$BASE_DIR/COMANDOS/C/offremoto${PIN}c"
done

# ==============================================================================
# 3. GENERAR CÓDIGOS EN ENSAMBLADOR NASM Y COMPILARLOS (COMANDOS/ASM)
# ==============================================================================
for PIN in 7 8 9 ""; do
    # --- ON en ASM ---
    cat <<EOF > "$BASE_DIR/COMANDOS/ASM/onremoto${PIN}ASM.asm"
section .data
    comando db '/bin/bash -c ', 39, 'resp=\$(/usr/bin/curl -fsS --connect-timeout 3 --max-time 5 "${ARDUINO_URL}/on${PIN}" 2>&1); if [ \$? -eq 0 ]; then echo "Arduino \$resp"; else echo "Error de conexion con Arduino: \$resp"; exit 1; fi', 39, 0

section .text
    global main
    extern system

main:
    sub rsp, 8
    mov rdi, comando
    call system
    add rsp, 8

    xor eax, eax
    ret
EOF
    nasm -f elf64 "$BASE_DIR/COMANDOS/ASM/onremoto${PIN}ASM.asm" -o "$BASE_DIR/COMANDOS/ASM/onremoto${PIN}ASM.o"
    gcc -no-pie "$BASE_DIR/COMANDOS/ASM/onremoto${PIN}ASM.o" -o "$BASE_DIR/COMANDOS/ASM/onremoto${PIN}ASM"

    # --- OFF en ASM ---
    cat <<EOF > "$BASE_DIR/COMANDOS/ASM/offremoto${PIN}ASM.asm"
section .data
    comando db '/bin/bash -c ', 39, 'resp=\$(/usr/bin/curl -fsS --connect-timeout 3 --max-time 5 "${ARDUINO_URL}/off${PIN}" 2>&1); if [ \$? -eq 0 ]; then echo "Arduino \$resp"; else echo "Error de conexion con Arduino: \$resp"; exit 1; fi', 39, 0

section .text
    global main
    extern system

main:
    sub rsp, 8
    mov rdi, comando
    call system
    add rsp, 8

    xor eax, eax
    ret
EOF
    nasm -f elf64 "$BASE_DIR/COMANDOS/ASM/offremoto${PIN}ASM.asm" -o "$BASE_DIR/COMANDOS/ASM/offremoto${PIN}ASM.o"
    gcc -no-pie "$BASE_DIR/COMANDOS/ASM/offremoto${PIN}ASM.o" -o "$BASE_DIR/COMANDOS/ASM/offremoto${PIN}ASM"
done

# ==============================================================================
# 4. GENERAR LECTURA DE ESTADO EN C (COMANDOS/C/lecturaArduino)
# ==============================================================================
cat <<EOF > "$BASE_DIR/COMANDOS/C/lecturaArduino.c"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main() {
    const char *cmd_curl = "/usr/bin/curl -fsS --connect-timeout 3 --max-time 5 ${ARDUINO_URL}/estado";
    char buffer[64];
    memset(buffer, 0, sizeof(buffer));

    FILE *fp = popen(cmd_curl, "r");
    if (fp == NULL) {
        printf("error: Fallo de comunicacion\n");
        return 1;
    }

    char *res = fgets(buffer, sizeof(buffer), fp);
    int status = pclose(fp);
    if (status != 0 || res == NULL) {
        printf("error: Fallo de comunicacion\n");
        return 1;
    }

    // Limpiar salto de línea
    buffer[strcspn(buffer, "\r\n")] = 0;

    // Formato esperado desde Arduino: "1,0,1" (D7,D8,D9)
    int d7, d8, d9;
    if (sscanf(buffer, "%d,%d,%d", &d7, &d8, &d9) == 3) {
        printf("%d,%d,%d\n", d7, d8, d9);
        return 0;
    } else {
        printf("Respuesta Incorrecta: %s\n", buffer);
        return 1;
    }
}
EOF
gcc "$BASE_DIR/COMANDOS/C/lecturaArduino.c" -o "$BASE_DIR/COMANDOS/C/lecturaArduino"

# Permisos de ejecución
chmod +x "$BASE_DIR/COMANDOS/SH/"*.sh
chmod +x "$BASE_DIR/COMANDOS/C/onremoto"* "$BASE_DIR/COMANDOS/C/offremoto"* "$BASE_DIR/COMANDOS/C/lecturaArduino"
chmod +x "$BASE_DIR/COMANDOS/ASM/onremoto"* "$BASE_DIR/COMANDOS/ASM/offremoto"*

echo "¡Listo! Binarios en C, ASM y scripts SH generados correctamente."
