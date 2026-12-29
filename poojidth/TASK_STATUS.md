# Poojidth Kumar S: Task Status (48 tasks)

Project: Intelligent Virtual Teaching and Classroom Monitoring System Using Generative AI, Computer Vision, and Holographic Display Technology  
Team 01 | Dev window: 07-12-2026 to 10-02-2027

## Summary

| Status | Count |
|---|---|
| Completed | 18 |
| Under Review | 1 |
| In Progress | 1 |
| Blocked | 0 |
| Not Started | 28 |
| **Total** | **48** |

## How to update (after every task)

1. Change the **Status** cell for that task. Fill **Done on** (DD-MM) and **Evidence** (PR link, screenshot path).
2. Put screenshots in `poojidth/<module-folder>/evidence/` named `<TaskID>-<what>.png`.
3. Update the **Summary** counts above.
4. Commit on a feature branch: `git commit -m "M1-P02: update status"`, then open a PR to `develop`.

**Status values:** Not Started, In Progress, Under Review, Completed, Blocked.  
**Completed** only after the guide verifies the evidence (task plan rule). Until then use **Under Review**.


## M1: Syllabus Analysis, AI Lesson Generation & Teacher Approval (07-12-2026 to 17-12-2026)

| # | Task ID | Planned | Task | Status | Done on | Evidence |
|---|---|---|---|---|---|---|
| 1 | M1-P01 | 07-12 | Initialize FastAPI/Flask backend skeleton, Git repo & .env configuration | Completed | 08-12 | PR #1 (code), PR #2 (develop to main), evidence/M1-P01-docs.png, evidence/M1-P01-health.png, guide verified |
| 2 | M1-P02 | 08-12 | Build database connection pool & base ORM models | Completed | 09-12 | evidence/M1-P02-docs.png, evidence/M1-P02-health.png, guide verified |
| 3 | M1-P03 | 09-12 | Implement password hashing & user registration API | Completed | 09-12 | evidence/M1-P03-register-201.png, evidence/M1-P03-duplicate-409.png, evidence/M1-P03-admin-422.png, guide verified |
| 4 | M1-P04 | 10-12 | Build JWT/Session login API & role-based access control (Teacher/Student/Admin) | Completed | 10-12 | evidence/M1-P04-login-200.png, evidence/M1-P04-login-401.png, evidence/M1-P04-me-200.png, evidence/M1-P04-teacher-200.png, evidence/M1-P04-teacher-admin-403.png, evidence/M1-P04-admin-200.png, guide verified |
| 5 | M1-P05 | 11-12 | Create auth middleware to protect teacher-only & student-only routes | Completed | 15-12 | evidence/M1-P05-docs.png, evidence/M1-P05-access-matrix.png, guide verified |
| 6 | M1-P06 | 14-12 | Build course CRUD APIs (create, list, fetch syllabus status) | Completed | 15-12 | evidence/M1-P06-docs.png, evidence/M1-P06-crud-check.png, guide verified |
| 7 | M1-P07 | 15-12 | Add API exception handling, logging & CORS config | Completed | 15-12 | evidence/M1-P07-check.png, evidence/M1-P07-log.png, guide verified |
| 8 | M1-P08 | 16-12 | Write Postman/Pytest test cases for Login, Role Auth & Approval APIs | Completed | 16-12 | evidence/M1-P08-pytest-summary.png, evidence/M1-P08-pytest-list.png, evidence/M1-P08-postman-run.png (Postman 29/29, Pytest 48 passed, 1 skipped: approval API not built yet), guide verified |
| 9 | M1-P09 | 17-12 | Merge Module 1 backend branches & tag v1.0-M1 | Completed | 16-12 | Tag v1.0-M1, GitHub release, evidence/M1-P09-tests-on-main.png, evidence/M1-P09-release.png, guide verified |

## M2: Teacher & Student Dashboards (18-12-2026 to 31-12-2026)

