# M1-G05 Work Log

- Task: Add JSON schema validation & fallback retry logic for LLM responses
- Member: Girishnath E (25583467)
- Folder: girishnath/m1-genai-lessons/validation-and-regeneration/
- Files: validation_retry.py (check_schema, call_with_retry), tests/test_validation_retry.py
- Test: python tests/test_validation_retry.py → PASS / FAIL
- Evidence: evidence/M1-G05-test-pass.png
- Notes: offline tests with fake LLM. Errors are sent back to the model on retry.
