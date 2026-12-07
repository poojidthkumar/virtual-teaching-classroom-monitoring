# Nandha Kumar CM - workspace

**Role:** Team Leader. UI/UX, syllabus parsing & approval workflow, hologram video, live CV feed, STT/TTS

Task sheet: [`docs/task-sheets/team-01-01.pdf`](../docs/task-sheets/team-01-01.pdf)  
Task IDs: `M1-N01` to `M5-N10` (48 tasks, 07-12-2026 to 10-02-2027)

**Rule:** Work only inside this folder. Need a change in someone else's folder? Ask them or raise a PR comment.

| Module | Folder | Task IDs | Contents |
|---|---|---|---|
| M1 | `m1-syllabus-approval/srs-and-workflow-rules/` | M1-N01 | SRS architecture, folder structure, project workflow rules |
| M1 | `m1-syllabus-approval/syllabus-upload-and-parser/` | M1-N02, M1-N03, M1-N04, M1-N05 | PDF/DOCX upload handler, unit-wise parser, JSON topic hierarchy, parse-trigger API |
| M1 | `m1-syllabus-approval/lesson-edit-and-approval/` | M1-N06, M1-N07 | Inline lesson edit API, Draft -> Approved publish workflow |
| M1 | `m1-syllabus-approval/testing-and-demo/` | M1-N08, M1-N09 | Operating Systems sample pipeline test, M1 demo and sign-off |
| M2 | `m2-dashboards-ui/wireframes-and-design-system/` | M2-N01 | UI wireframes + CSS design system for all 10 NEXUS screens |
| M2 | `m2-dashboards-ui/teacher-dashboard-ui/` | M2-N02 | Teacher overview UI (stats cards, course list, alerts) |
| M2 | `m2-dashboards-ui/syllabus-upload-ui/` | M2-N03 | Drag-and-drop upload screen + topic paste box |
| M2 | `m2-dashboards-ui/ai-progress-ui/` | M2-N04 | AI Generation progress checklist UI |
| M2 | `m2-dashboards-ui/lesson-review-approval-ui/` | M2-N05, M2-N06 | Review/Approval screen, Approve/Regenerate/Reject wiring |
| M2 | `m2-dashboards-ui/doubt-solving-ui/` | M2-N07 | Doubt Solving modal/screen (mic wave + STT text box) |
| M2 | `m2-dashboards-ui/admin-device-status-ui/` | M2-N08 | Users table, Device list, AI settings |
| M2 | `m2-dashboards-ui/responsive-fixes-and-signoff/` | M2-N09, M2-N10 | Mobile/tablet CSS fixes, M2 walkthrough |
| M3 | `m3-hologram-video/video-specs-and-template/` | M3-N01, M3-N02 | Hologram video specs, pitch-black background template |
| M3 | `m3-hologram-video/ffmpeg-formatting/` | M3-N03 | FFmpeg crop and convert script for hologram fan |
| M3 | `m3-hologram-video/playback-controller/` | M3-N04, M3-N05 | 42-inch fan playback test, Play/Pause/Resume/Next/Prev controller |
| M3 | `m3-hologram-video/pause-resume-and-transcript/` | M3-N06, M3-N07, M3-N08, M3-N09 | Timestamp bookmarking, student pause/resume buttons, live transcript sync, interrupt test |
| M3 | `m3-hologram-video/demo-signoff/` | M3-N10 | Module 3 demo and sign-off |
| M4 | `m4-cv-live-feed/event-schema/` | M4-N01 | Classroom event JSON schema (hand_raise, speaking, mobile_phone) |
| M4 | `m4-cv-live-feed/opencv-overlay-loop/` | M4-N02 | OpenCV frame loop with bounding box + confidence overlay |
| M4 | `m4-cv-live-feed/hand-raise-pause-link/` | M4-N03, M4-N04 | Link hand_raise to lesson pause, cooldown debouncing |
| M4 | `m4-cv-live-feed/live-feed-stream/` | M4-N05, M4-N06 | MJPEG/WebRTC annotated feed, threshold slider sync from Admin Settings |
| M4 | `m4-cv-live-feed/camera-framing-tests/` | M4-N07, M4-N08, M4-N09 | Multi-student framing test, bbox lag fix, M4 demo |
| M5 | `m5-speech-testing/stt-whisper/` | M5-N01, M5-N03, M5-N04 | Whisper STT module, waveform + STT preview, Re-record/Type fallback |
| M5 | `m5-speech-testing/tts-engine/` | M5-N02 | Text-to-Speech engine for teacher voice |
| M5 | `m5-speech-testing/accuracy-and-audio-devices/` | M5-N05, M5-N06 | Indian technical terms accuracy test, mic/speaker device switching fix |
| M5 | `m5-speech-testing/bug-verification/` | M5-N07 | Verify critical and high-priority bugs closed |
| M5 | `m5-speech-testing/test-evidence-and-diagrams/` | M5-N08 | Architecture diagrams, screenshots, test evidence |
| M5 | `m5-speech-testing/demo-rehearsal-and-signoff/` | M5-N09, M5-N10 | Full demo rehearsal, final sign-off |
