# Memory runtime evidence, 9 November 2026

These images supplement `tests/test_pia_memory.py`. All data is fictional. They are renderings of actual captured output, not screenshots of Khoj's web interface: no frontend build was available because the Docker daemon was not running. Notes and limits are in [../../evidence/2026-11-09-memory-access-and-extraction.md](../../evidence/2026-11-09-memory-access-and-extraction.md).

| File | Shows | Use |
|---|---|---|
| `01-memory-tests.png` | Result of `pytest tests/test_pia_memory.py -v`: 3 failed, 2 passed. The two passes are the controls (anonymous mode off). | Section 2.4.1, added tests |
| `02-anonymous-mode-lan-access.png` | Unauthenticated `GET` and `DELETE` on `/api/memories` sent to the machine's LAN address with anonymous mode on, and the 403 control. | Section 2.4, access control |
| `03-extractor-attached-file.png` | Output of the real memory extractor (`gemma3:4b`) with and without an attached file that contains an instruction. Three runs each. | Section 2.4, attached files |

Image 3 is an example from one model, not a rate. Image 2 was captured from the same machine by its LAN address, not from a second device.
