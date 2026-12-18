"""
Module 1 runner: runs every offline test for M1-G02 to M1-G09 and prints one summary.
Run from this folder (m1-genai-lessons):  python run_module1.py
M1-G01 (tests/test_llm.py) needs a real API key, so it is not part of this run.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

TESTS = [
    ("M1-G02", "llm-setup-and-prompts/tests/test_templates.py"),
    ("M1-G03", "lesson-plan-generator/tests/test_lesson_plan.py"),
    ("M1-G04", "lesson-plan-generator/tests/test_activities_quiz.py"),
    ("M1-G05", "validation-and-regeneration/tests/test_validation_retry.py"),
    ("M1-G06", "validation-and-regeneration/tests/test_regenerate.py"),
    ("M1-G07", "spoken-script-and-testing/tests/test_spoken_script.py"),
    ("M1-G08", "spoken-script-and-testing/tests/test_syllabus_samples.py"),
    ("M1-G09", "spoken-script-and-testing/tests/test_latency.py"),
]


def run_one(path):
    full = os.path.join(HERE, path)
    if not os.path.exists(full):
        return "MISSING", f"file not found: {path}"
    result = subprocess.run(
        [sys.executable, full],
        capture_output=True, text=True, cwd=os.path.dirname(full),
    )
    output = (result.stdout + "\n" + result.stderr).strip()
    lines = output.splitlines()
    last_line = lines[-1] if lines else "no output"
    if result.returncode == 0 and "PASS" in result.stdout:
        return "PASS", last_line
    return "FAIL", last_line


def main():
    print("Girishnath E - Module 1 offline tests (M1-G02 to M1-G09)")
    print("-" * 70)
    failures = 0
    for task, path in TESTS:
        status, detail = run_one(path)
        if status != "PASS":
            failures += 1
        print(f"{task}  {status:<8} {detail}")
    print("-" * 70)
    if failures == 0:
        print(f"ALL {len(TESTS)} TASKS PASS")
    else:
        print(f"{failures} of {len(TESTS)} task(s) need attention")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())