# M1-G07 Work Log

- Task: Tune LLM token limits & formatting for spoken-ready lesson scripts
- Member: Girishnath E (25583467)
- Folder: girishnath/m1-genai-lessons/spoken-script-and-testing/
- Files: spoken_script.py (clean_for_speech, build_spoken_script, token budget, trim_to_limit), tests/test_spoken_script.py
- Depends on: M1-G03 (lesson plan dict format)
- Test: python tests/test_spoken_script.py → PASS / FAIL
- Evidence: evidence/M1-G07-test-pass.png
- Notes: MAX_TOKENS = 600, about 428 words. Real LLM token check is the next step.