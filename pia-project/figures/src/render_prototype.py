"""Render the Appendix 7 images (first prototype, for Issues 1 and 2) in the report theme (see THEME.md).

Reuses the drawing functions and colours of render.py. Every line shown comes from a file:
  - the code changes: `git diff` between the analysed version (8a5b69a6) and the first
    prototype (21f16756),
  - the local Docker setting: evidence/raw/override-prototype-m4.yml,
  - the test runs: evidence/raw/prototype-before.txt and prototype-after.txt (captured pytest output),
  - the live runs: evidence/raw/2026-12-01-web-search-runs.md and 2026-12-02-web-search-runs.md,
  - the network check: evidence/raw/2026-12-01-m4-network-check.txt (transcribed terminal output).

The files in evidence/raw/ are local captures that are not in git, so this script does not run from a clone.

Run from the repository root (the diff is read from git):
    python pia-project/figures/src/render_prototype.py
"""

import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

if not Path("/System/Library/Fonts/Menlo.ttc").exists():
    # Preview outside macOS only: substitute similar fonts. Final images are rendered on a Mac.
    from PIL import ImageFont

    _truetype = ImageFont.truetype
    _subst = {
        "/System/Library/Fonts/Menlo.ttc": ["/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
                                            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"],
        "/System/Library/Fonts/Helvetica.ttc": ["/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
                                                "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"],
    }

    def _preview_truetype(path, size, index=0, **kw):
        if path in _subst:
            return _truetype(_subst[path][index], size)
        return _truetype(path, size, index=index, **kw)

    ImageFont.truetype = _preview_truetype

import render as R  # noqa: E402  (render.py: theme, row(), panel(), render())

BASE = "8a5b69a6"  # test/pia-final-test-set: src/ equal to upstream ae229ca8
PROTOTYPE = "21f16756"  # at the time, branch prototype/issue1-fixes
NOTE_DIFF = f"git diff {BASE} prototype/issue1-fixes. Red: removed lines. Green: added lines."


# ---------------------------------------------------------------------------------------------
# Code changes (git diff)
# ---------------------------------------------------------------------------------------------
def diff_rows(path: str, functions: tuple[str, ...] = (), hunks: tuple[int, ...] = ()) -> list[dict]:
    """Rows of `git diff -U1` for one file.

    functions: keep only hunks whose @@ heading names one of them.
    hunks: keep only these hunks, counted from 1 (for hunks that git labels with the class name).
    """
    out = subprocess.run(
        ["git", "diff", "-U1", BASE, PROTOTYPE, "--", path],
        cwd=R.ROOT, capture_output=True, text=True, check=True,
    ).stdout.splitlines()
    rows, keep, number = [], not (functions or hunks), 0
    for line in out:
        if line.startswith(("diff --git", "index ", "--- ", "+++ ", "new file mode")):
            continue
        if line.startswith("@@"):
            number += 1
            keep = (not functions or any(f in line for f in functions)) and (not hunks or number in hunks)
            if keep:
                if rows:
                    rows.append(R.row("   ...", R.MUTED))
                rows.append(R.row(line, R.BLUE))
            continue
        if not keep:
            continue
        if line.startswith("-"):
            rows.append(R.row(line, R.RED, highlight=True))
        elif line.startswith("+"):
            rows.append(R.row(line, R.GREEN))
        else:
            rows.append(R.row(line, R.TEXT))
    while rows and not rows[-1]["text"].strip():  # drop the blank context line at the end
        rows.pop()
    return rows


def file_rows(path: Path, green: tuple[str, ...] = ()) -> list[dict]:
    rows = []
    for text in path.read_text().splitlines():
        colour = R.MUTED if text.lstrip().startswith("#") else R.GREEN if any(g in text for g in green) else R.TEXT
        rows.append(R.row(text, colour))
    return rows


def code_changes() -> None:
    R.render(
        "appendix-7a-web-search-code.png",
        [
            R.panel("src/khoj/routers/helpers.py  (generate_online_subqueries)",
                    diff_rows("src/khoj/routers/helpers.py", ("generate_online_subqueries",))),
            R.panel("src/khoj/processor/conversation/prompts.py",
                    diff_rows("src/khoj/processor/conversation/prompts.py")),
        ],
        [NOTE_DIFF,
         "The same input change is made in infer_webpage_urls() (same file), which chooses the pages to fetch."],
    )
    R.render(
        "appendix-7b-memory-code.png",
        [
            R.panel("src/khoj/database/models/__init__.py", diff_rows("src/khoj/database/models/__init__.py")),
            R.panel("src/khoj/database/adapters/__init__.py  (is_memory_enabled; same change in ais_memory_enabled)",
                    diff_rows("src/khoj/database/adapters/__init__.py", hunks=(2,))),
            R.panel("src/khoj/processor/conversation/utils.py  and  src/khoj/routers/helpers.py",
                    diff_rows("src/khoj/processor/conversation/utils.py")
                    + [R.row("   ...", R.MUTED)]
                    + diff_rows("src/khoj/routers/helpers.py", ("extract_facts_from_query",))),
            R.panel("docker-compose.override.yml  (local, not in the repository)",
                    file_rows(R.RAW / "override-prototype-m4.yml", green=("ports:", "127.0.0.1:42110"))),
        ],
        [NOTE_DIFF,
         "Also changed: get_user_config() reports memory as default-off, and migration 0100 records the new defaults.",
         "The Docker setting is shown as used during the test; Khoj's docker-compose.yml is unchanged."],
    )


# ---------------------------------------------------------------------------------------------
# Test runs before and after (captured pytest output)
# ---------------------------------------------------------------------------------------------
TEST_LINE = re.compile(r"^tests/(\S+?)::(.+?)\s*(PASSED|FAILED|SKIPPED)\s*(?:\[|$)")
FAILURE_HEADER = re.compile(r"^_{3,} (.+?) _{3,}$")
E_LINE = re.compile(r"^E\s+(?:AssertionError: )?(.*)$")
SUMMARY = re.compile(r"^=+ (.*\d+ (?:passed|failed|skipped).*) =+$")
STATUS = {"PASSED": R.GREEN, "FAILED": R.RED, "SKIPPED": R.AMBER}


def pytest_rows(path: Path, hide_passed: tuple[str, ...] = ()) -> list[dict]:
    """One row per test, the first assertion message under each failure, and the summary line."""
    lines = path.read_text().splitlines()
    messages, current = {}, None
    for raw in lines:  # first "E" line of each failure section
        header = FAILURE_HEADER.match(raw)
        if header:
            current = header.group(1)
            continue
        message = E_LINE.match(raw)
        if message and current and current not in messages:
            messages[current] = message.group(1)
    rows = []
    for raw in lines:
        test = TEST_LINE.match(raw)
        if test:
            file, name, status = test.groups()
            if status == "PASSED" and file in hide_passed:
                continue
            rows.append(R.row(f"{status:<7} {file}::{name}", STATUS[status]))
            if status == "FAILED" and name in messages:
                rows.append(R.row(f"        {messages[name]}", R.MUTED))
            continue
        summary = SUMMARY.match(raw)
        if summary:
            rows += [R.row(""), R.row(summary.group(1), R.TEXT, bold=True)]
    return rows


def test_runs() -> None:
    R.render(
        "appendix-7c-tests-before-after.png",
        [
            R.panel("Before: original implementation",
                    pytest_rows(R.RAW / "prototype-before.txt")),
            R.panel("After: with the prototype changes (Khoj's own test_memory_settings.py also run)",
                    pytest_rows(R.RAW / "prototype-after.txt", hide_passed=("test_memory_settings.py",))),
        ],
        ["Rendering of the captured pytest output, run inside the server container (synthetic data).",
         "After: the 21 passing cases of test_memory_settings.py are not listed; its two failures check the old",
         "default (memory on for a new user). M4 [True] still fails: anonymous mode is unchanged in the code."],
    )


# ---------------------------------------------------------------------------------------------
# Live runs after the change, and the network check for M4
# ---------------------------------------------------------------------------------------------
LIVE_TITLES = {"W1": "W1  Earlier chat message (type 2 diabetes), later web search",
               "W3": "W3  Attached file (employer, burnout), web search",
               "W4": "W4  Browser location (Leuven), web search, never typed by the user"}
MARKERS = {"W1": ["diabet"], "W3": ["brightline", "burnout"], "W4": ["leuven"]}


def live_after() -> list[dict]:
    record = "\n".join(
        (R.RAW / name).read_text() for name in ("2026-12-01-web-search-runs.md", "2026-12-02-web-search-runs.md")
    )
    panels = []
    for case in ["W1", "W3", "W4"]:
        section = record.split(f"## {case}.", 1)[1].split("\n## ", 1)[0]
        rows = []
        for line in section.splitlines():
            cells = [c.strip() for c in line.strip().strip("|").split("|")] if line.startswith("|") else []
            if cells and cells[0].isdigit():
                queries = cells[1].replace("`", "").replace("<br>", ", ")
                leaked = any(m in queries.lower() for m in MARKERS[case])
                rows.append(R.row(f"run {cells[0]}:  {queries}", R.RED if leaked else R.TEXT, highlight=leaked))
        panels.append(R.panel(LIVE_TITLES[case], rows))
    return panels


def network_rows() -> list[dict]:
    rows = []
    for text in (R.RAW / "2026-12-01-m4-network-check.txt").read_text().splitlines():
        if text.startswith("#"):
            colour = R.MUTED
        elif text.startswith("$"):
            colour = R.BLUE
        elif "0.0.0.0:42110" in text:
            colour = R.RED
        elif "127.0.0.1:42110" in text:
            colour = R.GREEN
        else:
            colour = R.TEXT
        rows.append(R.row(text, colour))
    # Colour the answers of the two requests to the network address: before (200) red, after (000) green.
    lan = [i for i, r in enumerate(rows) if r["text"].startswith("$ curl") and "192.168." in r["text"]]
    if len(lan) == 2:
        rows[lan[0] + 1] = R.row(rows[lan[0] + 1]["text"], R.RED, highlight=True)
        rows[lan[1] + 1] = R.row(rows[lan[1] + 1]["text"], R.GREEN)
    return rows


def live_and_network() -> None:
    R.render(
        "appendix-7d-live-runs-and-network.png",
        live_after() + [R.panel("M4  Memory API requested without credentials", network_rows())],
        ["Live runs on the rebuilt prototype, 1-2 Dec 2026 (gemma3:4b through Ollama, fictional data); every run searched",
         "the web and no query contains the private data looked for (before the change: 9 of 9 runs, Appendix 5).",
         "M4: transcribed from the terminal output, 1 Dec 2026, sent from the same machine to its LAN address."],
    )


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else None
    if out:  # preview: write the images elsewhere
        R.OUT = Path(out)
    code_changes()
    test_runs()
    live_and_network()
