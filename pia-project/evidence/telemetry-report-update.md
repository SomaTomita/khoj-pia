# Proposed Google Docs update

Destination: `pic-project`, tab `<Report> 16th Nov`, sections 2.5, 2.6.3 and 3.3. Preserve the existing telemetry evidence, figures and before/after results. Add the text below and update the outdated test-file path. No changes to the team's individual working tabs.

## 2.5 Issue 3. Telemetry links a user's activity over time

Insert before the existing paragraph beginning “Runtime logs showed repeated upload attempts”. Keep the existing identifier and linkability discussion.

Additional runtime checks showed that telemetry can also contain conversation-derived text. We shared a fictional chat mentioning type 2 diabetes, then opened and continued it through Khoj's interface. The resulting events included `type-2-diabetes` in the shared-page `referer` and in `forked_conversation`. Deliberately sharing a chat does not necessarily imply agreeing to send its topic to a separate analytics service. This concerns shared-chat metadata; it does not demonstrate disclosure of every private conversation.

In a separate conditional check, submitting a fictional number through the optional phone API produced an event containing that number and the same `server_id` as earlier usage records, before phone verification. This permits linking the submitted number to previous activity, but does not establish ownership of that number. The observed settings screen did not expose phone registration, so this was an API check with OTP delivery stubbed, rather than a normal settings-screen workflow. Section 2.5.1 gives the method and limits of both checks.

## 2.5.1 Privacy tests — telemetry (formerly 2.6.3)

Keep the original four-case explanation and before/after figures. Replace the old file path `pia-project/test_telemetry.py` with `tests/test_pia_telemetry.py` in this section. Add the following after the original opt-out/identifier-test discussion.

### Additional regression cases

We retained those four cases and added three checks using the real backend functions and a temporary Postgres database. They cover shared-chat copying, shared-page viewing and linking a submitted phone number to earlier usage. All three failed on the original backend, giving five failures and two passes across the seven cases. These failures mean that the outgoing payload contains values the privacy assertions require it to exclude; the functional checks run before those assertions. External HTTP requests are mocked in these automated tests.

| Added check | Observed result on the original backend |
|---|---|
| Shared-chat copying | `forked_conversation` contains a public slug derived from the fictional health statement. |
| Shared-page viewing | `referer` contains the shared URL, including the health-related text. |
| Phone registration | The submitted number and earlier usage events can be joined through the same `server_id`. The number remains unverified. |

### Browser actions and captured HTTP uploads

On 5 November 2026, we also exercised the shared-chat paths in a browser. A two-message fictional conversation was preloaded through the DB adapter, shared using Khoj's Share button, and opened through its generated URL. Entering `/help` on that shared page triggered the fork operation; the original messages were present in the copied DB conversation. No new model reply was generated because an inference service was not configured.

We retained the real telemetry collection, record-building and upload functions, but redirected the upload destination to a loopback HTTP receiver that recorded the actual POST bodies. The captured viewing event contained `type-2-diabetes` in `referer`; the fork event contained it in `forked_conversation`. This confirms a route from browser action to outgoing telemetry, beyond the synthetic function inputs used by the regression tests.

[Insert the shared-page screen and received-event image as panels (a) and (b), with one caption below.]

Figure 2.Telemetry.Shared. (a) The fictional shared chat opened in Khoj. (b) The received telemetry contains conversation-derived health text in the referrer URL. Panel (a) is a direct UI screenshot; panel (b) is a rendering of captured JSON. UUIDs are shortened.

[Insert the fork-event image.]

Figure 2.Telemetry.Fork. Continuing the shared chat produces a fork event whose `forked_conversation` field also contains the health-related text. This separate field would remain if only the referrer were removed. The image renders actual captured JSON.

For the phone check, the current settings screen had no registration control. We therefore enabled the optional phone route in the validation launcher, stubbed OTP delivery and made a browser-originated POST with a fictional number. The API returned HTTP 200. A later registration event contained the same account ID as an earlier usage event, and a DB check confirmed that the number was still unverified. This is conditional API evidence, not a reproduction of normal phone registration through the settings UI.

[Insert the phone-linkage image.]

