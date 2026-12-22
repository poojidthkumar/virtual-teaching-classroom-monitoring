# Fonts

PT Serif (Regular, Bold) by ParaType, licensed under the SIL Open Font License 1.1.
Bundled locally so the app works without an internet connection in the classroom.

The `.woff2` files are a Latin subset of the same fonts (about 30 KB each instead of
350 KB), made with `pyftsubset ... --flavor=woff2`. Browsers load them first; the
`.ttf` files stay as the fallback.
