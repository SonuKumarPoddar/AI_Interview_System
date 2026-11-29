import os
import streamlit as st
from audiorecorder import audiorecorder
from pydub import AudioSegment

AudioSegment.converter = r"C:\ffmpeg\bin\ffmpeg.exe"
AudioSegment.ffprobe = r"C:\ffmpeg\bin\ffprobe.exe"

os.environ["PATH"] = r"C:\ffmpeg\bin" + os.pathsep + os.environ["PATH"]

st.title("HireLens - Audio Recorder Test")

audio = audiorecorder(
    "🎤 Start Recording",
    "⏹️ Stop Recording"
)

if len(audio) > 0:
    st.success("Recording completed!")

    audio_file = audio.export(format="wav")

    audio_file.seek(0)
    st.audio(audio_file.read(), format="audio/wav")

    audio_file.seek(0)

    with open("recording.wav", "wb") as f:
        f.write(audio_file.read())

    st.success("Audio saved successfully!")