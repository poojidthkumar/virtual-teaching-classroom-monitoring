# Girishnath E - workspace

**Role:** Python GenAI lessons, monitoring/reports UI, 3D avatar + lip-sync, CV/audio dataset, end-to-end integration

Task sheet: [`docs/task-sheets/team-01-03.pdf`](../docs/task-sheets/team-01-03.pdf)  
Task IDs: `M1-G01` to `M5-G10` (48 tasks, 07-12-2026 to 10-02-2027)

**Rule:** Work only inside this folder. Need a change in someone else's folder? Ask them or raise a PR comment.

| Module | Folder | Task IDs | Contents |
|---|---|---|---|
| M1 | `m1-genai-lessons/llm-setup-and-prompts/` | M1-G01, M1-G02 | Python venv, LLM prompt structures, templates for units/topics/objectives |
| M1 | `m1-genai-lessons/lesson-plan-generator/` | M1-G03, M1-G04 | Lesson-plan generator, activities and mini-quizzes |
| M1 | `m1-genai-lessons/validation-and-regeneration/` | M1-G05, M1-G06 | JSON schema validation + retry, single-topic regenerate endpoint |
| M1 | `m1-genai-lessons/spoken-script-and-testing/` | M1-G07, M1-G08, M1-G09 | Token limits, spoken scripts, Python/CN syllabus test, latency optimization |
| M2 | `m2-monitoring-reports-ui/live-monitoring-ui/` | M2-G01, M2-G02, M2-G03 | Layout, Live Classroom Monitoring UI, Live Event Log sidebar |
| M2 | `m2-monitoring-reports-ui/reports-analytics-ui/` | M2-G04, M2-G05, M2-G06, M2-G08 | Reports UI, charts, events API connection, PDF/CSV export |
| M2 | `m2-monitoring-reports-ui/ai-answer-bubble/` | M2-G07 | AI Answer chat bubble with Replay and Resume |
| M2 | `m2-monitoring-reports-ui/testing/` | M2-G09, M2-G10 | Mock session data tests, zero console errors |
| M3 | `m3-avatar-lipsync/avatar-model-and-rig/` | M3-G01, M3-G02, M3-G03 | Avatar software research, rigging, idle/teaching loops |
| M3 | `m3-avatar-lipsync/lip-sync-and-audio-sync/` | M3-G04, M3-G05, M3-G06, M3-G08 | Phoneme mapping, gesture sync, audio-visual latency, drift fix |
| M3 | `m3-avatar-lipsync/listening-thinking-states/` | M3-G07 | Listening/Thinking idle state for doubts |
| M3 | `m3-avatar-lipsync/render-and-assets/` | M3-G09, M3-G10 | Second sample lesson render, finalize assets + presets |
| M4 | `m4-cv-audio-dataset/dataset-collection-and-annotation/` | M4-G01, M4-G02, M4-G03 | Collect, annotate, augment dataset |
| M4 | `m4-cv-audio-dataset/audio-vad-speaking-detection/` | M4-G04, M4-G05, M4-G07 | VAD, lip/face speaking detection, mic sensitivity tuning |
| M4 | `m4-cv-audio-dataset/phone-and-interruption-tests/` | M4-G06, M4-G08 | Mobile-phone interruption test, 20-minute continuous run |
| M4 | `m4-cv-audio-dataset/threshold-configs/` | M4-G09 | CV and Audio threshold config files |
| M5 | `m5-integration/e2e-flow-map/` | M5-G01 | Map end-to-end flow across M1 to M5 |
| M5 | `m5-integration/doubt-pipeline-wiring/` | M5-G02, M5-G03, M5-G04 | Hand-raise -> pause -> mic -> STT -> LLM -> TTS -> lip-sync -> auto-resume |
| M5 | `m5-integration/dry-runs-and-race-fixes/` | M5-G05, M5-G06, M5-G07 | Full dry run, race conditions, 30-minute simulation |
| M5 | `m5-integration/report-and-viva-readiness/` | M5-G08, M5-G09, M5-G10 | Methodology chapters, hardware readiness for viva, sign-off |
