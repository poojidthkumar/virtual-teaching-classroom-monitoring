"""
M1-G08: Test lesson generation with Python and Computer Networks syllabi.
Runs the full pipeline (lesson plan -> activities and quiz -> spoken script)
for every topic in two sample syllabi, using a fake LLM (no API key needed).
Run: python tests/test_syllabus_samples.py
"""
import json, os, re, sys

HERE = os.path.dirname(__file__)
sys.path.append(os.path.join(HERE, ".."))                                  # spoken_script.py
sys.path.append(os.path.join(HERE, "..", "..", "lesson-plan-generator"))   # lesson_plan.py, activities_quiz.py

from activities_quiz import generate_lesson_package, validate_activities_quiz
from lesson_plan import validate_plan
from spoken_script import build_spoken_script, check_script_length

SYLLABI = {
    "Python": {
        "course": "Python Programming",
        "units": {
            "Unit 1": ["Variables", "Loops"],
            "Unit 2": ["Functions", "Lists"],
        },
    },
    "Computer Networks": {
        "course": "Computer Networks",
        "units": {
            "Unit 1": ["OSI model", "TCP vs UDP"],
            "Unit 2": ["IP addressing", "Subnetting"],
        },
    },
}


def fake_plan(topic):
    return {
        "title": topic,
        "explanation": f"{topic} is a core idea in this unit. It is explained with simple steps.",
        "examples": [f"Example one about {topic}.", f"Example two about {topic}."],
    }


def fake_activities(topic):
    question = {"question": f"Which statement about {topic} is correct?",
                "options": ["Option A", "Option B", "Option C", "Option D"], "answer": 1}
    return {
        "activities": [f"Explain {topic} to a partner.", f"Draw a diagram of {topic}.", f"Solve one {topic} exercise."],
        "quiz": [question, dict(question), dict(question)],
    }


def fake_llm(messages):
    """Answers the plan prompt or the activity prompt, depending on the request."""
    user = messages[-1]["content"]
    topic = re.search(r"Topic: (.+)", user).group(1).strip()
    if '"activities"' in user:
        return json.dumps(fake_activities(topic))
    return json.dumps(fake_plan(topic))


def run_all_topics():
    results = []
    for subject, info in SYLLABI.items():
        for unit, topics in info["units"].items():
            for topic in topics:
                pkg = generate_lesson_package(fake_llm, info["course"], unit, topic, [f"Explain {topic}"])
                script = build_spoken_script(pkg)
                results.append((subject, unit, topic, pkg, script))
    return results


def test_every_topic_passes_pipeline():
    results = run_all_topics()
    assert len(results) == 8
    for subject, unit, topic, pkg, script in results:
        assert validate_plan(pkg) == [], (subject, topic)
        assert validate_activities_quiz(pkg) == [], (subject, topic)
        assert check_script_length(script) == [], (subject, topic)


def test_spoken_script_has_topic_title():
    for subject, unit, topic, pkg, script in run_all_topics():
        assert script.startswith(f"Today's lesson is {topic}."), (subject, topic)


def test_both_syllabi_covered():
    subjects = {r[0] for r in run_all_topics()}
    assert subjects == {"Python", "Computer Networks"}


if __name__ == "__main__":
    test_every_topic_passes_pipeline()
    test_spoken_script_has_topic_title()
    test_both_syllabi_covered()
    print("PASS: 8 topics from Python and Computer Networks syllabi passed the full pipeline")