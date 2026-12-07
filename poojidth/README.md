# Poojidth Kumar S - workspace

**Role:** FastAPI backend, JWT auth, APIs, WebSocket, YOLO model, QA, final report, Git releases

Task sheet: [`docs/task-sheets/team-01-04.pdf`](../docs/task-sheets/team-01-04.pdf)  
Task IDs: `M1-P01` to `M5-P10` (48 tasks, 07-12-2026 to 10-02-2027)

**Rule:** Work only inside this folder. Need a change in someone else's folder? Ask them or raise a PR comment.

| Module | Folder | Task IDs | Contents |
|---|---|---|---|
| M1 | `m1-backend-core/backend-skeleton/` | M1-P01, M1-P02, M1-P07 | FastAPI/Flask skeleton, Git, .env, DB pool + ORM, logging/CORS |
| M1 | `m1-backend-core/auth-and-roles/` | M1-P03, M1-P04, M1-P05 | Password hashing, JWT login, role-based middleware |
| M1 | `m1-backend-core/course-and-approval-apis/` | M1-P06 | Course CRUD, syllabus status APIs |
| M1 | `m1-backend-core/tests-and-release/` | M1-P08, M1-P09 | Postman/Pytest tests, merge M1 and tag v1.0-M1 |
| M2 | `m2-dashboard-apis/frontend-structure/` | M2-P01 | Frontend project structure, routing, API service helper |
| M2 | `m2-dashboard-apis/dashboard-apis/` | M2-P02, M2-P03, M2-P04, M2-P05, M2-P06 | Teacher summary, AI progress polling, student dashboard, lesson content, admin/device APIs |
| M2 | `m2-dashboard-apis/error-handling-and-integration/` | M2-P07, M2-P08, M2-P09 | Global error banner + 401 redirect, E2E bindings, CORS fixes |
| M2 | `m2-dashboard-apis/release/` | M2-P10 | Tag v2.0-M2 |
| M3 | `m3-video-pipeline/media-storage-and-serving/` | M3-P01, M3-P06 | Media storage, video serving, video metadata in MySQL |
| M3 | `m3-video-pipeline/segment-and-video-generation/` | M3-P02, M3-P03, M3-P04 | Lesson text split, avatar/video generation pipeline, sample lesson |
| M3 | `m3-video-pipeline/websocket-playback-sync/` | M3-P05, M3-P07 | WebSocket laptop-to-hologram sync, playback speed + volume |
| M3 | `m3-video-pipeline/buffering-and-caching/` | M3-P08, M3-P09 | Buffering fallback, caching for instant start |
| M3 | `m3-video-pipeline/release/` | M3-P10 | Tag v3.0-M3 |
| M4 | `m4-yolo-model/training-env-and-config/` | M4-P01, M4-P02 | PyTorch + Ultralytics env, training hyperparameters, dataset split |
| M4 | `m4-yolo-model/train-and-evaluate/` | M4-P03, M4-P04 | Train custom YOLO, precision/recall/mAP |
| M4 | `m4-yolo-model/alert-engine/` | M4-P05, M4-P06, M4-P08 | Real-time alert + reminder engine, WebSocket notifications, rule verification |
| M4 | `m4-yolo-model/onnx-optimization/` | M4-P07 | Frame skipping, ONNX export for FPS |
| M4 | `m4-yolo-model/release/` | M4-P09 | Tag v4.0-M4 |
| M5 | `m5-qa-and-report/test-plan-and-cases/` | M5-P01, M5-P02 | Master QA plan, bug tracker, functional test cases |
| M5 | `m5-qa-and-report/test-execution/` | M5-P03, M5-P04, M5-P05 | Functional, hologram integration, CV/Audio integration tests |
| M5 | `m5-qa-and-report/bug-tracking-and-retest/` | M5-P06, M5-P07 | Log bugs by severity, re-test, evidence report |
| M5 | `m5-qa-and-report/final-report-and-freeze/` | M5-P08, M5-P09, M5-P10 | Diploma report, v5.0-FINAL freeze, sign-off |
