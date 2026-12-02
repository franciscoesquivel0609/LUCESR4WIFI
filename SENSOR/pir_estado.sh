#!/bin/bash
url="http://192.168.100.93:3000/estado"
resp=$(curl -fsS --connect-timeout 3 --max-time 5 "${url}" 2>&1 | tr -d '\r')
if [ $? -eq 0 ] && [ -n "$resp" ]; then
    supervision=$(echo "$resp" | cut -d',' -f4)
    alarma=$(echo "$resp" | cut -d',' -f5)
    echo "${supervision},${alarma}"
else
    echo "Error de conexion con arduino: $resp"
    exit 1
fi
