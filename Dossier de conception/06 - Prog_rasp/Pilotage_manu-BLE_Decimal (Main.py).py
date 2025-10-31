# Code d'essais voie 2 son a fond en stéréo : 12 104 374 654
# Off 105
# Importations nécessaires
from machine import Pin, I2C, ADC
import time
import bluetooth
import struct
import sys
import uasyncio # Bibliothèque pour la programmation asynchrone
from micropython import const # Pour les constantes IRQ

# --- Configuration Matérielle ---
i2c = I2C(0, sda=Pin(0), scl=Pin(1), freq=100000)
gpio_magneto = [Pin(pin, Pin.OUT) for pin in [4, 3, 2, 5, 6, 7]]
gpio_mute_L = Pin(8, Pin.OUT)
gpio_mute_R = Pin(9, Pin.OUT)
gpio_standby = Pin(10, Pin.OUT)
adc_L = ADC(26)
adc_R = ADC(27)

# Constantes MCP4451
MCP4451_ADDR = 0x2C
WIPER_0 = 0x00
WIPER_1 = 0x01

# Variable de debug
debug = True

# --- Configuration BLE ---
SERVICE_UUID = bluetooth.UUID("6E400001-B5A3-F393-E0A9-E50E24DCCA9E") # UUID de service type UART
CHAR_UUID_RX = bluetooth.UUID("6E400002-B5A3-F393-E0A9-E50E24DCCA9E") # Recevoir Commandes (Write)
CHAR_UUID_TX = bluetooth.UUID("6E400003-B5A3-F393-E0A9-E50E24DCCA9E") # Transmettre Vumètre (Read, Notify)

ble = bluetooth.BLE()
ble.active(True)

# Handles pour les caractéristiques
rx_handle = None
tx_handle = None

# Variables globales pour l'état BLE
ble_connected = False
conn_handle = None

# Constantes pour les IRQ BLE (pour la lisibilité)
_IRQ_CENTRAL_CONNECT = const(1)
_IRQ_CENTRAL_DISCONNECT = const(2)
_IRQ_GATTS_WRITE = const(3)
_IRQ_GATTS_READ_REQUEST = const(4) # Non utilisé ici mais existe
_IRQ_SCAN_RESULT = const(5)
_IRQ_SCAN_DONE = const(6)
_IRQ_PERIPHERAL_CONNECT = const(7)
_IRQ_PERIPHERAL_DISCONNECT = const(8)
# ... autres IRQs si nécessaires

# --- Fonctions Matérielles ---

def initialisation_systeme():
    """Initialise tous les composants au démarrage"""
    if debug: print("Début initialisation système")
    valeur_magneto_mute = 0x2C
    set_magneto(valeur_magneto_mute)
    if debug: print(f"Magnétoscope initialisé en mute (valeur: 0x{valeur_magneto_mute:02X})")
    # Initialiser les potards à une valeur sûre (volume 0)
    set_potentiometre(WIPER_0, 0)
    set_potentiometre(WIPER_1, 0)
    if debug: print("Potentiomètres initialisés à 0")
    gpio_mute_L.value(0)
    gpio_mute_R.value(0)
    gpio_standby.value(0)
    if debug: print("Amplis désactivés (mute et standby à 0)")
    if debug: print("Initialisation terminée\n")

def set_potentiometre(wiper, valeur):
    """Écrit une valeur (0-254) dans le potentiomètre numérique"""
    register_address = 0 # Initialiser au cas où
    try:
        valeur = max(0, min(254, valeur))
        # L'adresse mémoire = {Wiper Addr[1:0]}{TCON Addr[1:0]}{Command[3:0]}
        # Pour écrire une valeur (00) -> Command = 0000
        # Wiper 0 (00) -> Addr = 0000 0000 = 0x00
        # Wiper 1 (01) -> Addr = 0001 0000 = 0x10
        register_address = wiper << 4 # 0x00 pour Wiper 0, 0x10 pour Wiper 1
        i2c.writeto_mem(MCP4451_ADDR, register_address, bytes([valeur]))
        if debug: print(f"Potentiomètre wiper {wiper} (Registre 0x{register_address:02X}) réglé à {valeur}")
    except Exception as e:
        print(f"Erreur I2C set_potentiometre (Addr: 0x{MCP4451_ADDR:02X}, Reg: 0x{register_address:02X}, Val: {valeur}): {e}")

def set_magneto(valeur_hex):
    """Convertit une valeur hexadécimale en sorties GPIO"""
    try:
        valeur_hex &= 0x3F # Assure que la valeur est sur 6 bits
        for i in range(6):
            bit = (valeur_hex >> i) & 1
            gpio_magneto[i].value(bit)
        if debug: print(f"Valeur magnétoscope réglée: 0x{valeur_hex:02X} (binaire: {valeur_hex:06b})")
    except Exception as e:
        print(f"Erreur GPIO set_magneto: {e}")

