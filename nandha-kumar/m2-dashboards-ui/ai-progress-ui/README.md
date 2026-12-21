# AI Generation Progress UI (M2-N04)

URL: `/ui/dashboards/ai-progress-ui/?job=<id>` or `?course=<id>` (latest job). Teacher only.

Checklist from the wireframe flow Read → Topics → Explanations, with a progress bar,
the topic being written now, and counts (topics, drafted, failed). Polls
`GET /api/teacher/generation-jobs/{id}` (M2-P03) every 1.5 s and stops when the job is
completed or failed. When finished: "Review lessons" (enabled once M2-N05 exists) and
"Back to syllabus".

Implemented by Poojidth Kumar S (guide approved).
