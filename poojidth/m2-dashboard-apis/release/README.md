# Release v2.0-M2

**Owner:** Poojidth Kumar S  
**Module:** M2 - Teacher & Student Dashboards  
**Tasks:** M2-P10 (planned 31-12)

The tag is made only after the walkthrough with the Project Guide (M2-N10).

## Before the tag

- [x] 38 of the 40 Module 2 tasks are in `develop` (all except M2-N10 and M2-P10)
- [x] Backend tests: 259 passed, 1 skipped (28-12-2026; the skipped one needs a computer with a window system)
- [x] All screens opened with and without data: no console errors (28-12-2026)
- [ ] M2-N10: walkthrough and sign-off by the Project Guide, sheet in `nandha-kumar/m2-dashboards-ui/responsive-fixes-and-signoff/`
- [ ] Corrections of the guide merged into `develop`
- [ ] Tests repeated on the final `develop`
- [ ] `develop` merged into `main` by pull request

## Make the tag

```bash
git checkout main
git pull origin main
git tag -a v2.0-M2 -m "Module 2: teacher and student dashboards"
git push origin v2.0-M2
```

## Release notes

- **Teacher:** dashboard, syllabus upload, AI generation progress, lesson review and approval, class page, logbook
- **Student:** login, dashboard with progress, lesson view with the 3D teacher in English, Tamil and Telugu, quiz, library
- **Doubt solving:** by voice or text inside the lesson video, with follow-up doubts
- **Monitoring:** live view with demo detections, reports with filters, charts, PDF and CSV
- **Administrator:** accounts, devices and AI status, database records

**Not in this release:** camera detections (Module 4) and the hologram fan (Module 3). Live Monitoring uses demo detections.

## Checklist
- [ ] M2-P10

Commit format: `M2-P10: short message`
