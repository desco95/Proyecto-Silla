# NaviChair 🦽
**Sistema Inteligente de Asistencia y Monitoreo para Silla de Ruedas Manual**

> Proyecto Final — Sistemas Programables  
> Instituto Tecnológico de León · Ingeniería en Sistemas Computacionales  
> Docente: Ma. Verónica Tapia Ibarra

---

## Integrantes

| Nombre | No. Control | Rol |
|---|---|---|
| Diana Carolina Plascencia Rodríguez | 21240178 | HAL + MQTT en ESP32 |
| María Aurora Rodríguez López | 22240214 | Servidor Python + Pipeline IA |
| Luis David Escobedo Ojeda | 22240255 | Firebase + Dashboard Web |
| Quintero Frausto Valeria Melissa Leilani | 22240271 | Integración + Repositorio + Reporte |

---

## ¿Qué es NaviChair?

NaviChair es un sistema IoT embebido que asiste y monitorea en tiempo real al usuario de una silla de ruedas manual. Detecta obstáculos, inclinaciones peligrosas e inmovilidad prolongada mediante sensores físicos y visión artificial, y permite al cuidador supervisar y controlar el sistema de forma remota desde cualquier navegador web.

**Flujo completo del sistema:**
```
Sensor → HAL (dispositivos.py) → main.py → MQTT → mqtt_bridge.py → ia_processor.py → Firebase → Dashboard Web
```
**Canal de control inverso:**
```
Dashboard → Firebase → firebase_logger.py → MQTT → main.py → HAL → Actuador
```

---

## Estructura del Repositorio

```
NaviChair/
├── esp32/
│   ├── dispositivos.py        # Biblioteca HAL (CajaDeGestion + CajaDeControl)
│   ├── main.py                # Lógica principal MQTT en MicroPython
│   └── camara_navichair.ino   # Firmware ESP32-CAM (Arduino C++)
│
├── servidor/
│   ├── mqtt_bridge.py         # Puente MQTT con timestamps
│   ├── ia_processor.py        # Pipeline OpenCV Haar Cascade
│   ├── firebase_logger.py     # Persistencia Firebase + control bidireccional
│   └── requirements.txt       # Dependencias Python del servidor
│
├── interfaz/
│   └── index.html             # Dashboard web (Firebase JS SDK)
│
└── README.md
```

---

## Hardware Requerido

| Componente | Cantidad | Función |
|---|---|---|
| ESP32 (con MicroPython) | 1 | Microcontrolador principal |
| ESP32-CAM (OV2640) | 1 | Captura de imágenes para IA |
| HC-SR04 (Sensor Ultrasónico) | 3 | Detección de obstáculos Izq/Centro/Der |
| MPU-6050 (Giroscopio) | 1 | Detección de inclinación vía I2C |
| Sensor PIR | 1 | Detección de inmovilidad |
| Buzzer pasivo | 1 | Alertas sonoras por PWM |
| Pantalla OLED SSD1306 (128×64) | 1 | Visualización local de estado |
| Módulo Relevador 5V | 1 | Alerta física externa |
| Power Bank 5V | 1 | Alimentación portátil |

**Conexiones de pines ESP32:**

| Componente | Pin TRIG / SCL / Señal | Pin ECHO / SDA | Protocolo |
|---|---|---|---|
| HC-SR04 Izquierda | GPIO 5 (TRIG) | GPIO 18 (ECHO) | Digital |
| HC-SR04 Centro | GPIO 19 (TRIG) | GPIO 21 (ECHO) | Digital |
| HC-SR04 Derecha | GPIO 22 (TRIG) | GPIO 23 (ECHO) | Digital |
| MPU-6050 | GPIO 25 (SCL) | GPIO 26 (SDA) | I2C |
| Sensor PIR | GPIO 27 | — | Digital |
| Buzzer PWM | GPIO 13 | — | PWM |
| OLED SSD1306 | GPIO 22 (SCL) | GPIO 21 (SDA) | I2C |
| Relevador 5V | GPIO 14 | — | Digital |

---

## Instalación y Ejecución

### 1. Requisitos previos

