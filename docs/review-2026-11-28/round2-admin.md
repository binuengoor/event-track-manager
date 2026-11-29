# Round 2, organiser review: /admin, /console, stage monitor (2026-11-29)

Reviewer: Sonnet organiser session. Not committed. Test event `zztest-e2e-2026-12` ("ZZTEST E2E 2026-12"), copied from `paattukoottam-2026`, LIVE site https://eventmanager.extonmalayali.org. The real event was never edited, downloaded or exported. No phone numbers appear in any screenshot. No messages sent. Admin PIN never typed by me.

Screenshots: `img/round2-admin-*`.

**How I drove it.** BrowserOS neo. Admin tabs read through the UI. The console was driven by real clicks, except two things the tool cannot do: (a) press-and-hold on **Done** (a real mouse press via CDP did nothing, synthetic pointer events worked), and (b) drag-reorder (CDP drag did nothing). Reorder, notes and status resets were done with the same API calls the console uses (`/api/reorder-queue`, `/api/performance-notes`, `/api/status`). So "Done hold" and "drag" are **untested with real hardware**.

## Verdict

Round 1's three show-day breakers are all still there on live: the console does not notice it is signed out (O-01), the console does not follow server changes (O-02), and cueing a second act leaves the first "On Stage" (O-03). New in round 2: a console that keeps showing a stale running order with no way to refresh, a copied event that shows the old event's notes and time, and a squashed readiness list.

Show state worked well otherwise: moving the start time to now flipped `/` to "LIVE ON STAGE / Live now", `/live` followed cue, Done and announcements in about 1 to 2 seconds, vault auto-cached 4/4 tracks, offline ZIP built in 0.35 s.

## Round 1 items re-checked

| ID | Reproduces on live? | Notes |
|---|---|---|
| A-01 console signed-out, silent offline queue | **Yes** | O-01 |
| A-05 stage monitor only works in same browser | **Partly** | O-04. Same browser works and shows the announcement; flips to "Waiting for the console" later. |
| A-06 two consoles / console does not follow server | **Yes, worse** | O-02 |
| A-07 cue leaves previous act On Stage | **Yes** | O-03 |
| A-12 unsaved payment ticks lost on sub-tab switch | **Yes** (Payments to Spreadsheet and back: 1 unsaved, then "No unsaved changes") | not a new ID |
| A-09 New event switches live by default | **Yes** (guest pages changed the moment I created it) | O-12 |
| A-16 log misses actions | **Yes**: event creation not logged (only "Activated event"); cue, status, note, announcement, reorder, start-time change not logged. Admin sees only sign-ups, track uploads, activation. | O-13 |
| A-18 Lineup "Save order" does nothing here | **Yes** | text says order is saved in console; button still shown |
| A-19 numbers disagree | **Yes** | O-14 |
| A-24 raw ISO times | **Yes** (`2026-11-29T16:17:57.752296+00:00` next to `2026-11-29 16:18:25`) | |
| A-25 two Save Order buttons, "Audio track playing" while only cued | **Yes** | O-04, O-08 |

## Findings

Severity: Blocker / High / Medium / Low.

**O-01 | Console | High | Bug (A-01 reproduced on LIVE)**
- Steps: signed in, console open and working. In the admin tab call sign-out (`POST /api/auth/logout`, admin API then returns 401). In the console click **Cue next**.
- Expected: PIN dialog. Actual: console shows "Cued · 13", the bar says **"Online (1 syncing...)"** and a "WAITING TO SYNC 1: Status set to On stage" card. No PIN dialog. The server stayed on PK-008 (`/api/live-status`), so /live and the stage did not move. The operator thinks the act is cued.
- Evidence: `img/round2-admin-console-signed-out-queued.jpg`.
- Fix: console probes an admin-only endpoint on load; any 401 on a queued action opens the PIN dialog and retries, it must never become "offline".

**O-02 | Console | High | Bug (A-06 reproduced, plus new)**
The console never follows changes made elsewhere and, once the order is unlocked, cannot refresh.
- Steps: reorder PK-004 to first through the API (what a second operator or the admin would do), wait 5 s.
- Actual: console list unchanged after 5 s. Later it applied my reorder **by itself** when I pressed Done, so it cued the wrong "next" act (Junior Song first) and showed the orange banner "Stage sequence updated locally. Your new order is live, but track file names and the signup export still show the old order" with **Save Order & Rename Tracks**, although the operator reordered nothing. When I put the server order back, the console kept the wrong order. In unlocked/unsaved state the **Refresh Data button is replaced by Save Order**, so the only ways to get the server's order are a page reload or saving the stale order (which renames track files).
- Also: after I reset PK-001..004 to Upcoming on the server, the console kept showing them "Done" (4/13 completed) and the cued act's button turned into "Undo".
- Evidence: `img/round2-admin-console-stale-order.jpg`, `img/round2-admin-console-double-onstage.jpg`.
- Fix: console subscribes to `/api/live-stream` and re-renders; never show the "updated locally" banner unless the operator dragged; keep Refresh Data always available; warn when server state differs from local.

