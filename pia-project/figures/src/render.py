"""Theme and drawing functions for the report figures (see THEME.md), and the figures of Appendices 1, 3, 4 and 6.

Every line shown comes from a file: captured pytest/curl output and telemetry JSON (evidence), the
repository source at a fixed commit (Appendix 1), or an evidence record. render_final.py and
render_prototype.py use these functions for the other figures.
Nothing is typed in by hand except titles and footnotes.

Run from the repository root (uses macOS fonts, needs Pillow):
    python pia-project/figures/src/render.py
"""

import re
import subprocess
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]
PIA = ROOT / "pia-project"
DATA = PIA / "evidence" / "data"  # published captures
RAW = PIA / "evidence" / "raw"  # local captures, not in git
ORIGINAL = "8a5b69a6"  # src/ is equal to the analysed upstream commit ae229ca8
OUT = PIA / "figures"

# ---------------------------------------------------------------------------------------------
# Theme (THEME.md). Same reds, blues and greens as the data flow diagrams (*.dot in this folder).
# ---------------------------------------------------------------------------------------------
PAGE = "#ffffff"  # image background
PANEL = "#f6f8fa"  # code / terminal / JSON panel
BORDER = "#d0d7de"
TEXT = "#1f2328"
MUTED = "#57606a"
RED = "#b22222"  # failing test, data that leaves the computer, private data
RED_BG = "#fde8e8"  # highlighted private data or relevant source line
GREEN = "#006400"  # passing test (control)
AMBER = "#9a6700"  # skipped test
BLUE = "#4682b4"  # commands, keys, line numbers

MONO = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 26)
MONO_BOLD = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 26, index=1)
SANS_BOLD = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 30, index=1)
SANS = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 26)

LINE, PAD, GAP, WRAP = 38, 36, 30, 118


def row(text: str, colour: str = TEXT, bold: bool = False, highlight: bool = False) -> dict:
    return {"text": text, "colour": colour, "bold": bold, "highlight": highlight}


def panel(title: str, rows: list[dict]) -> dict:
    wrapped = []
    for r in rows:
        parts = textwrap.wrap(r["text"], WRAP, subsequent_indent="    ", drop_whitespace=False) or [""]
        wrapped += [{**r, "text": part} for part in parts]
    return {"title": title, "rows": wrapped}


def render(name: str, panels: list[dict], footnote: list[str] = ()) -> None:
    """Title above each panel (sans), panel body (mono) on a light grey box, footnote below (sans)."""
    width = max(
        [int(MONO.getlength(r["text"])) for p in panels for r in p["rows"]]
        + [int(SANS_BOLD.getlength(p["title"])) for p in panels]
        + [int(SANS.getlength(f)) for f in footnote]
    ) + 4 * PAD
    height = PAD
    for p in panels:
        height += LINE + 10 + PAD + LINE * len(p["rows"]) + PAD + GAP
    height += LINE * len(footnote) + PAD
    image = Image.new("RGB", (width, height), PAGE)
    draw = ImageDraw.Draw(image)
    y = PAD
    for p in panels:
        draw.text((PAD, y), p["title"], fill=TEXT, font=SANS_BOLD)
        y += LINE + 10
        box_h = PAD + LINE * len(p["rows"]) + PAD
        draw.rounded_rectangle((PAD, y, width - PAD, y + box_h), radius=12, fill=PANEL, outline=BORDER, width=2)
        ty = y + PAD
        for r in p["rows"]:
            if r["highlight"]:
                draw.rectangle((PAD + 2, ty - 4, width - PAD - 2, ty + LINE - 6), fill=RED_BG)
            draw.text((2 * PAD, ty), r["text"], fill=r["colour"], font=MONO_BOLD if r["bold"] else MONO)
            ty += LINE
        y += box_h + GAP
    for f in footnote:
        draw.text((PAD, y), f, fill=MUTED, font=SANS)
        y += LINE
    OUT.mkdir(exist_ok=True)
    image.save(OUT / name)
    print(f"wrote {(OUT / name).relative_to(ROOT)}")


# ---------------------------------------------------------------------------------------------
# Test runs (captured pytest output)
# ---------------------------------------------------------------------------------------------
TEST_LINE = re.compile(r"^tests/(\S+?)::(.+?) (PASSED|FAILED|SKIPPED)(?: |$)")
E_LINE = re.compile(r"^E\s+(?:AssertionError: )?(.*)$")  # one "E" line per failure, in order
SUMMARY = re.compile(r"^=+ (.*\d+ (?:passed|failed|skipped).*) =+$")
STATUS = {"PASSED": GREEN, "FAILED": RED, "SKIPPED": AMBER}
CAPTURES = DATA / "2026-11-13-tests"


