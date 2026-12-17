# Project rules for Claude

Project: Intelligent Virtual Teaching and Classroom Monitoring System Using Generative AI, Computer Vision, and Holographic Display Technology (Team 01, RKM Polytechnic College).

- Follow the project docs (Synopsis, SRS, SDD, Task Plan) strictly. Do not add features outside them.
- All code, comments, commit messages and error messages must be in professional English.
- When fixing a bug, change only the lines needed for the fix.
- Backend: FastAPI + SQLAlchemy 2.0 in backend/app, tests in backend/tests (pytest). Run pytest before finishing.
- Error responses use {"detail", "request_id"}. Role guards use require_roles().
- Never commit .env, *.sqlite3, logs/, uploads/ or runtime output files.
- Branch from develop; open PRs with base develop.
