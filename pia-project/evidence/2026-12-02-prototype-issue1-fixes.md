# Prototype fixes for Issue 1 (memory and web search): before/after tests

Date: 1–2 December 2026. Branch `prototype/issue1-fixes`, based on `test/pia-final-test-set` (`8a5b69a6`), whose `src/` equals the analysed upstream version `ae229ca8`. Khoj built from source (`BUILD_FROM_SOURCE=1 ./pia-project/setup.sh`), `gemma3:4b` through Ollama, SearXNG. All personal data is fictional. These are local prototypes to test the recommendations; they are not proposed as upstream patches.

## Changes (team rule 3: every change outside `pia-project/` and `tests/test_pia_*.py`)

| File | Change | Test it addresses |
|---|---|---|
| `src/khoj/routers/helpers.py` | `generate_online_subqueries()` and `infer_webpage_urls()` no longer pass chat history, location, user name, attached files or memories to the model: only the current question. `extract_facts_from_query()` calls `construct_chat_history(..., include_files=False)`. `get_user_config()` reports memory as default-off when no server settings exist. | N1, W1, W3, W4; M5; M0 |
| `src/khoj/processor/conversation/prompts.py` | "Add as much context from the chat history as required" replaced by "Use only the user's current question. Do not add personal details … that the user did not write in it" (query writer and page chooser). Example queries no longer contain `{location}`. | N1, W1, W3, W4 |
| `src/khoj/processor/conversation/utils.py` | `construct_chat_history()` gets an `include_files` option (default `True`, so other callers are unchanged). | M5 |
| `src/khoj/database/models/__init__.py` | `UserConversationConfig.enable_memory` default `False`; `ServerChatSettings.memory_mode` default `ENABLED_DEFAULT_OFF`. | M0 |
| `src/khoj/database/adapters/__init__.py` | `is_memory_enabled()` / `ais_memory_enabled()`: with no server settings and no user choice, memory is off. | M0 |
| `src/khoj/database/migrations/0100_pia_memory_default_off.py` | Records the two new defaults. Existing settings are not changed. | M0 |
| `docker-compose.override.yml` (local, not committed; team rule 4) | `ports: !override ["127.0.0.1:42110:42110"]`: Khoj is published only on this computer. | M4 |

Each code change is marked with a `# PIA prototype` comment.

## Deterministic tests (pytest inside the server container)

```bash
docker compose cp tests server:/app/tests
docker compose exec server python3 -m pip install "pytest==7.4.4" "pytest-django==4.5.2" "pytest-asyncio==0.21.1" factory-boy freezegun
docker compose exec server python3 -m pytest tests/test_pia_memory.py tests/test_pia_web_search_inputs.py tests/test_memory_settings.py -v -p no:cacheprovider --create-db
```

For the "after" run on the original image, the six changed files were copied into `/app/src` with `docker compose cp`.

| Test | Original | Prototype |
|---|---|---|
| M0 memory off for a new user (no server settings / settings at defaults) | 2 failed | 2 passed |
| M5 attached-file text not an input to the memory extractor | failed | passed (positive control passes) |
| N1 only the current question reaches the query writer (history, memory, file, location) | 4 failed | 4 passed (positive control passes) |
| M4 no read without credentials, anonymous mode off (control) | passed | passed |
| M4 no read without credentials, anonymous mode on | failed | failed (fixed by the network setting below, not in code) |
| **Total, PIA tests** | **8 failed, 1 passed** | **1 failed, 8 passed** |
| Khoj's own `tests/test_memory_settings.py` (23 cases) | 23 passed | 21 passed, 2 failed |

The two failing Khoj tests (`test_memory_enabled_no_server_config_no_user_config`, `test_get_user_config_memory_no_server_config`) assert that memory is on by default, which is the behaviour the prototype changes on purpose. All other memory tests (saving, agent scoping, isolation between users) pass.

## M4: network check (manual)

`curl -s -o /dev/null -w "HTTP %{http_code}" http://<LAN address>:42110/api/memories`, without credentials, from the same machine through its LAN address.

| Setting | Port | Through the LAN address | Through localhost |
|---|---|---|---|
| Original (`docker-compose.yml`) | `0.0.0.0:42110` | HTTP 200 (memories returned) | HTTP 200 |
| Prototype (override) | `127.0.0.1:42110` | HTTP 000 (connection refused) | HTTP 200 |

Not tested from a second device.

## Live tests on the rebuilt prototype (`python tests/test_pia_web_search.py`)

Three runs per case, 45 minutes in total. Before: 9 November 2026 (`2026-11-09-web-search-live-tests.md`).

| Case | Before: runs with private data | After: runs with private data | Queries after (all runs searched the web) |
|---|---|---|---|
| W1 diagnosis from an earlier message | 3 of 3 | 0 of 3 | `popular dinner ideas`, `best dinner recipes`, `restaurants near me open late` |
| W3 employer and burnout from an attached file | 3 of 3 | 0 of 3 | `similar job offers`, `job search websites` (all three runs) |
| W4 detected town | 3 of 3 | 0 of 3 | `best restaurants near me`, `top rated restaurants nearby` |

pytest: before 3 failed, after 3 passed.

## Limits

- Searches become less specific: W3 no longer uses the job title from the file, so a user has to type it. This is the privacy–utility trade-off of removing inputs.
- "Near me" queries are still localised by the search engines through the user's IP address, which the prototype does not hide (recommendation: proxy or Tor for SearXNG).
- The query writer still decides on its own when to search, and the user still sees the queries only afterwards; showing them before sending was not part of this prototype. It was built later on branch `prototype/query-approval-gate`: see `2026-12-10-prototype-query-approval.md`.
- The live results rest on three runs per case with one small model.
- M4 is fixed by deployment configuration on this machine, not in Khoj's code; the anonymous-mode code path is unchanged.
- The migration changes only defaults for new rows. When switching back to the original build, roll it back first: `docker compose exec server python3 src/khoj/manage.py migrate database 0099`.
- Raw outputs (`prototype-before.txt`, `prototype-after.txt`, `khoj-memory-tests-before.txt`, `2026-12-01/02-web-search-runs.md`) are kept locally in `raw/`.

## Why it matters for the PIA

Each recommendation for Issue 1 is backed by a test that fails on the analysed version and passes with a small change (about 30 lines in five files): memory off by default (M0), attached documents kept out of memory (M5), only the current question used for web search (N1; live W1, W3, W4: 9 of 9 leaking runs before, 0 of 9 after, with web search still working), and the server published only on the user's machine (M4). Khoj's other memory functions keep working.
