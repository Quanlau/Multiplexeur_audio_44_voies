import bluetooth
import machine
import struct
import time
from micropython import const

# Définition des UUIDs pour le service et la caractéristique BLE
_SERVICE_UUID = bluetooth.UUID("6E400001-B5A3-F393-E0A9-E50E24DCCA9E")
_CHAR_UUID = bluetooth.UUID("6E400002-B5A3-F393-E0A9-E50E24DCCA9E") 

# Définition des flags pour la caractéristique
_FLAG_READ = const(0x02)
_FLAG_WRITE = const(0x08)
_FLAG_NOTIFY = const(0x10)

# Initialisation du Bluetooth
ble = bluetooth.BLE()
ble.active(True)

# Définition de la LED intégrée
led = machine.Pin("LED", machine.Pin.OUT)

# Variables globales pour suivre les connexions
connected_device = None

# Définition des gestionnaires d'événements
def bt_irq(event, data):
    global connected_device
    
    if event == 1: # _IRQ_CENTRAL_CONNECT
        conn_handle, addr_type, addr = data
        connected_device = conn_handle
        print("Client connecté:", addr)
        
    elif event == 2: # _IRQ_CENTRAL_DISCONNECT
        conn_handle, addr_type, addr = data
        connected_device = None
        print("Client déconnecté")
        # Redémarrer l'advertising après déconnexion
        start_advertising()
        
    elif event == 3: # _IRQ_GATTS_WRITE
        conn_handle, value_handle = data
        if value_handle == handle:
            try:
                value = ble.gatts_read(value_handle)
                print("Valeur reçue:", value)
                
                if value == b'1':
                    led.value(1)  # Allume la LED
                    print("LED allumée")
                elif value == b'0':
                    led.value(0)  # Éteint la LED
                    print("LED éteinte")
                else:
                    print("Valeur non reconnue:", value)
                
                # Envoi de notification seulement si un client est connecté
                if connected_device is not None:
                    ble.gatts_notify(connected_device, handle, struct.pack('B', led.value()))
                    
            except Exception as e:
                print("Erreur lors de la lecture ou de l'écriture:", e)

# Enregistrement du gestionnaire d'événements
ble.irq(bt_irq)

# Déclaration du service et de la caractéristique
char = (_CHAR_UUID, _FLAG_READ | _FLAG_WRITE | _FLAG_NOTIFY)
service = (_SERVICE_UUID, (char,))

# Création du serveur GATT
((handle,),) = ble.gatts_register_services((service,))

# Fonction pour démarrer l'advertising
def start_advertising():
    name = b"PicoW_LED"
    adv_data = bytearray()
    adv_data += struct.pack("BB", 1, 0x06)  # LE General Discoverable Mode, BR/EDR not supported
    adv_data += struct.pack("BB", len(name) + 1, 0x09) + name  # Complete local name
    
    # Ajout de l'UUID du service dans l'advertising
    service_data = struct.pack("<H", 0xFEAA)  # Service data header
    adv_data += struct.pack("BB", len(service_data) + 1, 0x16) + service_data
    
    ble.gap_advertise(100, adv_data)
    print("Advertising démarré. Recherchez 'PicoW_LED' avec une app BLE.")

# Démarrer l'advertising
start_advertising()

# Boucle principale simplifiée
while True:
    time.sleep(1)