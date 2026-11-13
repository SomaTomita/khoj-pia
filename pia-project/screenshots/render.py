"""Render every generated image of the report in one theme (see THEME.md).

Every line shown comes from a file: captured pytest/curl output and telemetry JSON (evidence), the
repository source (Appendix 1), or the evidence record of the live web-search runs (Appendix 5).
Nothing is typed in by hand except titles and footnotes.

Run from the repository root:
    .venv/bin/python pia-project/screenshots/render.py
"""

import json
import re
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
PIA = ROOT / "pia-project"
RAW = PIA / "evidence" / "raw"
OUT = Path(__file__).resolve().parent / "report"

# ---------------------------------------------------------------------------------------------
# Theme (THEME.md). Same reds, blues and greens as the data flow diagrams in architecture/report/.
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
CAPTURES = RAW / "2026-11-13-tests"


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


def tests() -> None:
    note = "Rendering of the captured pytest output (original implementation, synthetic data)."
    render(
        "test-n1-web-search-inputs.png",
        [panel("pytest tests/test_pia_web_search_inputs.py -v", pytest_rows("pytest-test_pia_web_search_inputs.txt"))],
        [note, "N1 (Issue 1): one private input next to an unrelated question; the model call is mocked."],
    )
    render(
        "test-memory.png",
        [panel("pytest tests/test_pia_memory.py -v", pytest_rows("pytest-test_pia_memory.txt"))],
        [note, "Issue 2. M0: memory_is_off_for_a_new_user. M4: unauthenticated_request_cannot_read_memories",
         "([False] = anonymous mode off, the control). M5: attached_file_text_is_not_sent_to_memory_extractor."],
    )
    render(
        "test-telemetry.png",
        [panel("pytest tests/test_pia_telemetry.py -v", pytest_rows("pytest-test_pia_telemetry.txt"))],
        [note, "Issue 3. T1: outgoing_telemetry_excludes_identifiers. T2: shared_chat_url_content_is_not_sent.",
         "The upload call is mocked; each test first checks that an upload attempt happened."],
    )
    render(
        "test-suite-all.png",
        [panel("pytest tests/test_pia_*.py -v", pytest_rows("pytest-all.txt"))],
        [note, "The three SKIPPED cases are the live tests W1, W3 and W4 (they need Khoj and Ollama; Appendix 5)."],
    )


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
        "memory-api-lan-read.png",
        [
            panel("Anonymous mode (as in docker-compose.yml)", curl_rows(RAW / "2026-11-09-memory" / "m4_anonymous_capture.txt", True)),
            panel("Control: authentication required", curl_rows(RAW / "2026-11-09-memory" / "m4_auth_capture.txt", False)),
        ],
        ["Rendering of the captured output, 9 Nov 2026, sent from the same machine to its LAN address (not a second device).",
         "Highlighted: stored facts returned without credentials (fictional data)."],
    )


# ---------------------------------------------------------------------------------------------
# Telemetry records received by the local receiver (captured JSON, 5 November)
# ---------------------------------------------------------------------------------------------
def json_rows(event: dict, private: str) -> list[dict]:
    rows = []
    for text in json.dumps(event, indent=2).splitlines():
        rows.append(row(text, RED if private in text else TEXT, highlight=private in text))
    return rows


def telemetry_payloads() -> None:
    captured = json.loads((PIA / "evidence" / "2026-11-05-telemetry-captured-evidence.json").read_text())
    private = "type-2-diabetes"
    note = "Rendering of the JSON received by a local receiver (fictional chat; UUIDs shortened)."
    render(
        "telemetry-shared-view-payload.png",
        [panel("Opening a shared chat: get_shared_chat_history", json_rows(captured["shared_view"], private))],
        [note, "Highlighted: health text from the chat's first message, in the referer."],
    )
    render(
        "telemetry-fork-payload.png",
        [panel("Continuing a shared chat: fork_public_conversation", json_rows(captured["shared_fork"], private))],
        [note, "Highlighted: the same health text, in referer and forked_conversation."],
    )


# ---------------------------------------------------------------------------------------------
# Appendix 1: source excerpts (repository at upstream ae229ca8, src/ unchanged)
# ---------------------------------------------------------------------------------------------
def source_rows(path: str, ranges: list[tuple[int, int]], highlight: set[int], base: Path = ROOT / "src" / "khoj") -> list[dict]:
    lines = (base / path).read_text().splitlines()
    rows = []
    for k, (start, end) in enumerate(ranges):
        if k:
            rows.append(row("   ...", MUTED))
        for n in range(start, end + 1):
            rows.append(row(f"{n:>4}  {lines[n - 1]}", RED if n in highlight else TEXT, highlight=n in highlight))
    return rows


