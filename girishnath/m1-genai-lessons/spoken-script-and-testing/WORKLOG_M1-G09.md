# M1-G09 Work Log

- Task: Optimize GenAI response latency & finalize Module 1 AI scripts
- Member: Girishnath E (25583467)
- Folder: girishnath/m1-genai-lessons/spoken-script-and-testing/
- Files: latency.py (cached_llm, timed_llm, check_latency, average_latency), tests/test_latency.py
- Depends on: M1-G08 (full pipeline tests)
- Test: python tests/test_latency.py → PASS / FAIL
- Evidence: evidence/M1-G09-test-pass.png
- Notes: cache avoids repeated LLM calls for the same prompt. Budget is 10 seconds per call. Real latency measurement with the Groq API is the next step.