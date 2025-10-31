import os

# Liste des fichiers à lire
fichiers = [
    r"E:\Mon Drive\241212-Projet_industriel\06-Prog_Tablette\app\build.gradle.kts",
    r"E:\Mon Drive\241212-Projet_industriel\06-Prog_Tablette\app\src\main\AndroidManifest.xml",
    r"E:\Mon Drive\241212-Projet_industriel\06-Prog_Tablette\app\src\main\res\layout\activity_main.xml",
    r"E:\Mon Drive\241212-Projet_industriel\06-Prog_Tablette\app\src\main\res\values\colors.xml",
    r"E:\Mon Drive\241212-Projet_industriel\06-Prog_Tablette\app\src\main\res\values\strings.xml",
    r"E:\Mon Drive\241212-Projet_industriel\06-Prog_Tablette\app\src\main\res\values\themes.xml",
    r"E:\Mon Drive\241212-Projet_industriel\06-Prog_Tablette\app\src\main\java\com\example\mux44voies\MainActivity.kt"
    r"E:\Mon Drive\241212-Projet_industriel\06-Prog_Tablette\gradle\libs.versions.toml",
    r"E:\Mon Drive\241212-Projet_industriel\06-Prog_Tablette\app\src\main\java\com\example\mux44voies\BluetoothHandler.kt",
    r"E:\Mon Drive\241212-Projet_industriel\06 - Prog_rasp\SERV_LED_BLE_fonctionne_sans_bug.py",
    r"E:\Mon Drive\241212-Projet_industriel\06-Prog_Tablette\Prompt_transmis.txt",
]

# Dossier courant du script
repertoire_script = os.path.dirname(os.path.abspath(__file__))

# Fichier de sortie dans le même dossier que le script
output_path = os.path.join(repertoire_script, "extraction_fichiers.txt")

with open(output_path, "w", encoding="utf-8") as output_file:
    for fichier in fichiers:
        if os.path.exists(fichier):
            output_file.write(os.path.basename(fichier) + "\n")
            with open(fichier, "r", encoding="utf-8") as f:
                contenu = f.read()
                output_file.write(contenu)
            output_file.write("\n")
        else:
            output_file.write(f"[Fichier introuvable] {fichier}\n")

print("Extraction terminée. Fichier généré à :", output_path)
