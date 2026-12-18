"""
Live demo: type a topic, the real LLM (Groq) creates the lesson plan,
activities, mini-quiz and spoken script, and the result is printed in the terminal.
Needs LLM_URL, LLM_API_KEY, LLM_MODEL in llm-setup-and-prompts/.env.
Run from this folder: python live_demo.py
"""
import os
import re
import sys
import time

import requests
from dotenv import load_dotenv

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, "lesson-plan-generator"))
sys.path.append(os.path.join(HERE, "spoken-script-and-testing"))

from activities_quiz import generate_lesson_package
from latency import cached_llm, timed_llm
from spoken_script import build_spoken_script

load_dotenv(os.path.join(HERE, "llm-setup-and-prompts", ".env"))

LLM_URL = os.getenv("LLM_URL", "https://api.groq.com/openai/v1/chat/completions")
LLM_KEY = os.getenv("LLM_API_KEY")
LLM_MODEL = os.getenv("LLM_MODEL", "openai/gpt-oss-120b")
MAX_ATTEMPTS = 2

LAST_RAW = {"text": ""}


def extract_json_text(raw: str) -> str:
    """Remove ```json fences and any text before/after the JSON object."""
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.IGNORECASE)
    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end > start:
        return text[start:end + 1]
    return text


def call_llm(messages):
    r = requests.post(
        LLM_URL,
        headers={"Authorization": f"Bearer {LLM_KEY}"},
        json={"model": LLM_MODEL, "messages": messages, "temperature": 0.4, "max_tokens": 1200},
        timeout=90,
    )
    if r.status_code != 200:
        raise RuntimeError(f"LLM error {r.status_code}: {r.text[:200]}")
    raw = r.json()["choices"][0]["message"]["content"]
    LAST_RAW["text"] = raw
    return extract_json_text(raw)


def show(pkg):
    print("\n=== LESSON PLAN ===")
    print("Title:", pkg["title"])
    print("Explanation:", pkg["explanation"])
    for i, ex in enumerate(pkg["examples"], 1):
        print(f"Example {i}: {ex}")

    print("\n=== ACTIVITIES ===")
    for i, a in enumerate(pkg["activities"], 1):
        print(f"{i}. {a}")

    print("\n=== MINI QUIZ ===")
    for i, q in enumerate(pkg["quiz"], 1):
        print(f"Q{i}. {q['question']}")
        for j, opt in enumerate(q["options"]):
            print(f"   {chr(65 + j)}) {opt}")
        print(f"   Answer: {chr(65 + q['answer'])}")

    print("\n=== SPOKEN SCRIPT (for voice) ===")
    print(build_spoken_script(pkg))


def main():
    if not LLM_KEY or LLM_KEY.startswith("your_"):
        print("FAIL: LLM_API_KEY is not set in llm-setup-and-prompts/.env")
        return 1

    course = input("Course name (e.g. Python Programming): ").strip() or "Python Programming"
    unit = input("Unit (e.g. Unit 1): ").strip() or "Unit 1"
    topic = input("Topic (e.g. Loops): ").strip()
    if not topic:
        print("Please enter a topic.")
        return 1
    objectives = [f"Explain {topic} with a real example"]

    print("\n Generating... (this takes 30-60 seconds)\n")
    start = time.perf_counter()
    latency_log = []
    last_error = None

    for attempt in range(1, MAX_ATTEMPTS + 1):
        # new cache each attempt, so a bad answer is not reused
        llm = cached_llm(timed_llm(call_llm, latency_log))
        try:
            pkg = generate_lesson_package(llm, course, unit, topic, objectives)
            show(pkg)
            print(f"\nTotal time: {time.perf_counter() - start:.1f} seconds, LLM calls: {len(latency_log)}, attempt: {attempt}")
            return 0
        except (ValueError, RuntimeError) as e:
            last_error = e
            print(f"Attempt {attempt} failed: {e}. Retrying...")

    print("\nFAIL:", last_error)
    print("Model raw output (first 400 characters):")
    print(LAST_RAW["text"][:400])
    return 1


if __name__ == "__main__":
    sys.exit(main())