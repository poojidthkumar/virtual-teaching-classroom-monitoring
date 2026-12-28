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

## Checklist
- [x] M2-P07 (Under Review)
- [ ] M2-P08
- [ ] M2-P09

Commit format: `M2-P07: short message`
