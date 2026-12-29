# Figures of the report

All files are in [`figures/`](figures/). Numbers match the submitted report.

## Main text

| Figure | File | Source |
|---|---|---|
| 1 Deployment and external data flows | [`figure-01-deployment.png`](figures/figure-01-deployment.png) | Diagram, `src/figure-01-deployment.py` |
| 2 Web search data flow | [`figure-02-web-search-dfd.png`](figures/figure-02-web-search-dfd.png) | Diagram, `src/figure-02-web-search-dfd.dot` |
| 3 Private context in search queries | [`figure-03-queries.png`](figures/figure-03-queries.png) | Screenshots of the manual tests W2 and W1 |
| 4 N1 on the original code | [`figure-04-n1-before.png`](figures/figure-04-n1-before.png) | [pytest output](evidence/data/2026-11-13-tests/) |
| 5 Memory data flow | [`figure-05-memory-dfd.png`](figures/figure-05-memory-dfd.png) | Diagram, `src/figure-05-memory-dfd.dot` |
| 6 Facts saved from a chat | [`figure-06-memory-saved.png`](figures/figure-06-memory-saved.png) | Screenshot, 10 October |
| 7 Memories read without credentials | [`figure-07-memory-api.png`](figures/figure-07-memory-api.png) | [curl output](evidence/data/2026-11-09-memory/) |
| 8 Telemetry data flow | [`figure-08-telemetry-dfd.png`](figures/figure-08-telemetry-dfd.png) | Diagram, `src/figure-08-telemetry-dfd.dot` |
| 9 Telemetry record | [`figure-09-telemetry-record.png`](figures/figure-09-telemetry-record.png) | [Transcribed log](evidence/transcribed/telemetry-record.txt) |
| 10 T1 and T2 before and after | [`figure-10-telemetry-before-after.png`](figures/figure-10-telemetry-before-after.png) | [pytest output](evidence/data/2026-12-14-telemetry-rerun/) |
| 11 Health text in telemetry | [`figure-11-shared-chat-payloads.png`](figures/figure-11-shared-chat-payloads.png) | [Captured JSON](evidence/2026-11-05-telemetry-captured-evidence.json) |
| 12 Change in `log_telemetry()` | [`figure-12-log-telemetry-change.png`](figures/figure-12-log-telemetry-change.png) | [Transcribed code](evidence/transcribed/fig3-3-prototype-code.txt) |
| 13 Revised architecture | [`figure-13-revised-architecture.png`](figures/figure-13-revised-architecture.png) | Diagram, `src/figure-13-revised-architecture.dot` |

## Appendices

| Appendix | Files | Source |
|---|---|---|
| 1 Source excerpts | [`1a`](figures/appendix-1a-query-prompt.png), [`1b`](figures/appendix-1b-query-inputs.png) | Khoj's source at `ae229ca8` |
| 2 Khoj's answers | [`w4-answer.png`](evidence/screenshots/manual-tests/w4-answer.png), [`w1-answer.png`](evidence/screenshots/manual-tests/w1-answer.png) | Screenshots of the manual tests |
| 3 Manual tests | [W2 and W3](figures/appendix-3-manual-w2-w3.png), [attached file](figures/appendix-3-performance-review.png), [server log for W4](figures/appendix-3-restaurant-queries.png) | Screenshots, test source, [transcribed log](evidence/transcribed/appendix3-restaurant-queries.txt) |
| 4 SearXNG log | [`4`](figures/appendix-4-searxng-requests.png) | [Transcribed log](evidence/transcribed/appendix4-searxng-requests.tsv) |
| 5 Live test runs | [`5`](figures/appendix-5-live-runs.png) | [Evidence record](evidence/2026-11-09-web-search-live-tests.md) |
| 6 Test source | [N1](figures/appendix-6-issue1-n1.png), [M0 and M4](figures/appendix-6-issue2-m0-m4.png), [M5](figures/appendix-6-issue2-m5.png), [T1](figures/appendix-6-issue3-t1.png), [T2](figures/appendix-6-issue3-t2.png) | `tests/test_pia_*.py` |
| 7 First prototype | [`7a`](figures/appendix-7a-web-search-code.png), [`7b`](figures/appendix-7b-memory-code.png), [`7c`](figures/appendix-7c-tests-before-after.png), [`7d`](figures/appendix-7d-live-runs-and-network.png) | `git diff 8a5b69a6 21f16756`, [evidence record](evidence/2026-12-02-prototype-issue1-fixes.md) |
| 8 Approval step | 8a to 8c: [request](evidence/screenshots/2026-12-10-approval-1-request.png), [edit](evidence/screenshots/2026-12-10-approval-3-edit.png), [cancel](evidence/screenshots/2026-12-10-approval-5-cancelled.png) (cropped in the report); [`8d`](figures/appendix-8d-approval-code.png), [`8e`](figures/appendix-8e-approval-tests.png) | Screenshots, source, [pytest output](evidence/data/2026-12-10-query-approval/) |
| 9 Running from source | [`9a`](figures/appendix-9a-build-output.png), [`9b`](figures/appendix-9b-answer-from-notes.png) | [Transcribed output](evidence/transcribed/fig2a-build-output.txt), screenshot |

## How the figures are made

Terminal output, code and JSON are rendered from files, so that every figure has the same style ([theme](figures/src/THEME.md)). Titles and footnotes were added. Interface screenshots are real; some are cropped, and Figure 3 and Appendix 3 have more contrast for print.

The data flow diagrams follow the course notation: a rectangle is an external entity, a circle a process, two parallel lines a data store, and a dashed box the trust boundary. Test IDs on the arrows show which test covers which flow.

```bash
# From the repository root (macOS fonts, needs Pillow)
python pia-project/figures/src/render.py          # Appendices 1, 3, 4 and 6
python pia-project/figures/src/render_final.py    # Figures 3, 4, 6, 7, 9 to 12, Appendices 3, 5 and 9

# From pia-project/figures (needs Graphviz)
neato -Tpng -Gdpi=110 src/figure-05-memory-dfd.dot -o figure-05-memory-dfd.png
```

`figure-01-deployment.py` also needs the `diagrams` package. `render_prototype.py` (Appendix 7) uses captures that are not in the repository, and Appendices 8d and 8e have no script here.
