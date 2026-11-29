import time
import json
import io
import os
from datetime import datetime
import streamlit as st
import speech_recognition as sr
import uuid

from interview_ai import (
    generate_first_question,
    generate_interview_question,
    generate_response,
)

# ---------------- EXTERNAL CAMERA SERVER ----------------
CAMERA_SERVER_URL = "http://127.0.0.1:5050"

def get_recording_path():
    session_id = st.session_state.get("camera_session_id")
    if not session_id:
        return None
    folder = os.path.join(os.path.dirname(__file__), "recordings")
    path = os.path.join(folder, f"interview_{session_id}.webm")
    return path if os.path.exists(path) else None

# ---------------- TEXT TO SPEECH ----------------
def speak_question(text, question_number, interview_instance):
    safe_text = json.dumps(text)
    speech_id = json.dumps(f"{interview_instance}_{question_number}")
    components.html(f"""
        <script>
        const text = {safe_text};
        const speechId = {speech_id};
        if (!window.parent.__hirelensSpokenQuestions) {{
            window.parent.__hirelensSpokenQuestions = new Set();
        }}
        const spokenSet = window.parent.__hirelensSpokenQuestions;
        if (!spokenSet.has(speechId)) {{
            spokenSet.add(speechId);
            const synth = window.parent.speechSynthesis;
            synth.cancel();
            const utterance = new window.parent.SpeechSynthesisUtterance(text);
            utterance.lang = "en-IN"; utterance.rate = 0.95;
            utterance.pitch = 1; utterance.volume = 1;
            synth.speak(utterance);
        }}
        </script>
    """, height=0)

# ---------------- TRANSCRIPTION ----------------
def transcribe_audio(audio_upload):
    recognizer = sr.Recognizer()
    try:
        audio_upload.seek(0)
        audio_bytes = io.BytesIO(audio_upload.read())
        with sr.AudioFile(audio_bytes) as source:
            audio_data = recognizer.record(source)
        return recognizer.recognize_google(audio_data, language="en-IN")
    except sr.UnknownValueError:
        return "Speech could not be understood."
    except sr.RequestError as e:
        return f"Speech recognition error: {e}"
    except Exception as e:
        return f"Error processing audio: {e}"

# ---------------- CHECK EXTERNAL VIDEO ----------------
def check_external_recording():
    path = get_recording_path()
    if path:
        st.session_state.video_path = path
        st.session_state.video_saved = True
        return path
    return None

# ---------------- AI REPORT ----------------
WEIGHTS = {
    "Confidence & Presentation": 15,
    "Professional Etiquette": 10,
    "Basic Knowledge": 15,
    "Job-specific Knowledge": 40,
    "Communication Skills": 20,
}

def generate_interview_report():
    answers = st.session_state.interview_answers
    jd = st.session_state.job_description
    role = st.session_state.job_title
    transcript = "\n\n".join(
        f"Q{i}: {item['question']}\nAnswer: {item['answer']}"
        for i, item in enumerate(answers, 1)
    )
    prompt = f"""
Act as a fair, evidence-based job interview evaluator. Evaluate this candidate for the role: {role}.
Job description: {jd}
Interview transcript:
{transcript}

Evaluate five categories on a scale of 0 to 100:
- Confidence & Presentation (15% weight): use transcript evidence only for clarity/structure; do not claim to infer psychological confidence.
- Professional Etiquette (10% weight): respectfulness, professional wording and turn-taking evidence in transcript. Do not infer visual traits.
- Basic Knowledge (15% weight): foundational knowledge relevant to the role.
- Job-specific Knowledge (40% weight): technical/domain relevance, correctness, depth, problem solving.
- Communication Skills (20% weight): clarity, organization, relevance, understandable explanations.

Return ONLY valid JSON with this schema:
{{
 "category_scores": {{
  "Confidence & Presentation": 0,
  "Professional Etiquette": 0,
  "Basic Knowledge": 0,
  "Job-specific Knowledge": 0,
  "Communication Skills": 0
 }},
 "strengths": ["..."],
 "improvement_areas": ["..."],
 "question_feedback": [{{"question":"...", "score":0, "feedback":"...", "improvement":"..."}}],
 "summary": "...",
 "role_compatibility": "...",
 "recommendation": "Strong Match / Potential Match / Needs Improvement",
 "learning_topics": ["..."]
}}
All scores must be integers from 0 to 100. Be fair to fresher/entry-level candidates. Do not fabricate evidence.
"""
    with st.spinner("🤖 AI is evaluating the interview and generating the report..."):
        raw = generate_response(prompt)
    try:
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.split("\n", 1)[1]
            cleaned = cleaned.rsplit("```", 1)[0]
        report = json.loads(cleaned)
    except Exception:
        report = {
            "category_scores": {k: 0 for k in WEIGHTS},
            "strengths": [],
            "improvement_areas": ["The AI response could not be parsed. Please retry report generation."],
            "question_feedback": [],
            "summary": raw if isinstance(raw, str) else "Report generation failed.",
            "role_compatibility": "Unavailable",
            "recommendation": "Needs Improvement",
            "learning_topics": [],
        }
    scores = report.get("category_scores", {})
    weighted = sum(
        (max(0, min(100, float(scores.get(category, 0)))) * weight / 100)
        for category, weight in WEIGHTS.items()
    )
    report["overall_score"] = round(weighted)
    report["weights"] = WEIGHTS
    st.session_state.final_report = report
    # Save report as JSON file
    folder = os.path.join(os.path.dirname(__file__), "reports")
    os.makedirs(folder, exist_ok=True)
    report_path = os.path.join(folder, f"hirelens_report_{st.session_state.interview_instance}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump({
            "role": role,
            "job_description": jd,
            "answers": answers,
            "report": report,
            "camera_session_id": st.session_state.get("camera_session_id"),
            "video_path": st.session_state.get("video_path")
        }, f, indent=2, ensure_ascii=False)
    st.session_state.report_path = report_path
    return report

