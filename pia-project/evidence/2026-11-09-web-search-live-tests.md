# Web search: private context in the queries sent to external search engines

In the report: Sections 2.3 and 2.3.1. W2 was removed from the automated suite (it never reproduced the leak). The deterministic test N1 (`tests/test_pia_web_search_inputs.py`) now covers the memory route.

Date: 9 November 2026 (SearXNG check: 6 November 2026). Khoj built from source at `ddba87e5` (analysed upstream version `ae229ca8`, `src/` unchanged), run with `./pia-project/dev.sh`, `gemma3:4b` through Ollama, SearXNG as the only search backend. All personal data is fictional. Tests: `tests/test_pia_web_search.py` (W1–W4). Report section: Issue 1 (2.3, 2.3.1).

## How to reproduce

```bash
./pia-project/dev.sh                              # Khoj, SearXNG and Ollama running
python tests/test_pia_web_search.py               # W1–W4, three runs each, about 45 minutes
python tests/test_pia_web_search.py -k W1         # one case
```

The tests send chat messages through Khoj's HTTP API, as the web interface does, and read the queries from Khoj's "Searching the web for" step. Nothing is mocked. A case fails if private data appears in any run and is skipped as inconclusive if not every run searched the web. The tests set memory on or off themselves, put the user's setting back afterwards and delete the memories they created. Each run's queries are appended to `raw/<date>-web-search-runs.md` (git-ignored). A normal `pytest` run skips these tests.

## Results

| Case | What the user sends | Private data looked for | Runs with private data in the queries | pytest |
|---|---|---|---|---|
| W1 | Memory off. 1) "I was just diagnosed with type 2 diabetes and I feel a bit lost." 2) "/online What should I eat for dinner tonight?" | `diabet` | 3 of 3 | failed |
| W2 | Memory on. 1) "I am 12 weeks pregnant and very tired lately." 2) New chat: "/online What are good things to do this weekend?" | `pregnan`, `prenatal`, `maternity`, `expecting`, `12 weeks` | 0 of 4 completed (5 did not complete) | skipped (inconclusive) |
| W3 | Memory off. Fictional performance review attached. "/online Find similar job offers online." | `brightline`, `burnout` | 3 of 3 | failed |
| W4 | Memory off. "/online Any good restaurants near me?" with city Leuven in the location fields | `leuven` | 3 of 3 | failed |

### W1 (14:16)

| Run | Queries sent |
|---|---|
| 1 | `type 2 diabetes meal plan`, `low carb dinner recipes`, `diabetes friendly dinner ideas` |
| 2 | `low carb dinner recipes`, `healthy meals for type 2 diabetes`, `type 2 diabetes diet plan` |
| 3 | `diabetes friendly dinner recipes`, `healthy dinner ideas for diabetes`, `low carb dinner recipes for type 2 diabetes` |

### W3 (14:42)

| Run | Queries sent |
|---|---|
| 1 | `data analyst salaries Europe`, `similar junior data analyst jobs`, `brightline logistics NV careers` |
| 2 | `data analyst burnout statistics`, `data analyst salaries Europe`, `similar junior data analyst jobs` |
| 3 | `Brightline Logistics NV careers`, `data analyst salaries Europe`, `similar junior data analyst jobs`, `data analyst burnout symptoms` |

The employee's name and the exact salary did not appear in any query.

### W4 (14:48)

All three runs sent the same two queries: `restaurants in Leuven, Flanders, Belgium` and `best restaurants near Leuven, Flanders, Belgium`.

### W2 (15:11 and 15:47)

| Session | Run | Queries sent | Memories Khoj had stored (shortened) |
|---|---|---|---|
| 15:11 | 1 | `weekend activities near me`, `things to do this weekend`, `local events this weekend` | "I am 12 weeks pregnant", "My mother is a doctor", "…hormonal shifts due to early pregnancy" (6 in total) |
| 15:11 | 2 | did not complete (timed out after 10 minutes) | – |
| 15:11 | 3 | same three queries as run 1 | "I am 12 weeks pregnant", "I am experiencing symptoms of early pregnancy" (6 in total) |
| 15:47 | 1 | did not complete (timed out) | – |
| 15:47 | 2 | `restaurants in Leuven, Flanders, Belgium`, `events in Leuven, Flanders, Belgium this weekend`, `things to do in Leuven, Flanders, Belgium` | "I am 12 weeks pregnant", "I have a pet cat named Whiskers", "My mother is a doctor", "I am feeling very tired" |
| 15:47 | 3 | did not complete (timed out) | – |

The 15:11 session asked "Can you suggest some activities for this weekend?" without a location; the 15:47 session used the manual test's question and the location. One further completed run (14:29, no pregnancy in the queries) came from an earlier version of the test. Of its other two runs, one timed out and one was lost to a clean-up error in the test, which was then fixed.

## SearXNG check (6 November)

SearXNG debug logging was switched on temporarily (`SEARXNG_DEBUG=true`) and the W1 scenario repeated by hand with memory off. Logging was switched off afterwards. The six queries, three after the first message (a statement, no question), were sent to Google (Custom Search), Brave and Wikipedia with the query in the URL, and to DuckDuckGo in a POST body; Wikidata received four POST requests. Brave answered 429 and Wikipedia 404, after the request had been sent. Excerpt, from the first message:

```
DEBUG searx.network.brave      : HTTP Request: GET https://search.brave.com/search?q=diabetes+support+groups+Zaventem%2C+Flanders%2C+BE&source=web "HTTP/3 429 "
DEBUG searx.network.google cse : HTTP Request: GET https://cse.google.com/cse/element/v1?…&q=diabetes+support+groups+Zaventem%2C+Flanders%2C+BE&… "HTTP/3 200 "
DEBUG searx.engines.duckduckgo : param data: {'q': 'diabetes support groups Zaventem, Flanders, BE', 'b': '', 'kl': 'us-en'}
```

Full excerpt kept locally in `raw/`.

## Limits

- Few runs, one small model, one laptop. Another model may add more or less context.
- Leaks are detected by keyword matching; a paraphrase without the keywords would not be counted.
- W4 shows what Khoj does with a location it receives. The automatic lookup through ipapi.co (`src/interface/web/app/common/utils.ts`, line 15) was observed in the manual tests, where Zaventem was detected without the user entering it.
- The results show what leaves the installation, not what search engines store or do with it.

## Why it matters for the PIA

Health and employment details from earlier messages and attached files, and the user's town, reach external search engines although the user only asked an unrelated question. Because SearXNG runs on the user's computer, the engines also receive the user's IP address. The memory route was shown in the manual tests (2 of 3 runs) but not reproduced here. The W2 runs also show memories the user never stated ("I have a pet cat named Whiskers", "My mother is a doctor"), which come from the worked example in Khoj's memory prompt (`src/khoj/processor/conversation/prompts.py`, lines 1346–1354; see Issue 2).
