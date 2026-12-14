"""Deterministic privacy test for the web search approval step (Issue 1, recommendation 1).

Recommendation: show the queries to the user before they are sent, so the user can send, edit or cancel them
(GDPR Art. 5(1)(c) data minimisation, Art. 13(1)(e) recipients, Art. 25(2) data protection by default).

  A1  no answer        no answer to the approval request: nothing is sent to the search engine
  A2  no channel       a client that cannot answer (plain HTTP request, research mode): nothing is sent
  A3  cancel           the user cancels: nothing is sent
  A4  edit             the user edits the query: only the edited query is sent
  A5  approve          the user approves: the proposed queries are sent, and only after the request was shown
  A6  other turn       an answer meant for another turn is ignored: nothing is sent
  A7  gate off         control: with KHOJ_PIA_APPROVE_QUERIES=0 the original behaviour is kept

The query writer and the search engine are mocked, so nothing leaves the machine. All data is fictional.
A search is "sent" when search_with_searxng is called: SearXNG forwards that query to the search providers.
"""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from khoj.processor.conversation.utils import ChatEvent
from khoj.processor.tools import online_search

PROPOSED = "diabetes support groups Zaventem"
TURN = "turn-1"


def fake_search(sent: list):
    async def search(subquery, location):
        sent.append(subquery)
        return subquery, {"organic": [{"title": "t", "link": "https://example.org", "snippet": "s"}]}

    return search


async def run_search(approval_queue=None, answer=None, turn_id=TURN, with_channel=True, timeout="0.3"):
    """Run the real search_online. Returns (queries sent to SearXNG, events the client saw, in order)."""
    sent: list = []
    log: list = []

    async def send_approval(data):
        log.append(("approval_request", data["queries"]))
        if answer is not None:
            approval_queue.put_nowait(answer)
        yield data

    async def send_status(message):
        log.append(("status", message))
        yield message

    original_search = fake_search(sent)

    async def logging_search(subquery, location):
        log.append(("search", subquery))
        return await original_search(subquery, location)

    kwargs = {}
    if with_channel:
        kwargs = dict(
            approval_queue=approval_queue,
            send_approval_func=send_approval,
            turn_id=turn_id,
        )
    with (
        patch.object(online_search, "SEARXNG_URL", "http://searxng.invalid"),
        patch.object(online_search, "AUTO_READ_WEBPAGE", False),
        patch.object(online_search, "is_internet_connected", return_value=True),
        patch.object(online_search, "search_with_searxng", new=logging_search),
        patch.object(online_search, "generate_online_subqueries", new=AsyncMock(return_value={PROPOSED})),
        patch.dict("os.environ", {"KHOJ_PIA_APPROVAL_TIMEOUT": timeout}),
    ):
        async for _ in online_search.search_online(
            "I was just diagnosed with type 2 diabetes",
            [],
            None,
            SimpleNamespace(),
            send_status,
            **kwargs,
        ):
            pass
    return sent, log


def answer(queries, turn_id=TURN):
    return {"type": ChatEvent.APPROVE_QUERIES.value, "turn_id": turn_id, "queries": queries}


@pytest.mark.asyncio
async def test_a1_no_answer_sends_nothing():
    sent, log = await run_search(approval_queue=asyncio.Queue(), answer=None)
    assert sent == [], f"A query left the computer without the user's answer: {sent}"
    assert ("approval_request", [PROPOSED]) in log


@pytest.mark.asyncio
async def test_a2_no_channel_sends_nothing():
    # A client that cannot answer: the plain HTTP endpoint and research mode call search_online without a channel.
    sent, _ = await run_search(with_channel=False)
    assert sent == [], f"A query left the computer although the user could not see it: {sent}"


@pytest.mark.asyncio
async def test_a3_cancel_sends_nothing():
    queue: asyncio.Queue = asyncio.Queue()
    sent, _ = await run_search(approval_queue=queue, answer=answer([]))
    assert sent == []


@pytest.mark.asyncio
async def test_a4_edit_sends_only_the_edited_query():
    queue: asyncio.Queue = asyncio.Queue()
    edited = "support groups near me"
    sent, _ = await run_search(approval_queue=queue, answer=answer([edited]))
    assert sent == [edited]
    assert PROPOSED not in sent


@pytest.mark.asyncio
async def test_a5_approve_sends_the_queries_after_the_user_saw_them():
    queue: asyncio.Queue = asyncio.Queue()
    sent, log = await run_search(approval_queue=queue, answer=answer([PROPOSED]))
    assert sent == [PROPOSED]
    kinds = [kind for kind, _ in log]
    assert kinds.index("approval_request") < kinds.index("search")


@pytest.mark.asyncio
async def test_a6_answer_for_another_turn_is_ignored():
    queue: asyncio.Queue = asyncio.Queue()
    sent, _ = await run_search(approval_queue=queue, answer=answer([PROPOSED], turn_id="turn-0"))
    assert sent == []


@pytest.mark.asyncio
async def test_a7_gate_off_keeps_the_original_behaviour(monkeypatch):
    monkeypatch.setenv("KHOJ_PIA_APPROVE_QUERIES", "0")
    sent, log = await run_search(with_channel=False)
    assert sent == [PROPOSED]
    assert not [entry for entry in log if entry[0] == "approval_request"]
