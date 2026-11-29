import streamlit as st
from faster_whisper import WhisperModel
import tempfile
import os

st.set_page_config(page_title="HireLens Voice Test")

st.title("HireLens - Voice Interview Test")

question = "Tell me about yourself and your technical skills."

st.subheader("AI Interviewer")
st.write(question)

audio = st.audio_input("Record your answer")

if audio:
    st.audio(audio)

    if st.button("Convert Answer to Text"):
        with st.spinner("Transcribing your answer..."):

            audio_bytes = audio.getvalue()

            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as temp:
                temp.write(audio_bytes)
                audio_path = temp.name

            try:
                model = WhisperModel(
                    "base",
                    device="cpu",
                    compute_type="int8"
                )

                segments, info = model.transcribe(audio_path)

                transcript = " ".join(
                    segment.text for segment in segments
                )

                st.success("Transcription Complete")
                st.subheader("Your Answer")
                st.write(transcript)

            finally:
                if os.path.exists(audio_path):
                    os.remove(audio_path)