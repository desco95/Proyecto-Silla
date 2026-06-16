# =============================================================================
# PROYECTO: NaviChair — Sistema Inteligente de Asistencia y Monitoreo
#            para Silla de Ruedas Manual
#
# INTEGRANTES:
#   - Diana Carolina Plascencia Rodríguez
#   - María Aurora Rodríguez López
#   - Escobedo Ojeda Luis David
#   - Quintero Frausto Valeria Melissa Leilani
#
# DESCRIPCIÓN:
#   Programa principal que coordina la lógica de decisión del sistema
#   NaviChair. Lee el estado de todos los sensores mediante la biblioteca
#   dispositivos.py y activa los actuadores correspondientes. También publica
#   eventos de alerta por MQTT para notificar al cuidador en tiempo real.
#
# ARCHIVO: main.py
# =============================================================================

from dispositivos import CajaDeGestion, CajaDeControl
from umqtt.simple import MQTTClient
import time

# -----------------------------------------------------------------------------
# CONFIGURACIÓN MQTT
# Modificar estos valores de acuerdo con el servidor MQTT utilizado.
# -----------------------------------------------------------------------------
SERVIDOR_MQTT = "172.20.10.3"       # Dirección IP del servidor MQTT local
PUERTO_MQTT = 1883
ID_CLIENTE_MQTT = "navichair_esp32"

TOPICO_OBSTACULOS = "navichair/obstaculos"
TOPICO_INCLINACION = "navichair/inclinacion"
TOPICO_INMOVILIDAD = "navichair/inmovilidad"
TOPICO_ESTADO = "navichair/estado"
TOPICO_COMANDO_BUZZER = "navichair/cmd/buzzer"
TOPICO_COMANDO_RELEVADOR = "navichair/cmd/relevador"

# -----------------------------------------------------------------------------
# CONFIGURACIÓN DE RED WiFi
# Por seguridad, reemplazar estos valores antes de entregar o publicar el código.
# -----------------------------------------------------------------------------
NOMBRE_WIFI = "TU_RED_WIFI"
CONTRASENA_WIFI = "TU_CONTRASENA_WIFI"

# -----------------------------------------------------------------------------
# CONFIGURACIÓN DE LECTURA Y ALERTAS
# -----------------------------------------------------------------------------
ALTURA_PISO_CM = 17        # Distancia normal del sensor al piso plano
TOLERANCIA_CM = 1          # Margen para evitar alertas repetitivas
TIEMPO_CICLO_SEG = 1       # Tiempo entre cada lectura del ciclo principal


def conectar_wifi():
    """
    Parámetros : Ninguno
    Descripción: Conecta el ESP32 a la red WiFi configurada y espera hasta
                 confirmar la conexión.
    Retorna    : None
    """
    import network

    estacion = network.WLAN(network.STA_IF)
    estacion.active(True)

    if not estacion.isconnected():
        print("Conectando a WiFi...")
        estacion.connect(NOMBRE_WIFI, CONTRASENA_WIFI)

        while not estacion.isconnected():
            time.sleep(0.5)

    print("WiFi conectado:", estacion.ifconfig())


def conectar_mqtt():
    """
    Parámetros : Ninguno
    Descripción: Crea y conecta el cliente MQTT al servidor configurado.
    Retorna    : Instancia de MQTTClient conectada.
    """
    cliente = MQTTClient(ID_CLIENTE_MQTT, SERVIDOR_MQTT, port=PUERTO_MQTT)
    cliente.connect()
    print("MQTT conectado a", SERVIDOR_MQTT)
    return cliente


def publicar_alerta(cliente_mqtt, topico, mensaje):
    """
    Parámetros : cliente_mqtt (MQTTClient) — cliente MQTT conectado
                 topico (str)              — tópico donde se publicará
                 mensaje (str)             — contenido del mensaje
    Descripción: Publica un mensaje en el tópico indicado. Si ocurre un error,
                 lo muestra en consola sin detener el sistema.
    Retorna    : None
    """
    try:
        cliente_mqtt.publish(topico, mensaje)
        print("MQTT [{}] -> {}".format(topico, mensaje))
    except Exception as error:
        print("Error al publicar por MQTT:", error)


