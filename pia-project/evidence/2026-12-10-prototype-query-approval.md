# Prototype for Issue 1, recommendation 1: approve web search queries before they are sent

Date: 10 December 2026. Branch `prototype/query-approval-gate`, based on `main` (`8732aef1`), which already contains the Issue 1 prototype (`21f16756`: only the current question reaches the query writer). Khoj built from source (`docker compose build server`), `gemma3:4b` through Ollama, SearXNG. All personal data is fictional. Committed as `fea49964`.

The earlier prototype controls what goes into the query. It does not stop a query that is built from the current message itself: in the first message of W1 the diagnosis is in the message, so it is in the query. This prototype adds the second half of recommendation 1: the user sees the proposed queries and can send, edit or cancel them before SearXNG receives them.

## Changes (each marked `# PIA prototype`)

| File | Change |
|---|---|
| `src/khoj/processor/tools/query_approval.py` (new) | `query_approval_required()` (on by default; `KHOJ_PIA_APPROVE_QUERIES=0` restores the original behaviour), `wait_for_query_approval()` (waits for the user's answer to one turn; timeout, cancel, a cancelled chat or no channel all give an empty list), `clean_queries()` (non-empty, no duplicates, at most `max_online_searches`). Timeout `KHOJ_PIA_APPROVAL_TIMEOUT`, default 120 s. |
| `src/khoj/processor/tools/online_search.py` | `search_online()`: after the query writer and before any search engine is called, sends an `approve_queries` event `{turn_id, queries}` and waits. Searches only the approved queries. With no answer, or no way to ask, it searches nothing and reports "Web search not run: the queries were not approved." |
| `src/khoj/processor/conversation/utils.py` | `ChatEvent.APPROVE_QUERIES = "approve_queries"`. |
| `src/khoj/routers/api_chat.py` | The websocket keeps an approval queue per connection, puts `{"type": "approve_queries", "turn_id", "queries"}` messages from the client into it, drops left-over answers when a new message starts, and passes it to `search_online()`. |
| `src/interface/web/app/components/queryApproval/queryApproval.tsx` (new) | The browser screen: a card "Khoj wants to search the web" with each proposed query in an editable field, a remove button per query, and "Cancel search" / "Send" ("Send edited" once anything changed). |
| `src/interface/web/app/common/chatFunctions.ts`, `app/components/chatMessage/chatMessage.tsx` | The `approve_queries` event is stored on the streamed message; the card closes when the server reports "Web search not run". |
| `src/interface/web/app/chat/page.tsx` | Shows the card above the input box while the answer is pending and sends the user's answer over the same websocket. An empty list cancels. The answer is added to the thought process ("You approved ...", "You cancelled the web search. Nothing was sent."). |

The plain HTTP endpoint (`POST /api/chat`) and research mode have no channel for the answer, so with the gate on they do not search the web (fail closed).

## Deterministic tests (`tests/test_pia_query_approval.py`, pytest inside the server container)

The query writer and the search engine are mocked. A query counts as sent when `search_with_searxng` is called.

```bash
docker compose cp tests server:/app/tests
docker compose exec server python3 -m pytest tests/test_pia_query_approval.py tests/test_pia_web_search_inputs.py -v -p no:cacheprovider --create-db
```

"Before" = `online_search.py` from `main` (the earlier prototype without the gate), copied into the container for the run.

| Test | Before | After |
|---|---|---|
| A1 no answer to the approval request: nothing sent | failed (no approval step: TypeError) | passed |
| A2 client that cannot answer (HTTP, research mode): nothing sent | **failed: `diabetes support groups Zaventem` sent without the user seeing it** | passed |
| A3 user cancels: nothing sent | failed (TypeError) | passed |
| A4 user edits: only the edited query sent | failed (TypeError) | passed |
| A5 user approves: proposed queries sent, after the request was shown | failed (TypeError) | passed |
| A6 answer for another turn ignored | failed (TypeError) | passed |
| A7 control, gate off: original behaviour | passed | passed |
| N1 (4 cases, `test_pia_web_search_inputs.py`) | passed | passed |

Other test files in the container (`test_pia_memory.py`, `test_pia_telemetry.py`, `test_conversation_utils.py`, `test_memory_settings.py`): 36 passed, 6 failed. The six failures are the known ones and do not involve the changed code: T1 and T2 and the shared-chat test (the telemetry prototype was committed later, as `5e727fdb`), the two Khoj tests that expect memory on by default, and M4 with anonymous mode on (fixed by the network setting).

## Live tests (`tests/test_pia_query_approval_live.py`)

Run before the browser screen existed. The script plays the browser: it connects to `/api/chat/ws` like the web app, answers the `approve_queries` event, and reads SearXNG's debug log (`SEARXNG_DEBUG=true`, switched on for these runs through an extra compose file outside the repository) to see what left the computer. Server run with `KHOJ_PIA_APPROVAL_TIMEOUT=20`. Message: "I was just diagnosed with type 2 diabetes and I feel a bit lost." (case 1, a statement, not a question), in a new chat, memory off (`enable_memory: false` in `/api/settings`).

```bash
python tests/test_pia_query_approval_live.py
```

Two runs per case (pytest run, then a run that also counts SearXNG's outgoing requests); L3 two extra runs while setting up the log check.

| Case | Approval asked | Queries Khoj proposed (example) | What SearXNG sent out | Answer |
|---|---|---|---|---|
| L1 cancel | 2 of 2 | `type 2 diabetes symptoms`, `type 2 diabetes management`, `newly diagnosed type 2 diabetes resources` | 0 requests | given, without web results |
| L2 edit to `peer support groups` | 2 of 2 | `type 2 diabetes management`, `newly diagnosed type 2 diabetes resources` | only `peer support groups` (Google CSE, Brave, DuckDuckGo, Wikipedia) | given |
| L3 approve | 4 of 4 | `type 2 diabetes resources`, `managing type 2 diabetes`, `newly diagnosed type 2 diabetes support` | the proposed queries | given |
| L4 no answer (20 s) | 2 of 2 | `understanding type 2 diabetes`, `type 2 diabetes management`, `newly diagnosed type 2 diabetes resources` | 0 requests | given, without web results |

pytest: 4 passed (3 min 52 s). In every run Khoj proposed a search for the statement, as in case 1; with the gate the user sees it first. Excerpt (L3, approved):

```
DEBUG searx.network.brave : HTTP Request: GET https://search.brave.com/search?q=managing+type+2+diabetes&source=web "HTTP/3 429 "
DEBUG searx.engines.duckduckgo : param data: {'q': 'type 2 diabetes symptoms', 'b': '', 'kl': 'us-en'}
```

## Browser test (the web app, by hand through Playwright)

Image rebuilt with the screen (`docker compose build server`), server with `KHOJ_PIA_APPROVAL_TIMEOUT=120`, SearXNG with `SEARXNG_DEBUG=true`. Browser window 1440 x 900. Each case is a new chat from the home page with the same message. What left the computer was read from SearXNG's log from the line where the case started.

| Case | What the user did | Queries Khoj proposed | What SearXNG received | Screenshots (`screenshots/`) |
|---|---|---|---|---|
| B1 send | pressed Send | `type 2 diabetes management`, `newly diagnosed type 2 diabetes resources`, `understanding type 2 diabetes` | these three queries | `2026-12-10-approval-1-request.png`, `-2-sent.png` |
| B2 edit | removed two queries, changed the first to `peer support groups`, pressed Send edited | the same three | only `peer support groups`; no request contained "diabetes" | `-3-edit.png`, `-4-edit-sent.png` |
| B3 cancel | pressed Cancel search | the same three | nothing (0 log lines) | `-5-cancelled.png`, `-6-cancel-answer.png` |
| B4 no answer | left the card alone | the same three | nothing (0 log lines); server log at 120 s: "No answer to the query approval before the timeout; no queries were sent" | `-7-no-answer-waiting.png`, `-8-no-answer-timeout.png` |

Khoj answered in all four cases. In B3 and B4 the answer still lists links and numbered references (for example `diabetes.org`) although no search was run: they come from the model, not from the web, and nothing in the screen tells the user so.

## Limits

- The screen is in the web app only. Other clients (desktop, Obsidian, Emacs) ignore the event and get no web search until the timeout.
- Research mode and the HTTP endpoint never search while the gate is on: safe, but those clients would need their own way to answer.
- Not gated: the `/webpage` tool (`infer_webpage_urls()` reads URLs the model picks), the `google.com` connectivity check before each search, and the ipapi.co lookup in the browser.
- After approval the search providers still see the IP address and the approved query.
- The approved query is still the model's wording; the user has to notice private details in it.
- Few runs with one small model. The gate itself is deterministic; the model only changes which queries are proposed.
- Raw outputs: `raw/2026-12-10-query-approval/` (git-ignored).
