import bluetooth
import machine
from machine import Pin, I2C
import struct
import time
from micropython import const

# Configuration des broches MUX
bit_to_pin_map = [4, 3, 2, 5, 6, 7]
MUX_PINS = [machine.Pin(pin, machine.Pin.OUT) for pin in bit_to_pin_map]

# Broches de mute audio
UC_MUTE_L = machine.Pin(8, machine.Pin.OUT)
UC_MUTE_R = machine.Pin(9, machine.Pin.OUT)

# I2C pour le MCP4451
i2c = I2C(0, sda=Pin(0), scl=Pin(1), freq=100000)

# Adresse MCP4451
MCP4451_ADDR = 0x2C
WIPER_0 = 0x00
WIPER_1 = 0x01

# UUID BLE
SERVICE_UUID = bluetooth.UUID("6E400001-B5A3-F393-E0A9-E50E24DCCA9E")
CHAR_UUID = bluetooth.UUID("6E400002-B5A3-F393-E0A9-E50E24DCCA9E")

# Variables volume / balance
volume_global = 25  # 10%
balance_ratio = 127  # centre

ble = bluetooth.BLE()
ble.active(True)

def ecrire_valeur_pot(wiper, value):
    try:
        i2c.writeto(MCP4451_ADDR, bytes([(wiper << 4) | 0x00, value]))
        print(f"[POT] Wiper {wiper} = {value}")
    except Exception as e:
        print(f"[POT ERR] {e}")

def log_system_info():
    print("\n=== SYSTEM INFO ===")
    print(f"MUX Pins: {[pin.value() for pin in MUX_PINS]}")
    print(f"Audio: L={UC_MUTE_L.value()} R={UC_MUTE_R.value()}")
    print(f"Volume: {volume_global} | Balance: {balance_ratio}")
    print("===================")

def set_mux(channel):
    print(f"\n[SET MUX] Channel {channel}")
    try:
        if not 0 <= channel <= 43:
            raise ValueError("Channel must be 0-43")
        
        # Convertir le numéro de voie en valeur binaire pour le MUX
        # (identique à votre script de test manuel)
        for bit in range(6):
            pin_value = (channel >> bit) & 1
            MUX_PINS[bit].value(pin_value)
        
        print(f"[MUX SET] Channel {channel} configured")
        log_system_info()
    except Exception as e:
        print(f"[MUX ERR] {e}")

def update_audio_state(hp_g, hp_d, hp_s):
    if hp_s:
        UC_MUTE_L.value(0)
        UC_MUTE_R.value(0)
        print("[AUDIO] Stereo ON")
    else:
        UC_MUTE_L.value(0 if hp_g else 1)
        UC_MUTE_R.value(0 if hp_d else 1)
        state = []
        if hp_g: state.append("Left ON")
        if hp_d: state.append("Right ON")
        print(f"[AUDIO] {' '.join(state)}")

def handle_audio_command(cmd):
    actions = {
        90: (True, False, False, "HPG ON"),
        91: (False, False, False, "HPG OFF"),
        92: (False, True, False, "HPD ON"),
        93: (False, False, False, "HPD OFF"),
        94: (False, False, True, "HPS ON"),
        95: (False, False, False, "HPS OFF")
    }
    if cmd in actions:
        state = actions[cmd]
        update_audio_state(*state[:3])
        print(f"[AUDIO CMD] {state[3]}")
    else:
        print(f"[AUDIO ERR] Unknown cmd: {cmd}")

def appliquer_volume_et_balance():
    ratio_g = 255 - balance_ratio
    ratio_d = balance_ratio
    
    vol_g = int(volume_global * ratio_g / 255)
    vol_d = int(volume_global * ratio_d / 255)
    
    ecrire_valeur_pot(WIPER_0, vol_g)
    ecrire_valeur_pot(WIPER_1, vol_d)
    print(f"[VOLUME] L:{vol_g} R:{vol_d}")

def bt_irq(event, data):
    global volume_global, balance_ratio
    
    if event == 1:  # Connect
        print("\n=== BLE CONNECTED ===")
        log_system_info()
    elif event == 2:  # Disconnect
        print("\n=== BLE DISCONNECTED ===")
        start_advertising()
    elif event == 3:  # Data received
        _, value_handle = data
        if value_handle == char_handle:
            received = ble.gatts_read(value_handle)
            if received:
                cmd = received[0]
                print(f"\n[CMD RECEIVED] {cmd}")
                
                if 0 <= cmd <= 43:
                    print(f"[MAGNETO] Selecting channel {cmd}")
                    set_mux(cmd)
                elif 90 <= cmd <= 95:
                    print(f"[AUDIO] Audio command {cmd}")
                    handle_audio_command(cmd)
                elif 100 <= cmd <= 155:
                    volume_global = cmd - 100
                    print(f"[VOLUME] Set to {volume_global}")
                    appliquer_volume_et_balance()
                elif 200 <= cmd <= 255:
                    balance_ratio = cmd - 200 + 127
                    print(f"[BALANCE] Set to {balance_ratio}")
                    appliquer_volume_et_balance()
                else:
                    print(f"[CMD ERR] Unknown command: {cmd}")

def create_ad_payload(name="RaspPi_MUX44"):
    payload = bytearray()
    payload += struct.pack("BB", 0x02, 0x01) + b'\x06'
    payload += struct.pack("B", len(name) + 1)
    payload += b'\x09' + name.encode()
    return payload

def start_advertising():
    try:
        name = "RaspPi_MUX44"
        ble.gap_advertise(100_000, adv_data=create_ad_payload(name))
        print(f"\n=== ADVERTISING: {name} ===")
    except Exception as e:
        print(f"[ADV ERR] {e}")

# BLE Service Initialization
try:
    service = (SERVICE_UUID, ((CHAR_UUID, bluetooth.FLAG_READ | bluetooth.FLAG_WRITE),))
    services = (service,)
    ((char_handle,),) = ble.gatts_register_services(services)
    ble.irq(bt_irq)
    print("\n=== BLE SERVICE READY ===")
except Exception as e:
    print(f"[SERVICE ERR] {e}")

# System Startup
print("\n=== SYSTEM STARTING ===")
[p.value(0) for p in MUX_PINS]  # Reset all MUX pins
UC_MUTE_L.value(1)  # Mute left
UC_MUTE_R.value(1)  # Mute right
start_advertising()
print("=== SYSTEM READY ===")

# Main loop
try:
    while True:
        time.sleep(1)
except Exception as e:
    print(f"[MAIN ERR] {e}")
finally:
    ble.active(False)
    print("\n=== SYSTEM STOPPED ===")