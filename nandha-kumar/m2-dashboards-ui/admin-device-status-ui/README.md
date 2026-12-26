# Admin console (M2-N08)

URL: `/ui/dashboards/admin-device-status-ui/` (administrator only; create one with `python -m app.scripts.create_admin`)

| Tab | Content | Files |
|---|---|---|
| Users | Search, create, edit, disable, new password, delete | `users.js` |
| Devices & AI | Database, AI, voice, storage, Google Sheet; camera, microphone, speaker, fan with "Check now" | `devices.js` |
| Database | Create, read, update and delete records of all other tables | `tables.js` |

`form.js` is the shared input window, `admin.js` the tabs. APIs: `backend/app/api/{admin,admin_data,devices}.py`.

Safety rules of the database tab:
- Accounts are changed only in "Users", so a password hash is never shown and no administrator can be locked out.
- Every value is checked against its column. Links to missing records and duplicates are refused.
- `id`, times and the file name of a cover are read only. Lesson content must stay a valid lesson package.
- Deleting asks a security question. Records that belong to the deleted one are deleted too.
- Every change is written to the server log. AI keys and models stay in `.env`.

## Checklist
- [x] M2-N08

Implemented by Poojidth Kumar S (guide approved).
