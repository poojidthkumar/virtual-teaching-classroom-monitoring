# Live Monitoring UI (M2-G01, M2-G02, M2-G03)

URL: `/ui/monitoring/live-monitoring-ui/` (Teacher and Admin only)

## M2-G01: Layout for the Live Monitoring & Analytics screens

Follows the wireframe tab "Classroom Live Camera & CV Analytics" and uses the shared
design system (M2-N01) and app shell (M2-P01).

### Live Monitoring screen

| Region | Content | Filled in |
|---|---|---|
| A | Live camera frame with detection boxes, session timer | M2-G02 |
| B | Counters: hand raises, speaking, phone use, students in view | M2-G02 |
| C | Live event log sidebar with type filters (hand raise, speaking, phone) | M2-G03 |
| D | Behaviour timeline; click a point to see the evidence snapshot | M2-G06 |

Desktop: camera and counters on the left, event log on the right, timeline full width.
Below 1100 px the regions stack in the order A, B, C, D.

### Reports & Analytics screen (`reports-analytics-ui/`)

| Region | Content | Filled in |
|---|---|---|
| Filters | Course, date range, session | M2-G04 |
| Session records | Table of past sessions with event totals | M2-G04 |
| Charts | Events per session, doubts by topic | M2-G05 |
| Doubts log | Student questions and AI answers | M2-G04 |
| Export | PDF / CSV buttons | M2-G08 |

Implemented by Poojidth Kumar S (guide approved).