# ---------------- SUBMIT ANSWER ----------------
def submit_answer():
    question_number = st.session_state.question_number
    answer_key = f"answer_text_{question_number}"
    answer = st.session_state.get(answer_key, "")
    if not answer.strip() or st.session_state.get("submitted", False):
        st.session_state.timer_active = False
        return

    st.session_state.submitted = True
    st.session_state.interview_answers.append({
        "question": st.session_state.current_question,
        "answer": answer.strip(),
    })
    st.session_state.timer_active = False
    st.session_state.transcription_ready = False

    if question_number >= st.session_state.total_questions:
        st.session_state.interview_started = False
        st.session_state.interview_finished = True
        generate_interview_report()
        return

    next_number = question_number + 1
    previous_answers = "\n".join(
        f"Question: {item['question']}\nAnswer: {item['answer']}"
        for item in st.session_state.interview_answers
    )
    with st.spinner("🤖 AI is preparing your next question..."):
        next_question = generate_interview_question(
            job_title=st.session_state.job_title,
            job_description=st.session_state.job_description,
            previous_answers=previous_answers,
            question_number=next_number,
            total_questions=st.session_state.total_questions,
        )
    st.session_state.question_number = next_number
    st.session_state.current_question = next_question
    st.session_state.submitted = False
    st.session_state.timer_active = False
    st.session_state.transcription_ready = False
    st.session_state.timer_start = None

# ---------------- 30-SECOND COUNTDOWN ----------------
@st.fragment(run_every="1s")
def answer_timer():
    if not st.session_state.get("timer_active", False) or not st.session_state.get("transcription_ready", False):
        return
    elapsed = time.time() - st.session_state.timer_start
    remaining = max(0, 30 - int(elapsed))
    if remaining > 0:
        st.warning(f"⏳ Your answer will automatically submit in **{remaining} seconds**.")
        st.progress(remaining / 30)
        if st.button("➡️ Submit Answer", key=f"submit_{st.session_state.question_number}", use_container_width=True):
            submit_answer()
            st.rerun()
    else:
        st.info("⏰ Time is up! Submitting your answer...")
        submit_answer()
        st.rerun()

# ---------------- REPORT DISPLAY ----------------
def display_report():
    report = st.session_state.get("final_report")
    if not report:
        st.warning("The final report is not available yet.")
        if st.button("Generate report again"):
            generate_interview_report()
            st.rerun()
        return
    st.title("📊 HireLens Interview Report")
    st.metric("Overall Job-role Score", f"{report.get('overall_score', 0)}/100")
    st.markdown(f"**Recommendation:** {report.get('recommendation', 'N/A')}")
    st.markdown(f"**Role compatibility:** {report.get('role_compatibility', 'N/A')}")
    st.write(report.get("summary", ""))
    st.subheader("Category Scores")
    scores = report.get("category_scores", {})
    for category, weight in WEIGHTS.items():
        score = scores.get(category, 0)
        st.write(f"**{category}** — {score}/100 (weight {weight}%)")
        st.progress(max(0, min(100, int(score))) / 100)
    st.subheader("Strengths")
    for item in report.get("strengths", []):
        st.markdown(f"- {item}")
    st.subheader("Improvement Areas")
    for item in report.get("improvement_areas", []):
        st.markdown(f"- {item}")
    st.subheader("Question-wise Feedback")
    for i, item in enumerate(report.get("question_feedback", []), 1):
        with st.expander(f"Question {i} — Score {item.get('score', 'N/A')}/100"):
            st.write(item.get("question", ""))
            st.write(item.get("feedback", ""))
            st.markdown("**Suggested improvement:**")
            st.write(item.get("improvement", ""))
    st.subheader("Recommended Learning Topics")
    for topic in report.get("learning_topics", []):
        st.markdown(f"- {topic}")
    check_external_recording()
    if st.session_state.get("video_path") and os.path.exists(st.session_state.video_path):
        st.subheader("🎥 Interview Recording")
        st.video(st.session_state.video_path)
        with open(st.session_state.video_path, "rb") as f:
            st.download_button("Download interview video", f, file_name=os.path.basename(st.session_state.video_path), mime="video/webm")
    if st.session_state.get("report_path") and os.path.exists(st.session_state.report_path):
        with open(st.session_state.report_path, "rb") as f:
            st.download_button("⬇️ Download report (JSON)", f, file_name=os.path.basename(st.session_state.report_path), mime="application/json")