| # | Task ID | Planned | Task | Status | Done on | Evidence |
|---|---|---|---|---|---|---|
| 10 | M2-P01 | 18-12 | Set up frontend project structure, routing & API service helper | Completed | 21-12 | m2-dashboard-apis/frontend-structure/, backend/app/frontend.py, backend/tests/test_frontend.py, m2-dashboard-apis/evidence/M2-P01-app-shell.png, M2-P01-session-expired.png; implemented by Poojidth, guide verified |
| 11 | M2-P02 | 21-12 | Teacher Dashboard summary API (course count, pending approvals, alerts) | Completed | 21-12 | backend/app/api/teacher_dashboard.py, backend/tests/test_teacher_dashboard.py, m2-dashboard-apis/dashboard-apis/README.md; implemented by Poojidth, guide verified |
| 12 | M2-P03 | 22-12 | Real-time AI generation progress polling endpoint | Completed | 21-12 | backend/app/api/generation.py, backend/app/services/lesson_generation.py, backend/tests/test_generation.py; implemented by Poojidth, guide verified |
| 13 | M2-P04 | 23-12 | Student Dashboard API (enrolled courses & completion %) | Completed | 22-12 | backend/app/api/student_learning.py, backend/app/models/enrollment.py, backend/tests/test_student_learning.py; implemented by Poojidth, guide verified |
| 14 | M2-P05 | 24-12 | API endpoints for fetching & updating unit-wise lesson content | Completed | 21-12 | backend/app/api/lesson_review.py, backend/tests/test_approval.py (8 tests); implemented by Poojidth, guide verified |
| 15 | M2-P06 | 25-12 | Admin & Device Status API (user management & device health check) | Completed | 26-12 | backend/app/api/{admin,devices}.py, backend/app/services/health.py, tests/test_admin_system.py; implemented by Poojidth (guide approved), verified 28-12 |
| 16 | M2-P07 | 28-12 | Global frontend error banner, loading spinners & 401 session redirect | Completed | 28-12 | m2-dashboard-apis/frontend-structure/js/{notice,session,api}.js, backend/app/api/auth.py (renew), backend/tests/test_session_renew.py, m2-dashboard-apis/evidence/M2-P07-*.png; implemented by Poojidth, verified 28-12 |
| 17 | M2-P08 | 29-12 | Verify end-to-end API bindings across Teacher, Student & Admin dashboards | Completed | 28-12 | backend/tests/test_ui_bindings.py, backend/tests/test_full_flow.py, m2-dashboard-apis/error-handling-and-integration/README.md; implemented by Poojidth, verified 28-12 |
| 18 | M2-P09 | 30-12 | Resolve CORS, payload validation & broken link defects | Completed | 28-12 | backend/app/core/errors.py, backend/tests/test_payloads.py, backend/tests/test_ui_bindings.py, frontend-structure/js/api.js; implemented by Poojidth, verified 28-12 |
| 19 | M2-P10 | 31-12 | Tag v2.0-M2 integrated dashboard release | In Progress |  | Checklist and notes ready: m2-dashboard-apis/release/README.md. The tag waits for M2-N10 |

## M3: AI Virtual Teacher & Hologram Display (01-01-2027 to 14-01-2027)

