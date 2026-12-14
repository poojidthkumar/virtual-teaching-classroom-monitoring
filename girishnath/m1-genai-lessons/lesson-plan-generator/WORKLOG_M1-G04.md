# M1-G04 Work Log

- Task: Extend GenAI pipeline to generate classroom activities & mini-quizzes
- Member: Girishnath E (25583467)
- Folder: girishnath/m1-genai-lessons/lesson-plan-generator/
- Files: activities_quiz.py (activities, quiz validator, generate_lesson_package), tests/test_activities_quiz.py
- Depends on: M1-G03 (lesson_plan.py, PR #26)
- Test: python tests/test_activities_quiz.py → PASS / FAIL
- Evidence: evidence/M1-G04-test-pass.png
- Notes: offline tests use fake LLM functions. Real API run is the next step.