# Organiser review: /admin, /console, stage monitor (2026-11-28)

Reviewer session: "admin e2e". Not committed. App version: repo `main` at `f58b90d`; live build unknown (no version shown anywhere, see A-24).

**Environments**
- **LIVE** = https://eventmanager.extonmalayali.org, read-only. Binu typed the PIN. I only read pages, ran GET calls from the signed-in page and looked at screens. Nothing was saved, switched, applied, reordered, downloaded or played. No exports taken (real phones).
- **LOCAL** = `uvicorn app.main:app --port 8103`, fresh `EVENTS_DIR`/`CACHE_DIR` in my scratch folder, PIN from `.env.example` (2026), seeded with `docs/seed_demo_data.py` (patched copy, see A-22) plus my own acts, tracks and food. Server stopped at the end.

Screenshots: `docs/review-2026-11-28/img/admin-live-*` (real participant names visible, no phone numbers; do not publish) and `admin-local-*` (demo data). I skipped every screenshot that would show phone numbers (participants table, edit modal, spreadsheet).

Note: the live site was also being written to by the sibling guest session (ZZTEST sign-ups, a script-tag name, 300-character names, a 5-act jump from 16 to 21). Those are test data left on live, not organiser actions: Binu should delete them (A-21).

## Verdict

The organiser tools are broad and mostly well built (typed confirmations, preview-before-apply, readiness list, safety snapshots, CSV formula protection). Three things would hurt on show day and need fixing first:
1. **The console does not notice it is signed out** and silently queues every cue as "offline" (A-01).
2. **Live still uses the default PIN 2026**, one PIN for everybody, 4 digits (A-02, A-03, A-04).
3. **The stage monitor only works in the same browser as the console**; a TV, second laptop or phone cannot follow (A-05).

## Answers to the specific questions

| Question | Answer |
|---|---|
| Default PIN still on live? | **Yes.** `GET /api/auth/pin-status` returns `is_default: true`; Overview and readiness show "The Admin PIN is still the default". The default (2026) is printed in README, `.env.example` and both compose files. |
| Is one shared PIN enough for several organisers? | Not really. Every action is logged as "Admin / Role: admin", so no one can tell who did what. Changing the PIN signs everybody out at once (cookie is derived from the PIN). 4 digits = 10,000 guesses. One person's typos lock everybody out for 5 minutes (A-04). Fine for one trusted person, weak for a team. Suggest 2-3 named PINs or a per-person label, plus a longer passphrase. |
| Check-in on event day? | **Missing.** No "arrived" marker anywhere (admin, console, lineup). The only per-act states are track status and performance status. |
| Running order on a phone? | Admin Lineup is a wide table (horizontal scroll, no drag). The console is dark, desktop-shaped. There is no one-screen "run sheet for the stage manager" view on a phone. The offline ZIP contains `00_Run_Sheet.html` (good) but it is a download, not a page. See A-18. |
| Who has no track yet? | Available in three places (Overview card "17 acts still need one", readiness list, Lineup filter "Needs track"). The Overview/readiness text truncates to 5 names ("Binu Pradeep, Veda Vishnu, ..."). No "message these people" action (A-19). |
| Quick messaging? | **Missing.** No send/copy-list for "still needs a track", "bring your dish" or "we start in 30 min". Organisers must export phones and message by hand. The only broadcast is the 140-character on-screen announcement. |

## Findings

Severity: Blocker / High / Medium / Low. Type: Bug, UX, Design, Security, Data, Perf, Missing feature.

### Event-day breakers

