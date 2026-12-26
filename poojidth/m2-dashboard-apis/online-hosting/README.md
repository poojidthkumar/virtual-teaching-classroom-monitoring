# LearnX online (free, from the laptop)

The server runs on the laptop. A Cloudflare Quick Tunnel gives it an HTTPS address that only the
people you name can open, with a one-time PIN sent to their email. The lessons, voices and
accounts stay on the laptop.

## Without a terminal

Double click **`LearnX Start.bat`** in the main folder of the project.

| Button | What it does |
|---|---|
| Go online | Write the emails, press it, and send the link that appears. The first time it installs Cloudflare Tunnel |
| Only this laptop | Starts LearnX and opens it in the browser |
| Stop | Ends the server and the link. Closing the window does the same |
| New administrator account | Needed once. Other accounts: sign in as administrator, Admin Console, Users |

The rest of this page does the same in a terminal. Code: `backend/app/scripts/online_window.py`.

## Once

```bash
winget install Cloudflare.cloudflared
```

Close the terminal, open a new one, and check `cloudflared --version` (2026.9.3 or newer).

Give the accounts strong passwords and disable the test accounts, from `backend/`:

```bash
python -m app.scripts.manage_user --list
python -m app.scripts.manage_user --email teacher@example.com --new-password
python -m app.scripts.manage_user --email test@example.com --disable
```

## Each time

Stop the normal server, then from `backend/`:

```bash
python -m app.scripts.go_online guide@example.com priya@example.com
```

Share the `https://....trycloudflare.com` address from the output. Ctrl+C takes the site offline.
To let another person in, stop it and start it again with their email; the address changes.

## What protects the site

| Risk | Protection |
|---|---|
| Strangers | Only named emails, with a one-time PIN. The script does not start without emails |
| A stranger makes a teacher account | Registration is closed when `APP_ENV` is not `development` |
| Password guessing | 8 failed logins for an account, then 15 minutes wait (`login_limit.py`) |
| A forged login token | `go_online` makes a new `SECRET_KEY` for every run |
| Error details, API description | Debug mode and `/docs` are off |
| Foreign scripts, page in a frame | Content-Security-Policy and other headers (`security_headers.py`) |

## Limits

- Cloudflare offers Quick Tunnels for testing and development, without an uptime guarantee.
- The laptop must stay on, awake and connected. The address is new after each start.
- For the hologram demo in college use `http://127.0.0.1:8000` on the laptop; it needs no tunnel.
- `python -m app.scripts.prepare_voices` stores all voices beforehand, for a demo with weak internet.
- Use student names and emails only with permission.

Checked with a stand-in for cloudflared; the real tunnel was not opened in the test environment.

Implemented by Poojidth Kumar S (guide approved).
