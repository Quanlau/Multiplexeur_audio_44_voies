#include <Wire.h>

void setup() {
    Serial.begin(9600);
    Wire.begin();
    Serial.println("Scan I2C...");
}

void loop() {
    for (byte i = 0; i < 127; i++) {
        Wire.beginTransmission(i);
        if (Wire.endTransmission() == 0) {
            Serial.print("I2C trouvé à 0x");
            Serial.println(i, HEX);
        }
    }
    delay(1000);
}