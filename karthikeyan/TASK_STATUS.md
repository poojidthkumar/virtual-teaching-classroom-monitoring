# Karthikeyan G: Task Status (48 tasks)

Project: LearnX, Intelligent Virtual Teaching and Classroom Monitoring System Using Generative AI, Computer Vision, and Holographic Display Technology  
Team 01 | Dev window: 07-12-2026 to 10-02-2027

## Summary

| Status | Count |
|---|---|
| Completed | 19 |
| Under Review | 0 |
| In Progress | 0 |
| Blocked | 0 |
| Not Started | 29 |
| **Total** | **48** |


**Status values:** Not Started, In Progress, Under Review, Completed, Blocked.  
**Completed** only after the guide verifies the evidence. Until then use **Under Review**.

Fill **Done on** with the date you finished, and add evidence screenshots in `m1-database/evidence/` named `<TaskID>-<what>.png`.


## M1: Syllabus Analysis, AI Lesson Generation & Teacher Approval (07-12-2026 to 17-12-2026)

| # | Task ID | Planned | Task | Status | Done on | Evidence |
|---|---|---|---|---|---|---|
| 1 | M1-K01 | 07-12 | Design complete MySQL ER diagram & table relationships (users, courses, lessons) | Completed | 23-12 | m1-database/evidence/M1-K01-er-diagram.png, guide verified |
| 2 | M1-K02 | 08-12 | Write SQL DDL scripts for users & courses tables with constraints | Completed | 23-12 | ddl-scripts/M1-K02_*.sql; m1-database/evidence/M1-K02-create-db.png, M1-K02-users-courses.png, guide verified |
| 3 | M1-K03 | 09-12 | Write SQL DDL scripts for lessons, topics & approval_status tables | Completed | 23-12 | ddl-scripts/M1-K03_*.sql; m1-database/evidence/M1-K03-tables.png, guide verified |
| 4 | M1-K04 | 10-12 | Create SQL seed scripts with sample teacher, student & course records | Completed | 23-12 | seed-data/; m1-database/evidence/M1-K04-seed-users.png, M1-K04-seed-lessons.png, guide verified |
| 5 | M1-K05 | 11-12 | Verify foreign keys, indexing & query performance on MySQL DB | Completed | 23-12 | queries-and-indexes/M1-K05_*.sql; m1-database/evidence/M1-K05-foreign-keys.png, M1-K05-indexes.png, M1-K05-explain.png, guide verified |
| 6 | M1-K06 | 14-12 | Write SQL queries to filter Approved vs Pending lessons per course | Completed | 23-12 | queries-and-indexes/M1-K06_*.sql; m1-database/evidence/M1-K06-approved-pending.png, guide verified |
| 7 | M1-K07 | 15-12 | Test student lesson-fetch queries ensuring unapproved drafts stay hidden | Completed | 23-12 | queries-and-indexes/M1-K07_*.sql; m1-database/evidence/M1-K07-student-tests.png, guide verified |
| 8 | M1-K08 | 16-12 | Backup MySQL schema & document database dictionary for team reference | Completed | 23-12 | backup-and-data-dictionary/; m1-database/evidence/M1-K08-dictionary.png, M1-K08-backup.png, guide verified |
| 9 | M1-K09 | 17-12 | Fix DB/query bugs found during Module 1 integration testing | Completed | 23-12 | integration-fixes/FIXES.md; m1-database/evidence/M1-K09-checks.png, guide verified |

## M2: Teacher & Student Dashboards (18-12-2026 to 31-12-2026)

