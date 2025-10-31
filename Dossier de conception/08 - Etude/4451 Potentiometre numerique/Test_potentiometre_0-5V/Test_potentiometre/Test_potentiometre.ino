#include <Wire.h>

#define MCP4451_ADDR 0x2C  // Adresse I2C du MCP4451 (A0 et A1 à GND)
#define WIPER_0 0x00       // Adresse du Wiper 0 (Potentiomètre 0)
#define WIPER_1 0x01       // Adresse du Wiper 0 (Potentiomètre 1)
#define WIPER_2 0x06       // Adresse du Wiper 0 (Potentiomètre 2)
#define WIPER_3 0x07       // Adresse du Wiper 0 (Potentiomètre 3)
#define A0_PIN A0          // Broche de lecture de tension

uint8_t wiperValue = 0;  // Position initiale du potentiomètre (0 à 255)

void setup() {
  Serial.begin(9600);  // Démarrer la communication série
  Wire.begin();        // Initialiser le bus I2C
}

void loop() {
  if (1)  // si 1 affichage moniteur serie augmentation automatique de la résistance
  {
    int rawValue = analogRead(A0_PIN);          // Lire la tension sur A0
    float voltage = rawValue * (5.0 / 1023.0);  // Convertir en tension (0-5V)
    Ecrire_valeur_pot(WIPER_0, wiperValue);     // Régler la valeur du potentiomètre
    //Ecrire_valeur_pot(WIPER_1, wiperValue);     // Régler la valeur du potentiomètre
    //Ecrire_valeur_pot(WIPER_2, wiperValue);     // Régler la valeur du potentiomètre
    //Ecrire_valeur_pot(WIPER_3, wiperValue);     // Régler la valeur du potentiomètre

    //Lecture_valeur_pot(WIPER_0);
    Serial.print("Wiper: ");
    Serial.println(wiperValue);
    //Serial.print(" | Tension A0: ");
    //Serial.print(voltage, 2);
    //Serial.println("V");
    wiperValue += 2;  // Augmenter la résistance (ajuster pour 255 max)
    if (wiperValue > 255) {
      wiperValue = 0;  // Remettre à zéro après 255
    }
    delay(50);  // Attendre 500 ms avant la prochaine itération
  }

  if (0)  // si 1 affichage traceur serie augmentation automatique de la résistance
  {
    int rawValue = analogRead(A0_PIN);          // Lire la tension sur A0
    float voltage = rawValue * (5.0 / 1023.0);  // Convertir en tension (0-5V)
    Ecrire_valeur_pot(WIPER_0, wiperValue);     // Régler la valeur du potentiomètre
    //Lecture_valeur_pot(WIPER_0);
    Serial.println(voltage);
    wiperValue += 2;  // Augmenter la résistance (ajuster pour 255 max)
    if (wiperValue > 255) {
      wiperValue = 0;  // Remettre à zéro après 255
    }
    delay(500);  // Attendre 500 ms avant la prochaine itération
  }

  if (0)  // si 1 affichage moniteur serie augmentation manuelle de la résistance
   {
    // Vérifier si une entrée est disponible sur le moniteur série
    if (Serial.available() > 0) {
      // Lire l'entrée sous forme de chaîne de caractères
      String input = Serial.readStringUntil('\n');  // Lire jusqu'à la fin de ligne

      // Convertir l'entrée en entier
      int inputValue = input.toInt();

      // Vérifier que la valeur est dans la plage de 0 à 255
      if (inputValue >= 0 /*&& inputValue <= 255*/) {
        wiperValue = inputValue;  // Mettre à jour la valeur du potentiomètre
        Ecrire_valeur_pot(WIPER_0, wiperValue);  // Régler la valeur du potentiomètre
        Serial.print("Valeur du potentiomètre réglée à : ");
        Serial.println(wiperValue);  // Afficher la valeur du potentiomètre
      } else {
        Serial.println("Erreur: Veuillez entrer une valeur entre 0 et 255.");
      }
    }
  }

  if (0)  // Si 1 Scan de l'adresse I²C V2
  {
    Serial.println("Scan I2C...");
    for (byte i = 1; i < 127; i++) {  // On exclut 0x00 et 0x7F (réservés)
      Wire.beginTransmission(i);
      byte error = Wire.endTransmission();
      if (error == 0) {
        Serial.print(" | I2C trouvé à 0x");
        Serial.println(i, HEX);
      } else if (error == 4) {
        Serial.print(" | Erreur inconnue à 0x");
        Serial.println(i, HEX);
      }
    }
    delay(2000);
  }
}

// Fonction pour définir la position du potentiomètre
void Ecrire_valeur_pot(uint8_t wiper, uint8_t value) {
  Wire.beginTransmission(MCP4451_ADDR);
  Wire.write((wiper << 4) | 0x00);  // Commande pour le wiper 0
  Wire.write(value);                // Valeur à définir (0 à 255)
  Wire.endTransmission();
}

/*// Fonction pour lire la position du potentiomètre
void Lecture_valeur_pot(uint8_t wiper) {
  Wire.beginTransmission(MCP4451_ADDR);
  Wire.write((wiper << 4) | 0x0C);  // Commande de lecture
  Wire.endTransmission();
  delay(10);
  Wire.requestFrom(MCP4451_ADDR, 1);
  if (Wire.available()) {
    Serial.print(" | Valeur Wiper lue : ");
    Serial.println(Wire.read());
  } else {
    Serial.print(" | Erreur : pas de réponse du MCP4451");
  }
}*/