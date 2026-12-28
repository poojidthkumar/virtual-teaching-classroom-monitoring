# testing

**Owner:** Girishnath E  
**Module:** M2 - Teacher & Student Dashboards  
**Tasks:** M2-G09, M2-G10

Mock session data tests, zero console errors

## M2-G09: filters with mock session data

`mock-reports.json` holds 15 invented sessions (13 camera, 2 demo) of three courses and 9 doubts, in the format of `GET /api/reports`.
It is used only by the tests and is never loaded by the website.

```bash
node --test girishnath/m2-monitoring-reports-ui/testing/report-filters.test.mjs
```

| Checked | Result |
|---|---|
| Course, From, To, Session, Demo sessions, and several together | Lists, totals and doubts are right; the first and last day are included |
| From after To, unknown course, no result | Clear message, no error |
| One session | Totals and doubts of this session only; "Show all sessions" brings the rest back |
| More than 12 sessions | The chart shows the last 12 and says so; the table shows all |
| Text with `<b>`, quotes, Tamil, a formula | Shown as text; safe in the CSV file |

The same cases were run in headless Chrome with this data in place of the server answer (`evidence/M2-G09-*.png`).
Live Monitoring was tested with demo detections in M2-G06; detections of a real camera come with Module 4.

## Checklist
- [x] M2-G09 (Under Review)
- [ ] M2-G10

Commit format: `M2-G09: short message`
