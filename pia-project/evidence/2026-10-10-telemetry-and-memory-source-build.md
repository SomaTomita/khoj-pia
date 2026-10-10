# Telemetry and memory in the source build

- **Date**: 2026-10-10
- **Khoj version**: built from source, reported as `0.0.0+20d3e47a` (our commit on top of upstream `ae229ca8`, no changes to `src/`)
- **Setup**: `BUILD_FROM_SOURCE=1 ./pia-project/setup.sh`, `docker-compose.yml` defaults with Ollama `gemma3:4b`. `KHOJ_TELEMETRY_DISABLE` not set, server started with `--anonymous-mode`
- **How to reproduce**: upload the notes in `../screenshots/sample-notes/`, ask the two questions shown in `../screenshots/`, then read `./pia-project/dev.sh logs`
- **Raw log**: kept locally in `raw/`, not committed

## Telemetry

Records are still collected and uploaded by default. One record (IDs shortened).

```python
{'telemetry_type': 'api', 'server_version': '0.0.0+20d3e47a', 'os': 'Linux',
 'timestamp': '2026-10-10 00:08:11', 'user_agent': 'curl/8.7.1', 'referer': 'unknown',
 'host': 'localhost:42110', 'server_id': 'fb721553-...',
 'subscription_type': 'standard', 'is_recurring': False, 'client_id': 'default',
 'num_org': 0, 'num_markdown': 2, 'num_pdf': 0, ...}
```

Compared with the 1.42.10 record in `2026-10-05-telemetry-khoj-1.42.10.md`

- `client_host` (the client IP address) is **not** sent by the source build. It appeared 0 times in the log.
- `server_id` (the user UUID) is still in every record.
- `referer` still contains the open conversation, for example `http://localhost:42110/chat?conversationId=7e07d263-...`.
- Chat records add `conversation_command` (the tools used, such as `notes`), `agent` and `cost`.
- Uploads were logged at 00:09:34, 00:12:34 and 00:15:34, so about every 3 minutes. The job is scheduled every 2 minutes and the scheduler is polled every 60 seconds.
- The upload failed with `404 Client Error` for `https://khoj.beta.haletic.com/v1/telemetry`, as on 2026-10-05.

## Memory

Memory was on by default and nothing was configured. After two chats with the fictional student "Alex", Khoj saved nine facts in `UserMemory` without asking, including

```
I am Alex, a master's student in Leuven
I prefer to study in the mornings
My exam is on 20 January
I need help with scenario-based questions related to GDPR and differential privacy
```

Each fact is also written to the log, for example `Creating memory: I am studying GDPR`. Some facts were saved twice. Screenshot `../screenshots/2026-10-10-5-memories-saved-automatically.png`.

## Why it matters for the PIA

- The fixed user UUID and the conversation ID in the referer still let the telemetry receiver link events over time, even without the IP address.
- Memory turns a one-off sentence in a chat into a lasting profile (name, place, study habits, dates), stored in the database and in the log file.
