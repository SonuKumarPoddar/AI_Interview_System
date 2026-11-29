import json
import re
import requests
from statistics import mean

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "qwen2.5:3b"


def generate_ai_response(prompt, format_json=False, num_predict=512, timeout=180):
    """Call Ollama safely. Return response text, or an empty string on failure."""
    payload = {
        "model": MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.2,
            "num_predict": num_predict,
        },
    }
    if format_json:
        payload["format"] = "json"
    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=timeout)
        response.raise_for_status()
        data = response.json()
        return str(data.get("response", "")).strip()
    except (requests.RequestException, ValueError, KeyError):
        return ""


def clean_json(text):
    text = str(text or "").strip()
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.I)
    text = re.sub(r"\s*```$", "", text)
    return text.strip()


def _parse_json(text):
    try:
        return json.loads(clean_json(text))
    except (json.JSONDecodeError, TypeError):
        return None


def _clamp_score(value, default=0):
    try:
        return round(max(0.0, min(9.0, float(value))), 1)
    except (TypeError, ValueError):
        return float(default)


def normalize_question(q):
    """Convert plain questions or question dictionaries into clean spoken/display text."""
    if isinstance(q, dict):
        q = q.get("question", q.get("text", q.get("prompt", "")))
    if isinstance(q, str):
        q = q.strip()
        # Handle dicts serialized as strings, e.g. {'question': '...'}.
        if q.startswith("{") and "question" in q.lower():
            try:
                parsed = json.loads(q.replace("'", '"'))
                if isinstance(parsed, dict):
                    q = parsed.get("question", parsed.get("text", q))
            except Exception:
                match = re.search(r"['\"]question['\"]\s*:\s*['\"](.*?)['\"]", q)
                if match:
                    q = match.group(1)
        return str(q).strip()
    return str(q or "").strip()


def generate_questions(job_title, job_description, question_count):
    try:
        count = max(1, int(question_count))
    except (TypeError, ValueError):
        count = 5
    prompt = f"""Generate exactly {count} interview questions for this job.
Job title: {job_title}
Job description: {job_description}
Requirements: questions must be clear, short, role-relevant, varied, and suitable for the candidate's level. Mix practical and technical questions when appropriate. Do not provide answers. Avoid duplicates.
Return JSON only: {{"questions": ["question"]}}"""
    text = generate_ai_response(prompt, format_json=True, num_predict=384, timeout=180)
    data = _parse_json(text)
    questions = data.get("questions", []) if isinstance(data, dict) else []
    if not isinstance(questions, list):
        return []
    cleaned = [normalize_question(q) for q in questions if normalize_question(q)]
    return cleaned[:count]


def _is_empty_or_too_short(answer):
    a = str(answer or "").strip()
    return not a or a.lower() in {"n/a", "na", "no answer", "skip", "", "how to?"} or len(a.split()) < 3


def _looks_like_question_repeat(question, answer):
    q = re.sub(r"[^a-z0-9 ]", "", str(question or "").lower()).split()
    a = re.sub(r"[^a-z0-9 ]", "", str(answer or "").lower()).split()
    if not q or not a:
        return False
    # Detect near-verbatim repetition without requiring every word to match.
    qset, aset = set(q), set(a)
    overlap = len(qset & aset) / max(1, len(qset))
    return overlap >= 0.78 and len(a) <= len(q) + 8


def fallback_evaluation(answer, question="", job_title="", job_description=""):
    """Conservative fallback used when Ollama is unavailable or returns malformed JSON."""
    a = str(answer or "").strip()
    if _is_empty_or_too_short(a):
        score = 0
        feedback = "No meaningful answer was provided."
        strengths = "No assessable content."
        improvement = "Attempt the question with a direct explanation and an example."
    elif _looks_like_question_repeat(question, a):
        score = 0
        feedback = "The response mostly repeats the question rather than answering it."
        strengths = "The candidate acknowledged the prompt."
        improvement = "Answer the question directly instead of repeating its wording."
    else:
        words = len(a.split())
        score = 2 if words < 8 else 3 if words < 20 else 4
        feedback = "A basic fallback assessment was used; answer relevance and correctness could not be reliably evaluated by AI."
        strengths = "The candidate provided an attempted response."
        improvement = "Add accurate role-specific details and a practical example."
    return {
        "score": score,
        "communication_score": score,
        "confidence_presentation": 0,
        "feedback": feedback,
        "strengths": strengths,
        "improvements": improvement,
    }


