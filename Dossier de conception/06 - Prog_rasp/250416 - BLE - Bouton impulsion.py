import bluetooth
import machine
import struct
import time
from micropython import const
import _thread

# Configuration améliorée pour Android 7
SERVICE_UUID = bluetooth.UUID("6E400001-B5A3-F393-E0A9-E50E24DCCA9E")
CHAR_UUID = bluetooth.UUID("6E400002-B5A3-F393-E0A9-E50E24DCCA9E")

ble = bluetooth.BLE()
ble.active(True)
print("BLE activé")

# LED témoin
led = machine.Pin("LED", machine.Pin.OUT)
led_state = 0

# Variables pour le contrôle des clignotements
blink_command = 0
is_blinking = False
blink_lock = _thread.allocate_lock()

def blink_thread():
    global is_blinking, blink_command
    
    while True:
        with blink_lock:
            local_command = blink_command
            if not is_blinking:
                time.sleep(0.1)  # Pause courte si rien à faire
                continue
        
        # Arrêter tous les clignotements si command == 0
        if local_command == 0:
            led.off()
            with blink_lock:
                is_blinking = False
            continue
            
        # Boutons numériques (1-9) : N clignotements rapides
        if 1 <= local_command <= 9:
            for _ in range(local_command):
                led.on()
                time.sleep(0.05)  # 50ms allumé
                led.off()
                time.sleep(0.05)  # 50ms éteint
            time.sleep(1)  # Pause de 1s entre les répétitions
            
        # Boutons spéciaux (10-14) : 1 clignotement long suivi de N courts
        elif 10 <= local_command <= 14:
            # Clignotement long
            led.on()
            time.sleep(0.2)  # 200ms allumé
            led.off()
            time.sleep(0.1)  # 100ms éteint
            
            # Nombre de clignotements courts (EFF=1, OK=2, G=3, D=4, S=5)
            short_blinks = local_command - 9
            for _ in range(short_blinks):
                led.on()
                time.sleep(0.05)  # 50ms allumé
                led.off()
                time.sleep(0.05)  # 50ms éteint
            time.sleep(1)  # Pause de 1s entre les répétitions

# Démarrage du thread de clignotement
_thread.start_new_thread(blink_thread, ())

def bt_irq(event, data):
    global led_state, blink_command, is_blinking
    if event == 1:  # Connecté
        conn_handle, _, _ = data
        print("Client connecté!")
        led.on()
    elif event == 2:  # Déconnecté
        conn_handle, _, _ = data
        print("Client déconnecté")
        with blink_lock:
            blink_command = 0
            is_blinking = False
        led.off()
        start_advertising()
    elif event == 3:  # Données reçues
        conn_handle, value_handle = data
        if value_handle == char_handle:
            received = ble.gatts_read(value_handle)
            if received:
                command = received[0]
                print("Reçu:", command)
                
                with blink_lock:
                    blink_command = command
                    is_blinking = True

ble.irq(bt_irq)

# Service BLE
service = (SERVICE_UUID, (
    (CHAR_UUID, bluetooth.FLAG_READ | bluetooth.FLAG_WRITE),
),)
services = (service,)
((char_handle,),) = ble.gatts_register_services(services)

def start_advertising():
    name = "RaspPi_MUX44"
    ble.gap_advertise(100_000, adv_data=advertising_payload(name=name))
    print("Advertising started - Visible comme:", name)

def advertising_payload(name=None, services=None):
    payload = bytearray()

    # Flags: LE General Discoverable + BR/EDR Not Supported
    payload += struct.pack("BB", 0x02, 0x01)
    payload += struct.pack("B", 0x06)

    if name:
        payload += struct.pack("B", len(name) + 1)
        payload += struct.pack("B", 0x09)  # Complete Local Name
        payload += name.encode()

    if services:
        for uuid in services:
            b = bytes(uuid)
            payload += struct.pack("B", len(b) + 1)
            payload += struct.pack("B", 0x07)  # Complete List of 128-bit UUIDs
            payload += b

    return payload

start_advertising()

try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    ble.active(False)
    print("Arrêt BLE")