def recibir_comando(topico, mensaje):
    """
    Parámetros : topico (bytes)  — tópico MQTT recibido
                 mensaje (bytes) — contenido recibido
    Descripción: Ejecuta comandos enviados desde el panel de control. Permite
                 activar el buzzer o controlar el relevador de manera remota.
    Retorna    : None
    """
    topico = topico.decode()
    mensaje = mensaje.decode()

    if topico == TOPICO_COMANDO_BUZZER and mensaje == "ON":
        actuadores.alerta_obstaculo_frente()

    elif topico == TOPICO_COMANDO_RELEVADOR:
        if mensaje == "ON":
            actuadores.activar_alerta_fisica()
        elif mensaje == "OFF":
            actuadores.desactivar_alerta_fisica()


def configurar_comandos_mqtt(cliente_mqtt):
    """
    Parámetros : cliente_mqtt (MQTTClient) — cliente MQTT conectado
    Descripción: Registra la función de respuesta y realiza la suscripción a
                 los tópicos de comandos remotos.
    Retorna    : None
    """
    cliente_mqtt.set_callback(recibir_comando)
    cliente_mqtt.subscribe(TOPICO_COMANDO_BUZZER)
    cliente_mqtt.subscribe(TOPICO_COMANDO_RELEVADOR)


def evaluar_obstaculos(cliente_mqtt, distancia_izq, distancia_cen, distancia_der):
    """
    Parámetros : cliente_mqtt (MQTTClient) — cliente MQTT conectado
                 distancia_izq (float)     — distancia izquierda en cm
                 distancia_cen (float)     — distancia central en cm
                 distancia_der (float)     — distancia derecha en cm
    Descripción: Evalúa las distancias de los sensores y activa la alerta
                 correspondiente cuando se detecta una diferencia relevante
                 respecto a la distancia normal al piso.
    Retorna    : None
    """
    limite_alerta = ALTURA_PISO_CM + TOLERANCIA_CM

    if distancia_cen > limite_alerta:
        actuadores.alerta_obstaculo_frente()
        actuadores.mostrar_alerta("OBSTACULO FRENTE", "{:.0f}cm".format(distancia_cen))
        publicar_alerta(cliente_mqtt, TOPICO_OBSTACULOS, "FRENTE:{:.0f}cm".format(distancia_cen))

    elif distancia_izq > limite_alerta:
        actuadores.alerta_obstaculo_izquierda()
        actuadores.mostrar_alerta("OBSTACULO IZQ", "{:.0f}cm".format(distancia_izq))
        publicar_alerta(cliente_mqtt, TOPICO_OBSTACULOS, "IZQUIERDA:{:.0f}cm".format(distancia_izq))

    elif distancia_der > limite_alerta:
        actuadores.alerta_obstaculo_derecha()
        actuadores.mostrar_alerta("OBSTACULO DER", "{:.0f}cm".format(distancia_der))
        publicar_alerta(cliente_mqtt, TOPICO_OBSTACULOS, "DERECHA:{:.0f}cm".format(distancia_der))


def evaluar_inclinacion(cliente_mqtt, inclinacion):
    """
    Parámetros : cliente_mqtt (MQTTClient) — cliente MQTT conectado
                 inclinacion (float)       — inclinación actual en grados
    Descripción: Activa una alerta física y sonora cuando la inclinación
                 supera el umbral de seguridad.
    Retorna    : None
    """
    if inclinacion > CajaDeControl.UMBRAL_INCLINACION_GRADOS:
        actuadores.activar_alerta_fisica()
        actuadores.alerta_inclinacion_critica()
        actuadores.mostrar_alerta("INCLINACION", "PELIGROSA {:.1f}gr".format(inclinacion))
        publicar_alerta(cliente_mqtt, TOPICO_INCLINACION, "PELIGROSA:{:.1f}grados".format(inclinacion))
    else:
        actuadores.desactivar_alerta_fisica()


