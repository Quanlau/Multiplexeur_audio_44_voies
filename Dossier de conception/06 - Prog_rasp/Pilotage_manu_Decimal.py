from machine import Pin, I2C, ADC
import time

# Configuration des GPIO
# GPIO0 et GPIO1 pour I2C
i2c = I2C(0, sda=Pin(0), scl=Pin(1), freq=100000)

# GPIO pour le choix magnétoscope (LSB to MSB: GPIO4,3,2,5,6,7)
gpio_magneto = [Pin(pin, Pin.OUT) for pin in [4, 3, 2, 5, 6, 7]]

# GPIO pour commandes audio (GP8, GP9, GP10)
gpio_mute_L = Pin(8, Pin.OUT)   # Mute gauche
gpio_mute_R = Pin(9, Pin.OUT)   # Mute droite
gpio_standby = Pin(10, Pin.OUT) # Standby

# GPIO pour CAN (GPIO26 et GPIO27)
adc_L = ADC(26)  # Niveau sonore gauche
adc_R = ADC(27)  # Niveau sonore droite

# Constantes pour MCP4451
MCP4451_ADDR = 0x2C
WIPER_0 = 0x00  # HPG (voie gauche)
WIPER_1 = 0x01  # HPD (voie droite)

# Variables de debug
debug = True

def initialisation_systeme():
    """Initialise tous les composants au démarrage"""
    if debug: print("Début initialisation système")
    
    # Mise à zéro des GPIO de sélection magnétoscope
    valeur_magneto_mute = 0x2C
    set_magneto(valeur_magneto_mute)
    if debug: print(f"Magnétoscope initialisé en mute (valeur: 0x{valeur_magneto_mute:02X})")
    
    # Mise à zéro des potentiomètres numériques
    set_potentiometre(WIPER_0, 0)
    set_potentiometre(WIPER_1, 0)
    if debug: print("Potentiomètres initialisés à 0")
    
    # Désactivation des amplis
    gpio_mute_L.value(0)
    gpio_mute_R.value(0)
    gpio_standby.value(0)
    if debug: print("Amplis désactivés (mute et standby à 0)")
    
    if debug: print("Initialisation terminée\n")

def set_potentiometre(wiper, valeur):
    """Écrit une valeur (0-254) dans le potentiomètre numérique"""
    try:
        # Limitation de la valeur
        valeur = max(0, min(254, valeur))
        i2c.writeto(MCP4451_ADDR, bytes([(wiper << 4) | 0x00, valeur]))
        if debug: print(f"Potentiomètre wiper {wiper} réglé à {valeur}")
    except Exception as e:
        print(f"Erreur I2C: {e}")

def set_magneto(valeur_hex):
    """Convertit une valeur hexadécimale en sorties GPIO"""
    try:
        # Assure que la valeur est sur 6 bits
        valeur_hex = valeur_hex & 0x3F
        for i in range(6):
            bit = (valeur_hex >> i) & 1
            gpio_magneto[i].value(bit)
        if debug: print(f"Valeur magnétoscope: 0x{valeur_hex:02X} (binaire: {valeur_hex:06b})")
    except Exception as e:
        print(f"Erreur GPIO magnétoscope: {e}")

def commande_audio(commande):
    """Gère les commandes audio avec anti-pop"""
    try:
        if commande == 100:  # HPG_ON
            gpio_standby.value(1)
            time.sleep_ms(100)
            gpio_mute_L.value(1)
            if debug: print("Commande HPG_ON exécutée")
            
        elif commande == 101:  # HPG_OFF
            gpio_mute_L.value(0)
            time.sleep_ms(100)
            gpio_standby.value(0)
            if debug: print("Commande HPG_OFF exécutée")
            
        elif commande == 102:  # HPD_ON
            gpio_standby.value(1)
            time.sleep_ms(100)
            gpio_mute_R.value(1)
            if debug: print("Commande HPD_ON exécutée")
            
        elif commande == 103:  # HPD_OFF
            gpio_mute_R.value(0)
            time.sleep_ms(100)
            gpio_standby.value(0)
            if debug: print("Commande HPD_OFF exécutée")
            
        elif commande == 104:  # HPS_ON
            gpio_standby.value(1)
            time.sleep_ms(100)
            gpio_mute_L.value(1)
            gpio_mute_R.value(1)
            if debug: print("Commande HPS_ON exécutée")
            
        elif commande == 105:  # HPS_OFF
            gpio_mute_L.value(0)
            gpio_mute_R.value(0)
            time.sleep_ms(100)
            gpio_standby.value(0)
            if debug: print("Commande HPS_OFF exécutée")
            
    except Exception as e:
        print(f"Erreur commande audio: {e}")