# ---------------- MAIN INTERVIEW ----------------
def live_interview():
    st.title("🎙️ HireLens Live Interview")
    st.markdown("### AI-powered interview session")
    job_title = st.session_state.get("job_title", "Candidate")
    job_description = st.session_state.get("job_description", "")

    defaults = {
        "interview_started": False, "current_question": "", "question_number": 0,
        "interview_answers": [], "total_questions": 5, "interview_finished": False,
        "transcription_ready": False, "timer_active": False, "timer_start": None,
        "submitted": False, "interview_instance": 0, "video_path": None,
        "video_saved": False, "final_report": None, "report_path": None, "camera_session_id": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value
    st.session_state.job_title = job_title
    st.session_state.job_description = job_description

    # Pre-interview readiness check
    if not st.session_state.interview_started and not st.session_state.interview_finished:
        st.subheader("📷 Camera and microphone readiness")
        st.info("Camera recording is enabled inside the interview screen. Grant browser permission when prompted.")
        if st.button("🚀 Start Interview", use_container_width=True):
            st.session_state.interview_instance += 1
            st.session_state.camera_session_id = uuid.uuid4().hex
            st.session_state.interview_started = True
            st.session_state.interview_finished = False
            st.session_state.question_number = 1
            st.session_state.current_question = generate_first_question()
            st.session_state.interview_answers = []
            st.session_state.transcription_ready = False
            st.session_state.timer_active = False
            st.session_state.timer_start = None
            st.session_state.submitted = False
            st.session_state.video_path = None
            st.session_state.video_saved = False
            st.session_state.final_report = None
            st.session_state.report_path = None
            st.rerun()

    # Interview in progress
    if st.session_state.interview_started:
        st.divider()
        st.subheader("📹 Interview Video Recording")
        check_external_recording()
        session_id = st.session_state.camera_session_id
        camera_url = f"{CAMERA_SERVER_URL}/?session_id={session_id}"

        st.markdown(
            f'<a href="{camera_url}" target="_blank" rel="noopener noreferrer">'
            '📷 Open Camera & Recording Window</a>',
            unsafe_allow_html=True
        )
        st.caption(
            "In the opened camera window: Start Camera → Start Recording. "
            "Keep recording throughout the interview, then click Stop & Save after the last answer."
        )

        if st.button("🔄 Check Recording Status", key="check_video_status"):
            check_external_recording()
            st.rerun()

        if st.session_state.video_saved:
            st.success("Recording found and linked to this interview.")
        else:
            st.info("No saved recording found yet. Save the video in the camera window, then check status.")

        st.divider()

        q = st.session_state.question_number
        st.markdown(f"### Question {q} of {st.session_state.total_questions}")
        st.info(st.session_state.current_question)
        speak_question(st.session_state.current_question, q, st.session_state.interview_instance)

        answer_key = f"answer_text_{q}"
        audio_widget_key = f"audio_input_q_{st.session_state.interview_instance}_{q}"
        if not st.session_state.transcription_ready:
            st.subheader("🎤 Record your answer")
            audio_upload = st.audio_input("Record your answer, then stop recording", sample_rate=16000, key=audio_widget_key)
            if audio_upload is not None:
                st.success("Recording received! Transcribing...")
                with st.spinner("📝 Converting speech to text..."):
                    transcription = transcribe_audio(audio_upload)
                if transcription and transcription != "Speech could not be understood." and not transcription.startswith("Speech recognition error:") and not transcription.startswith("Error processing audio:"):
                    st.session_state[answer_key] = transcription
                    st.session_state.transcription_ready = True
                    st.session_state.timer_active = True
                    st.session_state.timer_start = time.time()
                    st.rerun()
                else:
                    st.error(transcription)
                    st.warning("Please record your answer again.")
        if st.session_state.transcription_ready:
            st.subheader("📝 Your Answer")
            st.text_area("Transcribed Answer", value=st.session_state.get(answer_key, ""), height=180, disabled=True, key=f"display_answer_{q}")
            st.caption("The transcript is submitted automatically after 30 seconds or when you click Submit Answer.")
            answer_timer()

    # Finished / report
    if st.session_state.get("interview_finished", False):
        st.success("🎉 Interview completed!")
        display_report()
        st.subheader("Interview Answers")
        for i, item in enumerate(st.session_state.interview_answers, 1):
            st.markdown(f"**Question {i}:** {item['question']}")
            st.write(item["answer"])
        if st.button("🔄 Restart Interview"):
            for key in ["interview_started", "interview_finished", "transcription_ready", "timer_active", "submitted", "video_saved"]:
                st.session_state[key] = False
            st.session_state.question_number = 0
            st.session_state.current_question = ""
            st.session_state.interview_answers = []
            st.session_state.timer_start = None
            st.session_state.video_path = None
            st.session_state.camera_session_id = None
            st.session_state.final_report = None
            st.session_state.report_path = None
            st.rerun()