**O-03 | Console / API | Medium | Bug (A-07 reproduced)**
- Steps: cue PK-001, then click PK-003.
- Actual (server queue): `001: On Stage, 003: On Stage`. The old one is not reset. It stayed On Stage through later cues until I patched it back. The audience "Up next"/counts rely on these states. Resetting an act with `PATCH /api/status` to Upcoming while it is still the cued act leaves `active_entry_id` pointing at it.
- Fix: cue sets any other On Stage act back to Upcoming in one transaction; status change on the cued act uncues it.

**O-04 | Stage monitor | High | Design (A-05, partly reproduced)**
- Opened in a second tab of the same browser: connected, showed the announcement and the cued act (better than round 1). A few seconds later the screenshot showed **"Waiting for the console / Open the stage monitor again from the sound console in this browser. Nothing is wrong on stage."** (console tab was in the background). Console also toasts "Stage monitor not connected".
- It shows **"Audio track playing"** when the act is only cued (A-25).
- A TV or phone on another device cannot follow at all (BroadcastChannel only).
- Evidence: `img/round2-admin-stage-monitor-waiting.jpg`.
- Fix: drive it from `/api/live-stream`.

**O-05 | Copied event | Medium | Bug**
A copied event with empty "General notes" in admin still shows the **old event's notes on the guest home page**: "Saturday, November 21, 2026", the Nov 21 times, the Zeffy fee link and the coordinator's phone number. The admin Notes box is empty (placeholder only), so the organiser cannot see what is being published. Same for the time line: with "Time range" blank, home shows **"Sunday, Nov 29 · 5:00 PM - 9:00 PM EST"** although the start time is 11:25 AM (fallback to a hard-coded 5 to 9 PM).
- Evidence: `img/round2-admin-setup-details.jpg` (empty Notes box).
- Fix: show the effective notes in the field; do not fall back to another event's text; derive the time from the start time or hide it.

**O-06 | Event details | Medium | Bug**
Two date fields drift. Saving Event details with a new "Date and time" changed `event_start_time` but `event_date_time` stayed `12-06-2026 05:00PM`. The home page and `/live` used the new value; anything reading the other one (exports, wizard) shows the old date. The date input is also too narrow to show the whole value ("12-06-2026 05:00F").

**O-07 | Overview | Medium | Bug (layout)**
After "Show all 13 checks" the readiness list lays the checks out as side-by-side columns; the Backing tracks card is about 20 px wide, so its text runs one letter per line down the page (several screens tall). Stays this way when you return to Overview.
- Evidence: `img/round2-admin-readiness-squashed.jpg`. Collapsed view is fine (`img/round2-admin-overview.jpg`).

**O-08 | Console / live | Medium | UX**
Cueing an act is enough for `/live` to say **"NOW ON STAGE"** with the act name, before anyone presses Play (also what the audience sees if the operator cues early to check the track). Same for the stage monitor ("Audio track playing"). Suggest a "Next / on deck" state until Play, or a delay.

**O-09 | Console | Low | UX**
Clicking a "Needs track" row does nothing: no toast, no message. After Done, the next cue skips needs-track acts silently. The operator is not told why.

**O-10 | Console notes | Low | UX**
Act notes use a native `prompt()` (cannot be used by automation, ugly on a tablet). The Edit note button inside the "ON DECK · 08" card opened a prompt titled for the **currently cued** act (PK-004), which is confusing. A note saved on PK-004 through the API did not appear on `/live` (nor in the open console) even after reload; it is meant to show on the stage screen only. Not verified on the stage monitor.

**O-11 | Console player | Low | UX**
When a track plays to the end the label is "PAUSED · 02" with the timeline at 0:20 (not "Ended"); after Fade out it says "ENDED · 03". Same state, two words. Nothing auto-advances at the end (fine), but the operator must notice.

**O-12 | New event / setup | Medium | UX**
- New event is activated at once (A-09 confirmed); the overview then says "Finish setting up your event" and readiness says "The setup wizard has not been run" on a copy of a configured event.
- Copy keeps the real event's payment link, hero tag "Stage Ready", poster setting.
- Sign-up needs a dish even for a performer who does not want one (API 400 "Please select a potluck dish to register a performance").
- Juniors are saved as "ZZTEST Junior Kiddo (ZZTEST)": the parent-first-name option takes the **first word of the guardian name**, which is wrong for names like this; and the admin screens show the unbracketed name, the public ones the bracketed one.
- A second old event `ema-event` ("Paattukoottam Sing & Serenade", empty) is still listed with the same name as the real one.