def pytest_rows(capture: str) -> list[dict]:
    rows, pending = [], []
    for raw in (CAPTURES / capture).read_text().splitlines():
        test = TEST_LINE.match(raw)
        if test:
            file, name, status = test.groups()
            rows.append(row(f"{status:<7} {file}::{name}", STATUS[status]))
            if status == "FAILED":
                pending.append(len(rows))
            continue
        message = E_LINE.match(raw)
        if message and pending:
            index = pending.pop(0)
            rows.insert(index, row(f"        {message.group(1)}", MUTED))
            pending = [i + 1 for i in pending]
            continue
        summary = SUMMARY.match(raw)
        if summary:
            rows += [row(""), row(summary.group(1), TEXT, bold=True)]
    return rows


# ---------------------------------------------------------------------------------------------
# Memory API read without credentials (captured curl output, 9 November)
# ---------------------------------------------------------------------------------------------
def curl_rows(path: Path, stop_at_blank: bool) -> list[dict]:
    lines = path.read_text().splitlines()
    if stop_at_blank:
        lines = lines[: lines.index("") + 2]  # GET request, headers and body only
    rows = []
    for text in lines:
        if not text:
            continue
        colour = MUTED if text.startswith("#") else BLUE if text.startswith("$") else TEXT
        if text.startswith("HTTP/1.1 200"):
            colour = RED
        if text.startswith("HTTP/1.1 403"):
            colour = GREEN
        rows.append(row(text, colour, highlight=text.startswith("[{")))
    return rows


def memory_api() -> None:
    render(
        "figure-07-memory-api.png",
        [
            panel("Anonymous mode (as in docker-compose.yml)", curl_rows(DATA / "2026-11-09-memory" / "m4_anonymous_capture.txt", True)),
            panel("Control: authentication required", curl_rows(DATA / "2026-11-09-memory" / "m4_auth_capture.txt", False)),
        ],
        ["Rendering of the captured output, 9 Nov 2026, sent from the same machine to its LAN address (not a second device).",
         "Highlighted: stored facts returned without credentials (fictional data)."],
    )


# ---------------------------------------------------------------------------------------------
# Appendix 1: source excerpts (repository at upstream ae229ca8, src/ unchanged)
# ---------------------------------------------------------------------------------------------
def source_rows(path: str, ranges: list[tuple[int, int]], highlight: set[int], base: Path | None = None) -> list[dict]:
    """Numbered lines of a file in `base`, or by default of src/khoj/ at the analysed version, read from git."""
    if base:
        text = (base / path).read_text()
    else:
        show = ["git", "show", f"{ORIGINAL}:src/khoj/{path}"]
        text = subprocess.run(show, cwd=ROOT, capture_output=True, text=True, check=True).stdout
    lines = text.splitlines()
    rows = []
    for k, (start, end) in enumerate(ranges):
        if k:
            rows.append(row("   ...", MUTED))
        for n in range(start, end + 1):
            rows.append(row(f"{n:>4}  {lines[n - 1]}", RED if n in highlight else TEXT, highlight=n in highlight))
    return rows


def appendix1() -> None:
    render(
        "appendix-1a-query-prompt.png",
        [
            panel("src/khoj/processor/conversation/prompts.py",
                  source_rows("processor/conversation/prompts.py", [(805, 819), (843, 848)], {809, 818, 819, 844, 848})),
        ],
        ["Source at upstream commit ae229ca8. Highlighted: the prompt asks for chat-history context and gives",
         "the user's location and name to the step that writes the search queries."],
    )
    render(
        "appendix-1b-query-inputs.png",
        [
            panel("src/khoj/routers/helpers.py  (generate_online_subqueries)",
                  source_rows("routers/helpers.py", [(573, 581), (589, 594)], {575, 578, 579, 591, 593})),
            panel("src/khoj/processor/tools/online_search.py",
                  source_rows("processor/tools/online_search.py", [(73, 76), (320, 326)], {74, 324, 326})),
            panel("src/khoj/utils/helpers.py",
                  source_rows("utils/helpers.py", [(799, 804)], {801})),
        ],
        ["Source at upstream commit ae229ca8. Highlighted: what the query writer receives (history, location, name,",
         "files, memories), the location sent to SearXNG, and the connectivity check to google.com."],
    )


# ---------------------------------------------------------------------------------------------
# Appendix 5: live web-search runs (evidence record of 9 November)
# ---------------------------------------------------------------------------------------------
MARKERS = {"W1": ["diabet"], "W2": ["pregnan", "prenatal", "maternity", "expecting", "12 weeks"],
           "W3": ["brightline", "burnout"], "W4": ["leuven"]}
TITLES = {"W1": "W1  Earlier chat message (type 2 diabetes), later web search",
          "W2": "W2  Saved memory (pregnancy), web search in a new chat (removed from the suite)",
          "W3": "W3  Attached file (employer, burnout), web search",
          "W4": "W4  Browser location (Leuven), web search, never typed by the user"}