def appendix1() -> None:
    render(
        "appendix1a-query-prompt-source.png",
        [
            panel("src/khoj/processor/conversation/prompts.py",
                  source_rows("processor/conversation/prompts.py", [(805, 819), (843, 848)], {809, 818, 819, 844, 848})),
        ],
        ["Source at upstream commit ae229ca8. Highlighted: the prompt asks for chat-history context and gives",
         "the user's location and name to the step that writes the search queries."],
    )
    render(
        "appendix1b-query-inputs-source.png",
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


def appendix5() -> None:
    render(
        "appendix5-live-web-search-runs.png",
        live_runs(),
        ["From the evidence record of 9 Nov 2026 (gemma3:4b through Ollama, fictional data).",
         "Highlighted: runs whose queries contain the private data looked for. W2 never did and was removed from the suite."],
    )


# ---------------------------------------------------------------------------------------------
# Test source code (the six tests in tests/) and the fictional input file of W3 (Appendix 3)
# ---------------------------------------------------------------------------------------------
def test_sources() -> None:
    tests = ROOT / "tests"
    note = "Source from tests/ in this repository. Highlighted: the privacy assertion of each test."
    render(
        "test-source-issue1-web-search.png",
        [panel("tests/test_pia_web_search_inputs.py  (N1)",
               source_rows("test_pia_web_search_inputs.py", [(62, 98)], {96, 97, 98}, tests))],
        [note],
    )
    render(
        "test-source-issue2a-memory-m0-m4.png",
        [
            panel("tests/test_pia_memory.py  (M0)", source_rows("test_pia_memory.py", [(90, 102)], {100, 101, 102}, tests)),
            panel("tests/test_pia_memory.py  (M4)", source_rows("test_pia_memory.py", [(70, 81)], {78, 79, 80, 81}, tests)),
        ],
        [note],
    )
    render(
        "test-source-issue2b-memory-m5.png",
        [panel("tests/test_pia_memory.py  (M5)", source_rows("test_pia_memory.py", [(117, 147)], {147}, tests))],
        [note],
    )
    render(
        "test-source-issue3a-telemetry-t1.png",
        [panel("tests/test_pia_telemetry.py  (T1)", source_rows("test_pia_telemetry.py", [(32, 81)], {81}, tests))],
        [note],
    )
    render(
        "test-source-issue3b-telemetry-t2.png",
        [panel("tests/test_pia_telemetry.py  (T2)", source_rows("test_pia_telemetry.py", [(136, 173)], {171, 172, 173}, tests))],
        [note],
    )
    render(
        "appendix3-performance-review.png",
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
        "fig2a-build-output.png",
        [panel("Khoj built from source and running (khoj-pia)", text_rows("fig2a-build-output.txt"))],
        [TRANSCRIBED_NOTE, "Analysed upstream commit ae229ca8, build 0.0.0+20d3e47a."],
    )
    render(
        "telemetry-record.png",
        [panel("Server log: a telemetry record of the original implementation", text_rows(
            "telemetry-record.txt", private=["'server_id'", "conversationId="]))],
        [TRANSCRIBED_NOTE, "Highlighted: the account UUID in server_id and the conversation ID in the referer URL."],
    )
    render(
        "fig3-3-prototype-code.png",
        [panel("Prototype: telemetry minimisation in log_telemetry() (src/khoj/utils/helpers.py)", text_rows(
            "fig3-3-prototype-code.txt", private=["safe_properties.pop", "get_server_id()"]))],
        [TRANSCRIBED_NOTE, "Prototype change (not in this repository). Highlighted: removed fields and the installation ID."],
    )
    render(
        "telemetry-prototype-before-after.png",
        [
            panel("Before: original implementation", text_rows(
                "telemetry-pytest-before.txt", red=["FAILED", "AssertionError", "is contained", "[{"], green=["PASSED"])),
            panel("After: with the prototype change", text_rows("telemetry-pytest-after.txt", green=["PASSED", "4 passed"])),
        ],
        [TRANSCRIBED_NOTE, "Run inside the server container (test_telemetry.py, earlier version of the suite with four cases)."],
    )
    render(
        "appendix3-restaurant-queries.png",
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
        "appendix4-searxng-requests.png",
        [panel(p["title"], p["rows"]) for p in panels],
        [TRANSCRIBED_NOTE, "SearXNG debug log, 6 Nov 2026 (memory off): outgoing requests in the order sent; last column is the HTTP status.",
         "Highlighted: requests whose query contains the health condition or the town."],
    )


if __name__ == "__main__":
    tests()
    memory_api()
    telemetry_payloads()
    appendix1()
    appendix5()
    test_sources()
    transcribed()
