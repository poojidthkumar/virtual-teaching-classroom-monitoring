# M2-P01: Frontend structure, routing & API service helper

LearnX uses plain HTML, CSS and JavaScript modules (no build step). The
FastAPI backend serves every member's Module 2 folder, so the UI and the API
share one origin and need no CORS setup in the classroom.

## URL map (served by `backend/app/main.py`)

| URL prefix | Repository folder | Owner |
|---|---|---|
| `/ui/core/` | `poojidth/m2-dashboard-apis/frontend-structure/` | Poojidth (this task) |
| `/ui/design/` | `nandha-kumar/m2-dashboards-ui/wireframes-and-design-system/` | Nandha (M2-N01) |
| `/ui/dashboards/` | `nandha-kumar/m2-dashboards-ui/` | Nandha |
| `/ui/student/` | `karthikeyan/m2-student-frontend/` | Karthikeyan |
| `/ui/monitoring/` | `girishnath/m2-monitoring-reports-ui/` | Girishnath |

`GET /` opens the home page (`/ui/student/home-ui/`).

## Files

| File | Purpose |
|---|---|
| `js/routes.js` | Every screen URL in one place, sidebar menu per role, home screen per role |
| `js/api.js` | `api.get/post/patch/put/del/upload`: adds the Bearer token, sends and parses JSON, turns `{detail, request_id}` errors into `ApiError`, logs out on 401; shows the waiting line and global errors |
| `js/notice.js`, `js/session.js` | M2-P07: banner, waiting line, warning before the session ends |
| `js/auth.js` | Save / read / clear the login session, `requireRole()` guard, `logout()` |
| `js/layout.js` | App shell: top bar (logo, role, user, logout) and role-based sidebar |

## A new screen

```html
<link rel="stylesheet" href="/ui/design/css/learnx.css">
<main id="lx-main">...</main>
<script type="module">
  import { requireRole } from "/ui/core/js/auth.js";
  import { renderShell } from "/ui/core/js/layout.js";
  import { api } from "/ui/core/js/api.js";
  const user = requireRole("teacher");
  if (user) renderShell({ user, active: "liveMonitoring", title: "Live Monitoring" });
</script>
```

When a screen's task is done, set `ready: true` for it in `js/routes.js`.

## Run

```bash
cd backend
uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000/> (home page) and <http://127.0.0.1:8000/ui/design/styleguide.html>.
