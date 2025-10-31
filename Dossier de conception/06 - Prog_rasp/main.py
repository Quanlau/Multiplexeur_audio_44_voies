# Code d'essais voie 2 : 12
# son a fond : 104
# en stéréo : 374 654
# Off 105

# Importations nécessaires
from machine import Pin, I2C, ADC
import time
import bluetooth
import struct
import sys
import uasyncio # Bibliothèque pour la programmation asynchrone
from micropython import const # Pour les constantes IRQ

# --- Configuration Matérielle -------------------------------------------------------
gpio_magneto = [Pin(pin, Pin.OUT) for pin in [4, 3, 2, 5, 6, 7]]
gpio_mute_L = Pin(8, Pin.OUT)
gpio_mute_R = Pin(9, Pin.OUT)
gpio_standby = Pin(10, Pin.OUT)

# Constantes MCP4451 -----------------------------------------------------------------
i2c = I2C(0, sda=Pin(0), scl=Pin(1), freq=100000) # --- Configuration Matérielle
MCP4451_ADDR = 0x2C
WIPER_0 = 0x00
WIPER_1 = 0x01

# Paramètres vumètre -----------------------------------------------------------------
adc_L = ADC(26) # --- Configuration Matérielle
adc_R = ADC(27)
SAMPLE_WINDOW = 254  # Nombre d'échantillons pour calculer le niveau

# Variable de debug ------------------------------------------------------------------
debug = True

# --- Configuration BLE --------------------------------------------------------------
SERVICE_UUID = bluetooth.UUID("6E400001-B5A3-F393-E0A9-E50E24DCCA9E") # UUID de service type UART
CHAR_UUID_RX = bluetooth.UUID("6E400002-B5A3-F393-E0A9-E50E24DCCA9E") # Recevoir Commandes (Write)
CHAR_UUID_TX = bluetooth.UUID("6E400003-B5A3-F393-E0A9-E50E24DCCA9E") # Transmettre Vumètre (Read, Notify)
ble = bluetooth.BLE()
ble.active(True)

ble_connected = False # Variables globales pour l'état BLE
conn_handle = None
rx_handle = None # Handles pour les caractéristiques
tx_handle = None 
_IRQ_CENTRAL_CONNECT = const(1) # Constantes pour les IRQ BLE (pour la lisibilité)
_IRQ_CENTRAL_DISCONNECT = const(2)
_IRQ_GATTS_WRITE = const(3)
_IRQ_GATTS_READ_REQUEST = const(4) # Non utilisé ici mais existe
_IRQ_SCAN_RESULT = const(5)
_IRQ_SCAN_DONE = const(6)
_IRQ_PERIPHERAL_CONNECT = const(7)
_IRQ_PERIPHERAL_DISCONNECT = const(8)

# --- Fonctions Matérielles -----------------------------------------------------------------
def initialisation_systeme(): # Initialise le forcage matériel au silence (voie mute, volume, Ampli G&D)
    if debug: print("Début initialisation système")
    
    # Initialise la voie mute mulitplexeur
    valeur_magneto_mute = 0x2C # Constante entrée cablée à la masse
    set_magneto(valeur_magneto_mute) # à l'initialisation, mise à la masse pour éviter une sélection aléatoire
    if debug: print(f"Magnétoscope initialisé en mute (valeur: 0x{valeur_magneto_mute:02X})") # Affiche l'info dans la console
     
    # Initialise le volume
    set_potentiometre(WIPER_0, 0) # Initialiser les potards à volume 0
    set_potentiometre(WIPER_1, 0)
    if debug: print("Potentiomètres initialisés à 0") # Affiche l'info dans la console

    # Initialise Mute et Std_by des amplis G&D
    gpio_mute_L.value(0) # Initialiser l'ampli gauche en mute
    gpio_mute_R.value(0) # Initialiser l'ampli droit en mute
    gpio_standby.value(0) # Initialiser l'ampli G et D en Std_by (meme broche cablée)
    if debug: print("Amplis désactivés (mute et standby à 0)") # Affiche l'info dans la console
    
    if debug: print("Initialisation terminée\n") # Affiche l'info dans la console

