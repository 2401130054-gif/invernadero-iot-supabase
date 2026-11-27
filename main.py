from machine import Pin, ADC
import dht
import time
import json
import network
import gc

try:
    import urequests as requests
except ImportError:
    import requests

# =====================================
# DATOS DE CONEXION  (cambia solo el WiFi)
# =====================================

WIFI_SSID = "NOMBRE_DE_LA_RED"
WIFI_PASS = ""      # deja vacio si la red es abierta

SUPABASE_URL = "https://TU-PROYECTO.supabase.co"   # sin "/" al final
SUPABASE_KEY = "TU_CLAVE_PUBLISHABLE"

# =====================================
# CONFIGURACION DE PINES
# =====================================

PIN_DHT = 15
PIN_SUELO = 26
PIN_LED = 16
PIN_RELE = 17          # <-- cambia este numero al GPIO donde conectes el IN del relevador

# Muchos modulos de relevador se activan con nivel BAJO (0).
# Si tu bomba se enciende al reves, cambia esto a False.
RELE_ACTIVO_BAJO = True

sensor_dht = dht.DHT22(Pin(PIN_DHT))
sensor_suelo = ADC(Pin(PIN_SUELO))
led = Pin(PIN_LED, Pin.OUT)
rele = Pin(PIN_RELE, Pin.OUT)

# =====================================
# CONFIGURACION DE HUMEDAD Y ENVIO
# =====================================

ADC_SECO = 65535       # calibrar: lectura con el sensor al aire
ADC_MOJADO = 0         # calibrar: lectura con el sensor en agua

# Histeresis: evita que la bomba se prenda y apague sin parar
UMBRAL_ENCENDER = 40   # si la humedad del suelo baja de 40 %, enciende la bomba
UMBRAL_APAGAR = 50     # cuando sube de 50 %, la apaga

ID_NODO = "PICO_W_INVERNADERO_01"
INTERVALO_LECTURA_S = 2    # el DHT22 necesita minimo 2 s entre lecturas
INTERVALO_ENVIO_S = 10     # cada cuantos segundos se manda un registro a Supabase

URL = SUPABASE_URL + "/rest/v1/historico_invernadero"

# =====================================
# FUNCIONES
# =====================================

estado_bomba = 0


def set_bomba(encender):
    """Enciende o apaga la bomba (a traves del relevador) y el LED."""
    global estado_bomba
    estado_bomba = 1 if encender else 0
    if RELE_ACTIVO_BAJO:
        rele.value(0 if encender else 1)
    else:
        rele.value(1 if encender else 0)
    led.value(1 if encender else 0)


wlan = network.WLAN(network.STA_IF)


def conectar_wifi(timeout_s=20):
    """Conecta al WiFi. Devuelve True si hay conexion."""
    wlan.active(True)
    if wlan.isconnected():
        return True
    print("Conectando a WiFi:", WIFI_SSID)
    wlan.connect(WIFI_SSID, WIFI_PASS)
    while not wlan.isconnected() and timeout_s > 0:
        time.sleep(1)
        timeout_s -= 1
    if wlan.isconnected():
        print("WiFi OK. IP:", wlan.ifconfig()[0])
        return True
    print("WiFi: no se pudo conectar")
    return False


def enviar_a_supabase(payload):
    """Manda el JSON por HTTPS POST a Supabase, con reintentos."""
    headers = {
        "Content-Type": "application/json",
        "apikey": SUPABASE_KEY,
        "Prefer": "return=minimal",
    }
    if SUPABASE_KEY.startswith("eyJ"):
        headers["Authorization"] = "Bearer " + SUPABASE_KEY

    for intento in range(1, 4):
        respuesta = None
        try:
            gc.collect()
            respuesta = requests.post(URL, data=json.dumps(payload), headers=headers)
            codigo = respuesta.status_code
            if codigo in (200, 201, 204):
                print(">>> Enviado a Supabase. Codigo:", codigo)
                return True
            print(">>> Error de Supabase. Codigo:", codigo)
            print(respuesta.text)
            return False
        except Exception as error:
            print(">>> Error al enviar (intento", intento, "):", error)
            wlan.disconnect()
            time.sleep(2)
            conectar_wifi()
        finally:
            if respuesta:
                respuesta.close()
            gc.collect()
    return False


# =====================================
# INICIO
# =====================================

set_bomba(False)

print("====================================")
print(" INVERNADERO INTELIGENTE")
print(" RASPBERRY PI PICO 2 W + SUPABASE")
print("====================================")

conectar_wifi()

temperatura = None
humedad_ambiental = None
ultimo_envio = time.ticks_add(time.ticks_ms(), -INTERVALO_ENVIO_S * 1000)

# =====================================
# PROGRAMA PRINCIPAL
# =====================================

while True:

    print("\n========== NUEVA LECTURA ==========")

    # --- DHT22 (si falla, se conservan los ultimos valores buenos) ---
    try:
        sensor_dht.measure()
        temperatura = sensor_dht.temperature()
        humedad_ambiental = sensor_dht.humidity()
        print("Temperatura:", temperatura, "°C")
        print("Humedad ambiental:", humedad_ambiental, "%")
    except Exception as error:
        print("Error DHT22:", error)

    # --- YL-69 ---
    valor_adc = sensor_suelo.read_u16()
    humedad_suelo = (ADC_SECO - valor_adc) * 100 / (ADC_SECO - ADC_MOJADO)
    humedad_suelo = max(0, min(100, humedad_suelo))
    humedad_suelo = round(humedad_suelo, 1)

    print("Valor ADC:", valor_adc)
    print("Humedad del suelo:", humedad_suelo, "%")

    # --- Logica local de riego con histeresis ---
    if humedad_suelo < UMBRAL_ENCENDER and estado_bomba == 0:
        set_bomba(True)
        print(">>> Suelo seco: BOMBA ENCENDIDA")
    elif humedad_suelo > UMBRAL_APAGAR and estado_bomba == 1:
        set_bomba(False)
        print(">>> Suelo humedo: BOMBA APAGADA")

    print("Estado de la bomba:", "ENCENDIDA" if estado_bomba else "APAGADA")

    # --- Envio a la nube cada INTERVALO_ENVIO_S segundos ---
    if time.ticks_diff(time.ticks_ms(), ultimo_envio) >= INTERVALO_ENVIO_S * 1000:
        if conectar_wifi():
            payload = {
                "id_nodo": ID_NODO,
                "temperatura_amb": round(temperatura, 1) if temperatura is not None else None,
                "humedad_amb": round(humedad_ambiental, 1) if humedad_ambiental is not None else None,
                "humedad_suelo": humedad_suelo,
                "estado_bomba": estado_bomba,
            }
            print("JSON:", json.dumps(payload))
            enviar_a_supabase(payload)
        ultimo_envio = time.ticks_ms()

    time.sleep(INTERVALO_LECTURA_S)