**A-01 | /console | LOCAL | High | Bug (auth)**
Console never asks for the PIN when the session is gone and queues actions as offline.
- Steps: sign in, open /console, sign out (or let the 24 h cookie lapse, or change the PIN), reload /console, click an act to cue it.
- Expected: PIN dialog. Actual: console loads normally, the act shows "Cued", the bar says "Online (1 syncing...)" and "Waiting to sync, 1: Status set to On stage". The server never changed (`/api/live-status` still showed the old act, stage monitor and /live did not move). No error, no prompt, nothing retries successfully.
- Cause: `testAuthAndLoad()` in `app/static/js/console/queue-load.js` probes `GET /api/stage-queue`, which is public (returns 200 without a PIN), so it never sees a 401. The later POST/PATCH get 401 and the offline-queue code treats that as "offline".
- Evidence: `img/admin-local-console-signed-out-queued.jpg` (Cued, "Online (1 syncing...)", "Waiting to sync, 1"); reproduced twice. Related: A-13.
- Fix idea: probe an admin-only endpoint (e.g. `/api/vault/manifest`), and treat any 401 on a queued action as "sign in again" not "offline".

**A-02 | Readiness / Overview | LIVE | High | Security**
Live runs the shipped default PIN. `pin-status` true; readiness warn. Anyone who read the README can open /admin (all phone numbers, guardian names, backups) and /console (play audio to the venue, delete acts).
Fix idea: set `ADMIN_PIN` in the live `.env`, restart; use a non-guessable value (not a date or 1234).

**A-03 | Auth | LOCAL | Medium | Security**
Session cookie never changes and logout does not invalidate it. I logged in, logged out, then replayed the old cookie: still 200. Cookie is an HMAC of the PIN (known in the 2026-11 audit, item 10). Also `X-Admin-PIN` header is accepted on every endpoint, so a PIN in any script or log is full access.
Fix idea: random per-login token stored server side with expiry; logout deletes it.

**A-04 | Auth throttle | LOCAL | Medium | Security / UX**
Lockout hits the real organiser. After 8 wrong PINs from one client, the 9th request returns 429 `retry_after: 300`, and then the **correct PIN, a valid cookie and a valid header all return 429** for five minutes (`_guard` checks the limiter before the credentials). Global cap is 100 failures per 5 min for everybody. On live, if `TRUST_CLOUDFLARE` is not set, every visitor shares the proxy's IP key, so 8 typos by anyone locks the whole team out during the show. I could not check the live env value (not testable read-only).
Also: a 4-digit PIN only costs an attacker about 3.5 days at 8 tries per 5 minutes from a single key.
Fix idea: count failures only for wrong credentials from the same client; let a valid cookie bypass the limiter; confirm `TRUST_CLOUDFLARE=true` on live.

**A-05 | Stage monitor | LOCAL | High | Design / Bug**
`/console/stage-monitor` follows the console only through `BroadcastChannel` (`js/console/stage-monitor-sync.js`, `js/stage-monitor.js`), so it only works in the same browser profile as the console. Opened alone, it says "Waiting for the console / Open the stage monitor again from the sound console in this browser. Nothing is wrong on stage." A stage TV on a separate computer, phone or tablet cannot work. It also did not show the announcement I sent through the API (the announcement reaches it only via the console tab), and it flipped from "Connected to the console" to "Waiting for the console" within seconds when the console tab was in the background.
- On LIVE the monitor shows "STANDBY / Event Track Manager / Connecting..." with the generic app name instead of the event name.
Fix idea: drive the monitor from the existing `/api/live-status` SSE (`/api/live-stream`) so it works on any device; keep BroadcastChannel only as a faster path.

**A-06 | Console (two operators) | LOCAL | Medium | Bug / Design**
Two console tabs do not sync. Console A cued PK-001; console B kept showing its old cue (PK-004) after 4.5 s and cued PK-003; A stayed on PK-001 while the server (and /live) said PK-003. No live push, no "someone else cued" warning. A backup operator laptop can show the wrong act and play the wrong track.
Fix idea: console subscribes to `/api/live-stream` and re-renders; warn when server state differs from local.