- Python 3.10 o superior
- [Mosquitto MQTT Broker](https://mosquitto.org/download/) instalado
- Cuenta de Firebase con proyecto creado y archivo `credenciales.json` descargado
- ESP32 con MicroPython flasheado (v1.20+)
- ESP32-CAM con firmware `camara_navichair.ino` cargado desde Arduino IDE

### 2. Instalar dependencias del servidor Python

```bash
pip install -r servidor/requirements.txt
```

El archivo `requirements.txt` contiene:
```
paho-mqtt
opencv-python
firebase-admin
numpy
```

### 3. Configurar Mosquitto

Editar (o crear) el archivo `mosquitto.conf` con:
```
listener 1883 0.0.0.0
allow_anonymous true
```

Iniciar el broker:
```bash
# Windows
mosquitto -v

# Linux / macOS
sudo mosquitto -c /etc/mosquitto/mosquitto.conf -v
```

### 4. Configurar Firebase

1. Descargar el archivo de credenciales de cuenta de servicio desde Firebase Console.
2. Renombrarlo como `credenciales.json` y colocarlo en la carpeta `servidor/`.
3. En `firebase_logger.py`, verificar que la constante `URL_BASE_DE_DATOS` apunte a tu proyecto:
```python
URL_BASE_DE_DATOS = "https://<tu-proyecto>-default-rtdb.firebaseio.com/"
```

### 5. Flashear la ESP32

Copiar los archivos `esp32/dispositivos.py` y `esp32/main.py` a la ESP32 usando Thonny IDE o `ampy`:
```bash
ampy --port COM3 put esp32/dispositivos.py
ampy --port COM3 put esp32/main.py
```

Actualizar en `main.py` los parámetros de red:
```python
SSID_WIFI    = 'TuRedWiFi'
PASSWORD     = 'TuContraseña'
BROKER_IP    = '172.20.10.3'   # IP de la laptop con Mosquitto
```

### 6. Cargar firmware de la ESP32-CAM

Abrir `esp32/camara_navichair.ino` en Arduino IDE y actualizar:
```cpp
const char* ssid     = "TuRedWiFi";
const char* password = "TuContraseña";
const char* mqtt_server = "172.20.10.3";
```
Seleccionar la placa **AI Thinker ESP32-CAM** y cargar el sketch.

### 7. Ejecutar el servidor (3 terminales)

```bash
# Terminal 1 — Puente MQTT (telemetría + timestamps en consola)
python servidor/mqtt_bridge.py

# Terminal 2 — Pipeline de IA (OpenCV + Haar Cascade)
python servidor/ia_processor.py

# Terminal 3 — Logger Firebase + control bidireccional del dashboard
python servidor/firebase_logger.py
```

### 8. Abrir el dashboard

El dashboard está publicado en GitHub Pages:  
👉 **https://desco95.github.io/NaviChair/interfaz/**

Para correrlo localmente, abrir `interfaz/index.html` directamente en el navegador (requiere conexión a internet para Firebase SDK).

---

## Tópicos MQTT

| Tópico | Dirección | Contenido |
|---|---|---|
| `navichair/estado` | ESP32 → Servidor | JSON: `{izq, cen, der, incl, inmov}` cada segundo |
| `navichair/obstaculos` | ESP32 → Servidor | `FRENTE:19cm` / `IZQUIERDA:19cm` / `DERECHA:19cm` |
| `navichair/inclinacion` | ESP32 → Servidor | `PELIGROSA:35.2grados` al superar 30° |
| `navichair/inmovilidad` | ESP32 → Servidor | `INMOVILIDAD:12.5min` al superar 10 min |
| `navichair/camara` | ESP32-CAM → Servidor | Imagen JPEG en Base64 |
| `navichair/cmd/buzzer` | Servidor/Web → ESP32 | `ON` / `OFF` |
| `navichair/cmd/relevador` | Servidor/Web → ESP32 | `ON` / `OFF` |

**Verificar comunicación en tiempo real:**
```bash
mosquitto_sub -h localhost -t 'navichair/#' -v
```

**Probar comandos manualmente:**
```bash
mosquitto_pub -h localhost -t 'navichair/cmd/buzzer' -m 'ON'
mosquitto_pub -h localhost -t 'navichair/cmd/relevador' -m 'ON'
```

---

## Arquitectura Firebase

| Nodo | Descripción |
|---|---|
| `/navichair/telemetria/{timestamp}` | Lecturas de sensores cada segundo |
| `/navichair/alertas/{timestamp}` | Eventos de obstáculo, inclinación o inmovilidad |
| `/navichair/ia/{timestamp}` | Resultados del clasificador Haar Cascade |
| `/navichair/estado_actual` | Última lectura (sobrescrita); acceso rápido desde dashboard |
| `/navichair/ultima_alerta` | Última alerta generada; acceso rápido desde dashboard |
| `/navichair/comandos` | Escritos por el dashboard; leídos por `firebase_logger.py` |

---

## Verificación de Cumplimiento

| Requisito | Estado |
|---|---|
| Encabezado (Objetivo, Integrantes, Proyecto) en todos los archivos | ✔ |
| Código comentado en español | ✔ |
| `main.py` sin primitivas directas de MicroPython | ✔ |
| Estructura de carpetas `/esp32`, `/servidor`, `/interfaz` | ✔ |
| `requirements.txt` con todas las dependencias | ✔ |
| Enlace al video demostrativo | ✔ |

---

## Video Demostrativo

📹 [Ver video en Google Drive](https://drive.google.com/drive/folders/10gVB03tJTeL4F4gLYV8wLGVtAy-nI7tq)

Duración máxima: 6 minutos · Formato: horizontal

---

## Referencias

- Eclipse Foundation. (2023). *Mosquitto — An Open Source MQTT Broker*. https://mosquitto.org  
- Google LLC. (2024). *Firebase Realtime Database Documentation*. https://firebase.google.com/docs/database  
- MicroPython Community. (2024). *MicroPython — Python for Microcontrollers*. https://micropython.org  
- OpenCV Team. (2024). *OpenCV — Open Source Computer Vision Library*. https://opencv.org  
- Viola, P., & Jones, M. (2001). Rapid Object Detection using a Boosted Cascade of Simple Features. *IEEE CVPR*, 1, I-511–I-518. https://doi.org/10.1109/CVPR.2001.990517
