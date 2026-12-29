# How the report was made

The report is submitted separately. This page describes how we got there and which files each section is based on.

## Approach

We started from the system diagram and used it to decide where to look in the code.

1. **Choose a version.** We chose one upstream commit, `ae229ca8`, and built Khoj from source, so that diagrams, line numbers and tests refer to the same code.
2. **Describe the system.** We read the code and drew the components and every connection that leaves the computer (Figure 1). The working diagrams and code references are in [`reference/`](reference/README.md).
3. **Model the threats.** From the architecture we listed the data at risk, the adversaries and the trust boundaries, and drew one data flow diagram per issue (Figures 2, 5 and 8). Threats are named after LINDDUN.
4. **Observe the behaviour.** We ran Khoj with fictional data and recorded what it sent, stored and logged in [`evidence/`](evidence/README.md).
5. **Rank the issues.** We used three criteria: whether data leaves the installation, how long it persists and how much control the user has.
6. **Turn each issue into tests.** Each test asserts the privacy-friendly behaviour, so it fails on the original code. Where the result depends on the model, a deterministic test covers the cause and live tests show the effect.
7. **Build and test the recommendations.** We implemented the main recommendations as small prototypes and ran the same tests again.
8. **Write the report from the records.** Numbers and figures in the report come from the evidence files. The figures are in [`figures/`](FIGURES.md).

## Timeline

| Date (2026) | Step | Record or commit |
|---|---|---|
| 5 October | Khoj imported at `ae229ca8`; setup scripts; first look at telemetry in the prebuilt image | [Telemetry in Khoj 1.42.10](evidence/2026-10-05-telemetry-khoj-1.42.10.md) |
| 5 to 17 October | Architecture diagrams; Khoj built and run from source | [Telemetry and memory in the source build](evidence/2026-10-10-telemetry-and-memory-source-build.md) |
| 4 to 6 November | Telemetry tests; real uploads captured with a local receiver | [Captured uploads](evidence/2026-11-05-telemetry-runtime.md) |
| 9 November | Memory tests; live web search tests; check of what SearXNG forwards | [Memory](evidence/2026-11-09-memory-access-and-extraction.md), [web search](evidence/2026-11-09-web-search-live-tests.md) |
| 13 November | Test set narrowed to the cases used in the report | `4834ac8d`, `8a5b69a6` |
| 1 to 2 December | First prototype: fewer inputs for web search, memory off by default, local access only | [First prototype](evidence/2026-12-02-prototype-issue1-fixes.md), `21f16756` |
| 10 December | Second prototype: the user approves web search queries | [Approval step](evidence/2026-12-10-prototype-query-approval.md), `fea49964` |
| 14 December | Telemetry fields removed | `5e727fdb` |
| 29 December | Final figures, repository prepared for submission | [Figures](FIGURES.md) |

## Changes along the way

- **W2 (memory reaching the search queries) is not in the automated live tests.** It leaked in two of three manual runs but in none of the four completed automated runs. The deterministic test N1 covers this route instead.
- **Logging tests were dropped.** Early tests on private data in Khoj's log file (commit `09fbc7ff`) did not become one of the three issues in the report, so they are not in the final test set.
- **A second prototype was needed.** The first one limits what the query writer sees, but a query can still contain private details from the current message. The approval step covers that case.

## Material behind each section

| Report section | Material |
|---|---|
| 1.1 to 1.5 Application description | [`reference/`](reference/README.md), [setup guide](SETUP-macOS.md), Figure 1 |
| 2.1 Threat model, 2.2 Ranking | Figures 1, 2, 5 and 8; the records listed below |
| 2.3 Issue 1, web search | [Live tests and SearXNG check](evidence/2026-11-09-web-search-live-tests.md), `tests/test_pia_web_search_inputs.py`, `tests/test_pia_web_search.py` |
| 2.4 Issue 2, memory | [Access and extraction](evidence/2026-11-09-memory-access-and-extraction.md), [source build](evidence/2026-10-10-telemetry-and-memory-source-build.md), `tests/test_pia_memory.py` |
| 2.5 Issue 3, telemetry | [Captured uploads](evidence/2026-11-05-telemetry-runtime.md), `tests/test_pia_telemetry.py` |
| 3.1 Web search and memory | [First prototype](evidence/2026-12-02-prototype-issue1-fixes.md), [approval step](evidence/2026-12-10-prototype-query-approval.md), `tests/test_pia_query_approval.py` |
| 3.2 Telemetry | `log_telemetry()` in `src/khoj/utils/helpers.py`, [test runs before and after](evidence/data/2026-12-14-telemetry-rerun/) |
| 3.3 Revised architecture | Figure 13 |
