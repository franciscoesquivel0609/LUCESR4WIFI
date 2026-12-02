#include "WiFiS3.h"

char ssid[] = "FamEsquivel2.4";
char pass[] = "Onepiece07";

IPAddress ip(192, 168, 100, 93);
IPAddress dns(8, 8, 8, 8);
IPAddress gateway(192, 168, 100, 1); 
IPAddress subnet(255, 255, 255, 0);

WiFiServer server(3000);


const int PIN_7 = 7;
const int PIN_8 = 8;
const int PIN_9 = 9;


const int SENSOR_PIR = 10;
const int BUZZER = 11;

const int BUZZER_ON = HIGH;
const int BUZZER_OFF = LOW;

bool supervisionPIR = false;
bool alarmaMovimiento = false;
bool sensorAnterior = LOW;
bool sensorArmado = false;

const unsigned long TIEMPO_ALARMA = 7000;
unsigned long tiempoInicio = 0;


void actualizarSalidaMovimiento() {
  digitalWrite(BUZZER, alarmaMovimiento ? BUZZER_ON : BUZZER_OFF);
}

void activarPIR() {
  supervisionPIR = true;
  alarmaMovimiento = false;
  sensorAnterior = digitalRead(SENSOR_PIR);
  sensorArmado = (sensorAnterior == LOW);
  actualizarSalidaMovimiento();
  Serial.println("PIR ACTIVADO");
}

void desactivarPIR() {
  supervisionPIR = false;
  alarmaMovimiento = false;
  sensorArmado = false;
  actualizarSalidaMovimiento();
  Serial.println("PIR DESACTIVADO");
}

void supervisarPIR() {
  if (!supervisionPIR) return;

  bool estadoActual = digitalRead(SENSOR_PIR);

  if (!alarmaMovimiento && sensorArmado && estadoActual == HIGH && sensorAnterior == LOW) {
    alarmaMovimiento = true;
    sensorArmado = false;
    tiempoInicio = millis();
    actualizarSalidaMovimiento();
    Serial.println("MOVIMIENTO DETECTADO");
  }

  if (estadoActual == LOW) {
    sensorArmado = true;
  }

  sensorAnterior = estadoActual;

  if (alarmaMovimiento && (millis() - tiempoInicio >= TIEMPO_ALARMA)) {
    alarmaMovimiento = false;
    actualizarSalidaMovimiento();
    Serial.println("ALARMA FINALIZADA");
  }
}


void setup() {
  Serial.begin(115200); 

  pinMode(PIN_7, OUTPUT);
  pinMode(PIN_8, OUTPUT);
  pinMode(PIN_9, OUTPUT);

  pinMode(SENSOR_PIR, INPUT);
  pinMode(BUZZER, OUTPUT);

  digitalWrite(PIN_7, HIGH);
  digitalWrite(PIN_8, HIGH);
  digitalWrite(PIN_9, HIGH);
  actualizarSalidaMovimiento();

  WiFi.config(ip, dns, gateway, subnet);

  Serial.print("Conectando a ");
  Serial.println(ssid);

  WiFi.begin(ssid, pass);
  while (WiFi.status() != WL_CONNECTED) {
    delay(1000);
    Serial.print(".");
  }

  server.begin();
  Serial.println("\nConectado con éxito!");
  Serial.print("Dirección IP asignada: ");
  Serial.println(WiFi.localIP());
}

void loop() {
  supervisarPIR();

  WiFiClient client = server.available();
  if (client) {
    String req = "";
    while (client.connected()) {
      supervisarPIR();

      if (client.available()) {
        char c = client.read();
        req += c;
        if (c == '\n') {
          String respuesta = "OK";
          if (req.indexOf("GET /estado ") >= 0) {
            respuesta = String(digitalRead(PIN_7)) + "," +
                        String(digitalRead(PIN_8)) + "," +
                        String(digitalRead(PIN_9)) + "," +
                        String(supervisionPIR) + "," +
                        String(alarmaMovimiento);
          }
          // --- PIN 7 ---
          else if (req.indexOf("GET /on7 ") >= 0)  { digitalWrite(PIN_7, HIGH); respuesta = "PIN7 ON"; }
          else if (req.indexOf("GET /off7 ") >= 0) { digitalWrite(PIN_7, LOW);  respuesta = "PIN7 OFF"; }
          // --- PIN 8 ---
          else if (req.indexOf("GET /on8 ") >= 0)  { digitalWrite(PIN_8, HIGH); respuesta = "PIN8 ON"; }
          else if (req.indexOf("GET /off8 ") >= 0) { digitalWrite(PIN_8, LOW);  respuesta = "PIN8 OFF"; }
          // --- PIN 9 ---
          else if (req.indexOf("GET /on9 ") >= 0)  { digitalWrite(PIN_9, HIGH); respuesta = "PIN9 ON"; }
          else if (req.indexOf("GET /off9 ") >= 0) { digitalWrite(PIN_9, LOW);  respuesta = "PIN9 OFF"; }
          // --- TODOS ---
          else if (req.indexOf("GET /on ") >= 0) {
            digitalWrite(PIN_7, HIGH);
            digitalWrite(PIN_8, HIGH);
            digitalWrite(PIN_9, HIGH);
            respuesta = "TODOS ON";
          }
          else if (req.indexOf("GET /off ") >= 0) {
            digitalWrite(PIN_7, LOW);
            digitalWrite(PIN_8, LOW);
            digitalWrite(PIN_9, LOW);
            respuesta = "TODOS OFF";
          }
         
          else if (req.indexOf("GET /pir/on ") >= 0)  { activarPIR();    respuesta = "PIR ACTIVADO"; }
          else if (req.indexOf("GET /pir/off ") >= 0) { desactivarPIR(); respuesta = "PIR DESACTIVADO"; }

          client.println("HTTP/1.1 200 OK");
          client.println("Content-Type: text/plain");
          client.println("Connection: close");
          client.println();
          client.println(respuesta);
          break;
        }
      }
    }
    delay(1);
    client.stop();
  }
}