| # | Task ID | Planned | Task | Status | Done on | Evidence |
|---|---|---|---|---|---|---|
| 20 | M3-P01 | 01-01 | Backend media storage directory & video serving endpoints | Under Review | 29-12 | m3-video-pipeline/media-storage-and-serving/README.md, evidence/M3-P01-play-and-jump.png |
| 21 | M3-P02 | 04-01 | Script to fetch approved lesson text & split into slide/scene segments | Not Started |  |  |
| 22 | M3-P03 | 05-01 | Integrate AI avatar/video generation pipeline with approved lesson segments | Not Started |  |  |
| 23 | M3-P04 | 06-01 | Generate full sample lesson video for Operating Systems Unit 1 | Not Started |  |  |
| 24 | M3-P05 | 07-01 | WebSocket/API playback state sync between laptop UI & hologram player | Not Started |  |  |
| 25 | M3-P06 | 08-01 | Store lesson video metadata & file paths in MySQL lessons table | Not Started |  |  |
| 26 | M3-P07 | 11-01 | Playback speed control (0.75x, 1x, 1.25x) & volume sync | Not Started |  |  |
| 27 | M3-P08 | 12-01 | Handle video buffering / missing file fallback errors | Not Started |  |  |
| 28 | M3-P09 | 13-01 | Optimize video loading & caching for instant lesson start | Not Started |  |  |
| 29 | M3-P10 | 14-01 | Tag v3.0-M3 Hologram & Virtual Teacher release | Not Started |  |  |

## M4: Classroom Monitoring (Computer Vision & Audio) (15-01-2027 to 27-01-2027)

| # | Task ID | Planned | Task | Status | Done on | Evidence |
|---|---|---|---|---|---|---|
| 30 | M4-P01 | 15-01 | Set up PyTorch & Ultralytics YOLO environment (object/pose detection) | Not Started |  |  |
| 31 | M4-P02 | 18-01 | Configure YOLO training hyperparameters & split dataset (train/val/test) | Not Started |  |  |
| 32 | M4-P03 | 19-01 | Train custom YOLO model for hand-raise & mobile-phone detection | Not Started |  |  |
| 33 | M4-P04 | 20-01 | Evaluate YOLO precision, recall & mAP on validation video | Not Started |  |  |
| 34 | M4-P05 | 21-01 | Real-time classroom alert & reminder engine (e.g., phone detected) | Not Started |  |  |
| 35 | M4-P06 | 22-01 | Push instant WebSocket notifications to Teacher Dashboard on new alerts | Not Started |  |  |
| 36 | M4-P07 | 25-01 | Optimize YOLO inference FPS (frame skipping / ONNX export) | Not Started |  |  |
| 37 | M4-P08 | 26-01 | Verify alert rules & teacher reminder popups on dashboard | Not Started |  |  |
| 38 | M4-P09 | 27-01 | Tag v4.0-M4 Classroom Monitoring release | Not Started |  |  |

## M5: Speech Interaction, AI Doubt Solving, Integration & Testing (28-01-2027 to 10-02-2027)

| # | Task ID | Planned | Task | Status | Done on | Evidence |
|---|---|---|---|---|---|---|
| 39 | M5-P01 | 28-01 | Prepare Master QA Test Plan, Integration Checklist & Bug Tracker sheet | Not Started |  |  |
| 40 | M5-P02 | 29-01 | Write functional test cases for Syllabus Upload, Lesson Approval & Login | Not Started |  |  |
| 41 | M5-P03 | 01-02 | Execute functional tests on Teacher & Student Dashboards | Not Started |  |  |
| 42 | M5-P04 | 02-02 | Execute integration tests on Hologram playback & pause/resume sync | Not Started |  |  |
| 43 | M5-P05 | 03-02 | Execute integration tests on CV/Audio alerts & Doubt Solving workflow | Not Started |  |  |
| 44 | M5-P06 | 04-02 | Log all integration bugs with severity & assign fixes to team members | Not Started |  |  |
| 45 | M5-P07 | 05-02 | Re-test fixed defects & compile final Test Evidence Report | Not Started |  |  |
| 46 | M5-P08 | 08-02 | Assemble & format complete Diploma Project Report (college guidelines) | Not Started |  |  |
| 47 | M5-P09 | 09-02 | Freeze final codebase (v5.0-FINAL), verify Git commits & print report copies | Not Started |  |  |
| 48 | M5-P10 | 10-02 | Final Project Submission, Guide Sign-off & Live Prototype Demonstration | Not Started |  |  |
