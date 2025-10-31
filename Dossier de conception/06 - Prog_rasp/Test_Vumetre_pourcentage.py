import machine
import utime
import math
from machine import Pin, ADC
from time import sleep

# Configuration des entrées analogiques
audio_pinL = ADC(26)  # Canal gauche sur GP26
audio_pinR = ADC(27)  # Canal droit sur GP27

# Paramètres du vumètre
SAMPLE_WINDOW = 254  # Nombre d'échantillons pour calculer le niveau
UPDATE_INTERVAL = 0.01  # Intervalle de mise à jour en secondes

def map_value(value, in_min, in_max, out_min, out_max):
    """Convertit une valeur d'une plage à une autre"""
    return (value - in_min) * (out_max - out_min) / (in_max - in_min) + out_min

def get_audio_levels():
    """Mesure le niveau audio pour les deux canaux"""
    max_valL = max_valR = 0
    min_valL = min_valR = 65535  # Valeur maximale pour ADC 16-bit
    
    # Collecte des échantillons
    for i in range(SAMPLE_WINDOW):
        sampleL = audio_pinL.read_u16()
        sampleR = audio_pinR.read_u16()
        
        # Canal gauche
        if sampleL > max_valL:
            max_valL = sampleL
        if sampleL < min_valL:
            min_valL = sampleL
            
        # Canal droit
        if sampleR > max_valR:
            max_valR = sampleR
        if sampleR < min_valR:
            min_valR = sampleR
    
    # Calcul des amplitudes pic à pic
    amplitudeL = max_valL - min_valL
    amplitudeR = max_valR - min_valR
    
    # Conversion en pourcentage (0-100)
    # Ajustez les valeurs 500 et 10000 selon vos besoins
    levelL = map_value(amplitudeL, 500, 10000, 0, 100)
    levelR = map_value(amplitudeR, 500, 10000, 0, 100)
    
    levelL = max(0, min(100, levelL))  # Limiter entre 0 et 100
    levelR = max(0, min(100, levelR))  # Limiter entre 0 et 100
    
    return int(levelL), int(levelR)

def display_levels(levelL, levelR):
    """Affiche les pourcentages des deux canaux"""
    print(f"L{levelL} R{levelR}")

def main():
    try:
        while True:
            levelL, levelR = get_audio_levels()
            display_levels(levelL, levelR)
            sleep(UPDATE_INTERVAL)

if __name__ == "__main__":
    main()