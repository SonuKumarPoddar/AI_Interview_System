import speech_recognition as sr

recognizer = sr.Recognizer()

with sr.AudioFile("recording.wav") as source:
    audio = recognizer.record(source)

try:
    text = recognizer.recognize_google(audio, language="en-IN")
    print("\nTranscribed text:")
    print(text)

except sr.UnknownValueError:
    print("Speech could not be understood.")

except sr.RequestError as e:
    print("Speech recognition service error:", e)