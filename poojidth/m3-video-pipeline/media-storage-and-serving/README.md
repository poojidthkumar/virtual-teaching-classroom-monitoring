# Media storage and video serving

**Owner:** Poojidth Kumar S  
**Module:** M3 - AI Virtual Teacher & Hologram Display  
**Tasks:** M3-P01, M3-P06

## M3-P01: storage directory and serving endpoints

One MP4 for each approved lesson, on the disk of the LearnX computer: `backend/media/videos/lesson-<id>-<time the lesson was made>.mp4`.
The folder is made at the first upload and is never committed (`.gitignore`). `VIDEO_DIR` in `.env` chooses another folder.

| Endpoint | Purpose |
|---|---|
| `PUT /api/teacher/lessons/{id}/video` | Store or replace the video (form field `file`). Own, approved lesson; MP4 up to 500 MB. 409 not approved or being played, 413 too large, 422 not an MP4 |
| `DELETE /api/teacher/lessons/{id}/video` | Remove the video (204) |
| `GET /api/lessons/{id}/video` | `url`, `size_bytes`, `saved_at`. Teacher of the course, or enrolled student. 404 without a video |
| `GET /api/lessons/{id}/video/file?ticket=...` | The MP4, also in parts (`Range`), so a player can jump to any time |

**Play it:** ask for `GET /api/lessons/{id}/video` with the login token and put `url` in `<video src>`. A `<video>` element cannot
send the login token, so the address holds a ticket: for one user and one lesson, 4 hours. Ask again for a new one.

- A student who leaves the course, or a disabled account, cannot use an old address
- A new video is written completely before it replaces the old one
- The videos of a course are deleted with the course

Code: `backend/app/services/videos.py`, `backend/app/api/videos.py`, `backend/app/core/security.py` (ticket)  
Tests: `backend/tests/test_videos.py`

Checked 29-12-2026 in Chrome with a test pattern (1280x720, 60 s, 22 MB): plays, and a jump to 0:45 loads the file from there on, not from the start.
A real lesson video follows with M3-P03 and M3-P04; the Lesson View does not use these endpoints yet.

![Playback check](../evidence/M3-P01-play-and-jump.png)

## Checklist
- [x] M3-P01
- [ ] M3-P06

Commit format: `M3-P01: short message`
