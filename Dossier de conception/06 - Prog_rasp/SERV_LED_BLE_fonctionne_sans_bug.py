import bluetooth
import machine
import struct
import time
from micropython import const

# Définition des UUIDs (exactement ceux utilisés par votre application)
SERVICE_UUID = bluetooth.UUID("6E400001-B5A3-F393-E0A9-E50E24DCCA9E")
LED_CHAR_UUID = bluetooth.UUID("6E400002-B5A3-F393-E0A9-E50E24DCCA9E")

# Définition des flags
FLAG_READ = const(0x02)
FLAG_WRITE = const(0x08)
FLAG_WRITE_NO_RESPONSE = const(0x04)

# Initialisation du Bluetooth
ble = bluetooth.BLE()
ble.active(True)

# Initialisation de la LED
led = machine.Pin("LED", machine.Pin.OUT)
led_state = 0

# Variable globale pour suivre les connexions
connected_device = None

def bt_irq(event, data):
    global connected_device, led_handle, led_state
    
    if event == 1:  # IRQ_CENTRAL_CONNECT
        conn_handle, addr_type, addr = data
        connected_device = conn_handle
        addr_str = ":".join(["{:02x}".format(b) for b in addr])
        print(f"Client connecté: {addr_str}")
        
    elif event == 2:  # IRQ_CENTRAL_DISCONNECT
        conn_handle, addr_type, addr = data
        connected_device = None
        print("Client déconnecté")
        start_advertising()
        
    elif event == 3:  # IRQ_GATTS_WRITE
        conn_handle, value_handle = data
        
        if value_handle == led_handle:
            try:
                # Lecture des données écrites à la caractéristique
                data_bytes = ble.gatts_read(value_handle)
                print(f"Données reçues (brut): {data_bytes.hex()}")
                
                # Votre application envoie probablement un entier (0 ou 1)
                # WriteIntegers pourrait envoyer au format little-endian
                if len(data_bytes) >= 1:
                    led_state = data_bytes[0]  # Premier octet pour la valeur
                    print(f"Valeur LED reçue: {led_state}")
                    
                    # Contrôler la LED
                    led.value(1 if led_state > 0 else 0)
                    print(f"LED {'allumée' if led_state > 0 else 'éteinte'}")
                
            except Exception as e:
                print(f"Erreur lors de la lecture: {e}")
    
    elif event != 27:  # Ignorer l'événement 27 qui semble être un événement interne
        print(f"Événement: {event}, données: {data}")

# Enregistrement du gestionnaire d'événements
ble.irq(bt_irq)

# Déclaration du service et des caractéristiques
led_char = (LED_CHAR_UUID, FLAG_WRITE | FLAG_WRITE_NO_RESPONSE | FLAG_READ)
service = (SERVICE_UUID, (led_char,))

# Création du serveur GATT
((led_handle,),) = ble.gatts_register_services((service,))
print(f"Service enregistré. LED handle: {led_handle}")

def start_advertising():
    name = b"RaspPi_LED"
    adv_data = bytearray()
    adv_data += struct.pack("BB", 1, 0x06)  # LE General Discoverable Mode
    adv_data += struct.pack("BB", len(name) + 1, 0x09) + name  # Complete local name
    
    # Démarrer l'advertising
    ble.gap_advertise(100000, adv_data)
    print("Advertising démarré")

# Démarrer l'advertising
start_advertising()

# Boucle principale
print("Programme LED BLE en cours d'exécution. Ctrl-C pour arrêter.")
try:
    while True:
        time.sleep(0.1)
except KeyboardInterrupt:
    print("\nProgramme arrêté")
    led.value(0)  # Éteindre la LED
    ble.active(False)
    