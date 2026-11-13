# Image theme for the report

All generated images (`report/` here and `../architecture/report/`) follow this theme. Use it for any new figure.

## Colours

| Role | Colour | Used for |
|---|---|---|
| Page | `#ffffff` | Image background (no dark backgrounds) |
| Panel | `#f6f8fa`, border `#d0d7de`, 2 px, rounded | Code, terminal output, JSON |
| Text | `#1f2328` | Body text |
| Muted | `#57606a` | Footnotes, assertion messages, comments |
| Red | `#b22222` | Failing test, data that leaves the computer, private data |
| Red highlight | `#fde8e8` | Highlighted line (private data, relevant source line) |
| Green | `#006400` | Passing test (control), flows from the browser |
| Amber | `#9a6700` | Skipped test |
| Blue | `#4682b4` | Commands, flows inside the server |
| Trust boundary (DFDs) | fill `#e3f4fc`, dashed border `#8fa3b0` | Local deployment |

Red, green and blue are the same as in the data flow diagrams, so a red line in a DFD and a red line in a test run mean the same thing: something that should not happen.

## Type

- Code, terminal and JSON: Menlo 26 px (monospace).
- Titles: Helvetica bold 30 px, above the panel. Footnotes: Helvetica 26 px, muted, below the panel.
- DFDs: Helvetica, 30 px nodes and 27 px labels (`architecture/report/*.dot`).

## Rules

- Every line shown comes from a file (captured output, JSON, source, evidence record). Titles and footnotes are the only hand-written text, and the footnote says what the image is a rendering of.
- Highlight only what the caption talks about.
- No dark screenshots of editors or terminals. Re-render them with `render.py` or retake them in a light theme.
- Real screenshots of Khoj's web interface (`ui/`) are kept as they are: changing them would change the evidence.
