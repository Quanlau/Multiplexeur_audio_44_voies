from machine import Pin

# Mapping personnalisé des broches (Bit 0 à Bit 5)
# Index = numéro de bit, Valeur = broche GPIO correspondante

bit_to_pin_map = [4, 3, 2, 5, 6, 7]

pins = [Pin(pin_num, Pin.OUT) for pin_num in bit_to_pin_map]

def write_binary_to_pins(value):
    for i in range(6):  # bits de 0 à 5
        bit = (value >> i) & 1
        pins[i].value(bit)

def to_binary_string(value):
    b = bin(value)[2:]
    return "0" * (6 - len(b)) + b

while True:
    hex_str = input("Entrer une valeur hexadécimale entre 00 et 3F (ex: 1A) : ").strip()
    try:
        value = int(hex_str, 16)
        if 0x00 <= value <= 0x3F:
            write_binary_to_pins(value)
            print("Valeur binaire :", to_binary_string(value), "envoyée sur GP4 → GP7 (selon mapping)")
        else:
            print("Erreur : la valeur doit être entre 00 et 3F.")
    except ValueError:
        print("Erreur : entrée non valide. Utilise un format hexadécimal, ex : 1A.")
