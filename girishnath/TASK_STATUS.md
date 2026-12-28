# Girishnath E: Task Status

Project: Intelligent Virtual Teaching and Classroom Monitoring System Using Generative AI, Computer Vision, and Holographic Display Technology
Team 01 | Dev window: 07-12-2026 to 10-02-2027

## Summary

| Status | Count |
|---|---|
| Completed | 19 |
| Under Review | 0 |
| In Progress | 0 |
| Blocked | 0 |
| Not Started | 29 |
| Total | 48 |

## M1: Syllabus Analysis, AI Lesson Generation & Teacher Approval (07-12-2026 to 17-12-2026)

| # | Task ID | Planned | Task | Status | Done on | Evidence |
|---|---|---|---|---|---|---|
| 1 | M1-G01 | 07-12 | Set up Python venv & test LLM API prompt structures | Completed | 10-12 | PR #19, evidence/Screenshot 2026-12-11 143446.png, guide verified |
| 2 | M1-G02 | 08-12 | Design prompt templates to extract units, topics & learning objectives | Completed | 12-12 | PR #21 (merged), evidence/M1-G02-template-test.png, guide verified |
| 3 | M1-G03 | 09-12 | Build GenAI lesson-plan generator (explanations & real-world examples) | Completed | 12-12 | PR #26 (merged), evidence/M1-G03-test-pass.png, guide verified |
| 4 | M1-G04 | 10-12 | Extend GenAI pipeline to generate classroom activities & mini-quizzes | Completed | 14-12 | PR #27 (merged), evidence/M1-G04-test-pass.png, guide verified |
| 5 | M1-G05 | 11-12 | Add JSON schema validation & fallback retry logic for LLM responses | Completed | 14-12 | PR #29 (merged), evidence/M1-G05-test-pass.png, guide verified |
| 6 | M1-G06 | 14-12 | Implement single-topic regeneration endpoint (Regenerate button) | Completed | 14-12 | PR #35 (merged), evidence/M1-G06-test-pass.png, guide verified |
| 7 | M1-G07 | 15-12 | Tune LLM token limits & formatting for spoken-ready lesson scripts | Completed | 16-12 | PR #44 (merged), evidence/M1-G07-test-pass.png, guide verified |
| 8 | M1-G08 | 16-12 | Test lesson generation with Python & Computer Networks syllabi | Completed | 16-12 | PR #49 (merged), evidence/M1-G08-test-pass.png, guide verified |
| 9 | M1-G09 | 17-12 | Optimize GenAI response latency & finalize Module 1 AI scripts | Completed | 17-12 | PR #51 (merged), evidence/M1-G09-test-pass.png, guide verified |

## M2: Teacher & Student Dashboards (18-12-2026 to 31-12-2026)

| # | Task ID | Planned | Task | Status | Done on | Evidence |
|---|---|---|---|---|---|---|
| 10 | M2-G01 | 18-12 | Design layout for Teacher Live Monitoring & Analytics screens | Completed | 21-12 | m2-monitoring-reports-ui/live-monitoring-ui/, evidence/M2-G01-live-monitoring-layout.png, M2-G01-tablet.png; implemented by Poojidth, guide verified |
| 11 | M2-G02 | 21-12 | Build Live Classroom Monitoring UI (camera frame box & live counters) | Completed | 21-12 | m2-monitoring-reports-ui/live-monitoring-ui/monitoring.js, evidence/M2-G02-live-monitoring.png, M2-G02-tablet.png; implemented by Poojidth, guide verified |
| 12 | M2-G03 | 22-12 | Build Live Event Log sidebar UI (hand raise, speaking & phone tags) | Completed | 21-12 | m2-monitoring-reports-ui/live-monitoring-ui/eventlog.js, evidence/M2-G03-event-log.png; implemented by Poojidth, guide verified |
| 13 | M2-G04 | 23-12 | Build Reports & Analytics UI (session records & student doubts log) | Completed | 26-12 | m2-monitoring-reports-ui/reports-analytics-ui/, evidence/M2-G04-reports.png, M2-G04-phone.png; implemented by Poojidth (guide approved), verified 28-12 |
| 14 | M2-G05 | 24-12 | Integrate charts for Events per Session & Doubts by Topic | Completed | 26-12 | m2-monitoring-reports-ui/reports-analytics-ui/, evidence/M2-G05-charts-one-session.png; implemented by Poojidth (guide approved), verified 28-12 |
| 15 | M2-G06 | 25-12 | Connect monitoring & reports screens to classroom events API | Completed | 26-12 | backend/app/api/monitoring.py, m2-monitoring-reports-ui/live-monitoring-ui/{session,timeline}.js, evidence/M2-G06-*.png; demo detections until Module 4; implemented by Poojidth (guide approved), verified 28-12 |
| 16 | M2-G07 | 28-12 | Build AI answer chat bubble with Replay & Resume lesson buttons | Completed | 28-12 | m2-monitoring-reports-ui/ai-answer-bubble/, backend/app/api/doubts.py, backend/app/services/doubts.py, evidence/M2-G07-*.png; tested with a test AI and voice; implemented by Poojidth (guide approved), verified 28-12 |
| 17 | M2-G08 | 29-12 | Add PDF/CSV export button logic on Teacher Reports screen | Completed | 28-12 | m2-monitoring-reports-ui/reports-analytics-ui/export.js, evidence/M2-G08-*; implemented by Poojidth (guide approved), verified 28-12 |
| 18 | M2-G09 | 30-12 | Test teacher monitoring & report filters with mock session data | Completed | 28-12 | m2-monitoring-reports-ui/testing/{report-filters.test.mjs,mock-reports.json}, evidence/M2-G09-*.png; implemented by Poojidth (guide approved), verified 28-12 |
| 19 | M2-G10 | 31-12 | Verify all dashboard charts & tables render zero console errors | Completed | 28-12 | m2-monitoring-reports-ui/testing/README.md, evidence/M2-G09-mock-data.png; implemented by Poojidth (guide approved), verified 28-12 |

