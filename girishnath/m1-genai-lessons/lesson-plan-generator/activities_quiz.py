"""
M1-G04: Classroom activities and mini-quizzes for a lesson plan.
Extends the M1-G03 lesson-plan generator (uses lesson_plan.generate_plan).
The LLM call is passed in as a function, so tests run without an API key.
"""
import json
from lesson_plan import generate_plan

SYSTEM_ROLE = (
    "You are an expert diploma-level computer engineering teacher. "
    "Respond ONLY with valid JSON, no extra text."
)

ACTIVITY_TEMPLATE = """
Topic: {topic}
Lesson explanation: {explanation}

Task: Create classroom activities and a mini-quiz for this topic.
Rules:
- activities: 3 to 5 short hands-on activities, each 1 sentence.
- quiz: exactly 3 multiple-choice questions.
- Each quiz question has exactly 4 options.
- "answer" is the index (0 to 3) of the correct option.

Return JSON in exactly this shape:
{{"activities": ["string"], "quiz": [{{"question": "string", "options": ["string", "string", "string", "string"], "answer": 0}}]}}
"""


def build_messages(topic, explanation):
    return [
        {"role": "system", "content": SYSTEM_ROLE},
        {"role": "user", "content": ACTIVITY_TEMPLATE.format(topic=topic, explanation=explanation)},
    ]


def validate_activities_quiz(data: dict) -> list:
    """Return a list of problems. Empty list means valid."""
    errors = []

    acts = data.get("activities")
    if not isinstance(acts, list) or not (3 <= len(acts) <= 5):
        errors.append("activities must be a list of 3 to 5 items")
    elif any(not isinstance(a, str) or not a.strip() for a in acts):
        errors.append("activities contain an empty item")

    quiz = data.get("quiz")
    if not isinstance(quiz, list) or len(quiz) != 3:
        errors.append("quiz must have exactly 3 questions")
        return errors

    for i, q in enumerate(quiz, 1):
        if not isinstance(q, dict):
            errors.append(f"question {i} is not an object")
            continue
        if not isinstance(q.get("question"), str) or not q["question"].strip():
            errors.append(f"question {i}: empty question text")
        opts = q.get("options")
        if not isinstance(opts, list) or len(opts) != 4:
            errors.append(f"question {i}: needs exactly 4 options")
        ans = q.get("answer")
        if not isinstance(ans, int) or isinstance(ans, bool) or not 0 <= ans <= 3:
            errors.append(f"question {i}: answer must be an index 0 to 3")

    return errors


def generate_activities_quiz(llm_call, topic, explanation) -> dict:
    """llm_call(messages) -> str. Returns validated activities and quiz, or raises ValueError."""
    raw = llm_call(build_messages(topic, explanation))
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        raise ValueError("LLM output is not valid JSON")

    errors = validate_activities_quiz(data)
    if errors:
        raise ValueError("activities/quiz invalid: " + "; ".join(errors))
    return data


def generate_lesson_package(llm_call, course_name, unit_title, topic, objectives) -> dict:
    """Full pipeline: lesson plan (M1-G03) first, then activities and quiz built from its explanation."""
    plan = generate_plan(llm_call, course_name, unit_title, topic, objectives)
    extra = generate_activities_quiz(llm_call, topic, plan["explanation"])
    return {**plan, **extra}