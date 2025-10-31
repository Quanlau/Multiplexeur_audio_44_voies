import bluetooth
import machine
import struct
import time
from micropython import const

# Configuration améliorée pour Android 7
SERVICE_UUID = bluetooth.UUID("6E400001-B5A3-F393-E0A9-E50E24DCCA9E")
CHAR_UUID = bluetooth.UUID("6E400002-B5A3-F393-E0A9-E50E24DCCA9E")

ble = bluetooth.BLE()
ble.active(True)
print("BLE activé")

# LED témoin
led = machine.Pin("LED", machine.Pin.OUT)
led_state = 0

def bt_irq(event, data):
    global led_state
    if event == 1:  # Connecté
        conn_handle, _, _ = data
        print("Client connecté!")
        led.on()
    elif event == 2:  # Déconnecté
        conn_handle, _, _ = data
        print("Client déconnecté")
        led.off()
        start_advertising()
    elif event == 3:  # Données reçues
        conn_handle, value_handle = data
        if value_handle == char_handle:
            received = ble.gatts_read(value_handle)
            if received:
                led_state = received[0]
                print("Reçu:", led_state)
                led.value(led_state)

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