## M3: AI Virtual Teacher & Hologram Display (01-01-2027 to 14-01-2027)

| # | Task ID | Planned | Task | Status | Done on | Evidence |
|---|---|---|---|---|---|---|
| 20 | M3-G01 | 01-01 | Research & select 3D virtual teacher avatar model & animation software | Not Started |  |  |
| 21 | M3-G02 | 04-01 | Rig & customize 3D teacher avatar (facial expressions, gestures, posture) | Not Started |  |  |
| 22 | M3-G03 | 05-01 | Configure idle & teaching loop animations for the 3D avatar | Not Started |  |  |
| 23 | M3-G04 | 06-01 | Implement lip-sync mapping to audio phoneme/amplitude | Not Started |  |  |
| 24 | M3-G05 | 07-01 | Synchronize avatar gestures & lip-sync with generated lesson audio | Not Started |  |  |
| 25 | M3-G06 | 08-01 | Fine-tune audio-visual latency so speech matches lip movement | Not Started |  |  |
| 26 | M3-G07 | 11-01 | Create listening/thinking avatar idle state for when a student asks a doubt | Not Started |  |  |
| 27 | M3-G08 | 12-01 | Fix frame drops or lip-sync drift in rendered avatar video | Not Started |  |  |
| 28 | M3-G09 | 13-01 | Render second sample lesson (Python Programming) to verify pipeline reuse | Not Started |  |  |
| 29 | M3-G10 | 14-01 | Finalize 3D avatar assets & animation presets | Not Started |  |  |

## M4: Classroom Monitoring (Computer Vision & Audio) (15-01-2027 to 27-01-2027)

| # | Task ID | Planned | Task | Status | Done on | Evidence |
|---|---|---|---|---|---|---|
| 30 | M4-G01 | 15-01 | Collect classroom training images for hand-raise, speaking & mobile-phone use | Not Started |  |  |
| 31 | M4-G02 | 18-01 | Annotate collected dataset with bounding boxes (hand_raise, mobile) | Not Started |  |  |
| 32 | M4-G03 | 19-01 | Augment dataset (brightness, angles) & verify annotation label accuracy | Not Started |  |  |
| 33 | M4-G04 | 20-01 | Implement microphone decibel / VAD (Voice Activity Detection) for speaking | Not Started |  |  |
| 34 | M4-G05 | 21-01 | Combine speaking detection with lip/face activity to reduce false positives | Not Started |  |  |
| 35 | M4-G06 | 22-01 | Test mobile-phone & distraction interruption logging during mock class | Not Started |  |  |
| 36 | M4-G07 | 25-01 | Tune microphone sensitivity threshold to ignore background fan noise | Not Started |  |  |
| 37 | M4-G08 | 26-01 | Run 20-minute continuous monitoring test & log false-positive rate | Not Started |  |  |
| 38 | M4-G09 | 27-01 | Finalize CV & audio threshold configs | Not Started |  |  |

## M5: Speech Interaction, AI Doubt Solving, Integration & Testing (28-01-2027 to 10-02-2027)

| # | Task ID | Planned | Task | Status | Done on | Evidence |
|---|---|---|---|---|---|---|
| 39 | M5-G01 | 28-01 | Map end-to-end integration flow across all 5 modules (M1 to M5) | Not Started |  |  |
| 40 | M5-G02 | 29-01 | Connect hand-raise detection -> lesson pause -> mic listening trigger | Not Started |  |  |
| 41 | M5-G03 | 01-02 | Connect STT output -> LLM doubt solver -> TTS -> avatar lip-sync | Not Started |  |  |
| 42 | M5-G04 | 02-02 | Trigger automatic hologram lesson resume after TTS finishes explaining doubt | Not Started |  |  |
| 43 | M5-G05 | 03-02 | Run full end-to-end dry run (Syllabus -> Hologram -> Doubt -> Resume) | Not Started |  |  |
| 44 | M5-G06 | 04-02 | Resolve state-machine race conditions during rapid hand-raise events | Not Started |  |  |
| 45 | M5-G07 | 05-02 | Perform 30-minute full classroom simulation test without manual intervention | Not Started |  |  |
| 46 | M5-G08 | 08-02 | Write GenAI, 3D avatar & Computer Vision methodology chapters of report | Not Started |  |  |
| 47 | M5-G09 | 09-02 | Verify hologram fan, camera, mic & speaker hardware readiness for viva | Not Started |  |  |
| 48 | M5-G10 | 10-02 | Final project submission, guide sign-off & live prototype demonstration | Not Started |  |  |
