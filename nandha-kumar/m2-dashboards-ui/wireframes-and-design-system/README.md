# M2-N01: Wireframes & CSS design system

Shared look for all 10 LearnX Module 2 screens. Layout follows the approved
wireframe in `docs/wireframes/learnx-interactive-wireframe.html`.

| File | Purpose |
|---|---|
| `css/learnx.css` | Design tokens (colours, type, spacing), buttons, forms, role tabs, cards, badges, tables, alerts, spinner, app shell (top bar + sidebar), responsive rules |
| `img/learnx-mark.svg` | LearnX logo mark: compact Academy Badge (graduation cap on a hologram projector) for the favicon, top bars and other small spots |
| `img/logo-mark.svg` | Same picture under the old name, kept only for old links. New code uses `learnx-mark.svg`, because browsers may still hold the old logo under this name |
| `img/logo-badge.svg` | Full LearnX Academy Badge with "LEARNX" and "VIRTUAL TEACHING" around the ring, for large spots (login, lesson start screen, style guide) |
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

## UI upgrade, phase 2: phones and keyboard (22-12-2026)

- Up to 900 px wide the sidebar is a drawer opened by the menu button. It closes with
  Escape, a tap outside or the button, and the page behind it cannot take focus.
- No screen scrolls sideways at 360 px (the teacher screens were 811 px wide before).
  Wide tables scroll inside their own card.
- Phones get two stat cards per row and touch targets of at least 32 px; the login form
  comes right after a short brand strip.
- "Skip to content" is the first Tab stop, and arrow keys move between the review filters.

Checked in headless Chrome: 360 px overflow on all screens; login, filter, open and approve
a lesson with the keyboard only; Lighthouse 99-100 in all three categories on every screen.

Evidence: `../evidence/M2-N01-ui-upgrade-mobile-before-after.png` (top row before) and
`../evidence/M2-N01-ui-upgrade-drawer.png`.

Implemented by Poojidth Kumar S (guide approved).
