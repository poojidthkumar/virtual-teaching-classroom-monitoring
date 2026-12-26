# Library (review 3)

URL: `/ui/student/library-ui/` (student, teacher, administrator). Shows the documents of https://reading-room-12229.web.app/

- `GET /api/library` reads the page "All documents" of the website once an hour, so new documents appear by themselves.
- Without internet, or if the page changes its form, the stored list `backend/app/services/library_documents.json` is used.
- A document opens on the website in a new tab. Teachers can also add its link to a lesson as a reference.

Implemented by Poojidth Kumar S (guide approved).