def evaluar_inmovilidad(cliente_mqtt, min_inmovil):
    """
    Parámetros : cliente_mqtt (MQTTClient) — cliente MQTT conectado
                 min_inmovil (float)       — minutos sin movimiento
    Descripción: Activa una alerta cuando el usuario permanece sin movimiento
                 durante más tiempo del permitido.
    Retorna    : None
    """
    if min_inmovil > CajaDeControl.UMBRAL_INMOVILIDAD_MIN:
        actuadores.alerta_inmovilidad()
        actuadores.mostrar_alerta("INMOVILIDAD", "{:.0f}min sin mov".format(min_inmovil))
        publicar_alerta(cliente_mqtt, TOPICO_INMOVILIDAD, "INMOVILIDAD:{:.1f}min".format(min_inmovil))


def publicar_estado_general(cliente_mqtt, distancia_izq, distancia_cen, distancia_der, inclinacion, min_inmovil):
    """
    Parámetros : cliente_mqtt (MQTTClient) — cliente MQTT conectado
                 distancia_izq (float)     — distancia izquierda en cm
                 distancia_cen (float)     — distancia central en cm
                 distancia_der (float)     — distancia derecha en cm
                 inclinacion (float)       — inclinación actual en grados
                 min_inmovil (float)       — minutos sin movimiento
    Descripción: Publica un resumen del estado general del sistema en formato
                 JSON simple para que pueda ser leído por el panel web.
    Retorna    : None
    """
    estado_json = (
        '{{"izq":{:.0f},"cen":{:.0f},"der":{:.0f},'
        '"incl":{:.1f},"inmov":{:.1f}}}'
    ).format(distancia_izq, distancia_cen, distancia_der, inclinacion, min_inmovil)

    publicar_alerta(cliente_mqtt, TOPICO_ESTADO, estado_json)


# -----------------------------------------------------------------------------
# PROGRAMA PRINCIPAL
# -----------------------------------------------------------------------------

try:
    conectar_wifi()
    cliente_mqtt = conectar_mqtt()

    sensores = CajaDeGestion()
    actuadores = CajaDeControl()

    configurar_comandos_mqtt(cliente_mqtt)

    print("NaviChair iniciado correctamente...")
    actuadores.mostrar_alerta("NaviChair", "Iniciando...")
    time.sleep(2)

    while True:
        try:
            datos = sensores.obtener_resumen_sensores()

            distancia_izq = datos["dist_izq"]
            distancia_cen = datos["dist_cen"]
            distancia_der = datos["dist_der"]
            inclinacion = datos["inclinacion"]
            min_inmovil = datos["min_inmovil"]

            actuadores.mostrar_distancias(distancia_izq, distancia_cen, distancia_der)

            evaluar_obstaculos(cliente_mqtt, distancia_izq, distancia_cen, distancia_der)
            evaluar_inclinacion(cliente_mqtt, inclinacion)
            evaluar_inmovilidad(cliente_mqtt, min_inmovil)
            publicar_estado_general(cliente_mqtt, distancia_izq, distancia_cen, distancia_der,
                                    inclinacion, min_inmovil)

            cliente_mqtt.check_msg()
            time.sleep(TIEMPO_CICLO_SEG)

        except KeyboardInterrupt:
            print("Interrupción detectada. Activando estado seguro...")
            actuadores.estado_seguro()
            cliente_mqtt.disconnect()
            break

        except Exception as error_general:
            print("Error en el ciclo principal:", error_general)
            actuadores.mostrar_alerta("ERROR", str(error_general)[:16])
            time.sleep(2)

except Exception as error_inicializacion:
    print("Error al iniciar el sistema:", error_inicializacion)

