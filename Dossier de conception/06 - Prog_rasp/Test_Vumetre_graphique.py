import machine
import utime
import math
from machine import Pin, ADC
from time import sleep

# Configuration des entrées analogiques sur la broche GP26
audio_pinL = ADC(26)  # GP26 correspond à ADC0
audio_pinR = ADC(27)  # GP27 correspond à ADC0

# Paramètres du vumètre
BAR_LENGTH = 70  # Longueur maximale du vumètre
SAMPLE_WINDOW = 254  # Nombre d'échantillons pour calculer le niveau
UPDATE_INTERVAL = 0.01  # Intervalle de mise à jour du vumètre en secondes

def map_value(value, in_min, in_max, out_min, out_max):
    """Convertit une valeur d'une plage à une autre"""
    return (value - in_min) * (out_max - out_min) / (in_max - in_min) + out_min

def get_audio_level():
    """Mesure le niveau audio sur plusieurs échantillons"""
    max_val = 0
    min_val = 65535  # Valeur maximale pour ADC 16-bit
    
    # Collecte des échantillons
    for i in range(SAMPLE_WINDOW):
        sample = audio_pinL.read_u16()
        if sample > max_val:
            max_val = sample
        if sample < min_val:
            min_val = sample
        #sleep(0.001)  # Petit délai entre les échantillons
    
    # Calcul de l'amplitude pic à pic
    amplitude = max_val - min_val
    
    # Conversion en niveau pour le vumètre (0-BAR_LENGTH)
    # Note: Ajustez les valeurs 500 et 10000 selon vos besoins et votre capteur
    level = map_value(amplitude, 500, 10000, 0, BAR_LENGTH)
    level = max(0, min(BAR_LENGTH, level))  # Limiter entre 0 et BAR_LENGTH
    
    return int(level)

def display_vumeter(level):
    """Affiche un vumètre textuel dans la console"""
    bar = "█" * level
    empty = "░" * (BAR_LENGTH - level)
    percentage = int(level / BAR_LENGTH * 100)
    
    print(f"Niveau: [{bar}{empty}] {percentage}% ({level}/{BAR_LENGTH})")

def main():
    print("Vumètre Audio - Raspberry Pi Pico W")
    print("Entrée analogique sur GP26")
    print("Appuyez sur Ctrl+C pour quitter")
    print("-" * 60)
    
    try:
        while True:
            level = get_audio_level()
            display_vumeter(level)
            sleep(UPDATE_INTERVAL)
    except KeyboardInterrupt:
        print("\nProgramme arrêté")

if __name__ == "__main__":
    main()