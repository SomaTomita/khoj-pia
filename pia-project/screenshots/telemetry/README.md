# Telemetry runtime evidence — 5 November 2026

These captures supplement the three added cases in `tests/test_pia_telemetry.py`. They are not screenshots of pytest. All conversation and phone data is fictional.

## What was observed

| Action | Received telemetry | Result |
|---|---|---|
| Open a shared chat | `get_shared_chat_history` includes `type-2-diabetes` in `referer` | Conversation-derived health text enters telemetry. |
| Continue a shared chat | `fork_public_conversation` includes the same text in `forked_conversation` | A second metadata field carries the shared chat's topic. The copied messages were also checked in the DB. |
| Submit a phone number through the optional API | `set_phone_number` includes the submitted number and the same `server_id` as earlier `chat_sessions` events | Earlier usage can be linked to the submitted number, before phone verification. This is a conditional API result, not a phone UI reproduction. |

The receiver accepted actual HTTP POSTs from Khoj's real `upload_telemetry()` function. Only the destination was redirected to `http://127.0.0.1:42112/telemetry`; the normal destination in this source is `https://khoj.beta.haletic.com/v1/telemetry`. This demonstrates the content of outgoing telemetry, not delivery to or storage by Khoj's remote service.

## Images and captions

| File | Caption / role |
|---|---|
| `02-share-url.png` | Clicking Khoj's Share button generates a public URL derived from the conversation's first message. The textbox clips the end; the complete URL is in the captured event. |
| `03-shared-chat-opened.png` | The generated shared page opened in the browser. Pair with image 07. |
| `05-fork-created.png` | The copied conversation is displayed after the fork. The new model reply was not generated because no inference provider was configured. |
| `06-settings-no-phone-control.png` | The current settings page has no phone input. Do not describe the phone check as a normal settings-screen operation. |
| `07-shared-view-payload.png` | Actual receiver JSON from opening the shared page: health text appears in `referer`. |
| `08-shared-fork-payload.png` | Actual receiver JSON from continuing the shared page: health text appears in `forked_conversation`. |
| `10-added-tests.png` | Rendering of actual pytest output: the three added cases fail on the original backend. |
| `09-phone-linkage-payload.png` | An earlier usage event and later phone-registration event carry the same account ID. The number was still unverified in the DB. |

Images 02, 03, 05 and 06 are direct browser screenshots of Khoj. Images 07–09 are browser screenshots of local HTML renderings of actual captured JSON, not terminal screenshots or Khoj screens. The underlying data is retained in `captured-evidence.json`; the temporary HTML files used for capture have been removed. UUIDs are shortened to eight characters in these renderings. No telemetry values were invented to illustrate a failure.

## Conditions and limits

- Backend: current worktree at `4e67b7a8`; no changes to files under `src/`. The telemetry test and README changes were uncommitted.
- UI: built assets extracted from the existing local `ghcr.io/khoj-ai/khoj:latest` image, not a new frontend build from this checkout. The browser called this checkout's real backend routes. Do not present this as a fully matched source build of both frontend and backend.
- Isolated Postgres: temporary `khoj-pia-testdb` container, loopback port 55432. No existing chats or accounts were used.
- Anonymous mode used the synthetic `default` account. Sharing and copying used the same account. These captures do not demonstrate cross-user disclosure or establish that a viewer has the condition described by a shared chat.
- A two-message fixture was preloaded through the real DB adapter; message dates were corrected to the UI's expected format. Sending a health statement to an inference model was outside this check.
- The capture launcher called the real uploader every five seconds rather than using Khoj's normal scheduler. This check does not establish the production upload interval.
- To exercise the optional phone route, the launcher enabled its Twilio feature flag and replaced `create_otp()` with a no-op success. No WhatsApp message or real number was used.
- The phone check was a browser-originated `fetch()` POST to `/api/phone?phone_number=%2B447700900123&client=web`; it returned HTTP 200 and `{"status":"ok"}`. The current settings UI does not expose a corresponding control. This is weaker evidence of user-facing reachability than the shared-chat checks.
- The submitted phone number is not proof of the user's identity or ownership. A stable ID nevertheless permits linking it to earlier usage.
- Runtime receiver data agrees with the three failing regression tests. It does not show that full private chat bodies are always uploaded, that arbitrary private chats are publicly accessible, or that the production telemetry endpoint stores these records.

Raw receiver JSON, server access logs, DB checks and the exact launcher used are retained locally in `pia-project/evidence/raw/2026-11-05-telemetry/` (git-ignored). `captured-evidence.json` contains the selected events and DB checks with UUIDs shortened.

## Suggested report paragraph

We supplemented the automated telemetry tests with browser actions against an isolated instance of the current backend. A fictional chat mentioning type 2 diabetes was preloaded and shared through Khoj's interface. Opening the shared page produced a `get_shared_chat_history` event whose `referer` contained the health-related text. Continuing that chat created a private copy and produced a `fork_public_conversation` event containing the same text in `forked_conversation`. We captured actual HTTP uploads at a loopback receiver by redirecting the telemetry destination. The result shows that conversation-derived sensitive text can enter usage telemetry through URLs and metadata; it does not establish receipt or storage by the production service. The UI assets came from the existing prebuilt image, while the backend came from our checkout.

In a separate conditional check, we enabled the optional phone API and stubbed OTP delivery. A browser-originated registration request emitted a submitted, unverified phone number with the same persistent ID used in earlier usage events. This demonstrates linkability within that configuration. It was an API check, since the observed settings screen did not expose a phone-registration control.

For the main report, use images 03 and 07 together, then image 08 as evidence of the additional fork field. Keep the conditional phone check in a separate paragraph or appendix.

Report-ready text with embedded figures: [telemetry runtime note](../../evidence/2026-11-05-telemetry-runtime.md).