def set_volume_silencieusement(wiper, valeur_cible, voie_active):
    """Passe temporairement la voie en mute, applique le volume, puis revient à la voie d'origine"""
    try:
        voie_mute = 0x2C  # Entrée reliée à la masse
        set_magneto(voie_mute)  # Coupe temporairement le son
        utime.sleep_ms(10)      # Stabilisation de la commutation
        set_potentiometre(wiper, valeur_cible)  # Appliquer la transition douce
        utime.sleep_ms(5)
        set_magneto(voie_active)  # Rétablir la voie initiale
        if debug:
            print(f"Volume modifié en silence pour wiper {wiper}, retour voie 0x{voie_active:02X}")
    except Exception as e:
        print(f"Erreur set_volume_silencieusement(wiper={wiper}, valeur={valeur_cible}, voie=0x{voie_active:02X}): {e}")


def set_magneto(valeur_hex): # Convertit une valeur hexadécimale en sorties GPIO pour commander les mux
    try:
        valeur_hex &= 0x3F # Assure que la valeur est sur 6 bits
        for i in range(6):
            bit = (valeur_hex >> i) & 1
            gpio_magneto[i].value(bit)
        if debug: print(f"Valeur magnétoscope réglée: 0x{valeur_hex:02X} (binaire: {valeur_hex:06b})") # Affiche l'info dans la console
    except Exception as e:
        print(f"Erreur GPIO set_magneto: {e}")

async def commande_audio(commande): # Gère les commandes audio avec anti-pop"
    try:
        if commande == 100: # HPG_ON
            gpio_standby.value(1)
            await uasyncio.sleep_ms(100) # Non bloquant
            gpio_mute_L.value(1)
            if debug: print("Commande HPG_ON exécutée")
        elif commande == 101: # HPG_OFF
            gpio_mute_L.value(0)
            await uasyncio.sleep_ms(100)
            if gpio_mute_R.value() == 0: # Vérifie si l'autre canal est aussi OFF
                gpio_standby.value(0)
            if debug: print("Commande HPG_OFF exécutée")
        elif commande == 102: # HPD_ON
            gpio_standby.value(1)
            await uasyncio.sleep_ms(100)
            gpio_mute_R.value(1)
            if debug: print("Commande HPD_ON exécutée")
        elif commande == 103: # HPD_OFF
            gpio_mute_R.value(0)
            await uasyncio.sleep_ms(100)
            if gpio_mute_L.value() == 0: # Vérifie si l'autre canal est aussi OFF
                gpio_standby.value(0)
            if debug: print("Commande HPD_OFF exécutée")
        elif commande == 104: # HPS_ON (les deux ON)
            gpio_standby.value(1)
            await uasyncio.sleep_ms(100)
            gpio_mute_L.value(1)
            gpio_mute_R.value(1)
            if debug: print("Commande HPS_ON exécutée")
        elif commande == 105: # HPS_OFF (les deux OFF)
            gpio_mute_L.value(0)
            gpio_mute_R.value(0)
            await uasyncio.sleep_ms(100)
            gpio_standby.value(0)
            if debug: print("Commande HPS_OFF exécutée")
    except Exception as e:
        print(f"Erreur commande_audio({commande}): {e}")

def lire_niveau_sonore(): #Lit les niveaux sonores avec calcul d'amplitude pic à pic pour les vumètres
    max_valL = max_valR = 0
    min_valL = min_valR = 65535  # Valeur maximale pour ADC 16-bit
    for i in range(SAMPLE_WINDOW): # Collecte des échantillons on réduit la fenetre à 256 valeurs
        sampleL = adc_L.read_u16()
        sampleR = adc_R.read_u16()
        if sampleL > max_valL: # Canal gauche
            max_valL = sampleL
        if sampleL < min_valL:
            min_valL = sampleL
        if sampleR > max_valR: # Canal droit
            max_valR = sampleR
        if sampleR < min_valR:
            min_valR = sampleR
    amplitudeL = max_valL - min_valL # Calcul des amplitudes pic à pic
    amplitudeR = max_valR - min_valR
    def map_value(value, in_min, in_max, out_min, out_max): # Conversion en pourcentage (0-100)
        return (value - in_min) * (out_max - out_min) / (in_max - in_min) + out_min
    levelL = map_value(amplitudeL, 500, 10000, 0, 100)
    levelR = map_value(amplitudeR, 500, 10000, 0, 100)
    levelL = max(0, min(100, levelL))  # Limiter entre 0 et 100
    levelR = max(0, min(100, levelR))
    vu_L_u8 = int(levelL * 2.55) # Conversion en 8 bits (0-255) pour la compatibilité avec l'application
    vu_R_u8 = int(levelR * 2.55)
    return vu_L_u8, vu_R_u8

