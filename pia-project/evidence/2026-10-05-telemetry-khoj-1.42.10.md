# Telemetry sent by default (Khoj 1.42.10)

- **Date**: 2026-10-05
- **Khoj version**: 1.42.10 (prebuilt image `ghcr.io/khoj-ai/khoj:latest`, not built from this repository's source)
- **Setup**: `docker-compose.yml` defaults with Ollama enabled. `KHOJ_TELEMETRY_DISABLE` not set, server started with `--anonymous-mode`
- **How to reproduce**: start Khoj with `./pia-project/dev.sh`, open the web app, then read `./pia-project/dev.sh logs`
- **Raw log**: kept locally in `raw/`, not committed

## What the log shows

Telemetry is enabled at startup.

```
INFO     khoj: 🚒 Initializing Khoj v1.42.10
INFO     khoj.configure: 📡 Telemetry enabled
```

About once a minute, Khoj tries to upload the collected events to an external server.

```
INFO     khoj.configure: 📡 Uploading telemetry to https://khoj.beta.haletic.com/v1/telemetry...
```

One uploaded event, after opening a conversation in the web app (IDs shortened).

```python
{'telemetry_type': 'api', 'server_version': '1.42.10', 'os': 'Linux',
 'timestamp': '2026-10-05 14:33:12', 'client_host': '192.168.65.1',
 'user_agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/154.0.0.0 Safari/537.36',
 'referer': 'http://localhost:42110/chat?conversationId=bf79128c-...',
 'host': 'localhost:42110', 'server_id': 'd8f8dc7a-...',
 'subscription_type': 'standard', 'is_recurring': False, 'client_id': 'default',
 'api': 'chat_options'}
```

The upload failed, because the endpoint returned 404 on that day.

```
ERROR    khoj.configure: 📡 Error uploading telemetry: 404 Client Error: Not Found for url: https://khoj.beta.haletic.com/v1/telemetry
```

## Why it matters for the PIA

- `server_id` is a per-user UUID that stays the same until the Khoj data is deleted (it changed only after `docker compose down -v`), so events can be linked over time.
- `client_host`, `user_agent` and `referer` add the client IP, browser and OS, and the open conversation ID.
- The official docs describe this telemetry as "completely anonymized".
- The upload failing with 404 does not change that the data leaves the machine as an HTTP request.

## Caveat

This is the behaviour of the 1.42.10 image. The source code in this repository (upstream `ae229ca8`) is newer and, according to `../architecture/README.md`, no longer sends `client_host`. Check the source version before using this in the report.
