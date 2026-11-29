HireLens voice interview upgrade

Copy app.py into your existing project folder (make a backup first).
Copy the entire hirelens_camera_component folder into that same project folder.
Keep your existing database.py, ai_engine.py, and report_generator.py.

Run:
.\venv312\Scripts\python.exe -m streamlit run app.py

Candidate flow:
1. Enter Job ID/name/email and consent.
2. Click Continue.
3. In camera component, click Enable Camera & Microphone.
4. Click Start Interview / Recording.
5. Questions are spoken using browser speech synthesis.
6. Click Record Spoken Answer; browser speech recognition transcribes it.
7. Review/edit transcription and submit for AI evaluation.
8. After final answer, Stop Recording & Finish in component. Report generation runs and candidate can download report.

Browser speech recognition availability varies. Chrome/Edge recommended. Permission must be granted.
Recording files are saved locally in the recordings folder when the component transfers the video.
