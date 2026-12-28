# LearnX frontend: setup and screen guide (M2-K10)

For the team and for a new developer. Pictures: 28-12-2026, with test data.

## 1. Setup

Needed: Git (with Git Bash on Windows), Python 3.12 or 3.13, Chrome or Edge. There is no Node.js, no build step and no package for the frontend: it is plain
HTML, CSS and JavaScript modules, and the backend sends the files.

```bash
git clone https://github.com/poojidthkumar/virtual-teaching-classroom-monitoring.git
cd virtual-teaching-classroom-monitoring
git checkout develop
cp .env.example .env
cd backend
python -m venv venv
source venv/Scripts/activate
python -m pip install -r requirements.txt
python -m app.scripts.create_admin --name "Site Admin" --email admin@example.com
python -m uvicorn app.main:app --port 8000
```

Then open <http://127.0.0.1:8000>. On Linux or macOS use `source venv/bin/activate`.

| In `.env` | Needed for |
|---|---|
| `SECRET_KEY` | Logins. A long random text |
| `LLM_API_KEY` | AI lessons, translations and answers to doubts. Everything else works without it |
| `TTS_ENABLED=true` and internet | Voice of the teacher. Without it the voice of the browser is used |

Never commit `.env`. Without a terminal: double click `LearnX Start.bat` in the main folder.

**Accounts:** the first administrator comes from the command above. The administrator makes teachers and students in the Admin Console.

## 2. Folders and addresses

| Address | Folder | Owner |
|---|---|---|
| `/ui/core/` | `poojidth/m2-dashboard-apis/frontend-structure/` | Poojidth |
| `/ui/design/` | `nandha-kumar/m2-dashboards-ui/wireframes-and-design-system/` | Nandha Kumar |
| `/ui/dashboards/` | `nandha-kumar/m2-dashboards-ui/` | Nandha Kumar |
| `/ui/student/` | `karthikeyan/m2-student-frontend/` | Karthikeyan |
| `/ui/monitoring/` | `girishnath/m2-monitoring-reports-ui/` | Girishnath |

Shared files: `routes.js` (all addresses and menus), `api.js` (requests, login token, errors), `auth.js` and `session.js` (login),
`layout.js` (top bar and menu), `notice.js` (messages), `learnx.css` (look). A new screen: see `frontend-structure/README.md`.

## 3. How the screens are connected

```mermaid
flowchart LR
  Home --> Login
  Login -->|Teacher| TD[Teacher Dashboard]
  Login -->|Student| SD[My Dashboard]
  Login -->|Admin| AC[Admin Console]
  TD --> SU[Syllabus Upload] --> AI[AI Generation] --> LR[Lesson Review]
  LR -.->|published lesson| SD
  TD --> LM[Live Monitoring] --> RP[Reports & Analytics]
  TD --> CP[Class page]
  SD --> LV[Lesson View] --> V[Lesson video] --> Q[Quiz]
  V --> D[Doubt Solving] --> V
  D -.->|doubt without a name| RP
  AC --> LM
  AC --> RP
```

| Role | Menu |
|---|---|
| Teacher | Dashboard, Syllabus Upload, AI Generation, Lesson Review, Logbook & Tasks, Live Monitoring, Reports & Analytics, Library |
| Student | My Dashboard, Lesson View, Library |
| Admin | Admin Console, Live Monitoring, Reports & Analytics, Library |

A screen of another role sends the user back to the own first screen. Without a login the login page opens first.

## 4. The screens

### 4.1 Home

What LearnX does. The teacher introduces it in English, Tamil or Telugu.

- Address: `/` · Role: Everybody · Code: `home-ui/`
- **Get started** or **Sign in**: Login
- **I am a student / I am a teacher**: the matching introduction

![Home](guide/home.webp)

### 4.2 Login

Role tab, email, password. After the login the first screen of the role opens, or the page that was asked for.

- Address: `/ui/student/login-ui/` · Role: Everybody · Code: `login-ui/`
- **Login**: Teacher Dashboard, My Dashboard or Admin Console

![Login](guide/login.webp)

### 4.3 Teacher Dashboard

Number of courses, waiting lessons, approved lessons and students; all own courses.

- Address: `/ui/dashboards/teacher-dashboard-ui/` · Role: Teacher · Code: `teacher-dashboard-ui/`
- **+ New course**: makes a course
- **Syllabus**: Syllabus Upload
- **Lessons**: Lesson Review
- **Start class**: class page or Live Monitoring
- Picture of a course: its class page

![Teacher Dashboard](guide/teacher-dashboard.webp)

### 4.4 Syllabus Upload

PDF, DOCX, TXT (up to 5 MB) or pasted text becomes units and topics. Topics can be chosen and combined.

- Address: `/ui/dashboards/syllabus-upload-ui/` · Role: Teacher · Code: `syllabus-upload-ui/`
- **Generate lessons with AI**: AI Generation

![Syllabus Upload](guide/syllabus-upload.webp)

### 4.5 AI Generation