| # | Task ID | Planned | Task | Status | Done on | Evidence |
|---|---|---|---|---|---|---|
| 10 | M2-K01 | 18-12 | Build Login UI screen with Teacher/Student/Admin tabs & input validation | Completed | 21-12 | m2-student-frontend/login-ui/, m2-student-frontend/evidence/M2-K01-login.png, M2-K01-3d-teacher.png, M2-K01-home-page.png, M2-K01-validation.png; implemented by Poojidth, guide verified |
| 11 | M2-K02 | 21-12 | Connect Login UI to backend auth API & handle token/role redirects | Completed | 21-12 | m2-student-frontend/login-ui/login.js, evidence/M2-K02-wrong-password.png, M2-K02-role-mismatch.png, M2-K02-teacher-redirect.png; implemented by Poojidth, guide verified |
| 12 | M2-K03 | 22-12 | Build Student Dashboard UI (Continue Learning bar & course cards grid) | Completed | 22-12 | m2-student-frontend/student-dashboard/dashboard.js, evidence/M2-K03-continue-hero.png, M2-K03-continue-learning.png, M2-K03-dashboard-enrolled.png, M2-K03-mobile.png; implemented by Poojidth, guide verified |
| 13 | M2-K04 | 23-12 | Implement course enrollment & approved-only filter on Student Dashboard | Completed | 22-12 | m2-student-frontend/student-dashboard/enroll.js, evidence/M2-K04-browse-before-enroll.png; implemented by Poojidth, guide verified |
| 14 | M2-K05 | 24-12 | Build Student Lesson View UI (virtual teacher preview box & playback controls) | Completed | 23-12 | m2-student-frontend/student-lesson-view/teacher3d.js, evidence/M2-K05-lesson-view.png, M2-K05-two-teachers.png, M2-K05-3d-hologram-teacher.png, M2-K05-photo-teacher.png, M2-K05-background-lesson.png, M2-K05-hologram-mode.png, M2-K05-mobile.png; implemented by Poojidth, guide verified |
| 15 | M2-K06 | 25-12 | Build Lesson Outline sidebar & Live Transcript box on Student Lesson View | Completed | 23-12 | m2-student-frontend/student-lesson-view/lesson.js, evidence/M2-K06-outline-transcript.png; implemented by Poojidth, guide verified |
| 16 | M2-K07 | 28-12 | Add Ask a Doubt trigger button & class status badges (Mic/Cam On) | Completed | 23-12 | m2-student-frontend/student-lesson-view/device-status.js, evidence/M2-K07-ask-a-doubt.png, M2-K07-mic-cam-on.png; implemented by Poojidth, guide verified |
| 17 | M2-K08 | 29-12 | Connect Student Lesson View controls (Prev, Next, Pause, Speed) to state | Completed | 23-12 | m2-student-frontend/student-lesson-view/player.js, video-player.js, evidence/M2-K08-popup-video.png, M2-K08-tamil.png, M2-K08-telugu.png, M2-K08-mini-player.png, M2-K08-finish-screen.png, M2-K08-quiz-check.png; implemented by Poojidth, guide verified |
| 18 | M2-K09 | 30-12 | Test complete student flow (Login -> Select Course -> Open Approved Lesson) | Completed | 28-12 | backend/tests/test_student_flow.py, m2-student-frontend/testing-and-docs/README.md, m2-student-frontend/evidence/M2-K09-*.png; implemented by Poojidth (guide approved), verified 28-12 |
| 19 | M2-K10 | 31-12 | Document frontend setup & screen navigation guide | Completed | 28-12 | m2-student-frontend/testing-and-docs/frontend-guide.md; implemented by Poojidth (guide approved), verified 28-12 |

## M3: AI Virtual Teacher & Hologram Display (01-01-2027 to 14-01-2027)

