# error-handling-and-integration

**Owner:** Poojidth Kumar S  
**Module:** M2 - Teacher & Student Dashboards  
**Tasks:** M2-P07, M2-P08, M2-P09

Global error banner + 401 redirect, E2E bindings, CORS fixes

## M2-P07: error banner, waiting line, end of the session

The code is in `frontend-structure/js/`, because every screen uses it without own code:

| File | What it does |
|---|---|
| `notice.js` | Banner above everything (also the full-screen video), waiting line at the top for a request longer than 0.35 s |
| `session.js` | Warning five minutes before the session ends with "Stay signed in"; a logout in one tab ends the others |
| `api.js` | Calls them: server not reachable, error 500 with its number, 401 to the login page and back to the same page after it |
| `backend/app/api/auth.py` | `POST /api/auth/renew`: new token for the same login, for at most 12 hours |

- Server not reachable: the page asks `/health` every 4 seconds and says when LearnX is back.
- Expected answers (wrong field, AI limit, not allowed) stay with the screen, next to the place they belong to.
- Work in the background (voice, translation, saving the place) uses `{ quiet: true }` and shows no waiting line.

Tests: `backend/tests/test_session_renew.py` and headless Chrome.

## M2-P08: the screens and the API together

| Test | What it proves |
|---|---|
| `backend/tests/test_ui_bindings.py` | Every request in the page scripts has an endpoint with the same method; every page, script, style and picture that is named exists; every menu entry opens |
| `backend/tests/test_full_flow.py` | Admin creates a teacher and a student, the teacher makes and publishes a lesson, the student learns, asks and completes, both see it in the reports; other roles are refused; a disabled account is out at once |
| Headless Chrome at 360 px | The same flow by clicking through all screens, no console error |

Both tests run with `pytest`, so a new request without an endpoint is found at once. The AI was a test double.

## M2-P09: CORS, payload validation, broken links

| Defect | Fix |
|---|---|
| A number over 64 bits in an address or a body gave error 500 | 422 with a clear message (`app/core/errors.py`) |
| `ALLOWED_ORIGINS` with a `/` at the end did not work, without any message | The `/` is ignored (`app/main.py`) |
| A form error was shown only as "Request validation failed" | The first problem is shown in words (`js/api.js`) |

No broken link was found. Tests: `backend/tests/test_payloads.py` (wrong ids and bodies for every endpoint and role, CORS on 200, 401,
403, 404, 422 and 500, other websites refused) and `backend/tests/test_ui_bindings.py` (links, scripts, styles, pictures).

## Checklist
- [x] M2-P07 (Under Review)
- [x] M2-P08 (Under Review)
- [x] M2-P09 (Under Review)

Commit format: `M2-P07: short message`