**O-13 | Activity log | Medium | Missing feature (A-16)**
Creating an event is not logged (only "Activated event", action `admin_edit`). Cue, Done, status changes, announcements, notes, start-time change, payments save and reorder are not in the log either. Log times are local ("11:18:31 AM"), Backups/Events screens show UTC ("2026-11-29 16:18:41").

**O-14 | Numbers | Low | UX (A-19)**
Same event, same minute: Overview "Paid 0 / 9" (9 singers) then "0 / 10"; Events card "Paid 0/8"; Participants tab "All 9" vs Event Summary "10 participants"; "7 acts" vs "9 singers". Readiness lists "ZZTEST Gopal Two Songs, ZZTEST Gopal Two Songs" (same person twice for two songs). Partners appear in Participants as separate rows with the same sequence number and "No dish".

**O-15 | Lineup tab | Low | UX (A-18)**
"Save order" button remains next to the text "Dragging and running order changes stay in the sound console" (nothing to save here). Names and songs truncate ("ZZTEST Anita S...") at 1190 px width.

## What works well
- Vault auto-cached 4/4 then 5/5 tracks without clicking ("Cached in Vault (Offline Safe)", green badge, `img/round2-admin-console-idle.jpg`).
- Cue loads without autoplay; Play, Pause, resume, Fade out (ends cleanly, "ENDED"), Done (marks Performed, cues the next ready act, toast "Updated ZZTEST Junior Kiddo status to Performed") all worked. Hold-to-confirm: a plain tap on Done does nothing, as designed.
- /live followed cue, Done, order change, announcement within about 1 to 2 s; "0 of N performed" counter correct; "Up next" skips needs-track acts.
- Announcement from the console appears on /live and the stage monitor in under 3 s; Clear works ("Cleared.").
- Payments: single tick, Save, green "Saved. 1 of 9 have paid." banner (`img/round2-admin-payments-saved.jpg`); select-all box works; Discard works.
- Presets show "what will change" with from/to before applying (`img/round2-admin-preset-freeze-preview.jpg`); I only previewed, did not apply.
- Readiness collapsed view is clear; track checks and ffmpeg/yt-dlp checks OK.
- Offline ZIP: built in 0.35 s, 21 KB, contains the ready tracks in running order plus `00_Run_Sheet.html`, `00_Show_Run_Sheet.txt`, `00_SEQUENCE_MANIFEST.txt`, `00_Playlist.m3u8`; no phone numbers. Checked by fetching inside the page, nothing saved to disk.
- Event copy resets sign-ups, payments and potluck claims (30 fresh open slots) and the New event help text says so.
- Console list reload (F5) restores the correct server order and cue.

## Lineup run
Cue to Play (about 20 s) to Done: pass 1 PK-001, 002, 003, 004 (all in order, steady). Pass 2 (after resetting statuses): PK-001, 002, 003, 004 again (with a deliberate pause/resume on 001, fade on 003 in pass 1, announcement and reorder in between). PK-005 to 007 have no track and cannot be cued. Guest session added PK-008 onward during the run (including "Long Title" PK-013 and a renamed "Uma" act), which also exercised the console with long titles: title truncates with an ellipsis, `/live` prints the full 150-character title in one block.

## Not tested, and why
- Real press-and-hold on **Done** and real drag-and-drop reorder (BrowserOS cannot send them; synthetic events and API used instead).
- Real audio output, output-device picker, loudness readings, "Screens" sheet, video tracks, lyrics.
- Real offline mode (network drop and reconnect) and vault sync after reconnect.
- Hold / Uncue / Next / skip buttons beyond one Uncue (used in the first reset), the 5 s skip buttons.
- Two operators with two real browsers (only two tabs in one browser).
- The wizard (Resume setup wizard not run: it would change settings), New event dialog (dialog did not open when I tried; the event was created by API), Delete act, Replace track (done once through the file chooser during setup), Add act, edit-participant modal, YouTube link, gallery/poster upload, passcode, edit verification.
- Stage monitor on a separate device; fullscreen key.
- Any exports with real phone numbers (not done, by rule).
- Phone and tablet layouts of admin and console.
- Re-activation of the real event (clean-up belongs to the orchestrator).
- I signed out on purpose for O-01; at the time of writing the admin tab needs the PIN typed by Binu.
