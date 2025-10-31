import machine
from machine import ADC
from time import sleep_us

# ADC sur GP26
audio_pin = ADC(26)

# BLE non inclus ici (à intégrer dans boucle avec write si besoin)
SAMPLE_WINDOW = 64  # Réduit pour minimiser le délai (~64 échantillons)
DELAY_US = 250      # 0.25ms entre échantillons = ~250µs
AMP_MAX = 30000     # Ajusté à ton environnement pour bien remplir 0-255

def read_audio_level():
    """Mesure rapide de l'amplitude pic-à-pic sur quelques échantillons"""
    max_val = 0
    min_val = 65535

    for _ in range(SAMPLE_WINDOW):
        sample = audio_pin.read_u16()
        if sample > max_val:
            max_val = sample
        if sample < min_val:
            min_val = sample
        sleep_us(DELAY_US)

    amplitude = max_val - min_val
    return min(255, max(0, amplitude * 255 // AMP_MAX))  # conversion directe en uint8

def main_loop():
    while True:
        audio_level = read_audio_level()
        # Transmet directement 1 octet ici via BLE
        # Exemple (pseudo code) : ble.send(bytes([audio_level]))
        # Pour l’instant, juste affichage debug :
        print(audio_level)
        # Pas de delay ici si tu veux max perf, sinon ajoute un sleep_us(500) pour ~1kHz

main_loop()
