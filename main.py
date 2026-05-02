import network
import urequests
import time
import math
from machine import PWM, Pin


SSID     = ""
PASSWORD = ""

# Coordenadas CDMX
LAT = 19.4326
LON = -99.1332

# Distancias de alerta en km
DIST_CERCA  = 3000
DIST_ENCIMA = 1000

CHECK_INTERVAL = 30  # segundos entre consultas

buzzer = PWM(Pin(0))
r_pin  = PWM(Pin(1))
g_pin  = PWM(Pin(2))
b_pin  = PWM(Pin(3))
r_pin.freq(1000)
g_pin.freq(1000)
b_pin.freq(1000)

def set_color(r, g, b):
    r_pin.duty_u16(65535 - int(r * 257))
    g_pin.duty_u16(65535 - int(g * 257))
    b_pin.duty_u16(65535 - int(b * 257))

def led_off():
    set_color(0, 0, 0)

def connect_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    wlan.connect(SSID, PASSWORD)
    print("Conectando", end="")
    while not wlan.isconnected():
        print(".", end="")
        time.sleep(0.5)
    print(" OK →", wlan.ifconfig()[0])

def haversine(lat1, lon1, lat2, lon2):
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2
    return R * 2 * math.asin(math.sqrt(a))

def get_iss():
    try:
        r = urequests.get("http://api.open-notify.org/iss-now.json")
        data = r.json()
        r.close()
        lat = float(data['iss_position']['latitude'])
        lon = float(data['iss_position']['longitude'])
        return lat, lon
    except:
        return None, None

def get_crew():
    try:
        r = urequests.get("http://api.open-notify.org/astros.json")
        data = r.json()
        r.close()
        iss_crew = [p['name'] for p in data['people'] if p['craft'] == 'ISS']
        return iss_crew
    except:
        return []

def alerta_encima(lat, lon, dist, crew):
    print("\n" + "★" * 34)
    print("  ISS SOBRE MÉXICO AHORA")
    print("★" * 34)
    print("Posición:  " + str(round(lat, 2)) + "°N  " + str(round(lon, 2)) + "°E")
    print("Distancia: " + str(int(dist)) + " km de CDMX")
    print("Altitud:   ~408 km sobre el suelo")
    print("Velocidad: ~27,600 km/h")
    if crew:
        print("Tripulación a bordo:")
        for nombre in crew:
            print("  · " + nombre)
    print("★" * 34 + "\n")

    for i in range(6):
        set_color(255, 255, 255)
        buzzer.freq(880)
        buzzer.duty_u16(30000)
        time.sleep_ms(300)
        led_off()
        buzzer.duty_u16(0)
        time.sleep_ms(200)

    set_color(255, 255, 255)
    buzzer.deinit()

def alerta_cerca(lat, lon, dist):
    print("\n⚡ ISS acercándose — " + str(int(dist)) + " km de CDMX")
    print("   Posición actual: " + str(round(lat, 2)) + "°  " + str(round(lon, 2)) + "°\n")


    for i in range(3):
        set_color(255, 200, 0)
        time.sleep_ms(400)
        led_off()
        time.sleep_ms(400)


connect_wifi()
led_off()
print("\nISS Tracker activo.")
print("Consultando cada " + str(CHECK_INTERVAL) + " segundos.\n")

estado_anterior = "lejos"

while True:
    lat, lon = get_iss()

    if lat is None:
        print("Error al consultar API, reintentando...")
        time.sleep(10)
        continue

    dist = haversine(LAT, LON, lat, lon)

    if dist < DIST_ENCIMA:
        if estado_anterior != "encima":
            crew = get_crew()
            alerta_encima(lat, lon, dist, crew)
            estado_anterior = "encima"
            buzzer = PWM(Pin(0))
        else:
         
            print("ISS aún sobre México: " + str(int(dist)) + " km · " + str(round(lat,2)) + "° " + str(round(lon,2)) + "°")
            set_color(255, 255, 255)

    elif dist < DIST_CERCA:
        if estado_anterior != "cerca":
            alerta_cerca(lat, lon, dist)
            estado_anterior = "cerca"
        else:
            print("ISS cercana: " + str(int(dist)) + " km")
            set_color(255, 200, 0)

    else:
        if estado_anterior != "lejos":
            print("ISS se alejó → " + str(int(dist)) + " km\n")
            estado_anterior = "lejos"
        else:
            print("ISS: " + str(int(dist)) + " km de CDMX · " + str(round(lat,2)) + "° " + str(round(lon,2)) + "°")
        set_color(0, 0, 40)

    time.sleep(CHECK_INTERVAL)
