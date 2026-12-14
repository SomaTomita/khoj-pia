# PIA prototype: the user approves, edits or cancels web search queries before they leave the computer.
#
# Recommendation 1 of the PIA: show the proposed queries before they are sent (GDPR Art. 5(1)(c), Art. 13(1)(e),
# Art. 25(2)). This module holds the server-side gate. It does not draw a screen: a client has to answer the
# "approve_queries" event. Without an answer the queries are not sent (fail closed).
import asyncio
import logging
import os
import time
from typing import Callable, List, Optional

logger = logging.getLogger(__name__)

APPROVAL_POLL_SECONDS = 0.5


def query_approval_required() -> bool:
    """On by default. KHOJ_PIA_APPROVE_QUERIES=0 restores the original behaviour (used as the control in tests)."""
    return os.getenv("KHOJ_PIA_APPROVE_QUERIES", "1").strip().lower() not in ("0", "false", "no", "off")


def approval_timeout_seconds() -> float:
    try:
        return float(os.getenv("KHOJ_PIA_APPROVAL_TIMEOUT", "120"))
    except ValueError:
        return 120.0


def clean_queries(queries, max_queries: int) -> List[str]:
    """Keep what the user approved: non-empty strings, no duplicates, at most max_queries."""
    if not isinstance(queries, list):
        return []
    cleaned: List[str] = []
    for query in queries:
        if isinstance(query, str) and query.strip() and query.strip() not in cleaned:
            cleaned.append(query.strip())
    return cleaned[:max_queries]


async def wait_for_query_approval(
    approval_queue: Optional[asyncio.Queue],
    turn_id: str,
    max_queries: int,
    timeout: Optional[float] = None,
    is_cancelled: Optional[Callable[[], bool]] = None,
) -> List[str]:
    """Wait for the user's answer to one approval request and return the queries to send.

    The answer is a dict {"type": "approve_queries", "turn_id": ..., "queries": [...]}.
    An empty list means cancel. A timeout, a cancelled chat or a missing queue also gives an empty list,
    so nothing is sent without an answer. Answers for another turn are ignored.
    """
    if approval_queue is None:
        return []
    timeout = approval_timeout_seconds() if timeout is None else timeout
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if is_cancelled and is_cancelled():
            logger.info("Chat cancelled while waiting for query approval")
            return []
        try:
            answer = await asyncio.wait_for(approval_queue.get(), timeout=APPROVAL_POLL_SECONDS)
        except asyncio.TimeoutError:
            continue
        if not isinstance(answer, dict) or answer.get("turn_id") != turn_id:
            logger.info("Ignoring a query approval for another turn")
            continue
        return clean_queries(answer.get("queries"), max_queries)
    logger.info("No answer to the query approval before the timeout; no queries were sent")
    return []