Figure 2.Telemetry.Phone. The earlier usage event and later phone-registration event share a persistent account ID, linking usage to a submitted, unverified number. Optional phone routing was enabled for this API check; OTP delivery was stubbed. The image renders captured JSON and the DB verification check.

These runtime checks used this checkout's backend and frontend assets extracted from the existing local prebuilt image, rather than a fresh matching frontend build. A single fictional account performed sharing and copying; cross-user disclosure was not tested, and the topic of a shared chat need not describe its viewer. Uploads were triggered every five seconds for capture. The loopback receiver confirms outgoing content, not receipt or storage by the production telemetry service. The three added automated cases were rerun and all failed consistently with these observations.

[Insert the additional-test results image.]

Figure 2.Telemetry.AddedTests. Captured pytest output for the three added regression cases: three failures on the original backend, with the original four cases deselected. This is a rendering of command output, separate from the browser-based HTTP capture.

## 3.3 Recommendation for issue 3: Minimise telemetry and make participation explicit

Keep the existing recommendations, local minimisation prototype and installation-ID limitation. Replace the outdated sentence saying the phone and public-slug paths have not received dedicated regression tests with:

The phone-number and public-conversation-slug paths now have dedicated regression cases, supplemented by the browser and conditional API checks in Section 2.5.1. The original four-case before/after results remain evidence for the prototype; they should not be read as a seven-case retest of the same implementation.

Add:

The shared-chat checks show why removing account IDs alone is insufficient: URL and slug fields can also carry conversation-derived sensitive text. We recommend constructing telemetry from an explicit allowlist of fields needed for feature-use counts, such as the event name and client type, while excluding full URLs, conversation slugs, phone numbers and arbitrary metadata. Any persistent installation ID should be retained only where its analytical need is demonstrated.

Regression checks should inspect the complete outgoing payload for identifiers and conversation-derived values, while confirming that sharing, copying and phone registration still work. Browser-based checks should complement those tests where controls are exposed. Phone registration should remain a separately documented conditional path until its user-facing reachability is established in the deployment being assessed. These changes reduce unnecessary disclosure; they do not establish anonymity or a legal-compliance finding.

Update telemetry test links in these three sections to `tests/test_pia_telemetry.py`.

## Images to upload

(Paths below refer to the layout before 13 November 2026; the images now live in `pia-project/screenshots/report/` and `ui/`.)

- `03-shared-chat-opened.png`: shared-page UI, Figure 2.Telemetry.Shared (a).
- `07-shared-view-payload.png`: received viewing event, Figure 2.Telemetry.Shared (b).
- `08-shared-fork-payload.png`: received copying event, Figure 2.Telemetry.Fork.
- `09-phone-linkage-payload.png`: conditional phone-API evidence, Figure 2.Telemetry.Phone.
- `10-added-tests.png`: automated-test output, Figure 2.Telemetry.AddedTests.

## Figure formatting across the main report

Preserve the existing images and caption descriptions. Follow Part 1: center each image within the text margins, retain its aspect ratio, and place a centered caption below. Use Arial 10 pt and dark grey for captions, with normal body text remaining unchanged. Keep each caption with its image where pagination allows. Use the full text width where necessary for legibility; do not stretch narrow screenshots or force unlike aspect ratios to the same height.

Replace global running labels such as “Figure 7” with stable section-and-topic labels, and update their corresponding textual references. For example: `Figure 1.Deployment`, `Figure 1.LocalChat`, `Figure 2.Telemetry.Record`, `Figure 2.Telemetry.IdentifierTests`, `Figure 3.3.Minimisation`. Give other existing figures similarly descriptive labels based on their current section and subject; do not change their substantive descriptions. New figures use the exact labels and captions above. This avoids renumbering unrelated figures when images are added or removed.

## Approved structural constraint

Only telemetry substantive text is edited. Move the existing Web-search test heading, paragraph and full table unchanged into Issue 1, under `2.3.1 Privacy tests — web search`. Keep existing memory content unchanged and place any existing memory tests within Issue 2. Put telemetry tests under Issue 3 as `2.5.1 Privacy tests — telemetry`. Remove the redundant standalone privacy-tests heading after successful moves. Update the contents list and references to match. Other changes are limited to structure, image layout, figure labels and caption formatting; preserve non-telemetry caption wording.
