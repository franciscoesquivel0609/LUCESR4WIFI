#include <stdlib.h>
#include <sys/wait.h>

int main() {
    const char *comando = "/bin/bash -c 'resp=$(/usr/bin/curl -fsS --connect-timeout 3 --max-time 5 \"http://192.168.100.93:3000/off8\" 2>&1); if [ $? -eq 0 ]; then echo \"Arduino $resp\"; else echo \"Error de conexion con Arduino: $resp\"; exit 1; fi'";
    int resultado = system(comando);
    return WEXITSTATUS(resultado);
}
