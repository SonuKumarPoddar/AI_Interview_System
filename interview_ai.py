
import requests
import json

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "qwen2.5:3b"


def generate_response(prompt, system_prompt=None):

    payload = {
        "model": MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.7
        }
    }

    if system_prompt:
        payload["system"] = system_prompt

    try:
        response = requests.post(
            OLLAMA_URL,
            json=payload,
            timeout=180
        )

        response.raise_for_status()

        return response.json().get("response", "").strip()

    except requests.exceptions.RequestException as e:
        return f"Ollama connection error: {str(e)}"


# --------------------------------------------------
# FIRST INTERVIEW QUESTION
# --------------------------------------------------

def generate_first_question():
    return "Tell me about yourself."


# --------------------------------------------------
# GENERATE ADAPTIVE INTERVIEW QUESTIONS
# --------------------------------------------------

def generate_interview_question(
    job_title,
    job_description,
    previous_answers,
    question_number,
    total_questions
):

    if question_number == 1:
        return generate_first_question()

    difficulty = {
        2: "Intermediate",
        3: "Intermediate to advanced",
        4: "Advanced",
        5: "Advanced",
    }.get(question_number, "Advanced")

    prompt = f"""
You are conducting a professional job interview for the role of {job_title}.

JOB TITLE:
{job_title}

JOB DESCRIPTION:
{job_description}

PREVIOUS INTERVIEW CONVERSATION:
{previous_answers}

CURRENT QUESTION NUMBER:
{question_number}

TOTAL QUESTIONS:
{total_questions}

TARGET DIFFICULTY:
{difficulty}

YOUR OBJECTIVE:
Conduct a realistic, adaptive and job-specific interview.

INTERVIEW RULES:

- Ask exactly ONE question.
- Carefully analyze the candidate's previous answers.
- Do not assume the candidate has experience, skills, projects,
  hobbies or qualifications unless they actually mentioned them.
- If the candidate mentions a project, explore the project
  and their actual contribution when appropriate.
- If the candidate gives a vague answer, ask a question
  that tests or clarifies their understanding.
- If the candidate gives a strong answer, increase the difficulty.
- Questions must be relevant to the job description.
- Avoid generic questions that could apply to any job.
- Include practical scenarios where appropriate.
- Assess technical knowledge, practical application,
  analytical thinking and problem-solving.
- Gradually increase the difficulty.
- Do not repeat previous questions.
- Do not provide hints or answers.
- Do not ask multiple questions together.
- Maintain a professional conversational tone.
- Return ONLY the question.

QUESTION STRATEGY:

EARLY STAGE:
Explore candidate background, learning and relevant experience.

MIDDLE STAGE:
Test job-specific knowledge and practical application.

LATER STAGE:
Test advanced concepts, decision-making and problem-solving.

ADAPTIVE BEHAVIOUR:
Your next question must be influenced by the candidate's
actual previous responses.

Generate the next interview question.
"""

    system_prompt = """
You are HireLens, an intelligent professional AI interviewer.

You conduct structured, fair, adaptive and job-related interviews.

You:
- Ask one question at a time.
- Adapt questions based on actual candidate responses.
- Avoid inventing candidate experiences.
- Focus on job-related skills.
- Progressively increase difficulty.
- Maintain a professional conversational tone.

Return only the interview question.
"""

    return generate_response(prompt, system_prompt)


# --------------------------------------------------
# EVALUATE INDIVIDUAL ANSWER
# --------------------------------------------------

def evaluate_answer(question, answer, job_description):

    prompt = f"""
You are an objective professional interview evaluator.

JOB DESCRIPTION:
{job_description}

INTERVIEW QUESTION:
{question}

CANDIDATE ANSWER:
{answer}

Evaluate the answer based only on the information provided.

Score the following categories from 0 to 10:

1. Technical Knowledge
2. Answer Relevance
3. Problem Solving
4. Communication and Clarity

For each category:
- Give a score out of 10.
- Explain the score briefly.

ALSO PROVIDE:

STRENGTHS:
Identify what the candidate did well.

MISSING INFORMATION:
Identify important information missing from the answer.

AREAS FOR IMPROVEMENT:
Explain how the answer could be improved.

SUGGESTED BETTER APPROACH:
Describe what a stronger answer could include.
Do not fabricate candidate experiences.

IMPORTANT:

- Evaluate the answer, not the candidate's personality.
- Do not invent facts.
- Be fair to entry-level candidates.
- Consider that candidates may not have professional experience.
- Judge answers against the job description.
- Do not penalize candidates for not having experience
  when the question does not require it.

Return a clearly structured evaluation.
"""

    system_prompt = """
You are HireLens, an objective and fair interview evaluator.

Evaluate answers using evidence from the candidate's response.
Avoid unsupported conclusions.
"""

    return generate_response(prompt, system_prompt)


# --------------------------------------------------
# GENERATE FINAL INTERVIEW REPORT
# --------------------------------------------------

def generate_final_report(interview_data, job_description):

    prompt = f"""
You are HireLens, a professional AI interview evaluation system.

JOB DESCRIPTION:
{job_description}

INTERVIEW DATA:
{interview_data}

Create a detailed professional interview evaluation report.

REPORT STRUCTURE:

1. CANDIDATE INTERVIEW SUMMARY

Provide a concise summary of the interview.

2. TECHNICAL KNOWLEDGE

Score out of 10 and explain the score.

3. COMMUNICATION AND CLARITY

Score out of 10 and explain the score using evidence
from the candidate's answers.

4. PROBLEM-SOLVING ABILITY

Score out of 10 and explain the score.

5. JOB RELEVANCE

Score out of 10 and explain how the answers relate
to the job description.

6. OVERALL SCORE

Provide an overall score out of 10.

Explain how the overall score was determined.

7. STRENGTHS

List the candidate's demonstrated strengths.

8. WEAKNESSES

Identify areas where the answers lacked depth,
accuracy or clarity.

9. AREAS FOR IMPROVEMENT

Provide actionable suggestions.

10. QUESTION-WISE EVALUATION

For every interview question:
- Question
- Summary of the candidate's answer
- Score
- Strengths
- Missing information
- Improvement suggestion

11. RECOMMENDED LEARNING TOPICS

Suggest relevant topics to improve the candidate's
skills for this job.

12. JOB COMPATIBILITY SUMMARY

Summarize how well the demonstrated skills align
with the job description.

13. FINAL RECOMMENDATION

Provide one of these:

- Strong Match
- Potential Match
- Needs Improvement

Explain the recommendation using interview evidence.

EVALUATION RULES:

- Evaluate only evidence supported by the interview.
- Do not invent qualifications or experience.
- Do not make unsupported personality judgments.
- Fairly evaluate entry-level and fresher candidates.
- Focus on demonstrated knowledge and answers.
- Use professional language.
- Make the report constructive and actionable.

Return a detailed, professionally formatted report.
"""

    system_prompt = """
You are HireLens, a professional AI interview evaluator.

Produce objective, evidence-based, structured and
constructive interview reports.
"""

    return generate_response(prompt, system_prompt)