async def send_vumeter_data(): #Tâche périodique asynchrone pour envoyer les niveaux ADC via BLE Notify
    global ble, tx_handle, conn_handle, ble_connected
    interval_ms = 100
    """
    On vient lire l'état des niveaux ADC qui sont envoyé toutes les 100ms (10 Hz)
    Le temps d'échantillonnage du pico est de 2 μs par échantillon
    Ainsi, on vient prélever 1 échantillon tous les 50 000 que l'ADC est capable de fournir.
    Ce choix s'explique par le fait qu'il est inutile de saturer la liaison par des échantillons qui ne seront pas visible
    """
    while True:
        if ble_connected and tx_handle is not None and conn_handle is not None:
            try:
                vu_L_u8, vu_R_u8 = lire_niveau_sonore()

                # Format: 2 octets (Gauche, Droite)
                payload = struct.pack('<BB', vu_L_u8, vu_R_u8)

                ble.gatts_write(tx_handle, payload)
                ble.gatts_notify(conn_handle, tx_handle)

                #if debug: 
                    # Afficher les niveaux en pourcentage pour le debug
                    #print(f"[VUMETER] L:{vu_L_u8/2.55:.1f}% R:{vu_R_u8/2.55:.1f}%")

            except OSError as e:
                if e.args[0] == 104:
                    print("[VUMETER TX ERR] Connexion perdue pendant l'envoi.")
                else:
                    print(f"[VUMETER TX ERR] OSError: {e}")
                await uasyncio.sleep_ms(500)
            except Exception as e:
                print(f"[VUMETER TX ERR] Erreur: {e}")
                await uasyncio.sleep_ms(500)

        await uasyncio.sleep_ms(interval_ms)

def decoder_magneto(valeur_decimale): # Convertit une valeur décimale en valeur hexa pour le magnétoscope
    
    # Plages de mute (0x2C)
    if (0 <= valeur_decimale <= 10) or (17 <= valeur_decimale <= 20) or \
       (27 <= valeur_decimale <= 30) or (37 <= valeur_decimale <= 40) or \
       (47 <= valeur_decimale <= 50) or (57 <= valeur_decimale <= 60) or \
       (67 <= valeur_decimale <= 70) or (75 <= valeur_decimale <= 80) or \
       (85 <= valeur_decimale <= 99):
        return 0x2C  # les valeurs hors magneto actifs sont renvoyées en mute
    # Plages actives des magnétoscopes
    elif 11 <= valeur_decimale <= 16: return valeur_decimale - 11         # Magneto 1-6   (0x00 - 0x05)
    elif 21 <= valeur_decimale <= 26: return 0x06 + (valeur_decimale - 21) # Magneto 7-12  (0x06 - 0x0B)
    elif 31 <= valeur_decimale <= 36: return 0x0C + (valeur_decimale - 31) # Magneto 13-18 (0x0C - 0x11)
    elif 41 <= valeur_decimale <= 46: return 0x12 + (valeur_decimale - 41) # Magneto 19-24 (0x12 - 0x17)
    elif 51 <= valeur_decimale <= 56: return 0x18 + (valeur_decimale - 51) # Magneto 25-30 (0x18 - 0x1D)
    elif 61 <= valeur_decimale <= 66: return 0x1E + (valeur_decimale - 61) # Magneto 31-36 (0x1E - 0x23)
    elif 71 <= valeur_decimale <= 74: return 0x24 + (valeur_decimale - 71) # Magneto 37-40 (0x24 - 0x27)
    elif 81 <= valeur_decimale <= 84: return 0x28 + (valeur_decimale - 81) # Magneto 41-44 (0x28 - 0x2B)
    else: return 0x2C  # Cas par défaut: Mute

