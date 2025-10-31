
# Multiplexeur Audio Industriel 44 Voies Stéréo (HW/SW)

Voici la conception et la réalisation en totale autonomie d'un système de multiplexage audio 44 voies (88 signaux) pour un client industriel.

Le projet couvre l'intégralité du cycle de vie, du cahier des charges au prototype fonctionnel.
Cela inclus :
 - la conception matérielle (PCB 4 couches) sous eagle
 - le firmware embarqué
 - l'application de contrôle Android

![Multiplexeur Audio Industriel 44 Voies Stéréo](https://github.com/Quanlau/Multiplexeur_audio_44_voies/blob/main/Dossier%20de%20conception/21%20-%20Photos/IMG_20250609_165806.jpg)

## Contexte Industriel
Ce projet n'est pas qu'un simple exercice académique. Il répond au besoin concret de la société Devotis-Forever, spécialisée dans la numérisation audiovisuelle.

### Problématique Client
L'entreprise exploite un "mur" de 44 magnétoscopes pour la numérisation de masse. La présence du son sur la bande était contrôlé en post numérisation ce qui parfois nécessitait une nouvelle numérisation de la bande.
Afin d'améliorer la production, il était nécessaire de pouvoir contrôler la présence du signal audio en temps réel sur n'importe quelle magnétoscope et ainsi interrompre une numérisation défaillante.

### Solution
Un rack 19" centralise les 44 voies stéréos, qui sont pilotées par tablette. La carte permet de router n'importe laquelle des 44 sources stéréo vers une sortie audio amplifiée, contrôlé en balance, niveau sonore, mute, et vu-mètre.
![44 entrées stéréos vers 1 sortie](https://github.com/Quanlau/Multiplexeur_audio_44_voies/blob/main/Dossier%20de%20conception/21%20-%20Photos/IMG_20250609_172112.jpg)
## Développement de toutes les étapes d'ingénierie
J'ai mené seul, en autonomie complète (sans tutorat) ce projet en plus de 800 heures qui incluent des phases d'acquisition de connaissances nécessaires, tout en assumant l'intégralité des responsabilités:

 - Gestion de Projet : Recueil du besoin client, rédaction du Cahier des Charges (CdC) et planification (Gantt).
 - Conception Matérielle (Hardware) ![Diagramme](https://github.com/Quanlau/Multiplexeur_audio_44_voies/blob/main/Dossier%20de%20conception/03%20-%20Diagrammes%20fonctionnels/FS2.jpg)
	- Architecture système (double étage de multiplexage).
![Logique de sélection des voies](https://github.com/Quanlau/Multiplexeur_audio_44_voies/blob/main/Dossier%20de%20conception/03%20-%20Diagrammes%20fonctionnels/logiquemux.jpg)
	- Schémas électroniques sous Eagle et routage d'un PCB 4 couches complexe, avec séparation des plans de masse (GNDA/GNDI) et d'alimentation pour garantir l'intégrité du signal audio.
	 ![Schema](https://github.com/Quanlau/Multiplexeur_audio_44_voies/blob/main/Dossier%20de%20conception/Schema.png)
	- Simulation de circuits (LTspice) pour les filtres et protections.
	- Simulation de la logique de sélection
 - Développement Logiciel (Software) :
	 - Firmware pour le microcontrôleur Raspberry Pi Pico 2W, gérant la logique de commutation, le bus I²C et la communication BLE.
	 - Application de contrôle Android (développée sous android studio avec Kotlin/XML) pour le pilotage à distance via Bluetooth. 
	 
	 
![Interface graphique](https://github.com/Quanlau/Multiplexeur_audio_44_voies/blob/main/Dossier%20de%20conception/IG.jpg)
 - Prototypage et Validation :
	 - Validation de la logique de sélection sur banc de test (SimulIDE , breadboards ).
 - Tests physiques avec :
	 - Appareilages de mesures classique (GBF, oscilloscope, etc...)
	 - Conception d'outils de test spécifiques
	 - Assemblage manuel des prototypes, incluant la pose et le brasage des composants CMS. 
	 ![PCB](https://github.com/Quanlau/Multiplexeur_audio_44_voies/blob/main/Dossier%20de%20conception/PCB.jpg)


## Technique
### Composants Hardware 
 - Microcontrôleur	Raspberry Pi Pico 2W
 - Mux analogiques (74HC4051)
 - Décodeur (74HCT138)
 - Level Shifters (74HCT125)
 - Amplis (TDA7297)
 - Potentiomètre numérique (MCP4451)

### Ingénierie Hardware
 - Eagle (Schéma & PCB)
 
![CAO](https://github.com/Quanlau/Multiplexeur_audio_44_voies/blob/main/Dossier%20de%20conception/CAO.jpg)
 - LTspice (Simulation)
 - SimulIDE

### Software (Embarqué)
 - Firmware : 
	 - prototypage Arduino (language C)
	 - développement sous environnement Thonny(Python)
 - Software Applicatif : 
	 - Android Studio
	 - Kotlin
	 - XML
	
![Android Sutdio](https://github.com/Quanlau/Multiplexeur_audio_44_voies/blob/main/Dossier%20de%20conception/Android_studio.jpg)
	
### Protocoles de Communication
 - Bluetooth (BLE)
 - I²C

### Test & Validation
 - Oscilloscope
 - Générateurs de fonctions (GBF)![ Test & Validation](https://github.com/Quanlau/Multiplexeur_audio_44_voies/blob/main/Dossier%20de%20conception/21%20-%20Photos/IMG_20250123_152533.jpg)

## Défis Techniques et Solutions
Ce projet a nécessité une analyse méticuleuse pour surmonter des défis techniques ce qui démontre ma capacité à résoudre des problèmes complexes.

### Défi : Garantir la qualité du signal audio (88 canaux)
**Problème** : Éviter la distorsion du signal audio alternatif (centré sur 0V) lors du passage dans les multiplexeurs 74HC4051 alimentés en 0-5V.
 **Analyse** : Des tests ont montré que sans alimentation négative (VEE), les signaux dépassant ~0.7V étaient écrêtés, provoquant une distorsion majeure.
 **Solution** : Implémentation d'une alimentation symétrique (+5V / -5V) en intégrant un régulateur inverseur (LM2776). L'étude détaillée de ce phénomène a validé ce choix de conception critique.

### Défi : Gérer la diaphonie et le bruit sur un PCB dense
**Problème** : Faire cohabiter 88 pistes de signaux analogiques sensibles avec des bus de contrôle numériques (GPIO, I²C) et des alimentations (dont un élévateur de tension bruyant ) sur un même PCB.
**Solution** : Conception d'un PCB 4 couches. Utilisation de couches internes dédiées aux plans d'alimentation (VCC, 3V3) et séparation stricte des plans de masse (GNDA pour l'analogique, GNDI pour le numérique) pour blinder les signaux et éviter les boucles de masse.

### Défi : Incompatibilité des niveaux logiques
**Problème** : Le Raspberry Pi Pico (3.3V) ne pouvait pas piloter de manière fiable les entrées de sélection des multiplexeurs 74HC4051, qui attendaient un niveau haut de 3.15V minimum (avec VCC=4.5V).
**Solution** : Identification du problème lors de l'étude de compatibilité. Ajout de level shifters (buffers non-inverseurs 74HCT125) pour translater le signal 3.3V du Pico en un signal 5V propre, garantissant la fiabilité de la commutation.

## Le prototype est aujourd'hui 100% fonctionnel, validé sur banc de test et en production chez le client.
