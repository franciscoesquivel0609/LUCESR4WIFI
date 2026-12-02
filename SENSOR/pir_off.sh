#!/bin/bash
url="http://192.168.100.93:3000/pir/off"
resp=$(curl -fsS --connect-timeout 3 --max-time 5 "${url}" 2>&1)
if [ $? -eq 0 ]; then
    echo "Arduino $resp"
    echo "desactivado SENSOR_PIR" >> "/home/parallels/LUCESR4WIFI/log.txt"
else
    echo "Error de conexion con arduino: $resp"
    exit 1
fi
