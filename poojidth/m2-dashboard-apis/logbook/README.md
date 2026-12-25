# Logbook in a Google Sheet

LearnX writes every step of all teachers and of the virtual teacher into a logbook. With these steps it is copied to one
Google Sheet. It is needed once, on the computer that runs the backend.

1. Open https://sheets.new and name the sheet "LearnX Logbook".
2. Extensions > Apps Script. Delete the text there and paste `Code.gs` from this folder.
3. Make a key: `python -c "import secrets; print(secrets.token_urlsafe(24))"`. Put it into `KEY` in the script and save.
4. Deploy > New deployment > type "Web app". Execute as: **Me**. Who has access: **Anyone**. Deploy, allow the access and
   copy the Web app URL (it ends with `/exec`).
5. In `.env`:

   ```
   LOGBOOK_SHEET_URL=https://script.google.com/macros/s/.../exec
   LOGBOOK_SHEET_KEY=the key from step 3
   ```
6. Restart the backend. The sheets "Logbook" and "Tasks" appear, and the page Logbook shows "Open the Google Sheet".
7. Share the sheet with the teachers as **Viewer**.

Good to know

- "Anyone" is needed because the server has no Google account. Without the key the script writes nothing. Never commit the key.
- Without internet the entries stay in the database and are sent later. An entry is never written twice.
- The copy goes one way: a change in the sheet does not change LearnX.
- Student names are not written into the logbook.
- After a change in `Code.gs`: Deploy > Manage deployments > Edit > New version. The URL stays the same.
