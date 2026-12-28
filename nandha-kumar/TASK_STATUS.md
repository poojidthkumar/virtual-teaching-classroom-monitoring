# Nandha Kumar CM: Task Status (48 tasks)

Project: Intelligent Virtual Teaching and Classroom Monitoring System Using Generative AI, Computer Vision, and Holographic Display Technology  
Team 01 | Dev window: 07-12-2026 to 10-02-2027

## Summary

| Status | Count |
|---|---|
| Completed | 18 |
| Under Review | 0 |
| In Progress | 0 |
| Blocked | 0 |
| Not Started | 30 |
| **Total** | **48** |

## How to update (after every task)

1. Change the **Status** cell for that task. Fill **Done on** (DD-MM) and **Evidence** (PR link, screenshot path).
2. Put screenshots in `nandha-kumar/<module-folder>/evedence/` named `<TaskID>-<what>.png`.
3. Update the **Summary** counts above.
4. Commit on a feature branch: `git commit -m "M1-N02: update status"`, then open a PR to `develop`.

**Status values:** Not Started, In Progress, Under Review, Completed, Blocked.  
**Completed** only after the guide verifies the evidence (task plan rule). Until then use **Under Review**.


## M1: Syllabus Analysis, AI Lesson Generation & Teacher Approval (07-12-2026 to 17-12-2026)

| # | Task ID | Planned | Task | Status | Done on | Evidence |
|---|---|---|---|---|---|---|
| 1 | M1-N01 | 07-12 | Finalize SRS architecture, folder structure & project workflow rules | Completed | 07-12 | [README.md](./m1-syllabus-approval/srs-and-workflow-rules/README.md), guide verified |
| 2 | M1-N02 | 08-12 | Build syllabus file upload handler (PDF/DOCX validation & storage) | Completed | 12-12 | [task1.py](./m1-syllabus-approval/syllabus-upload-and-parser/task1.py), [Evidence](./m1-syllabus-approval/evedence/), guide verified |
| 3 | M1-N03 | 09-12 | Implement PDF/DOCX text & unit-wise syllabus parser script | Completed | 12-12 | [task2.py](./m1-syllabus-approval/syllabus-upload-and-parser/task2.py), [Evidence](./m1-syllabus-approval/evedence/), guide verified |
| 4 | M1-N04 | 10-12 | Convert parsed syllabus text into structured JSON topic hierarchy | Completed | 14-12 | [task4_json_builder.py](./m1-syllabus-approval/syllabus-upload-and-parser/task4_json_builder.py), [Evidence](./m1-syllabus-approval/evedence/), guide verified |
| 5 | M1-N05 | 11-12 | Build API endpoint to trigger syllabus parsing & store extracted units | Completed | 15-12 | [task5_parse_api.py](./m1-syllabus-approval/syllabus-upload-and-parser/task5_parse_api.py), [Evidence](./m1-syllabus-approval/evedence/), guide verified |
| 6 | M1-N06 | 14-12 | Build teacher lesson review & inline content editing API (Draft state) | Completed | 15-12 | [task6_review_edit_api.py](./m1-syllabus-approval/lesson-edit-and-approval/task6_review_edit_api.py), [Evidence](./m1-syllabus-approval/evedence/), guide verified |
| 7 | M1-N07 | 15-12 | Implement teacher approval & publish workflow (Draft -> Approved lock) | Completed | 15-12 | [task7_approval_workflow.py](./m1-syllabus-approval/lesson-edit-and-approval/task7_approval_workflow.py), [Evidence](./m1-syllabus-approval/evedence/), guide verified |
| 8 | M1-N08 | 16-12 | Test full syllabus-to-lesson pipeline with Operating Systems sample syllabus | Completed | 16-12 | [test_os_syllabus_pipeline.py](./m1-syllabus-approval/testing-and-demo/test_os_syllabus_pipeline.py), [Evidence](./m1-syllabus-approval/evedence/), guide verified |
| 9 | M1-N09 | 17-12 | Conduct Module 1 review demo & sign-off checklist with Project Guide | Completed | 22-12 | [MODULE1_SIGNOFF.md](./m1-syllabus-approval/MODULE1_SIGNOFF.md), [Evidence](./m1-syllabus-approval/evedence/task9.1.png), guide verified |