**A-07 | Console / API cue | LOCAL | Medium | Bug**
Cueing a second act leaves the first as "On Stage". `POST /api/set-active` and clicking a row set the new act to On Stage but never reset the previous one. After cueing PK-001 then PK-003, both (and a seeded PK-002) were "On Stage"; only the explicit Uncue/Done resets. The audience "Up next" list then shows an "On Stage" act as upcoming; readiness/summary counts are off. Row badges in the console hide it (they are local state), so the operator never sees the stale one.
Fix idea: when cueing, set any other On Stage act back to Upcoming (or Reset) in one transaction.

**A-08 | Wizard and presets | LOCAL | Medium | UX / Data**
Presets and the wizard change settings the organiser did not ask about. "Full event" lowers "Solo songs per person" from 2 to 1 (visible in the preview, easy to miss). The wizard, run on an already-configured event, preselects "Full event" and its Finish button "applies the preset": solo limit went 2 to 1 silently (Review only says "2 (1 solo)"). On LIVE the preview for "Full event" also lists this change. Wizard offers 6 of the 8 presets (no freeze, no rehearsal).
Fix idea: wizard starts from the current state and only changes what the organiser edits; show "will change X from A to B" on the Review step.

**A-09 | New event dialog | LOCAL | Medium | UX**
"Switch to it now (every page shows the new event)" is ticked by default. One click on live swaps what every guest sees. API default `activate: true` too. Duplicate names are allowed (`Second Night`, `Second Night`; ids `second-night`, `second-night-2`), and the live switcher already shows two events with the identical name "Paattukoottam Sing & Serenade" (ids `paattukoottam-2026`, `ema-event`), which is confusing and risky to switch.
Fix idea: untick by default; show the id and date in bold; refuse duplicate names; offer to archive/hide the old empty `ema-event`.

### Data integrity and validation

**A-10 | Admin edit API | LOCAL | Medium | Data**
`PUT /api/admin/participants/{id}` accepts anything. Verified: empty performer name, status "Banana", phone "abc", Junior with no guardian, sequence 0, duplicate sequence numbers (PK-001 and PK-003 both 3), 100 kB stage notes (separate PATCH). The edit modal blocks an empty name and phone in the browser (HTML `required`) but nothing else, and the exports then contain the blank/garbage rows. `PUT /api/admin/payments` returns success for an unknown participant id (`changed: 0`). `POST /api/reorder-queue` accepts duplicate sequence numbers and unknown ids.
Fix idea: server-side validation mirroring the sign-up rules; reject unknown status; reject duplicate sequences.

**A-11 | Settings API | LOCAL | Medium | Security / Data**
`event_start_time="garbage"`, `payment_url`, `external_link_url`, `post_event_link_url` and `event_poster_url` = `javascript:alert(1)` were all saved (HTTP 200). The guest pages I opened (/, /signup, /my-entry, /live, /schedule) did not render a `javascript:` link, so the front end seems to drop them, but the server should refuse. A garbage start time breaks the countdown and ISO time on /live. Numeric limits are validated properly (1 to 20).
Fix idea: allow only http(s)/relative URLs; parse the date on save.

**A-12 | Two admins | LOCAL | Medium | Bug**
Last write wins with no warning. Admin A saved subtitle "A", Admin B saved "B"; A's change vanished. Only an "active event changed" check exists (409). Same for the participant edit modal and payments (a stale page overwrites newer values). Positive: unsaved payment edits trigger a "leave site?" prompt, but switching sub-tab (Payments to Spreadsheet and back) **drops unsaved ticks silently** (reproduced).
Fix idea: send `updated_at`/version with every save; keep unsaved payment state when changing tabs.

**A-13 | Session expiry in admin | LOCAL | Medium | UX**
After sign-out/expiry, Save in Payments shows a red banner "Unauthorized: Admin PIN required" at the top of the panel (off screen when you are at the bottom bar) and keeps the unsaved edits, but never shows the PIN dialog. The header still says "Signed in as Admin". The user must reload and loses the edits. (`img/admin-local-session-expired.jpg`)
Fix idea: on any 401, open the PIN dialog and retry the save afterwards.