# DOIT être async car utilise await uasyncio.sleep_ms
async def commande_audio(commande):
    """Gère les commandes audio avec anti-pop (maintenant asynchrone)"""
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

def lire_niveau_sonore():
    """Lit les niveaux sonores des deux voies (ADC 16 bits)"""
    niveau_L, niveau_R = 0, 0 # Initialiser en cas d'erreur
    try:
        niveau_L = adc_L.read_u16()
        niveau_R = adc_R.read_u16()
        return niveau_L, niveau_R
    except Exception as e:
        print(f"Erreur lecture ADC: {e}")
        return 0, 0 # Retourner 0 en cas d'erreur

def decoder_magneto(valeur_decimale):
    """Convertit une valeur décimale en valeur hexa pour le magnétoscope (Inchangé)"""
    # Plages de mute (0x2C)
    if (0 <= valeur_decimale <= 10) or (17 <= valeur_decimale <= 20) or \
       (27 <= valeur_decimale <= 30) or (37 <= valeur_decimale <= 40) or \
       (47 <= valeur_decimale <= 50) or (57 <= valeur_decimale <= 60) or \
       (67 <= valeur_decimale <= 70) or (75 <= valeur_decimale <= 80) or \
       (85 <= valeur_decimale <= 99):
        return 0x2C  # Mute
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

# DOIT être async car appelle await commande_audio
async def traiter_commande(cmd_decimale_recu):
    """Traite la commande décimale reçue (depuis BLE ou Console)"""
    try:
        if debug: print(f"--- Commande reçue: {cmd_decimale_recu} ---")

        if 0 <= cmd_decimale_recu <= 99:       # 0-99: Choix magnétoscope
            valeur_hex = decoder_magneto(cmd_decimale_recu)
            set_magneto(valeur_hex)
        elif 100 <= cmd_decimale_recu <= 105:  # 100-105: Commandes audio
            await commande_audio(cmd_decimale_recu) # Utiliser await ici
        elif 120 <= cmd_decimale_recu <= 374:  # 120-374: Volume HPG (0-254) -> Pot 0
            valeur_pot = cmd_decimale_recu - 120
            set_potentiometre(WIPER_0, valeur_pot)
        elif cmd_decimale_recu == 375:         # 375: Mute HPG forcé
            set_potentiometre(WIPER_0, 254) # Max atténuation (ou 0 selon logique désirée)
            if debug: print("Mute HPG forcé (valeur 254)")
        elif 400 <= cmd_decimale_recu <= 654:  # 400-654: Volume HPD (0-254) -> Pot 1
            valeur_pot = cmd_decimale_recu - 400
            set_potentiometre(WIPER_1, valeur_pot)
        elif cmd_decimale_recu == 655:         # 655: Mute HPD forcé
            set_potentiometre(WIPER_1, 254) # Max atténuation (ou 0 selon logique désirée)
            if debug: print("Mute HPD forcé (valeur 254)")
        # Ajouter ici la commande 656 pour lire et renvoyer les niveaux ADC si besoin via TX ?
        else:
            print(f"Commande non reconnue: {cmd_decimale_recu}")

    except Exception as e:
        print(f"Erreur traitement commande {cmd_decimale_recu}: {e}")


# --- Fonctions BLE ---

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
    while True: # Boucle pour réessayer si l'advertising échoue
        if not ble_connected: # N'advertise que si non connecté
            try:
                # Interval 100ms, connectable=True
                ble.gap_advertise(100_000, adv_data=payload, connectable=True)
                if debug: print(f"Advertising comme '{name}'...")
                # Attendre passivement une connexion (gérée par bt_irq)
                # On sort de la boucle interne de retry, mais on reste dans la boucle while externe
                # pour pouvoir relancer l'advertising après une déconnexion.
                # Une simple pause ici pour éviter de spammer le CPU si gap_advertise revient immédiatement.
                await uasyncio.sleep_ms(2000) # Attend 2s avant de revérifier l'état

            except Exception as e:
                print(f"Erreur Advertising: {e}, réessai dans 5s")
                await uasyncio.sleep_ms(5000)
        else:
            # Si connecté, on arrête explicitement l'advertising (optionnel mais propre)
            try:
                ble.gap_advertise(None)
            except Exception as e:
                 # Peut échouer si déjà arrêté, pas grave
                 pass
            # Attend un moment avant de revérifier l'état de connexion
            await uasyncio.sleep_ms(2000)


