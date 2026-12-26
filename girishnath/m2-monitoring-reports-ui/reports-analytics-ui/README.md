# Reports & Analytics UI (M2-G04, M2-G05)

URL: `/ui/monitoring/reports-analytics-ui/` (Teacher and Admin only)

| File | Content |
|---|---|
| `index.html`, `reports.css`, `reports.js` | M2-G04: filters (course, dates, session), totals, session records, one session in detail (SRS UC-05), doubts log with answers |
| `charts.js` | M2-G05: events per session (stacked columns) and doubts by topic (bars). SVG, no library, tooltips for mouse and keyboard |
| `data.js` | Data shape, filter and totals. **Sample sessions until M2-G06**; the page shows a "Sample data" label |

- A column or "Open" in the table chooses a session. Totals, doubts and the second chart then show only this session.
- The columns show the last 12 sessions; the table shows all.
- Event names are those of `shared/event-schema.json`. Phone use is written as "possible", as in the SRS. No student names are shown.
- The three event colours are those of Live Monitoring and were checked for colour-blind readers.

## Checklist
- [x] M2-G04
- [x] M2-G05
- [ ] M2-G06: replace `loadReports()` in `data.js` with the API; the shape is described there
- [ ] M2-G08

Implemented by Poojidth Kumar S (guide approved).
