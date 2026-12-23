# Online hosting (Render)

`render.yaml` in the repository root describes the server: one Python process, a 1 GB disk for the
database and the teacher's voice files, and HTTPS from Render. Checked on 23-12-2026 with the same
install and start commands in a clean environment. It has not been deployed on Render yet.

Cost on 23-12-2026: about 7.25 US dollars a month (7 for the server, 0.25 for the disk), before tax.
See <https://render.com/pricing>. The free plan has no disk: the database would be lost at every restart.

## 1. Prepare on your computer

From `backend/`, with internet:

```bash
python -m app.scripts.prepare_voices
```

It stores every sentence of the approved lessons in `media/speech`. The voice service often refuses
hosting companies, so the server should bring its own voice files. It can be stopped and started again.
Lessons approved later on the server may use the browser's voice until their files are copied too.

## 2. Create the server

1. Sign in to Render with GitHub. Give it access to this repository only.
2. New > Blueprint > choose the repository. Render reads `render.yaml`.
3. Enter `LLM_API_KEY` when asked. `SECRET_KEY` is made by Render.
4. Apply, and wait until `/health` answers.

## 3. Copy the lessons and voices

Add your SSH key in the Render account settings, stop the local server, then from `backend/`
(the SSH address is on the service page, Connect > SSH):

```bash
scp -s dev.sqlite3 YOUR_SERVICE@ssh.singapore.render.com:/opt/data/learnx.sqlite3
scp -s -r media/speech YOUR_SERVICE@ssh.singapore.render.com:/opt/data/
```

Restart the service in the Render dashboard.

## 4. Accounts (before you share the address)

The copied database holds the test accounts. In the Render Shell:

```bash
cd backend
python -m app.scripts.manage_user --list
python -m app.scripts.manage_user --email teacher@example.com --new-password
python -m app.scripts.manage_user --email test@example.com --disable
python -m app.scripts.manage_user --email priya@example.com --name "Priya S" --role student
```

## What protects the server

| Risk | Protection |
|---|---|
| A stranger makes a teacher account | Registration is closed when `APP_ENV` is not `development` |
| Password guessing | 8 failed logins for an account, then 15 minutes wait (`login_limit.py`) |
| A forged login token | The server does not start with a default or short `SECRET_KEY` |
| Error details, API description | `DEBUG` must be false; `/docs` is off |
| Foreign scripts, page in a frame | Content-Security-Policy and other headers (`security_headers.py`) |
| Keys on GitHub | `render.yaml` has no secret; `.env` is ignored |

## Limits

- One process only, because of SQLite and the login limit. For many classes use MySQL.
- An account can be locked for 15 minutes by somebody who keeps typing wrong passwords for it.
- Student data: use names and emails only with permission, and turn the server off after the project.
- The hologram demo in college should still run on the laptop, so it does not depend on the server.

Implemented by Poojidth Kumar S (guide approved).
