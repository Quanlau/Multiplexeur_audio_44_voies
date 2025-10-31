from machine import Pin, I2C
import time

# Définition des constantes
MCP4451_ADDR = 0x2C  # Adresse I2C du MCP4451 (A0 et A1 à GND)
WIPER_0 = 0x00       # Adresse du Wiper 0 Voie Gauche
WIPER_1 = 0x01       # Adresse du Wiper 1 Voie Droite
WIPER_2 = 0x06       # Adresse du Wiper 2 Non Utilisé
WIPER_3 = 0x07       # Adresse du Wiper 3 Non utilisé

# Configuration I2C0: GP0 (SDA) et GP1 (SCL)
i2c = I2C(0, sda=Pin(0), scl=Pin(1), freq=100000)

# Position initiale du potentiomètre (0 à 255)
wiper_value = 0

# Fonction pour définir la position du potentiomètre
def ecrire_valeur_pot(wiper, value):
    i2c.writeto(MCP4451_ADDR, bytes([(wiper << 4) | 0x00, value]))

# Boucle principale
def main():
    global wiper_value
    
    # Variable pour contrôler le mode de fonctionnement
    mode_affichage_moniteur = True
    
    print("Programme MCP4451 démarré")
    
    try:
        while True:
            if mode_affichage_moniteur:       
                ecrire_valeur_pot(WIPER_0, wiper_value)  # Régler la valeur du potentiomètre
                # Décommentez si vous voulez régler d'autres potentiomètres
                # ecrire_valeur_pot(WIPER_1, wiper_value)
                # ecrire_valeur_pot(WIPER_2, wiper_value)
                # ecrire_valeur_pot(WIPER_3, wiper_value)
                
                print(f"Wiper: {wiper_value}")
               
                wiper_value += 2  # Augmenter la résistance
                if wiper_value > 255:
                    wiper_value = 0  # Remettre à zéro après 255
                
                time.sleep_ms(50)  # Attendre 50 ms
    except Exception as e:
        print(f"Erreur: {e}")
          
# Exécuter le programme principal
if __name__ == "__main__":
    main()