Progress of the lessons that the AI writes, and topics that failed.

- Address: `/ui/dashboards/ai-progress-ui/` · Role: Teacher · Code: `ai-progress-ui/`
- **Review lessons**: Lesson Review

![AI Generation](guide/ai-progress.webp)

### 4.6 Lesson Review

Read, change, reject or publish each draft. A published lesson is locked and open for students.

- Address: `/ui/dashboards/lesson-review-approval-ui/` · Role: Teacher · Code: `lesson-review-approval-ui/`
- **Publish** asks for the word PUBLISH

![Lesson Review](guide/lesson-review.webp)

### 4.7 Class page

Cover, announcements, lessons and people of one course.

- Address: `/ui/dashboards/class-page-ui/?course=1` · Role: Teacher, enrolled students · Code: `class-page-ui/`
- **Customize** (teacher): cover
- **Begin** (student): the next lesson

![Class page](guide/class-page.webp)

### 4.8 Logbook & Tasks

Tasks for the teacher or the virtual teacher, and what was done when.

- Address: `/ui/dashboards/logbook-ui/` · Role: Teacher · Code: `logbook-ui/`

![Logbook & Tasks](guide/logbook.webp)

### 4.9 Live Monitoring

Camera picture and the events hand raise, speaking and possible phone use. The detections are demo data until Module 4; the screen says so.

- Address: `/ui/monitoring/live-monitoring-ui/` · Role: Teacher, Admin · Code: `live-monitoring-ui/`
- **Start / Stop monitoring**: the session is saved for the reports

![Live Monitoring](guide/live-running.webp)

### 4.10 Reports & Analytics

Sessions, events and doubts with filters and charts.

- Address: `/ui/monitoring/reports-analytics-ui/` · Role: Teacher, Admin · Code: `reports-analytics-ui/`
- **Open**: one session
- **PDF report, Sessions CSV, Doubts CSV**: export

![Reports & Analytics](guide/reports.webp)

### 4.11 Library

Notes and courses to read online.

- Address: `/ui/student/library-ui/` · Role: All roles · Code: `library-ui/`
- A card opens the document in a new tab

![Library](guide/library.webp)

### 4.12 My Dashboard

Progress, own courses, and courses to enrol in.

- Address: `/ui/student/student-dashboard/` · Role: Student · Code: `student-dashboard/`
- **Continue**: the last lesson at the same line
- **+ Enroll**, **Open course**, **Lessons**

![My Dashboard](guide/student-dashboard.webp)

### 4.13 Lesson View

Outline, transcript, activities and quiz. Choice of teacher, language, speed and timer.

- Address: `/ui/student/student-lesson-view/?course=1&lesson=2` · Role: Student · Code: `student-lesson-view/`
- **Begin lesson / Play**: the lesson video
- **1 min recap**, **Hologram**, **Take the quiz**

![Lesson View](guide/lesson-view.webp)

### 4.14 Lesson video

The 3D teacher explains with pictures and highlighted words. With a timer the next lesson follows by itself; at the end the quiz opens.

- Address: in the Lesson View · Role: Student · Code: `student-lesson-view/video-player.js`
- Space: play or pause; arrows: one sentence back or on; F: full screen; C: captions; M: voice; H: ask a doubt; Esc: close

![Lesson video](guide/lesson-video.webp)

### 4.15 Doubt Solving

The student speaks or types a doubt; the teacher explains the answer on the board.

- Address: in the lesson video · Role: Student · Code: `nandha-kumar/.../doubt-solving-ui/, girishnath/.../ai-answer-bubble/`
- **Replay answer**, **Explain it simpler**, **Resume lesson**

![Doubt Solving](guide/lesson-doubt.webp)

### 4.16 Admin Console: Users

Create, change, disable and delete accounts; records of the database.

- Address: `/ui/dashboards/admin-device-status-ui/` · Role: Admin · Code: `admin-device-status-ui/`
- **+ New user**: teacher or student account

![Admin Console: Users](guide/admin-console.webp)

### 4.17 Admin Console: Devices & AI

State of the database, AI, voice, storage and the classroom devices.

- Address: the second tab · Role: Admin · Code: `admin-device-status-ui/`
- **Full check** asks the AI and the voice service once

![Admin Console: Devices & AI](guide/admin-devices.webp)

## 5. When something does not work

| Seen | Do |
|---|---|
| "This site can't be reached" | The server is not running. Start it (section 1) and keep its window open |
| "address already in use" | An older server is still running. Close it |
| A page is empty after `git pull` | Restart the server, then press Ctrl + Shift + R in Chrome once |
| "The AI teacher is not set up" | `LLM_API_KEY` in `.env`, then restart |
| "The AI teacher is busy" | The free limit of the AI is reached. Wait for the time that is shown |
| No sound at once on Home or Login | Browsers allow sound only after the first click on the page |
| Microphone or camera is blocked | Allow it in the address bar |
| "Something went wrong on the server" | Search the error number in the server window or in `logs/app.log` |