# NE PAS mettre 'async' devant 'def bt_irq'
def bt_irq(event, data):
    """Gestionnaire d'interruptions BLE (NON asynchrone)"""
    global ble_connected, conn_handle, rx_handle, tx_handle # Assurer que global est utilisé si on modifie

    conn_handle_local = data[0] # Handle de la connexion concernée

    if event == _IRQ_CENTRAL_CONNECT: # Connexion depuis un central (téléphone, etc.)
        conn_handle = conn_handle_local # Stocker le handle de connexion globalement
        ble_connected = True
        # Optionnel: Arrêter l'advertising une fois connecté économise un peu d'énergie
        # try:
        #    ble.gap_advertise(None)
        # except Exception as e:
        #    print(f"Warn: Echec arrêt advertising: {e}") # Non critique
        print(f"\n=== BLE CONNECTED (Handle: {conn_handle}) ===")

    elif event == _IRQ_CENTRAL_DISCONNECT: # Déconnexion du central
        print(f"\n=== BLE DISCONNECTED (Handle: {conn_handle_local}) ===")
        ble_connected = False
        conn_handle = None
        # Important: L'advertising sera redémarré par la tâche start_advertising()
        # Pas besoin de le faire ici directement dans l'IRQ

    elif event == _IRQ_GATTS_WRITE: # Écriture sur une caractéristique par le central
        written_handle = data[1]
        if written_handle == rx_handle: # Vérifie si c'est bien sur NOTRE caractéristique RX
            received_bytes = ble.gatts_read(rx_handle) # Lire la donnée écrite
            try:
                cmd_str = received_bytes.decode('utf-8').strip()
                cmd_decimale = int(cmd_str)
                if debug: print(f"[BLE RX] Reçu: '{cmd_str}' -> {cmd_decimale}")

                # --- CORRECTION MAJEURE ---
                # Ne pas faire 'await' ici. Planifier la tâche.
                uasyncio.create_task(traiter_commande(cmd_decimale))
                # La commande sera traitée par la boucle d'événements uasyncio

            except ValueError:
                print(f"[BLE RX ERR] Donnée invalide reçue: {received_bytes}")
            except Exception as e:
                print(f"[BLE RX ERR] Erreur traitement IRQ: {e}")

    # Ajouter d'autres événements si nécessaire (ex: _IRQ_GATTS_READ_REQUEST pour TX)

# --- Tâches Asynchrones ---

async def handle_console_input():
    """Gère les commandes entrées depuis la console série (REPL/USB)"""
    print("\nInterface Console Active. Entrez une commande (0-655) ou 'q' pour quitter.")
    sreader = uasyncio.StreamReader(sys.stdin)
    while True:
        try:
            print("> ", end='')
            res = await sreader.readline()
            if not res: # Connexion série fermée?
                await uasyncio.sleep_ms(100)
                continue

            entree = res.decode('utf-8').strip()
            if not entree: # Ignorer ligne vide
                continue

            if debug: print(f"[CONSOLE RX] Reçu: '{entree}'")

            if entree.lower() == 'q':
                print("Arrêt demandé via console (désactivation interface console).")
                break # Sortir de la boucle while de handle_console_input

            try:
                cmd = int(entree)
                # Valider la plage (0-655 pour inclure Mute HPD)
                if 0 <= cmd <= 655:
                     # OK pour 'await' ici car handle_console_input est une coroutine
                    await traiter_commande(cmd)
                else:
                    print(f"Erreur: La valeur '{cmd}' doit être entre 0 et 655.")
            except ValueError:
                print(f"Erreur: '{entree}' n'est pas un nombre valide.")

        except Exception as e:
            print(f"Erreur lecture console: {e}")
            await uasyncio.sleep_ms(1000) # Pause en cas d'erreur

    print("Interface Console désactivée.")

