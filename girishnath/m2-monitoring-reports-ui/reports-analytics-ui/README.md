# Reports & Analytics UI (M2-G04, M2-G05, M2-G06)

URL: `/ui/monitoring/reports-analytics-ui/` (Teacher and Admin only)

| File | Content |
|---|---|
| `index.html`, `reports.css`, `reports.js` | M2-G04: filters (course, dates, session), totals, session records, one session in detail (SRS UC-05), doubts log with answers |
| `charts.js` | M2-G05: events per session (stacked columns) and doubts by topic (bars). SVG, no library, tooltips for mouse and keyboard |
| `export.js` | M2-G08: PDF report, Sessions CSV, Doubts CSV. All three hold what the filters show now |
| `data.js` | M2-G06: data of `GET /api/reports`, filter and totals |

- Demo sessions (invented detections) carry a label. They are left out as soon as there is a session with the real camera feed; the box "Demo sessions" brings them back.
- A teacher can remove an own session with its events, after a security question.
- PDF: the browser makes it in its print window ("Save as PDF"), because it draws Tamil and Telugu letters correctly. All answers are opened on paper.
- CSV: UTF-8 with a mark, so Excel shows Tamil. A text that starts like a formula (`=`, `+`, `-`, `@`) gets an apostrophe, so Excel does not run it.
- A column or "Open" in the table chooses a session. Totals, doubts and the second chart then show only this session.
- The columns show the last 12 sessions; the table shows all.
- Event names are those of `shared/event-schema.json`. Phone use is written as "possible", as in the SRS. No student names are shown.
- The three event colours are those of Live Monitoring and were checked for colour-blind readers.

## Checklist
- [x] M2-G04
- [x] M2-G05
- [x] M2-G06
- [x] M2-G08 (Under Review)

Implemented by Poojidth Kumar S (guide approved).
