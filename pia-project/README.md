# Privacy Impact Assessment of Khoj

Code, tests and evidence for our privacy impact assessment (PIA) of [Khoj](https://github.com/khoj-ai/khoj), an open source personal AI assistant. The report itself is submitted separately.

- **Course**: Privacy and Big Data: Practical Sessions [H00Y3a], KU Leuven, 2026-2027
- **Group**: Abby Nguyen, David O'Grady, Eva Cornelis, Soma Tomita
- **Analysed version**: upstream commit [`ae229ca8`](https://github.com/khoj-ai/khoj/tree/ae229ca8), run locally with `gemma3:4b` through Ollama
- **Data**: all personal data in the tests and screenshots is fictional

## Main finding

Khoj can run its language model locally, but personal data can still leave the computer. By default, it passes on more context than a task needs, without showing the user. We looked at three cases, wrote tests for them and built prototypes to fix them.

| | Issue | Tests | Prototype | Evidence |
|---|---|---|---|---|
| 1 | Web search can send private context to external search engines | N1 [`test_pia_web_search_inputs.py`](../tests/test_pia_web_search_inputs.py)<br>W1, W3, W4 [`test_pia_web_search.py`](../tests/test_pia_web_search.py) (live)<br>A1 to A6 [`test_pia_query_approval.py`](../tests/test_pia_query_approval.py) | Only the current question reaches the query writer: `generate_online_subqueries()` in [`helpers.py`](../src/khoj/routers/helpers.py)<br>The user approves queries: [`query_approval.py`](../src/khoj/processor/tools/query_approval.py), [`queryApproval.tsx`](../src/interface/web/app/components/queryApproval/queryApproval.tsx) | [Live runs](evidence/2026-11-09-web-search-live-tests.md)<br>[First prototype](evidence/2026-12-02-prototype-issue1-fixes.md)<br>[Approval step](evidence/2026-12-10-prototype-query-approval.md) |
| 2 | Memory is on by default and saves facts without asking | M0, M4, M5 [`test_pia_memory.py`](../tests/test_pia_memory.py) | Off by default: [migration `0100`](../src/khoj/database/migrations/0100_pia_memory_default_off.py)<br>Attached files left out: `extract_facts_from_query()` in [`helpers.py`](../src/khoj/routers/helpers.py)<br>Local access only: [`localhost-only.yml`](docker/localhost-only.yml) | [Access and extraction](evidence/2026-11-09-memory-access-and-extraction.md)<br>[First prototype](evidence/2026-12-02-prototype-issue1-fixes.md) |
| 3 | Telemetry links a user's activity over time | T1, T2 [`test_pia_telemetry.py`](../tests/test_pia_telemetry.py) | Identifying fields removed: `log_telemetry()` in [`helpers.py`](../src/khoj/utils/helpers.py) | [Captured uploads](evidence/2026-11-05-telemetry-runtime.md) |

Code changes are marked `PIA prototype` in the source. They are local prototypes for the assessment, not patches proposed to Khoj.

## Test results

Each test asserts the privacy-friendly behaviour, so it fails while the issue exists and passes once it is fixed.

| Tests | Before | After (`main`) |
|---|---|---|
| N1: only the current question reaches the query writer | 4 of 4 cases fail | pass |
| A1 to A6: nothing is sent without the user's approval | 6 of 6 fail (first prototype, without the approval step) | pass |
| M0: memory is off for a new user | 2 of 2 cases fail | pass |
| M5: attached files do not reach the memory extractor | fails | passes |
| M4: stored memories need credentials | fails with anonymous mode on | **still fails, as expected** |
| T1, T2: no identifiers or shared-chat topics in telemetry | 3 of 3 cases fail | pass |
| W1, W3, W4: private data in live search queries | 9 of 9 runs | 0 of 9 runs |

M4 still fails because anonymous mode is unchanged in the code. The recommended [network setting](docker/localhost-only.yml) blocks access from other devices, but programs on the same computer can still read memories without credentials.

## Run the tests

The deterministic tests need no Docker, model or network connection. They use an embedded Postgres database. Install the locked dependencies with [uv](https://docs.astral.sh/uv/) and run from the repository root.

```bash
uv sync --frozen --extra dev --python 3.12
source .venv/bin/activate

USE_EMBEDDED_DB=true python -m pytest \
  tests/test_pia_memory.py tests/test_pia_web_search_inputs.py \
  tests/test_pia_query_approval.py tests/test_pia_telemetry.py
```

On macOS 27, the locked version of scipy does not load. If the tests stop with an `ImportError` from scipy, run `uv pip install scipy==1.16.3` and try again.

Expected on `main`: **18 passed, 1 failed**. The failure is M4 with anonymous mode on, explained above.

### See the tests fail on the original code

At commit `8a5b69a6`, `src/` is identical to the analysed upstream version and the tests are already present. A separate worktree leaves your checkout unchanged. Use the same virtual environment.

```bash
git worktree add ../khoj-original 8a5b69a6
cd ../khoj-original
USE_EMBEDDED_DB=true python -m pytest \
  tests/test_pia_memory.py tests/test_pia_web_search_inputs.py tests/test_pia_telemetry.py
```

Expected: **11 failed, 1 passed**. The pass is the M4 control, with anonymous mode off.

The approval tests compare against the first prototype, commit `8732aef1`. From the repository root:

```bash
git worktree add ../khoj-first-prototype 8732aef1
cp tests/test_pia_query_approval.py ../khoj-first-prototype/tests/
cd ../khoj-first-prototype
USE_EMBEDDED_DB=true python -m pytest tests/test_pia_query_approval.py
```

Expected: **6 failed, 1 passed**. The pass is A7, the control with the approval step switched off.

### Live tests

W1, W3 and W4 send real chat messages to a running Khoj and take about 45 minutes. Results can vary, because the model writes different queries each time.

```bash
# macOS only, see SETUP-macOS.md
BUILD_FROM_SOURCE=1 ./pia-project/setup.sh

# Switch the approval step off for these tests
docker compose -f docker-compose.yml -f docker-compose.override.yml \
  -f pia-project/docker/live-tests.yml up -d

python tests/test_pia_web_search.py
```

The approval step must be off, because these tests use the HTTP API, which cannot answer the approval request. With it on, Khoj does not search and the tests are inconclusive.

## Where to find things

| Path | Contents |
|---|---|
| [`METHOD.md`](METHOD.md) | How the report was made, from choosing the version to the final figures, with the material behind each section |
| [`FIGURES.md`](FIGURES.md), [`figures/`](figures/) | Every figure of the report, with its source |
| [`evidence/`](evidence/README.md) | Dated records of what we observed and how to reproduce it |
| [`reference/`](reference/README.md) | Background: how Khoj works, with diagrams and code references |
| [`docker/`](docker/) | Source build with pinned dependencies, and the Compose settings for M4 and the live tests |
| [`SETUP-macOS.md`](SETUP-macOS.md) | Running Khoj locally, with `setup.sh` and `dev.sh` |
| [`WORKFLOW.md`](WORKFLOW.md) | The group's working agreement |

To review every change to Khoj's own code:

```bash
git diff 8a5b69a6 main -- src
```

## Limits

- The live results rest on three runs per case, one small model and one computer.
- We observed what leaves the installation, not what external services do with it.
- Access through the network address was tested from the same machine, not from a second device.
- Telemetry without account identifiers is minimised, not anonymous. An installation ID, the host and browser information remain.

## Licence

Khoj is licensed under the [GNU AGPL v3](../LICENSE). Our changes to it are covered by the same licence.