**A-14 | Match / replace track | LOCAL | Low | Bug**
`POST /api/admin/acts/{id}/match` renames a dropped-in file but does not read duration or loudness: the vault manifest shows `duration: null` for it, and the console row has no time. "Restore previous track" restores the file but the list kept the old duration (00:08) while the player showed 0:12. Wrong-type files and corrupt MP3s are rejected with clear messages (good).
Fix idea: run the same probe after match/restore.

**A-15 | /api/stream/{id} | LOCAL | Low | Security / Privacy**
Backing tracks stream without a PIN (`/api/stream/PK-003` 200 with range support; download is protected). Entry ids are guessable (PK-001...). Anyone can pull all performers' tracks and covers.
Fix idea: require the PIN or a per-guest token, or document it as intended.

**A-16 | Activity log | LOCAL | Medium | Missing feature**
The log is useful and searchable but incomplete. Not logged: settings saves (rules, switches, event details, payment URL), event creation, cueing, status changes, notes, announcements, reorder, Save Order, snapshot download, exports. Edits log only the new name, not what changed (7 rapid edits show as "Aarav Menon" or "()" with no before/after). Everything is "Admin / Role: admin" and action names are raw codes (`preset_applied`, `admin_edit`). Times: log shows local time ("Nov 28, 11:35 PM") but Events cards show UTC ("Last use 2026-11-29 04:24"), so two formats side by side.
Fix idea: log settings and console actions with before/after; show friendly action names; one time format.

### Missing for event day

**A-17 | Whole app | Both | High | Missing feature**
No check-in / arrived marker, no "no-show" handling, no "swap with the next act" shortcut. Acts for people who are late cannot be moved to the end in the console in one tap (needs Unlock plus drag).

**A-18 | Lineup / phone | LIVE+LOCAL | Medium | UX**
Admin Lineup is a 9-column table meant for desktop (names truncate "Dhyan Rakesh ...", song truncates). The "Save order" button sits next to the text "Dragging and running order changes stay in the sound console", so the button has nothing to save here. Rows have an unlabelled-looking circular arrow button (restore previous track) next to Replace and Delete. Delete asks a native browser confirm on Participants ("permanently remove ... track cache"); on a phone a mis-tap on a row of three adjacent buttons is easy.
Fix idea: card layout under 768 px; hide Save order in Lineup; label the circular button.

**A-19 | Overview and readiness | LIVE | Low | UX**
"11 act(s) have no song title yet: Veda Vishnu, Eshana Sumesh, Dhyan Menon, Dhyan Rakesh Madhavan, Rajiv Sukumaran..." truncates at 5 and "act(s)" reads like debug text. No way to copy or message the list. Numbers disagree across screens during my session: Overview "Paid 0/16", Payments "0 of 13 paid", events card "Paid 0/20", readiness "16 of 16 acts need a track" vs "0/17". (Some of this was the sibling session adding acts mid-review, but the singers-vs-acts-vs-participants wording is inconsistent.)

**A-20 | Overview | LIVE | Low | Bug**
"Finish setting up your event / The setup wizard was not finished" flashes on the Overview during load while readiness later says "Setup wizard completed". Also on LIVE the event date (Nov 21) has passed ("The event date has passed") but sign-ups, uploads and potluck are all still open and no act has a status; if the show happened, nobody closed it out (no "End event" action, status, or freeze prompt).

**A-21 | LIVE data | LIVE | Medium | Data**
Test data on live: "Binu Pradeep / Oru Pushpam-test" (PK-001, sequence 1, would be the first act on stage), ZZTEST acts including a script-tag name, 300-character names (PK-018, PK-019), group/duet/sibling. Needs cleaning before any real run; delete from Lineup (each is one act).

### Smaller items