def lire_niveau_sonore():
    """Lit les niveaux sonores des deux voies"""
    niveau_L = adc_L.read_u16()
    niveau_R = adc_R.read_u16()
    if debug: print(f"Niveaux sonores - Gauche: {niveau_L}, Droite: {niveau_R}")
    return niveau_L, niveau_R

def traiter_commande(cmd_decimale_recu):
    """Traite la commande décimale reçue"""
    try:
        if debug: print(f"Commande reçue: {cmd_decimale_recu}")
        
        # 0-99: Choix magnétoscope
        if 0 <= cmd_decimale_recu <= 99:
            valeur_hex = decoder_magneto(cmd_decimale_recu)
            set_magneto(valeur_hex)
            
        # 100-105: Commandes audio
        elif 100 <= cmd_decimale_recu <= 105:
            commande_audio(cmd_decimale_recu)
            
        # 120-375: Volume HPG
        elif 120 <= cmd_decimale_recu <= 375:
            valeur_pot = cmd_decimale_recu - 120
            set_potentiometre(WIPER_0, valeur_pot)
            
        # 375-399: Mute HPG forcé
        elif 375 <= cmd_decimale_recu <= 399:
            set_potentiometre(WIPER_0, 254)
            
        # 400-654: Volume HPD
        elif 400 <= cmd_decimale_recu <= 654:
            valeur_pot = cmd_decimale_recu - 400
            set_potentiometre(WIPER_1, valeur_pot)
            
        # 655-699: Mute HPD forcé
        elif 655 <= cmd_decimale_recu <= 699:
            set_potentiometre(WIPER_1, 254)
            
        else:
            print("Commande non reconnue")
            
    except Exception as e:
        print(f"Erreur traitement commande: {e}")

def decoder_magneto(valeur_decimale):
    """Convertit une valeur décimale en valeur hexa pour le magnétoscope"""
    # Plages de mute (0x2C)
    if (0 <= valeur_decimale <= 10) or (17 <= valeur_decimale <= 20) or \
       (27 <= valeur_decimale <= 30) or (37 <= valeur_decimale <= 40) or \
       (47 <= valeur_decimale <= 50) or (57 <= valeur_decimale <= 60) or \
       (67 <= valeur_decimale <= 70) or (75 <= valeur_decimale <= 80) or \
       (85 <= valeur_decimale <= 99):
        return 0x2C  # Mute
        
    # Plages actives des magnétoscopes
    elif 11 <= valeur_decimale <= 16:  # Magneto 1-6
        return valeur_decimale - 11
        
    elif 21 <= valeur_decimale <= 26:  # Magneto 7-12
        return 0x06 + (valeur_decimale - 21)
        
    elif 31 <= valeur_decimale <= 36:  # Magneto 13-18
        return 0x0C + (valeur_decimale - 31)
        
    elif 41 <= valeur_decimale <= 46:  # Magneto 19-24
        return 0x12 + (valeur_decimale - 41)
        
    elif 51 <= valeur_decimale <= 56:  # Magneto 25-30
        return 0x18 + (valeur_decimale - 51)
        
    elif 61 <= valeur_decimale <= 66:  # Magneto 31-36
        return 0x1E + (valeur_decimale - 61)
        
    elif 71 <= valeur_decimale <= 74:  # Magneto 37-40
        return 0x24 + (valeur_decimale - 71)
        
    elif 81 <= valeur_decimale <= 84:  # Magneto 41-44
        return 0x28 + (valeur_decimale - 81)
        
    else:  # Cas par défaut (normalement déjà couvert par les plages ci-dessus)
        return 0x2C  # Mute

def interface_utilisateur():
    """Simule l'interface utilisateur (sera remplacée par BLE plus tard)"""
    print("\nSystème prêt. Entrez une valeur décimale (0-699) ou 'q' pour quitter")
    while True:
        entree = input("\n> ").strip()
        if entree.lower() == 'q':
            print("Arrêt du programme")
            break
        try:
            cmd = int(entree)
            if 0 <= cmd <= 699:
                traiter_commande(cmd)
            else:
                print("Erreur: valeur doit être entre 0 et 699")
        except ValueError:
            print("Erreur: entrez un nombre valide")

# Programme principal
if __name__ == "__main__":
    initialisation_systeme()
    interface_utilisateur() 