## M2: Teacher & Student Dashboards (18-12-2026 to 31-12-2026)

| # | Task ID | Planned | Task | Status | Done on | Evidence |
|---|---|---|---|---|---|---|
| 10 | M2-N01 | 18-12 | Finalize UI wireframes & CSS design system for all 10 LearnX screens | Completed | 21-12 | m2-dashboards-ui/wireframes-and-design-system/, evidence/M2-N01-styleguide.png, M2-N01-ui-upgrade-drawer.png, M2-N01-ui-upgrade-entrance.png, M2-N01-ui-upgrade-hover.png, M2-N01-ui-upgrade-mobile-before-after.png, M2-N01-ui-upgrade-skeleton-glass.png; implemented by Poojidth, guide verified |
| 11 | M2-N02 | 21-12 | Build Teacher Dashboard overview UI (stats cards, course list & alerts panel) | Completed | 21-12 | m2-dashboards-ui/teacher-dashboard-ui/, evidence/M2-N02-teacher-dashboard.png, M2-N02-new-course.png; implemented by Poojidth, guide verified |
| 12 | M2-N03 | 22-12 | Build Syllabus Upload UI screen with drag-and-drop zone & topic paste box | Completed | 21-12 | m2-dashboards-ui/syllabus-upload-ui/, evidence/M2-N03-upload-ready.png, M2-N03-topics-extracted.png; implemented by Poojidth, guide verified |
| 13 | M2-N04 | 23-12 | Build AI Generation Progress checklist UI (Read -> Topics -> Explanations) | Completed | 21-12 | m2-dashboards-ui/ai-progress-ui/, evidence/M2-N04-progress-running.png, M2-N04-progress-done.png; implemented by Poojidth, guide verified |
| 14 | M2-N05 | 24-12 | Build Lesson Review & Approval screen (unit sidebar + editable lesson form) | Completed | 21-12 | m2-dashboards-ui/lesson-review-approval-ui/, evidence/M2-N05-review-editor.png; implemented by Poojidth, guide verified |
| 15 | M2-N06 | 25-12 | Wire Approve & Publish, Regenerate & Reject buttons to backend APIs | Completed | 21-12 | m2-dashboards-ui/lesson-review-approval-ui/actions.js, evidence/M2-N06-approved-locked.png, M2-N06-rejected.png, M2-N06-dashboard-after-review.png; implemented by Poojidth, guide verified |
| 16 | M2-N07 | 28-12 | Build Doubt Solving modal/screen UI (mic listening wave + STT text box) | Completed | 28-12 | m2-dashboards-ui/doubt-solving-ui/, m2-dashboards-ui/evidence/M2-N07-*.png; speech to text of Chrome/Edge, to be replaced by M5-N01; implemented by Poojidth (guide approved), verified 28-12 |
| 17 | M2-N08 | 29-12 | Build Admin & Device Status screen UI (Users table, Device list & AI settings) | Completed | 26-12 | m2-dashboards-ui/admin-device-status-ui/, backend/app/api/admin_data.py, m2-dashboards-ui/evidence/M2-N08-*.png; AI settings are shown, they are changed in .env; implemented by Poojidth (guide approved), verified 28-12 |
| 18 | M2-N09 | 30-12 | Fix mobile/tablet responsive CSS issues across all dashboard layouts | Completed | 28-12 | m2-dashboards-ui/responsive-fixes-and-signoff/README.md, m2-dashboards-ui/evidence/M2-N09-*.png; checked in headless Chrome, not on real phones; implemented by Poojidth (guide approved), verified 28-12 |
| 19 | M2-N10 | 31-12 | Complete Module 2 UI walkthrough & sign-off with Project Guide | Not Started |  |  |

## M3: AI Virtual Teacher & Hologram Display (01-01-2027 to 14-01-2027)

