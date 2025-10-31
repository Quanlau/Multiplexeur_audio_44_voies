from gtts import gTTS
from pydub import AudioSegment

# Génération des fichiers de 1 à 100
for i in range(1, 101):
    texte = str(i)  # Texte à convertir
    tts = gTTS(text=texte, lang='fr')  # Générer un fichier MP3 temporaire
    mp3_filename = f"nombre_{i}.mp3"
    wav_filename = f"nombre_{i}.wav"

    # Sauvegarder le fichier MP3
    tts.save(mp3_filename)

    # Convertir MP3 en WAV avec pydub
    sound = AudioSegment.from_mp3(mp3_filename)
    sound.export(wav_filename, format="wav")
    print(f"Fichier {wav_filename} généré.")

print("Tous les fichiers WAV sont générés avec succès.")