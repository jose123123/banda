import network
from umqtt.simple import MQTTClient
from machine import Pin, PWM, time_pulse_us
from time import sleep_us, sleep
import ssl

# ======== CONFIGURACIÓN ========
SSID = "UAIM"
PASSWORD = ""

# ===== CONFIGURACIÓN MQTT (HiveMQ Cloud con SSL) =====
CLIENT_ID = "ESP32_BANDA"
BROKER = "3d4742092dfd40cb84829fd5072116e4.s1.eu.hivemq.cloud"
PORT = 8883
USER = "distancia"
PASS = "13Jose21"


TOPIC_DETECCION = b"banda/deteccion"
TOPIC_RESULTADO = b"banda/resultado"       

# ======== PINES ========

# Motores 
IN1 = Pin(27, Pin.OUT)
IN2 = Pin(26, Pin.OUT)

# Sensor ultrasónico
TRIG = Pin(5, Pin.OUT)
ECHO = Pin(17, Pin.IN)

# Servos
servo_bueno = PWM(Pin(18), freq=50)
servo_malo = PWM(Pin(19), freq=50)

# ======== FUNCIONES ========

def conectar_wifi():
    wifi = network.WLAN(network.STA_IF)
    wifi.active(True)
    wifi.connect(SSID, PASSWORD)
    print("Conectando a Wi-Fi...")
    while not wifi.isconnected():
        sleep(1)
    print("Wi-Fi conectada:", wifi.ifconfig())

def medir_distancia():
    TRIG.value(1)
    sleep_us(10)
    TRIG.value(0)
    duracion = time_pulse_us(ECHO, 1, 30000)
    distancia = (duracion / 2) / 29.1
    return distancia

def mover_banda(estado):
    if estado == "ON":
        IN1.value(1)
        IN2.value(0)
        print("Banda encendida")
    elif estado == "OFF":
        IN1.value(0)
        IN2.value(0)
        print("Banda detenida")

def servo_angulo(servo, angulo):
    duty = int((angulo / 180) * 102 + 26)
    servo.duty(duty)

def clasificar(resultado):
    if resultado == b"BUENO":
        print("Producto BUENO → Servo bueno")
        servo_angulo(servo_bueno, 90)
        sleep(1)
        servo_angulo(servo_bueno, 0)
    elif resultado == b"MALO":
        print("Producto MALO → Servo malo")
        servo_angulo(servo_malo, 90)
        sleep(1)
        servo_angulo(servo_malo, 0)

def callback(topic, msg):
    print("Mensaje recibido:", topic, msg)
    if topic == TOPIC_RESULTADO:
        clasificar(msg)
        mover_banda("ON")  # reinicia la banda después de clasificar

def conectar_mqtt():
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.verify_mode = ssl.CERT_NONE
    client = MQTTClient(CLIENT_ID, BROKER, port=PORT, user=USER, password=PASS, ssl=context)
    client.set_callback(callback)
    client.connect()
    print("Conectado al broker MQTT")
    client.subscribe(TOPIC_RESULTADO)
    return client

# ======== PROGRAMA PRINCIPAL ========

conectar_wifi()
mqtt_client = conectar_mqtt()

mover_banda("ON")

try:
    while True:
        distancia = medir_distancia()
        if distancia < 10:  # objeto detectado a menos de 10 cm
            print("Objeto detectado")
            mover_banda("OFF")
            mqtt_client.publish(TOPIC_DETECCION, b"producto_detectado")
            sleep(2)
        mqtt_client.check_msg()
        sleep(0.1)

except KeyboardInterrupt:
    mover_banda("OFF")
    print("Programa detenido")
