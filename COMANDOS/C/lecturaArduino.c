#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main() {
    const char *cmd_curl = "/usr/bin/curl -fsS --connect-timeout 3 --max-time 5 http://192.168.100.93:3000/estado";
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