| # | Task ID | Planned | Task | Status | Done on | Evidence |
|---|---|---|---|---|---|---|
| 20 | M3-K01 | 01-01 | Unbox & assemble 42-inch hologram fan stand, mounting bracket & power supply | Not Started |  |  |
| 21 | M3-K02 | 04-01 | Test hologram fan rotation, Wi-Fi/SD card upload & safety enclosure clearance | Not Started |  |  |
| 22 | M3-K03 | 05-01 | Run calibration test pattern video on 42-inch hologram fan & check brightness | Not Started |  |  |
| 23 | M3-K04 | 06-01 | Set up external classroom speaker & test audio clarity near hologram fan | Not Started |  |  |
| 24 | M3-K05 | 07-01 | Measure viewing angle & ambient lighting requirements for clear 3D projection | Not Started |  |  |
| 25 | M3-K06 | 08-01 | Build hardware device-status ping check for Hologram Fan & Speaker | Not Started |  |  |
| 26 | M3-K07 | 11-01 | Test continuous 15-minute playback stability on hologram hardware | Not Started |  |  |
| 27 | M3-K08 | 12-01 | Capture photo/video evidence of virtual teacher teaching on 42-inch hologram | Not Started |  |  |
| 28 | M3-K09 | 13-01 | Verify hologram & speaker reconnection recovery if Wi-Fi drops | Not Started |  |  |
| 29 | M3-K10 | 14-01 | Document hologram hardware setup & safety checklist | Not Started |  |  |

## M4: Classroom Monitoring (Computer Vision & Audio) (15-01-2027 to 27-01-2027)

| # | Task ID | Planned | Task | Status | Done on | Evidence |
|---|---|---|---|---|---|---|
| 30 | M4-K01 | 15-01 | Mount classroom webcam/IP camera & microphone; verify OpenCV live feed | Not Started |  |  |
| 31 | M4-K02 | 18-01 | Create MySQL classroom_events table (session_id, event_type, confidence, time) | Not Started |  |  |
| 32 | M4-K03 | 19-01 | Build POST /api/events endpoint to log detected events into MySQL | Not Started |  |  |
| 33 | M4-K04 | 20-01 | Build GET /api/events/live endpoint to stream recent alerts to dashboard | Not Started |  |  |
| 34 | M4-K05 | 21-01 | Test real-time event insertion rate & database timestamps under live session | Not Started |  |  |
| 35 | M4-K06 | 22-01 | Build session summary aggregator query (total hand raises, interruptions, phones) | Not Started |  |  |
| 36 | M4-K07 | 25-01 | Verify event records appear accurately in Teacher Reports & Analytics tables | Not Started |  |  |
| 37 | M4-K08 | 26-01 | Save screenshot snapshots of detected events as audit evidence | Not Started |  |  |
| 38 | M4-K09 | 27-01 | Clean up test event records & verify DB indexes | Not Started |  |  |


## M5: Speech Interaction, AI Doubt Solving, Integration & Testing (28-01-2027 to 10-02-2027)

| # | Task ID | Planned | Task | Status | Done on | Evidence |
|---|---|---|---|---|---|---|
| 39 | M5-K01 | 28-01 | Design contextual LLM prompt using current lesson topic + student question | Not Started |  |  |
| 40 | M5-K02 | 29-01 | Build /api/doubt/ask endpoint sending transcribed question to LLM | Not Started |  |  |
| 41 | M5-K03 | 01-02 | Store every student question & AI answer in MySQL student_doubts table | Not Started |  |  |
| 42 | M5-K04 | 02-02 | Implement follow-up doubt support (Ask Another) keeping topic context | Not Started |  |  |
| 43 | M5-K05 | 03-02 | Display solved student doubts in Teacher Reports & Analytics screen | Not Started |  |  |
| 44 | M5-K06 | 04-02 | Optimize LLM doubt-solving response time (< 3 seconds target) | Not Started |  |  |
| 45 | M5-K07 | 05-02 | Perform database stress test & verify clean backup/restore procedure | Not Started |  |  |
| 46 | M5-K08 | 08-02 | Write database schema, hardware setup & doubt-solving chapters of report | Not Started |  |  |
| 47 | M5-K09 | 09-02 | Prepare presentation slides (PPT) & backup demo video recordings | Not Started |  |  |
| 48 | M5-K10 | 10-02 | Final Project Submission, Guide Sign-off & Live Prototype Demonstration | Not Started |  |  |