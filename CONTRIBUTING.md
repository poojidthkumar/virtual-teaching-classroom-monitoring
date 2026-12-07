# Contributing - Team 01 workflow

## Branches
- `main` : stable, demo-ready. PR only.
- `develop` : everyone merges here first.
- `feature/<task-id>-<short-name>` : one branch per task, example `feature/m1-n02-upload-handler`

## Daily routine
```bash
git checkout develop
git pull origin develop
git checkout -b feature/m1-n02-upload-handler
# ...work inside YOUR folder only...
git add .
git commit -m "M1-N02: Add syllabus upload handler with PDF/DOCX validation"
git push origin feature/m1-n02-upload-handler
```
Then open a Pull Request into `develop`, ask 1 teammate to review, merge.

## Rules
1. Work only in your own folder. `shared/` and `docs/` need all-member review.
2. Commit message starts with the task ID.
3. Never commit `.env`, API keys, trained models (`.pt`, `.onnx`), videos, or raw datasets. Share those through Google Drive and put the link in your module README.
4. Pull `develop` before starting work every day.
5. Poojidth tags releases: `v1.0-M1`, `v2.0-M2`, `v3.0-M3`, `v4.0-M4`, `v5.0-FINAL`.
