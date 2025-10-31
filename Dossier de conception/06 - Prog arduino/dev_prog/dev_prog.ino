#include <SoftwareSerial.h> //debug
#include <Wire.h>

// Définir les broches pour SoftwareSerial //debug
#define RX_PIN A2  // Réception sur A4 //debug
#define TX_PIN A3  // Transmission sur A5 //debug

// Configuration des pins
int pin;

// Initialiser le port série logiciel //debug
SoftwareSerial mySerial(RX_PIN, TX_PIN); //debug

void setup() {
  // Configurer les broches D2 à D7 comme sorties
  for (int i = 2; i <= 7; i++) {
    pinMode(i, OUTPUT);
    digitalWrite(i, LOW);
  }
  sel_magneto(0x2F);  // Sélection initiale sur Mute (voie 45)

  // Initialiser SoftwareSerial à 9600 bauds + port série matériel pour debug
  mySerial.begin(9600); //debug
  Serial.begin(9600);  //debug
  Serial.println("Entrez numero de magneto :"); //debug //mySerial
}

void loop() {
  // Vérifier si des données sont reçues sur le port série logiciel
  if (Serial.available() == 2) {			// debug : des que 2 caractères entrée et validé //mySerial
    int num_magneto = Serial.parseInt();  // Lecture d'un entier, c'est cette variable num_magneto qui est à modifier par le bluetooth//mySerial
    Serial.print("Numero du magneto en decimal : "); //debug
    Serial.println(num_magneto); //debug
	if (num_magneto == 0 || num_magneto > 45) { //les valeur autres que les 44 magneto seront redirigée en mute prog a mettre dans la tablette
		num_magneto = 45; //prog a mettre dans la tablette
	}
	num_magneto = num_magneto -1 ; // les magneto sont numéroté de 1 à 44, les voies de commencent avec l'@ 00h donc décalage de 1 //prog a mettre dans la tablette
    sel_magneto(num_magneto);
  }
}

void sel_magneto(int magneto_a_selectionner) {
  for (pin = 2; pin <= 7; pin++) {
    // Écrire chaque bit sur les broches D2 à D7
    digitalWrite(pin, (magneto_a_selectionner >> (pin - 2)) & 0x01);
  }
}