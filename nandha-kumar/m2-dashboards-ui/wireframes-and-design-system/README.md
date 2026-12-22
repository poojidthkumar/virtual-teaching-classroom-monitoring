# M2-N01: Wireframes & CSS design system

Shared look for all 10 LearnX Module 2 screens. Layout follows the approved
wireframe in `docs/wireframes/learnx-interactive-wireframe.html`.

| File | Purpose |
|---|---|
| `css/learnx.css` | Design tokens (colours, type, spacing), buttons, forms, role tabs, cards, badges, tables, alerts, spinner, app shell (top bar + sidebar), responsive rules |
| `img/logo-mark.svg` | LearnX logo mark (hologram pyramid X, AI teacher, detection corners) |
| `fonts/` | PT Serif Regular and Bold (SIL OFL), bundled for offline use |
| `styleguide.html` | Every component on one page, plus the screen-to-task map |

Use in any screen:

```html
<link rel="stylesheet" href="/ui/design/css/learnx.css">
```

Open the style guide while the backend is running: <http://127.0.0.1:8000/ui/design/styleguide.html>

Brand: indigo `#6366F1`, cyan `#06B6D4`, ink `#1E293B`, white background, PT Serif.

## UI upgrade, phase 1 (22-12-2026)

Applied from the team UI/UX checklist. Only `learnx.css` and the fonts changed, so every
screen gets the upgrade; class names and element ids used by the scripts are unchanged.

- Status text colours (`--lx-*-ink`) meet WCAG AA 4.5:1 on the light badge and alert backgrounds.
- Motion tokens, page entrance (sections rise in one after another), card lift and button
  light sweep on hover, active-menu gradient marker, gradient line under the top bar.
- `.lx-skeleton` loading placeholders and `.lx-glass` panel (monitoring and hologram screens only).
- `prefers-reduced-motion: reduce` switches every animation off.
- PT Serif is served as a Latin-subset WOFF2 (62 KB for both weights instead of 700 KB).

Lighthouse (mobile preset: slow 4G, 4x CPU slowdown), every ready screen:

| Screen | Performance | Accessibility | Best practices |
|---|---|---|---|
| Login | 99 | 100 | 100 |
| Teacher dashboard | 100 | 100 | 100 |
| Syllabus upload | 100 | 100 | 100 |
| Lesson review | 100 | 100 | 100 |
| Live monitoring | 99 | 100 | 100 |
| Student dashboard | 100 | 100 | 100 |

Before the change the login page scored 69 for performance (largest paint 5.0 s, now 1.7 s)
and five screens failed the colour-contrast check.

Evidence: `../evidence/M2-N01-ui-upgrade-*.png`.

Implemented by Poojidth Kumar S (guide approved).
