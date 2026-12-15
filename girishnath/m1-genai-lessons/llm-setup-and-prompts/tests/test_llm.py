"""
M1-G01: Test that the LLM API responds and returns parseable JSON.
Run: python tests/test_llm.py
"""
import json, os, sys
import requests
from dotenv import load_dotenv

sys.path.append(os.path.join(os.path.dirname(__file__), "..", "prompts"))
from prompt_structures import build_prompt, SYLLABUS_ANALYSIS_TEMPLATE

load_dotenv()
API_KEY = os.getenv("LLM_API_KEY")
MODEL = os.getenv("LLM_MODEL")
URL = os.getenv("LLM_URL", "https://api.openai.com/v1/chat/completions")

SAMPLE_SYLLABUS = "Unit 1: Python basics - variables, loops. Unit 2: Functions and modules."


def main():
    if not API_KEY or API_KEY == "your_key_here":
        print("FAIL: LLM_API_KEY not set in .env")
        return 1

    payload = build_prompt(SYLLABUS_ANALYSIS_TEMPLATE, syllabus_text=SAMPLE_SYLLABUS)
    payload.update({"model": MODEL, "temperature": 0})

    r = requests.post(URL, headers={"Authorization": f"Bearer {API_KEY}"},
                      json=payload, timeout=60)
    print("HTTP status:", r.status_code)

    if r.status_code != 200:
        print("Error body:", r.text)
        return 1

    text = r.json()["choices"][0]["message"]["content"]
    try:
        data = json.loads(text)
        print("PASS: valid JSON with", len(data.get("units", [])), "unit(s)")
        print(json.dumps(data, indent=2))
        return 0
    except json.JSONDecodeError:
        print("FAIL: response is not valid JSON")
        print(text)
        return 1


if __name__ == "__main__":
    sys.exit(main())