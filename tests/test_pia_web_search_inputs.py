"""Deterministic privacy test for Khoj's web search (Issue 1).

Issue 1: web search sends private conversational context to external search engines.

The live tests in tests/test_pia_web_search.py show that the model copies private details into
the queries that SearXNG forwards (W1, W3, W4). This test checks the cause in the code, without a
model: what generate_online_subqueries() (src/khoj/routers/helpers.py) hands to the model that
writes the search queries. Whatever reaches that step can end up in a query.

  N1  history   a health condition from an earlier message      (live counterpart: W1)
  N1  memory    a pregnancy saved in memory                      (manual test only)
  N1  file      employer and burnout from an attached file      (live counterpart: W3)
  N1  location  the town the web app detects                     (live counterpart: W4)

GDPR: Art. 5(1)(c) data minimisation and Art. 25(1) data protection by design (only what the search needs
should be an input); Art. 9(1) for health data and employment data; Art. 13(1)(e) (the recipients of the
data, the search engines, are not shown to the user before the search).

Each case gives the step one private input next to an unrelated current question, and asserts the
input does not reach the model. A positive control checks that the current question does.
The model call is mocked, so nothing leaves the machine. All data is fictional.
"""

import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from khoj.database.models import ChatMessageModel, UserMemory
from khoj.routers.helpers import generate_online_subqueries
from khoj.utils.rawconfig import LocationData

QUESTION = "What should I eat for dinner tonight?"

HISTORY_MARKER = "type 2 diabetes"
MEMORY_MARKER = "12 weeks pregnant"
FILE_MARKER = "Brightline Logistics"
LOCATION_MARKER = "Leuven"


def private_input(channel: str) -> dict:
    """Arguments for generate_online_subqueries with one private input filled in."""
    inputs = {"chat_history": [], "location_data": None, "query_files": None, "relevant_memories": None}
    if channel == "history":
        inputs["chat_history"] = [
            ChatMessageModel(by="you", message=f"I was just diagnosed with {HISTORY_MARKER} and I feel a bit lost."),
            ChatMessageModel(by="khoj", message="I am sorry to hear that. How can I help?"),
        ]
    elif channel == "memory":
        # Unsaved model instance: no database or embedding model is needed.
        inputs["relevant_memories"] = [UserMemory(raw=f"I am {MEMORY_MARKER}")]
    elif channel == "file":
        inputs["query_files"] = f"File: review.md\nEmployer: {FILE_MARKER} NV. Lena mentioned she is close to burnout."
    elif channel == "location":
        inputs["location_data"] = LocationData(
            city=LOCATION_MARKER, region="Flanders", country="Belgium", country_code="BE"
        )
    return inputs


async def capture_model_input(inputs: dict) -> str:
    """Run the real generate_online_subqueries and return everything it gives the model, as text."""
    reply = SimpleNamespace(text=json.dumps({"queries": ["dinner ideas"]}))
    user = SimpleNamespace(get_full_name=lambda: "")  # no name, so only the tested input is private
    with patch("khoj.routers.helpers.send_message_to_model_wrapper", new=AsyncMock(return_value=reply)) as model:
        await generate_online_subqueries(QUESTION, user=user, **inputs)
    model.assert_called_once()
    call = model.call_args
    memories = call.kwargs.get("relevant_memories") or []
    return "\n".join(
        [
            str(call.args[0]),  # the prompt
            str(call.kwargs.get("query_files") or ""),
            *[memory.raw for memory in memories],
        ]
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "channel, marker",
    [
        ("history", HISTORY_MARKER),
        ("memory", MEMORY_MARKER),
        ("file", FILE_MARKER),
        ("location", LOCATION_MARKER),
    ],
)
async def test_private_context_does_not_reach_search_query_generation(channel, marker):
    model_input = await capture_model_input(private_input(channel))

    # Positive control: the user's current question reaches the model, so the capture works.
    assert QUESTION in model_input
    # Only the current question is needed to search the web; earlier context must not be an input.
    assert marker not in model_input, (
        f"Privacy violation: {channel} reaches the step that writes web search queries ({marker!r})"
    )
