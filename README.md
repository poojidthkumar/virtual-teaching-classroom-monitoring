# Virtual Teaching & Classroom Monitoring System (LearnX)

Intelligent Virtual Teaching and Classroom Monitoring System Using Generative AI, Computer Vision, and Holographic Display Technology.

Diploma in Computer Engineering, Ramakrishna Mission Polytechnic College, Chennai. In-House Project 2026-27, Team 01. Guide: M. Mugundhan, M.E.

## Team and folders

| Member | Folder | Focus |
|---|---|---|
| Nandha Kumar CM | `nandha-kumar/` | Team Leader. UI/UX, syllabus parsing & approval workflow, hologram video, live CV feed, STT/TTS |
| Karthikeyan G | `karthikeyan/` | MySQL database, student frontend, hologram hardware, event logging APIs, LLM doubt solving |
| Girishnath E | `girishnath/` | Python GenAI lessons, monitoring/reports UI, 3D avatar + lip-sync, CV/audio dataset, end-to-end integration |
| Poojidth Kumar S | `poojidth/` | FastAPI backend, JWT auth, APIs, WebSocket, YOLO model, QA, final report, Git releases |

## Modules

| ID | Module |
|---|---|
| M1 | Syllabus Analysis, AI Lesson Generation & Teacher Approval |
| M2 | Teacher & Student Dashboards |
| M3 | AI Virtual Teacher & Hologram Display |
| M4 | Classroom Monitoring (Computer Vision & Audio) |
| M5 | Speech Interaction, AI Doubt Solving, Integration & Testing |

Each member's folder has one sub-folder per module (`m1-...` to `m5-...`) and inside it one folder per group of tasks, with task IDs in the README.

## Repo layout

```
nandha-kumar/   karthikeyan/   girishnath/   poojidth/   <- personal workspaces
shared/         API contract, event schema, DB reference (all-member review)
tests/          cross-module integration tests
docs/           synopsis, SRS, SDD, task plan, task sheets, wireframes, report
.github/        PR template
```

## Start here
1. Read [CONTRIBUTING.md](CONTRIBUTING.md)
2. Copy `.env.example` to `.env` (never commit it)
3. Open your own folder README and follow your task sheet in `docs/task-sheets/`

## Release tags
`v1.0-M1` | `v2.0-M2` | `v3.0-M3` | `v4.0-M4` | `v5.0-FINAL`