async def send_vumeter_data():
    """Tâche périodique pour envoyer les niveaux ADC via BLE Notify"""
    global ble, tx_handle, conn_handle, ble_connected
    interval_ms = 100 # Envoyer toutes les 100ms (10 Hz)

    while True:
        if ble_connected and tx_handle is not None and conn_handle is not None:
            try:
                niveau_L_u16, niveau_R_u16 = lire_niveau_sonore()

                # Mise à l'échelle simple 16 bits -> 8 bits (0-65535 -> 0-255)
                # Vous pouvez ajuster cette mise à l'échelle (ex: logarithmique)
                vu_L_u8 = niveau_L_u16 // 257 # 65535 / 255 = 257
                vu_R_u8 = niveau_R_u16 // 257

                # Format: 2 octets (Gauche, Droite)
                payload = struct.pack('<BB', vu_L_u8, vu_R_u8) # Little-endian bytes

                # Écrire la nouvelle valeur localement AVANT de notifier
                ble.gatts_write(tx_handle, payload)
                # Envoyer la notification au client connecté
                ble.gatts_notify(conn_handle, tx_handle)

                #if debug: print(f"[VUMETER TX] L:{vu_L_u8} R:{vu_R_u8} (Raw: L={niveau_L_u16}, R={niveau_R_u16})")

            except OSError as e:
                # Gérer spécifiquement les erreurs BLE potentielles (ex: déconnexion pendant l'envoi)
                if e.args[0] == 104: # ECONNRESET - Probablement déconnecté
                     print("[VUMETER TX ERR] Connexion perdue pendant l'envoi.")
                     # ble_connected sera mis à False par l'IRQ de déconnexion
                else:
                     print(f"[VUMETER TX ERR] OSError: {e}")
                # Forcer une pause plus longue après une erreur d'envoi
                await uasyncio.sleep_ms(500)
            except Exception as e:
                print(f"[VUMETER TX ERR] Erreur: {e}")
                # Forcer une pause plus longue après une erreur générale
                await uasyncio.sleep_ms(500)

        # Attendre l'intervalle souhaité avant la prochaine lecture/envoi
        # S'assurer qu'on attend même si non connecté pour ne pas surcharger le CPU
        await uasyncio.sleep_ms(interval_ms)


# --- Programme Principal Asynchrone ---
async def main():
    global ble, rx_handle, tx_handle # Déclarer global pour modification

    # 1. Initialisation Matérielle
    initialisation_systeme()

    # 2. Configuration et Enregistrement Service BLE
    print("Configuration Service BLE...")
    try:
        # RX: Client écrit vers Pico (Write)
        # TX: Pico écrit, Client lit/notifie (Read, Notify)
        uart_service = (
            SERVICE_UUID,
            (
                (CHAR_UUID_TX, bluetooth.FLAG_READ | bluetooth.FLAG_NOTIFY), # Pour envoyer Vumètre
                (CHAR_UUID_RX, bluetooth.FLAG_WRITE | bluetooth.FLAG_WRITE_NO_RESPONSE), # Pour recevoir Commandes
            ),
        )
        services = (uart_service,)

        # Enregistrer les services et obtenir les handles (dans l'ordre défini)
        # ((tx_handle_tuple, rx_handle_tuple),) = ble.gatts_register_services(services) # Si TX est avant RX
        # Attention: L'ordre des handles retournés dépend de l'ordre dans la définition du service
        handles = ble.gatts_register_services(services)
        print(f"DEBUG: Structure retournée par gatts_register_services: {handles}") # Optionnel mais utile
        tx_handle = handles[0][0] # Handle de la première caractéristique (TX)
        rx_handle = handles[0][1] # Handle de la deuxième caractéristique (RX)
        #bug tx_handle = handles[0][0][0] 
        #bug rx_handle = handles[0][1][0] 

        print(f"Service BLE enregistré. TX Handle: {tx_handle}, RX Handle: {rx_handle}")

        # Définir le gestionnaire d'interruptions BLE
        ble.irq(bt_irq)

    except Exception as e:
        print(f"Erreur initialisation BLE: {e}")
        # On pourrait choisir de redémarrer le Pico ou d'arrêter ici
        return # Arrêter si BLE ne s'initialise pas

    # 3. Démarrer les tâches asynchrones en parallèle
    print("Démarrage des tâches asynchrones...")
    # Tâche pour gérer l'advertising (et le redémarrer si besoin)
    uasyncio.create_task(start_advertising())
    # Tâche pour écouter les commandes sur la console série
    uasyncio.create_task(handle_console_input())
    # Tâche pour envoyer périodiquement les données du vumètre
    uasyncio.create_task(send_vumeter_data())

    # 4. Boucle principale (peut être quasi vide car tout est géré par les tâches)
    print("Système Prêt. En attente de commandes (BLE ou Console)...")
    loop_count = 0
    while True:
        # La boucle principale peut faire des tâches de fond très légères si nécessaire,
        # mais l'essentiel est géré par les tâches uasyncio.
        # Juste une pause pour céder le contrôle.
        await uasyncio.sleep_ms(2000) # Pause longue, les tâches tournent en fond
        # Exemple: Afficher un message de statut toutes les 30 secondes
        # if loop_count % 15 == 0:
        #    print(f"[STATUS] Toujours actif. Connecté: {ble_connected}")
        # loop_count += 1


# --- Point d'Entrée ---
if __name__ == "__main__":
    try:
        uasyncio.run(main())
    except KeyboardInterrupt:
        print("Interruption Clavier")
    except Exception as e:
        print(f"Erreur fatale dans la boucle principale: {e}")
    finally:
        # Nettoyage à l'arrêt
        if ble.active():
            ble.gap_advertise(None) # Arrêter l'advertising
            ble.active(False)       # Désactiver le module BLE
        print("Programme Terminé.")