async def traiter_commande(cmd_decimale_recu): #Traite la commande décimale reçue (depuis BLE ou Console)
    try:
        if debug: print(f"--- Commande reçue: {cmd_decimale_recu} ---")
        if 0 <= cmd_decimale_recu <= 99:  # 0-99: Choix magnétoscope
            valeur_hex = decoder_magneto(cmd_decimale_recu)
            set_magneto(valeur_hex)
            # Répondre à la tablette avec la valeur sélectionnée
            if conn_handle is not None and tx_handle is not None:
                try:
                    ble.gatts_write(tx_handle, f"{cmd_decimale_recu:02d}")
                    ble.gatts_notify(conn_handle, tx_handle)
                    if debug: print(f"[BLE TX] Réponse envoyée: {cmd_decimale_recu:02d}")
                except Exception as e:
                    print(f"[BLE TX ERR] Erreur envoi réponse magnétoscope: {e}")
        elif 100 <= cmd_decimale_recu <= 105:  # 100-105: Commandes audio
            await commande_audio(cmd_decimale_recu)
        elif 120 <= cmd_decimale_recu <= 374:  # 120-374: Volume HPG (0-254) -> Pot 0
            valeur_pot = cmd_decimale_recu - 120
            set_potentiometre(WIPER_0, valeur_pot)
        elif cmd_decimale_recu == 375:  # 375: Mute HPG forcé
            set_potentiometre(WIPER_0, 254)
            if debug: print("Mute HPG forcé (valeur 254)")
        elif 400 <= cmd_decimale_recu <= 654:  # 400-654: Volume HPD (0-254) -> Pot 1
            valeur_pot = cmd_decimale_recu - 400
            set_potentiometre(WIPER_1, valeur_pot)
        elif cmd_decimale_recu == 655:  # 655: Mute HPD forcé
            set_potentiometre(WIPER_1, 254)
            if debug: print("Mute HPD forcé (valeur 254)")
        else:
            print(f"Commande non reconnue: {cmd_decimale_recu}")
    except Exception as e:
        print(f"Erreur traitement commande {cmd_decimale_recu}: {e}")

# --- Fonctions BLE ------------------------------------------------------------------
def create_ad_payload(name="RaspPi_MUX44"):
    """Crée le payload pour l'advertising BLE"""
    payload = bytearray()
    # Flags Section: LE General Discoverable Mode, BR/EDR Not Supported
    payload += struct.pack("BB", 2, 0x01) + b'\x06'
    # Complete Local Name Section
    name_bytes = name.encode('utf-8')
    payload += struct.pack("B", len(name_bytes) + 1) + b'\x09' + name_bytes
    return payload

async def start_advertising():
    """Démarre l'advertising BLE de manière asynchrone"""
    global ble
    name = "RaspPi_MUX44" # Nom du device BLE
    payload = create_ad_payload(name)
    if debug: print("Démarrage Advertising...")
    while True:
        if not ble_connected:
            try:
                ble.gap_advertise(100_000, adv_data=payload, connectable=True)
                if debug: print(f"Advertising comme '{name}'...")
                await uasyncio.sleep_ms(2000)
            except Exception as e:
                print(f"Erreur Advertising: {e}, réessai dans 5s")
                await uasyncio.sleep_ms(5000)
        else:
            try:
                ble.gap_advertise(None)
            except Exception as e:
                pass
            await uasyncio.sleep_ms(2000)