| # | Task ID | Planned | Task | Status | Done on | Evidence |
|---|---|---|---|---|---|---|
| 20 | M3-N01 | 01-01 | Define hologram video specs (resolution, circular crop & pure black background) | Not Started |  |  |
| 21 | M3-N02 | 04-01 | Create pitch-black background template & framing guide for 3D hologram effect | Not Started |  |  |
| 22 | M3-N03 | 05-01 | Build video formatting script (FFmpeg) to crop & convert MP4 for hologram fan | Not Started |  |  |
| 23 | M3-N04 | 06-01 | Test sample formatted video playback on 42-inch hologram fan & adjust contrast | Not Started |  |  |
| 24 | M3-N05 | 07-01 | Implement hologram playback controller (Play, Pause, Resume, Next/Prev unit) | Not Started |  |  |
| 25 | M3-N06 | 08-01 | Add exact timestamp bookmarking so paused lessons resume from the same second | Not Started |  |  |
| 26 | M3-N07 | 11-01 | Connect Student Lesson View Pause/Resume buttons to hologram player controller | Not Started |  |  |
| 27 | M3-N08 | 12-01 | Synchronize Live Transcript highlighting on laptop screen with hologram audio | Not Started |  |  |
| 28 | M3-N09 | 13-01 | Test interrupt-pause-resume cycle triggered by simulated hand-raise signal | Not Started |  |  |
| 29 | M3-N10 | 14-01 | Complete Module 3 demonstration & sign-off with Project Guide | Not Started |  |  |

## M4: Classroom Monitoring (Computer Vision & Audio) (15-01-2027 to 27-01-2027)

| # | Task ID | Planned | Task | Status | Done on | Evidence |
|---|---|---|---|---|---|---|
| 30 | M4-N01 | 15-01 | Design classroom event JSON schema (hand_raise, speaking, mobile_phone) | Not Started |  |  |
| 31 | M4-N02 | 18-01 | Build OpenCV frame-processing loop with bounding box & confidence overlay | Not Started |  |  |
| 32 | M4-N03 | 19-01 | Link hand_raise detection trigger to automatically pause hologram lesson | Not Started |  |  |
| 33 | M4-N04 | 20-01 | Add cooldown timer (debouncing) so single hand-raise doesn't fire duplicate events | Not Started |  |  |
| 34 | M4-N05 | 21-01 | Stream annotated live camera feed (MJPEG/WebRTC) to Teacher Live Monitor UI | Not Started |  |  |
| 35 | M4-N06 | 22-01 | Add detection confidence threshold slider sync from Admin Settings UI | Not Started |  |  |
| 36 | M4-N07 | 25-01 | Test multi-student classroom framing (front & back rows) on camera feed | Not Started |  |  |
| 37 | M4-N08 | 26-01 | Fix bounding-box lag & camera disconnect error handling | Not Started |  |  |
| 38 | M4-N09 | 27-01 | Complete Module 4 live detection demo & sign-off with Project Guide | Not Started |  |  |

## M5: Speech Interaction, AI Doubt Solving, Integration & Testing (28-01-2027 to 10-02-2027)

| # | Task ID | Planned | Task | Status | Done on | Evidence |
|---|---|---|---|---|---|---|
| 39 | M5-N01 | 28-01 | Implement Speech-to-Text (STT) module (Whisper/SpeechRecognition) for student voice | Not Started |  |  |
| 40 | M5-N02 | 29-01 | Implement Text-to-Speech (TTS) engine for clear virtual teacher voice output | Not Started |  |  |
| 41 | M5-N03 | 01-02 | Add audio waveform animation & STT text preview on Doubt Solving screen | Not Started |  |  |
| 42 | M5-N04 | 02-02 | Add Re-record & Type instead fallback options if mic noise affects STT | Not Started |  |  |
| 43 | M5-N05 | 03-02 | Test STT & TTS accuracy with Indian English technical terms (OS, Python, Networks) | Not Started |  |  |
| 44 | M5-N06 | 04-02 | Fix audio device switching conflicts between mic recording and TTS speaker output | Not Started |  |  |
| 45 | M5-N07 | 05-02 | Verify all critical & high-priority bugs assigned to M1/M3/M5 are closed | Not Started |  |  |
| 46 | M5-N08 | 08-02 | Compile system architecture diagrams, screenshots & test evidence for report | Not Started |  |  |
| 47 | M5-N09 | 09-02 | Conduct full live demonstration rehearsal (all 4 members) & time each module | Not Started |  |  |
| 48 | M5-N10 | 10-02 | Final Project Submission, Guide Sign-off & Live Prototype Demonstration | Not Started |  |  |