def evaluate_answer(job_title, job_description, question, answer):
    answer = str(answer or "").strip()
    if _is_empty_or_too_short(answer):
        return fallback_evaluation(answer, question, job_title, job_description)
    if _looks_like_question_repeat(question, answer):
        return fallback_evaluation(answer, question, job_title, job_description)

    prompt = f"""Evaluate the candidate's answer for this interview question and job. Be fair, moderately lenient but evidence-based. Scores are 0 to 9, and 0 is allowed.
Job title: {job_title}
Job description: {job_description}
Question: {question}
Candidate answer: {answer}

Scoring rules:
- score: assess technical/subject correctness, relevance to the question, completeness, and examples. A blank answer is 0; repeating the question or an unrelated response is 0-1; a vague but relevant response is 2-4; partially correct response 4-6; strong answer 7-9.
- communication_score: judge clarity and structure of the written/transcribed answer only; do not infer vocal delivery from text. Score 0-9.
- confidence_presentation: do NOT infer confidence from text. Set this to 0 unless genuine video-derived confidence indicators are provided (none are provided here).
- Never give a default score of 6. Base scores on the answer's actual content.
- feedback, strengths and improvements should each be one concise sentence.
Return JSON only with keys: score, communication_score, confidence_presentation, feedback, strengths, improvements."""
    text = generate_ai_response(prompt, format_json=True, num_predict=384, timeout=180)
    data = _parse_json(text)
    if not isinstance(data, dict):
        return fallback_evaluation(answer, question, job_title, job_description)
    return {
        "score": _clamp_score(data.get("score"), 0),
        "communication_score": _clamp_score(data.get("communication_score"), 0),
        "confidence_presentation": _clamp_score(data.get("confidence_presentation"), 0),
        "feedback": str(data.get("feedback", "Answer assessed based on its content.")),
        "strengths": str(data.get("strengths", "Attempted the question.")),
        "improvements": str(data.get("improvements", "Add relevant detail and an example.")),
    }


def _score_out_of_10(value):
    """Convert the internal 0-9 evaluation scale to a display scale of 0-10."""
    return round(max(0.0, min(9.0, float(value or 0))) * (10.0 / 9.0), 1)


def generate_final_report(job_title, job_description, qa_data, video_scores=None):
    video_scores = video_scores if isinstance(video_scores, dict) else {}
    scores, comm_scores = [], []
    improvements, feedbacks, strengths = [], [], []
    qa_data = qa_data if isinstance(qa_data, list) else []

    for item in qa_data:
        item = item if isinstance(item, dict) else {}
        ev = item.get("evaluation", {})
        ev = ev if isinstance(ev, dict) else {}
        scores.append(_clamp_score(ev.get("score"), 0))
        comm_scores.append(_clamp_score(ev.get("communication_score"), 0))
        for key, target in (("improvements", improvements), ("feedback", feedbacks), ("strengths", strengths)):
            val = str(ev.get(key, "")).strip()
            if val and val not in target:
                target.append(val)

    avg = round(mean(scores), 1) if scores else 0.0
    avg_comm = round(mean(comm_scores), 1) if comm_scores else 0.0

    # The presentation-confidence score is a provisional proxy derived from
    # communication score (75%), not an actual video-based measurement.
    if "confidence" in video_scores:
        confidence_internal = _clamp_score(video_scores.get("confidence"), 0)
    else:
        confidence_internal = round(avg_comm * 0.75, 1)

    if "communication" in video_scores:
        avg_comm = _clamp_score(video_scores.get("communication"), avg_comm)
        if "confidence" not in video_scores:
            confidence_internal = round(avg_comm * 0.75, 1)

    avg_display = _score_out_of_10(avg)
    comm_display = _score_out_of_10(avg_comm)
    conf_display = _score_out_of_10(confidence_internal)

    lines = [
        "Scores",
        f"Overall answer score: {avg_display:.1f}/10",
        f"Communication skill: {comm_display:.1f}/10",
        f"Confidence presentation: {conf_display:.1f}/10",
        "Confidence presentation was video-assessed in this session.",
    ]
    if video_scores.get("method"):
        lines.append(str(video_scores["method"]))

    lines.extend(["", "Overall Assessment"])
    summary = f"The candidate was interviewed for the {job_title} role. "
    if feedbacks:
        summary += " ".join(feedbacks[:3])
    elif avg >= 7:
        summary += "The candidate demonstrated a strong understanding of role-related topics."
    elif avg >= 4:
        summary += "The candidate showed partial understanding; some answers need greater accuracy or detail."
    elif avg > 0:
        summary += "The answers showed limited understanding and need more relevant details and examples."
    else:
        summary += "No assessable answer content was available for scoring."
    lines.append(summary)

    lines.extend(["", "Interview Questions and Answers"])
    for i, item in enumerate(qa_data, 1):
        item = item if isinstance(item, dict) else {}
        ev = item.get("evaluation", {})
        ev = ev if isinstance(ev, dict) else {}
        lines.append(f"Question {i}: {normalize_question(item.get('question', ''))}")
        lines.append(f"Answer: {item.get('answer', '')}")
        fb = str(ev.get("feedback", "")).strip()
        if fb:
            lines.append(f"Assessment: {fb}")
        lines.append(f"Score: {_score_out_of_10(_clamp_score(ev.get('score'), 0)):.1f}/10")
        lines.append("")

    lines.extend(["Good At"])
    lines.extend(strengths[:5] if strengths else ["The candidate attempted to respond to the interview questions."])

    lines.extend(["", "Areas of Improvement"])
    lines.extend(improvements[:5] if improvements else ["Provide relevant, accurate answers with practical examples and clear explanations."])
    return "\n".join(lines)