**A-22 | docs/seed_demo_data.py | LOCAL | Low | Bug (tooling)** hard-coded port 8770 and PIN 4321, and half the sign-ups fail because it omits a potluck dish ("Please select a potluck dish...") and re-signs the same person.
**A-23 | Setup & Rules | LOCAL | Low | UX** date fields are free text ("MM-DD-YYYY HH:MMAM", garbage accepted). Preset cards show no "currently active" badge. Fresh install ships `config.yaml` with the real Zeffy payment URL, animated poster and "✨🎤✨" event name, so a new local install looks like the live event. Quick add: `Dal x100` silently became one item named "Dal x100" (limit appears to be 30 slots); no undo or bulk delete for 34 wrongly added slots (one click each); Dish slots list is one 14,000 px page.
**A-24 | Whole app | LIVE | Low | Missing feature** no build/version/commit shown anywhere, so I could not tell whether live matches `main` (live spreadsheet "Last updated" shows raw ISO UTC `2026-11-16T16:26:56+00:00`; local shows `2026-11-28 23:29:34`).
**A-25 | Console | LOCAL | Low | UX** "Save Order" and "Save Order & Rename Tracks" are two buttons for nearly the same thing; the banner text "Stage sequence updated locally" is jargon. Stage monitor says "Audio track playing" when the console is only cued. Modal headings show a thick black focus box (wizard).
**A-26 | Preset on live | LIVE | Low | UX** the Quick preset chips on Overview apply after a preview; good, but "Show-day freeze" blocks sign-up, food, uploads *and performer edits* in one step and there is no one-click undo besides applying "Full event" (which also resets solo limit, A-08).

## What works well
- Typed confirmations: restore needs "RESTORE", clear media needs the event id, wrong text refused (400). Restore takes a safety snapshot first and I restored it back successfully (`img/admin-local-restore-confirm.jpg`).
- Preset preview shows from/to values before applying (`img/admin-local-preset-preview.jpg`); presets only toggle flags, never delete data.
- Readiness checklist is clear and honest (PIN, disk, ffmpeg, downloader, track files, backup age).
- Security basics: all admin data APIs are 401 without the PIN; public queue and live endpoints return no phone numbers; CSV/XLSX cells starting with `=`, `+`, `-`, `@` get a leading `'`; script-tag and 300-character names render as plain text in console and admin; path traversal in snapshot names returns 404/400.
- Lineup actions: add act, replace track (MP3/WAV accepted; fake MP3 and .exe rejected with plain messages), match from `incoming/`, delete; entry ids are never reused (PK-010 after deleting PK-009); dropped file `PK-005_...mp3` was auto-picked up.
- All downloads work: xlsx, csv, tsv, json, csv-zip, offline tracks ZIP (three URLs, same file with run sheet, manifest, m3u8); unknown format/tab gives a clear 400.
- Console basics worked: cue, play with waveform, countdown, hold-to-complete Done advanced to the next act and marked Performed, vault auto-cached 5/5, announcement (140 char limit) reached /live in under 3 s, /live updated Now/Next/Coming up.
- Admin shell load: about 1.7 s on live, API calls 140-220 ms; no failed requests seen.
- Two-admin event-id guard returned 409 "active event changed".

## Not tested, and why
- LIVE: anything that writes (by instruction). I did not look at the Event details values field by field beyond the text, and I did not open Participants, Spreadsheet or Payments screenshots (phone numbers). Live console errors/network failures: only checked through API timings and the page text, not a full console log.
- Live `TRUST_CLOUDFLARE` setting and whether live is behind Cloudflare cookie rules: not visible read-only.
- Cloudflare blocks plain curl (403), so unauthenticated checks were done locally only.
- Console hardware paths: offline mode with real network drop, drag reorder after Unlock, Fade (F), Hold/Uncue, Screens sheet, output-device picker, loudness, video tracks and lyrics, "Save Order & Rename Tracks" button, Download offline ZIP click, vault sync after reconnect. I ran out of session budget. API equivalents (reorder, push-sequence, status, notes, announce, export) were tested.
- Phone/tablet layouts, VoiceOver, audio quality, YouTube link extraction (downloader unreachable locally).
- Poster/gallery uploads, passcode gate, edit-verification option, LRC lyrics.
- Real audio from speakers: I played a 12-second sine test file locally only.
