int pin;

void setup() {
  // Configurer les broches D0 à D5 comme sorties
  for (pin = 0; pin <= 5; pin++) {
    pinMode(pin, OUTPUT);
  }
}

void loop() {
  for (int num_magneto = 0x00; num_magneto <= 0x2C; num_magneto++) {
    sel_magneto(num_magneto);
    delay(1200);
  }
}

void sel_magneto(int magneto_a_selectionner) {
  for (pin = 0; pin <= 5; pin++) {
    // Écrire chaque bit sur les broches D0 à D5
    digitalWrite(pin, (magneto_a_selectionner >> pin) & 0x01);
  }
}