def bt_irq(event, data):
    """Gestionnaire d'interruptions BLE (NON asynchrone)"""
    global ble_connected, conn_handle, rx_handle, tx_handle
    conn_handle_local = data[0]
    if event == _IRQ_CENTRAL_CONNECT:
        conn_handle = conn_handle_local
        ble_connected = True
        print(f"\n=== BLE CONNECTED (Handle: {conn_handle}) ===")
    elif event == _IRQ_CENTRAL_DISCONNECT:
        print(f"\n=== BLE DISCONNECTED (Handle: {conn_handle_local}) ===")
        ble_connected = False
        conn_handle = None
    elif event == _IRQ_GATTS_WRITE:
        written_handle = data[1]
        if written_handle == rx_handle:
            received_bytes = ble.gatts_read(rx_handle)
            try:
                cmd_str = received_bytes.decode('utf-8').strip()
                cmd_decimale = int(cmd_str)
                if debug: print(f"[BLE RX] Reçu: '{cmd_str}' -> {cmd_decimale}")
                uasyncio.create_task(traiter_commande(cmd_decimale))
            except ValueError:
                print(f"[BLE RX ERR] Donnée invalide reçue: {received_bytes}")
            except Exception as e:
                print(f"[BLE RX ERR] Erreur traitement IRQ: {e}")
# ------------------------------------------------------------------------------------

async def handle_console_input(): # --- Tâches Asynchrones ---
    """Gère les commandes entrées depuis la console série (REPL/USB)"""
    print("\nInterface Console Active. Entrez une commande (0-655) ou 'q' pour quitter.")
    sreader = uasyncio.StreamReader(sys.stdin)
    while True:
        try:
            print("> ", end='')
            res = await sreader.readline()
            if not res:
                await uasyncio.sleep_ms(100)
                continue
            entree = res.decode('utf-8').strip()
            if not entree:
                continue
            if debug: print(f"[CONSOLE RX] Reçu: '{entree}'")
            if entree.lower() == 'q':
                print("Arrêt demandé via console (désactivation interface console).")
                break
            try:
                cmd = int(entree)
                if 0 <= cmd <= 655:
                    await traiter_commande(cmd)
                else:
                    print(f"Erreur: La valeur '{cmd}' doit être entre 0 et 655.")
            except ValueError:
                print(f"Erreur: '{entree}' n'est pas un nombre valide.")

        except Exception as e:
            print(f"Erreur lecture console: {e}")
            await uasyncio.sleep_ms(1000)
    print("Interface Console désactivée.")




async def main(): # --- Programme Principal Asynchrone ---
    global ble, rx_handle, tx_handle # Initialisation Matérielle
    initialisation_systeme() # Configuration et Enregistrement Service BLE
    print("Configuration Service BLE...")
    try:
        uart_service = (
            SERVICE_UUID,
            (
                (CHAR_UUID_TX, bluetooth.FLAG_READ | bluetooth.FLAG_NOTIFY),
                (CHAR_UUID_RX, bluetooth.FLAG_WRITE | bluetooth.FLAG_WRITE_NO_RESPONSE),
            ),
        )
        services = (uart_service,)
        handles = ble.gatts_register_services(services)
        print(f"DEBUG: Structure retournée par gatts_register_services: {handles}")
        tx_handle = handles[0][0]
        rx_handle = handles[0][1]
        print(f"Service BLE enregistré. TX Handle: {tx_handle}, RX Handle: {rx_handle}")
        ble.irq(bt_irq)
    except Exception as e:
        print(f"Erreur initialisation BLE: {e}")
        return
  
    print("Démarrage des tâches asynchrones...") # Démarrer les tâches asynchrones en parallèle
    uasyncio.create_task(start_advertising())
    uasyncio.create_task(handle_console_input())
    uasyncio.create_task(send_vumeter_data())
    print("Système Prêt. En attente de commandes (BLE ou Console)...") # Boucle principale
    loop_count = 0
    while True:
        await uasyncio.sleep_ms(2000)
        if loop_count % 15 == 0:
            print(f"[STATUS] Toujours actif. Connecté: {ble_connected}")
        loop_count += 1


if __name__ == "__main__": # --- Point d'Entrée ---
    try:
        uasyncio.run(main())
    except KeyboardInterrupt:
        print("Interruption Clavier")
    except Exception as e:
        print(f"Erreur fatale dans la boucle principale: {e}")
    finally:
        if ble.active():
            ble.gap_advertise(None)
            ble.active(False)
        print("Programme Terminé.")