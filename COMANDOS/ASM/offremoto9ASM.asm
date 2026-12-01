section .data
    comando db '/bin/bash -c ', 39, 'resp=$(/usr/bin/curl -fsS --connect-timeout 3 --max-time 5 "http://192.168.100.93:3000/off9" 2>&1); if [ $? -eq 0 ]; then echo "Arduino $resp"; else echo "Error de conexion con Arduino: $resp"; exit 1; fi', 39, 0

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
