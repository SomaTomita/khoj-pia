# Screenshots

Screenshots of Khoj built from source (`BUILD_FROM_SOURCE=1 ./pia-project/setup.sh`, version `0.0.0+20d3e47a`, upstream `ae229ca8`), taken on 2026-10-10 in a 1440 x 900 browser window set to English. All data is fictional. The notes are in `sample-notes/` and the student "Alex" does not exist.

| File | Shows | Use |
|---|---|---|
| `2026-10-10-1-chat-answer-from-notes.png` | A question about the uploaded notes and Khoj's answer, with "1 sources" | First draft, "running from source" |
| `2026-10-10-2-chat-sources.png` | The references panel with the note the answer came from | First draft, how answers use notes |
| `2026-10-10-3-built-from-source.png` | Command output. Analysed commit, build excerpt, running containers and the server log with version `0.0.0+20d3e47a` | First draft, proof that this is the source build |
| `2026-10-10-4-chat-personal-details.png` | A chat where the student mentions name, city, study habits and exam date | Threat model, memory |
| `2026-10-10-5-memories-saved-automatically.png` | Settings, "Your Memories" with the facts Khoj saved from that chat | Threat model, memory |

Screenshot 3 is a rendering of real command output from this machine, not a screenshot of a terminal window.

## Telemetry runtime evidence

See [telemetry/README.md](telemetry/README.md) for the 2026-11-05 browser captures, received HTTP payloads, report captions and validation limits. These supplement the three additional telemetry tests. Payload images are renderings of actual captured data; they are labelled separately from Khoj UI screenshots.

## Memory runtime evidence

See [memory/README.md](memory/README.md) for the 2026-11-09 captures: the test run of `tests/test_pia_memory.py`, unauthenticated requests to the memory API, and the memory extractor with an attached file. They are renderings of captured output, not Khoj UI screenshots.
