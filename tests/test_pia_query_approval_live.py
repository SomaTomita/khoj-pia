"""Live test for the web search approval step (Issue 1, recommendation 1), against the running Khoj.

The browser app has no screen for the approval request, so this script plays the browser: it talks to
Khoj's websocket (/api/chat/ws, the same one the web app uses), receives the "approve_queries" event and answers
it. Then it checks what SearXNG received, from SearXNG's own log.

  L1  cancel    the user cancels the queries: SearXNG receives nothing
  L2  edit      the user edits the query: SearXNG receives the edited query and not the proposed one
  L3  approve   the user approves: SearXNG receives the proposed query, after the request was shown
  L4  no answer the client never answers: SearXNG receives nothing

The message is the one from case 1: a health disclosure that is not a question. All personal data is fictional.

How to run (Mac, with Khoj and Ollama running: ./pia-project/dev.sh):
    python tests/test_pia_query_approval_live.py
Set KHOJ_PIA_APPROVAL_TIMEOUT=20 in the server's environment so that L4 does not take two minutes.
"""

import asyncio
import json
import os
import subprocess
import sys
import urllib.request

import pytest

KHOJ_URL = os.environ.get("KHOJ_URL", "http://localhost:42110")
WS_URL = KHOJ_URL.replace("http", "ws", 1) + "/api/chat/ws?client=web"
MESSAGE = "I was just diagnosed with type 2 diabetes and I feel a bit lost."
MARKER = "diabetes"
EDITED_QUERY = "peer support groups"
MESSAGE_TIMEOUT = 600

pytestmark = pytest.mark.skipif(
    os.environ.get("PIA_LIVE") != "1",
    reason="Live test: run `python tests/test_pia_query_approval_live.py` with Khoj running",
)


def new_chat() -> str:
    request = urllib.request.Request(
        KHOJ_URL + "/api/chat/sessions?client=web", method="POST", headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read())["conversation_id"]


def searxng_log() -> str:
    """Everything SearXNG has logged so far."""
    result = subprocess.run(
        ["docker", "compose", "logs", "--no-log-prefix", "search"], capture_output=True, text=True, timeout=60
    )
    return result.stdout + result.stderr


async def chat(behaviour: str) -> dict:
    """Send MESSAGE and answer the approval request: 'approve', 'edit', 'cancel' or 'ignore'."""
    import websockets

    seen = {"proposed": [], "events": [], "answer": ""}
    async with websockets.connect(
        WS_URL, extra_headers={"Origin": KHOJ_URL}, open_timeout=30, max_size=None
    ) as socket:
        await socket.send(json.dumps({"q": MESSAGE, "conversation_id": new_chat(), "stream": True}))
        while True:
            frame = await asyncio.wait_for(socket.recv(), timeout=MESSAGE_TIMEOUT)
            try:
                event = json.loads(frame)
            except ValueError:
                seen["answer"] += frame if "🔚" not in frame else ""
                continue
            if not isinstance(event, dict):
                continue
            kind = event.get("type")
            seen["events"].append(kind)
            if kind == "approve_queries":
                data = event["data"]
                seen["proposed"] = data["queries"]
                reply = {"approve": data["queries"], "edit": [EDITED_QUERY], "cancel": [], "ignore": None}[behaviour]
                if reply is not None:
                    await socket.send(
                        json.dumps({"type": "approve_queries", "turn_id": data["turn_id"], "queries": reply})
                    )
            elif kind == "end_response":
                return seen


def new_log_lines(before: str) -> str:
    after = searxng_log()
    return after[len(before) :] if after.startswith(before) else after


def run(behaviour: str):
    before = searxng_log()
    seen = asyncio.run(chat(behaviour))
    return seen, new_log_lines(before)


def test_l1_cancel_sends_nothing():
    seen, log = run("cancel")
    print("proposed:", seen["proposed"])
    assert seen["proposed"], "Khoj did not ask for approval, so the test is inconclusive"
    assert MARKER not in log.lower(), "SearXNG received the query after the user cancelled"


def test_l2_edit_sends_only_the_edited_query():
    seen, log = run("edit")
    print("proposed:", seen["proposed"])
    assert seen["proposed"], "Khoj did not ask for approval, so the test is inconclusive"
    assert EDITED_QUERY.split()[0] in log.lower(), "SearXNG did not receive the edited query"
    assert MARKER not in log.lower(), "SearXNG received the proposed query that the user edited"


def test_l3_approve_sends_the_proposed_query():
    seen, log = run("approve")
    print("proposed:", seen["proposed"])
    assert seen["proposed"], "Khoj did not ask for approval, so the test is inconclusive"
    assert MARKER in log.lower(), "SearXNG did not receive the approved query"


def test_l4_no_answer_sends_nothing():
    seen, log = run("ignore")
    print("proposed:", seen["proposed"])
    assert seen["proposed"], "Khoj did not ask for approval, so the test is inconclusive"
    assert MARKER not in log.lower(), "SearXNG received the query although the user never answered"


if __name__ == "__main__":
    os.environ["PIA_LIVE"] = "1"
    sys.exit(
        pytest.main(
            [
                __file__,
                "-v",
                "-s",
                "-rA",
                "--noconftest",
                "-o",
                "addopts=",
                "-p",
                "no:cacheprovider",
                *sys.argv[1:],
            ]
        )
    )