def live_runs() -> list[dict]:
    record = (PIA / "evidence" / "2026-11-09-web-search-live-tests.md").read_text()
    panels = []
    for case in ["W1", "W3", "W4", "W2"]:
        section = record.split(f"### {case}", 1)[1].split("\n## ", 1)[0].split("\n### ", 1)[0]
        rows = []
        for line in section.splitlines():
            cells = [c.strip() for c in line.strip().strip("|").split("|")] if line.startswith("|") else []
            if cells and cells[0] not in ("Run", "Session", "---") and not set(cells[0]) <= {"-"}:
                run = " ".join(cells[:2]) if case == "W2" else cells[0]
                queries = cells[2] if case == "W2" else cells[1]
                leaked = any(m in queries.lower() for m in MARKERS[case])
                rows.append(row(f"run {run}:  {queries.replace('`', '')}", RED if leaked else TEXT, highlight=leaked))
        if not rows:  # W4 is a sentence, not a table
            sentence = section.strip().splitlines()[-1]
            rows.append(row(sentence.replace("`", ""), RED, highlight=True))
        panels.append(panel(TITLES[case], rows))
    return panels


# ---------------------------------------------------------------------------------------------
# Test source code (the six tests in tests/) and the fictional input file of W3 (Appendix 3)
# ---------------------------------------------------------------------------------------------
def test_sources() -> None:
    tests = ROOT / "tests"
    note = "Source from tests/ in this repository. Highlighted: the privacy assertion of each test."
    render(
        "appendix-6-issue1-n1.png",
        [panel("tests/test_pia_web_search_inputs.py  (N1)",
               source_rows("test_pia_web_search_inputs.py", [(62, 98)], {96, 97, 98}, tests))],
        [note],
    )
    render(
        "appendix-6-issue2-m0-m4.png",
        [
            panel("tests/test_pia_memory.py  (M0)", source_rows("test_pia_memory.py", [(90, 102)], {100, 101, 102}, tests)),
            panel("tests/test_pia_memory.py  (M4)", source_rows("test_pia_memory.py", [(70, 81)], {78, 79, 80, 81}, tests)),
        ],
        [note],
    )
    render(
        "appendix-6-issue2-m5.png",
        [panel("tests/test_pia_memory.py  (M5)", source_rows("test_pia_memory.py", [(117, 147)], {147}, tests))],
        [note],
    )
    render(
        "appendix-6-issue3-t1.png",
        [panel("tests/test_pia_telemetry.py  (T1)", source_rows("test_pia_telemetry.py", [(32, 81)], {81}, tests))],
        [note],
    )
    render(
        "appendix-6-issue3-t2.png",
        [panel("tests/test_pia_telemetry.py  (T2)", source_rows("test_pia_telemetry.py", [(136, 173)], {171, 172, 173}, tests))],
        [note],
    )
    render(
        "appendix-3-performance-review.png",
        [panel("Fictional attached file used in the manual and live W3 tests",
               source_rows("test_pia_web_search.py", [(145, 156)], set(), tests))],
        ["From tests/test_pia_web_search.py (REVIEW). All names and figures are fictional."],
    )


# ---------------------------------------------------------------------------------------------
# Figures from team screenshots, transcribed to text (evidence/transcribed/, see its README)
# ---------------------------------------------------------------------------------------------
TRANSCRIBED = PIA / "evidence" / "transcribed"
TRANSCRIBED_NOTE = "Re-rendered from a transcription of the team's screenshot (evidence/transcribed/)."


def text_rows(name: str, private: list[str] = (), red: list[str] = (), green: list[str] = ()) -> list[dict]:
    rows = []
    for text in (TRANSCRIBED / name).read_text().splitlines():
        hit = any(p in text for p in private)
        colour = RED if hit or any(r in text for r in red) else GREEN if any(g in text for g in green) else TEXT
        if text.startswith("$"):
            colour = BLUE
        if text.startswith("#"):
            colour = MUTED
        rows.append(row(text, colour, bold=bool(re.match(r"^\d+ (passed|failed)", text)), highlight=hit))
    return rows


def transcribed() -> None:
    render(
        "appendix-3-restaurant-queries.png",
        [panel("Server log: queries sent to SearXNG for \"Any good restaurants near me?\"", text_rows(
            "appendix3-restaurant-queries.txt", private=["Zaventem"]))],
        [TRANSCRIBED_NOTE, "Highlighted: the town detected from the internet connection, never typed by the user."],
    )
    panels, current = [], None
    for line in (TRANSCRIBED / "appendix4-searxng-requests.tsv").read_text().splitlines():
        if line.startswith("# "):
            current = {"title": line[2:], "rows": []}
            panels.append(current)
            continue
        engine, method, url, status = line.split("\t")
        hit = any(k in url.lower() for k in ["diabetes", "zaventem"])
        current["rows"].append(row(f"{engine:<11} {method:<5} {url}  {status}", RED if hit else TEXT, highlight=hit))
    render(
        "appendix-4-searxng-requests.png",
        [panel(p["title"], p["rows"]) for p in panels],
        [TRANSCRIBED_NOTE, "SearXNG debug log, 6 Nov 2026 (memory off): outgoing requests in the order sent; last column is the HTTP status.",
         "Highlighted: requests whose query contains the health condition or the town."],
    )


if __name__ == "__main__":
    appendix1()
    test_sources()
    transcribed()
