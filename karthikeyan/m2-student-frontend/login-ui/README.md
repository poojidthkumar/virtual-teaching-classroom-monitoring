# Login UI (M2-K01, M2-K02)

URL: <http://127.0.0.1:8000/> (redirects to `/ui/student/login-ui/`)

| File | Purpose |
|---|---|
| `index.html` | Two-half layout from the wireframe: LearnX summary on the left, login panel on the right |
| `login.css` | Login-only layout; shared styles come from the design system (M2-N01) |
| `login.js` | Role tabs (Teacher / Student / Admin, arrow keys work), show/hide password, validation matching the backend rules |

**M2-K01:** UI, role tabs and input validation (email format, password 8 to 72 bytes).

**M2-K02:** Sends `POST /api/auth/login` through the shared API helper, checks that the
account's role matches the selected tab, saves the session, and redirects to the
`?next=` page or the role's home screen. Shows the API message for wrong password (401)
and disabled account (403), and a warning after an expired session.

Implemented by Poojidth Kumar S (guide approved).
