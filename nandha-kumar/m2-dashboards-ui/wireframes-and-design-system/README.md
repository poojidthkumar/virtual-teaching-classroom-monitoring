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

Implemented by Poojidth Kumar S (guide approved).
