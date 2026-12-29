"""Render the reduced figures of the final report: only what each caption talks about.

Uses the theme and the evidence files of render.py. Interface screenshots are cropped and placed
side by side at one scale; their content is not edited. In Figure 3 and Appendix 3 the
contrast is raised, because Khoj shows past search steps in light grey.

Run from the repository root:
    python pia-project/figures/src/render_final.py
"""

import json
import re

import render as r
from PIL import Image

UI = r.PIA / "evidence" / "screenshots"
OUT = r.OUT
SHOWN_FIELDS = ("api", "server_id", "referer", "forked_conversation")
MARKER = "type-2-diabetes"
r.WRAP = 84  # narrower than render.py, so the text is larger at page width


def crop(name: str, box: tuple[int, int, int, int] | None = None) -> Image.Image:
    image = Image.open(UI / name).convert("RGB")
    return image.crop(box) if box else image


def side_by_side(name: str, images: list[Image.Image], gap: int = 40) -> None:
    width = sum(i.width for i in images) + gap * (len(images) - 1)
    page = Image.new("RGB", (width, max(i.height for i in images)), r.PAGE)
    x = 0
    for image in images:
        page.paste(image, (x, 0))
        x += image.width + gap
    page.save(OUT / name)
    print(f"wrote {(OUT / name).relative_to(r.ROOT)}")


def darken(image: Image.Image, black: int = 170) -> Image.Image:
    """Stretch the contrast: grey level `black` and below become black, white stays white."""
    return image.point(lambda v: max(0, round((v - black) * 255 / (255 - black))))


def payload_rows(event: dict) -> list[dict]:
    rows = [r.row("{")]
    skipped = False
    for key, value in event.items():
        if key not in SHOWN_FIELDS:
            skipped = True
            continue
        if skipped:
            rows.append(r.row("  ...", r.MUTED))
            skipped = False
        text = f"  {json.dumps(key)}: {json.dumps(value)}"
        hit = MARKER in text
        rows.append(r.row(text, r.RED if hit else r.TEXT, highlight=hit))
    return rows + ([r.row("  ...", r.MUTED)] if skipped else []) + [r.row("}")]


def build_output() -> None:
    """Commit, build result, containers and version; the full transcript is fig2a-build-output.txt."""
    keep = ("$ git log", "ae229ca8", "$ BUILD", "Successfully", "==>", "$ docker", "SERVICE", "database", "sandbox",
            "search", "server", "[00:", "        ")
    rows = [row for row in r.text_rows("fig2a-build-output.txt") if row["text"].startswith(keep)]
    r.render("appendix-9a-build-output.png", [r.panel("Khoj built from source and running (excerpt)", rows)])


def telemetry() -> None:
    captured = json.loads((r.PIA / "evidence" / "2026-11-05-telemetry-captured-evidence.json").read_text())
    r.render(
        "figure-11-shared-chat-payloads.png",
        [
            r.panel("Opening the shared chat", payload_rows(captured["shared_view"])),
            r.panel("Copying the shared chat", payload_rows(captured["shared_fork"])),
        ],
    )


def results(capture: str, folder: str) -> list[dict]:
    """Pass or fail per test. The panel title names the file and Appendix 6 has the assertions."""
    r.CAPTURES = r.DATA / folder
    rows = [row for row in r.pytest_rows(capture) if row["colour"] != r.MUTED]
    return [{**row, "text": re.sub(r"test_pia_\w+\.py::", "", row["text"])} for row in rows]


def test_runs() -> None:
    r.render(
        "figure-04-n1-before.png",
        [r.panel("pytest tests/test_pia_web_search_inputs.py (original implementation)",
                 results("pytest-test_pia_web_search_inputs.txt", "2026-11-13-tests"))],
    )
    folder = "2026-12-14-telemetry-rerun"
    r.render(
        "figure-10-telemetry-before-after.png",
        [
            r.panel("tests/test_pia_telemetry.py before: original log_telemetry()", results("before.txt", folder)),
            r.panel("After: with the minimisation change", results("after.txt", folder)),
        ],
    )


def logs_and_code() -> None:
    r.memory_api()
    record = r.text_rows("telemetry-record.txt", private=["'server_id'", "conversationId="])
    r.render(
        "figure-09-telemetry-record.png",
        [r.panel("Server log: one telemetry record", [{**row, "text": row["text"].removeprefix("server-1  | ")} for row in record])],
    )
    code = r.text_rows("fig3-3-prototype-code.txt", private=["safe_properties.pop", "get_server_id()"])
    r.render(
        "figure-12-log-telemetry-change.png",
        [r.panel("log_telemetry() in src/khoj/utils/helpers.py (excerpt)", code[:14] + [r.row("...", r.MUTED), r.row("")] + code[22:])],
    )


def live_runs() -> None:
    """W1, W3 and W4; W2 did not leak in the automated runs, which the report states in the text."""
    r.render("appendix-5-live-runs.png", [p for p in r.live_runs() if not p["title"].startswith("W2")])


def interface() -> None:
    crop("2026-10-10-1-chat-answer-from-notes.png", (440, 50, 1250, 540)).save(OUT / "appendix-9b-answer-from-notes.png")
    side_by_side(
        "figure-03-queries.png",
        [darken(crop("manual-tests/w2-queries-pregnancy.png")), darken(crop("manual-tests/w1-queries-diabetes.png"))],
    )
    memory = "2026-10-10-memory-saved-chat-and-settings.png"
    message, facts = crop(memory, (455, 55, 1241, 165)), crop(memory, (1330, 150, 1890, 730))
    page = Image.new("RGB", (message.width, message.height + 16 + facts.height), r.PAGE)
    page.paste(message, (0, 0))
    page.paste(facts, ((message.width - facts.width) // 2, message.height + 16))
    page.save(OUT / "figure-06-memory-saved.png")
    side_by_side(
        "appendix-3-manual-w2-w3.png",
        [darken(crop(f"manual-tests/{name}.png", (355, 58, 785, 560))) for name in ("w2-town-only", "w3-performance-review")],
    )


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    build_output()
    telemetry()
    test_runs()
    logs_and_code()
    live_runs()
    interface()
