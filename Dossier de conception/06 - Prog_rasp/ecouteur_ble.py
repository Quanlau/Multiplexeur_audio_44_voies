import bluetooth
import struct
import time
from micropython import const

# Définition des UUIDs (mêmes que l'application)
SERVICE_UUID = bluetooth.UUID("6E400001-B5A3-F393-E0A9-E50E24DCCA9E")
CHAR_UUID = bluetooth.UUID("6E400002-B5A3-F393-E0A9-E50E24DCCA9E")

# Flags : écriture + lecture
FLAG_READ = const(0x02)
FLAG_WRITE = const(0x08)
FLAG_WRITE_NO_RESPONSE = const(0x04)

# Initialisation Bluetooth
ble = bluetooth.BLE()
ble.active(True)

connected_device = None  # Pour suivre la connexion

def bt_irq(event, data):
    global connected_device, char_handle

    if event == 1:  # Connexion
        conn_handle, addr_type, addr = data
        connected_device = conn_handle
        addr_str = ":".join(["{:02x}".format(b) for b in addr])
        print(f"Client connecté: {addr_str}")
        
    elif event == 2:  # Déconnexion
        conn_handle, addr_type, addr = data
        connected_device = None
        print("Client déconnecté")
        start_advertising()
        
    elif event == 3:  # Données reçues
        conn_handle, value_handle = data
        if value_handle == char_handle:
            try:
                data_bytes = ble.gatts_read(value_handle)
                print(f"Données reçues (brut) : {data_bytes}")
                print(f"Hexadécimal : {data_bytes.hex()}")
                try:
                    print(f"Texte décodé : {data_bytes.decode('utf-8')}")
                except UnicodeDecodeError:
                    print("Impossible de décoder en UTF-8")
            except Exception as e:
                print(f"Erreur lors de la lecture : {e}")
    elif event != 27:
        print(f"Événement: {event}, données: {data}")

# Enregistrer le handler Bluetooth
ble.irq(bt_irq)

# Définir le service et la caractéristique
char = (CHAR_UUID, FLAG_WRITE | FLAG_WRITE_NO_RESPONSE | FLAG_READ)
service = (SERVICE_UUID, (char,))
((char_handle,),) = ble.gatts_register_services((service,))
print(f"Service enregistré. Handle caractéristique : {char_handle}")

def start_advertising():
    name = b"RaspPi_Display"
    adv_data = bytearray()
    adv_data += struct.pack("BB", 1, 0x06)
    adv_data += struct.pack("BB", len(name) + 1, 0x09) + name
    ble.gap_advertise(100000, adv_data)
    print("Advertising en cours...")

# Lancer l’advertising
start_advertising()

# Boucle principale
print("Programme Bluetooth de réception en cours d'exécution. Ctrl-C pour arrêter.")
try:
    while True:
        time.sleep(0.1)
except KeyboardInterrupt:
    print("\nProgramme arrêté.")
    ble.active(False)
