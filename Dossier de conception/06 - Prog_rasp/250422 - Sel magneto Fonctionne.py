import bluetooth
import machine
import struct
import time
from micropython import const

# Configuration des broches (adaptée à votre câblage)
bit_to_pin_map = [4, 3, 2, 5, 6, 7]  # Mapping personnalisé Bit0->GP4, Bit1->GP3, etc.

# Initialisation BLE
SERVICE_UUID = bluetooth.UUID("6E400001-B5A3-F393-E0A9-E50E24DCCA9E")
CHAR_UUID = bluetooth.UUID("6E400002-B5A3-F393-E0A9-E50E24DCCA9E")

ble = bluetooth.BLE()
ble.active(True)
print("[INIT] BLE activé")

# Initialisation GPIO
MUX_PINS = [machine.Pin(pin, machine.Pin.OUT) for pin in bit_to_pin_map]
UC_MUTE_L = machine.Pin(8, machine.Pin.OUT)
UC_MUTE_R = machine.Pin(9, machine.Pin.OUT)

def log_system_info():
    """Affiche les informations système importantes"""
    print("\n=== CONFIGURATION SYSTÈME ===")
    print(f"Broches MUX: {[pin.value() for pin in MUX_PINS]}")
    print(f"Audio: L={UC_MUTE_L.value()} R={UC_MUTE_R.value()}")
    print("============================\n")

def set_mux(channel):
    """Configure le multiplexeur avec vérification renforcée"""
    print(f"[MUX] Configuration canal {channel}")
    try:
        if not 0 <= channel <= 43:  # 44 canaux (0 à 43)
            raise ValueError("Canal invalide")
            
        address = channel
            
        #print(f"[MUX] Adresse: {address} (binaire: {bin(address)[2:].zfill(6)})")
        binary_str = bin(address)[2:]
        padded_binary = '0' * (6 - len(binary_str)) + binary_str
        print(f"[MUX] Adresse: {address} (binaire: {padded_binary})")
        
        for bit in range(6):
            pin_value = (address >> bit) & 1
            MUX_PINS[bit].value(pin_value)
            print(f"  Bit{bit} (GP{bit_to_pin_map[bit]}): {pin_value}")
            
        print("[MUX] Configuration réussie\n")
        log_system_info()
    except Exception as e:
        print(f"[ERREUR MUX] {e}\n")

def update_audio_state(hp_g, hp_d, hp_s):
    """Gestion audio avec logging complet"""
    print(f"[AUDIO] Commande: G={hp_g} D={hp_d} S={hp_s}")
    try:
        if hp_s:  # Mode stéréo
            print("  Activation STEREO")
            UC_MUTE_L.value(0)
            UC_MUTE_R.value(0)
        else:
            print(f"  Gauche: {'ON' if hp_g else 'OFF'}")
            print(f"  Droite: {'ON' if hp_d else 'OFF'}")
            UC_MUTE_L.value(0 if hp_g else 1)
            UC_MUTE_R.value(0 if hp_d else 1)
        
        print(f"[AUDIO] État final: L={UC_MUTE_L.value()} R={UC_MUTE_R.value()}\n")
    except Exception as e:
        print(f"[ERREUR AUDIO] {e}\n")

def bt_irq(event, data):
    """Gestionnaire BLE avec logging étendu"""
    if event == 1:  # Connecté
        _, _, _ = data
        print("\n=== BLE CONNECTÉ ===\n")
        log_system_info()
        
    elif event == 2:  # Déconnecté
        _, _, _ = data
        print("\n=== BLE DÉCONNECTÉ ===\n")
        start_advertising()
        
    elif event == 3:  # Données reçues
        _, value_handle = data
        if value_handle == char_handle:
            received = ble.gatts_read(value_handle)
            if received:
                cmd = received[0]
                print(f"\n=== COMMANDE REÇUE ===")
                print(f"Trame brute: {bytes(received).hex()}")
                print(f"Commande décodée: {cmd}")
                
                if 0 <= cmd <= 43:  # Modification pour accepter les valeurs 0-43
                    print(f"Type: Commande VCR")
                    set_mux(cmd)
                elif cmd in range(90, 96):
                    print(f"Type: Commande audio")
                    handle_audio_command(cmd)
                else:
                    print(f"[ERREUR] Commande inconnue: {cmd}")

def handle_audio_command(cmd):
    """Gestion centralisée des commandes audio"""
    commands = {
        90: (True, False, False, "HPG ON"),
        91: (False, False, False, "HPG OFF"),
        92: (False, True, False, "HPD ON"), 
        93: (False, False, False, "HPD OFF"),
        94: (False, False, True, "HPS ON"),
        95: (False, False, False, "HPS OFF")
    }
    
    if cmd in commands:
        state = commands[cmd]
        print(f"  Action: {state[3]}")
        update_audio_state(*state[:3])
    else:
        print(f"[ERREUR] Commande audio inconnue: {cmd}")

def start_advertising():
    """Lance l'annonce BLE avec vérification"""
    try:
        name = "RaspPi_MUX44"
        ble.gap_advertise(100_000, adv_data=create_ad_payload(name))
        print(f"[BLE] Diffusion activée: {name}")
    except Exception as e:
        print(f"[ERREUR BLE] Échec advertising: {e}")

def create_ad_payload(name=None):
    """Crée le payload d'annonce BLE"""
    payload = bytearray()
    payload += struct.pack("BB", 0x02, 0x01)  # Flags
    payload += struct.pack("B", 0x06)         # Type général
    if name:
        payload += struct.pack("B", len(name) + 1)
        payload += struct.pack("B", 0x09)     # Nom complet
        payload += name.encode()
    return payload

# Initialisation du service BLE
try:
    service = (SERVICE_UUID, ((CHAR_UUID, bluetooth.FLAG_READ | bluetooth.FLAG_WRITE),))
    services = (service,)
    ((char_handle,),) = ble.gatts_register_services(services)
    ble.irq(bt_irq)
    print("[BLE] Service initialisé")
except Exception as e:
    print(f"[ERREUR BLE] Init service: {e}")

# Démarrage
print("\n=== INITIALISATION ===")
[pin.value(0) for pin in MUX_PINS]  # Reset MUX
UC_MUTE_L.value(1)  # Audio OFF
UC_MUTE_R.value(1)
start_advertising()
log_system_info()

# Boucle principale
print("\n=== SYSTÈME PRÊT ===\n")
try:
    while True:
        time.sleep(1)
except Exception as e:
    print(f"[ERREUR] {e}")
finally:
    ble.active(False)
    print("Arrêt propre du BLE")