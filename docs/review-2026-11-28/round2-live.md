# Round 2, live show: audience screens (L-01 …)

Date: 2026-11-29, 11:20 to 11:55 local. Event: `zztest-e2e-2026-12` ("ZZTEST E2E 2026-12", Dec 6 5:00 PM). Read-only: I never used /admin or /console controls and typed no PIN. Tool: BrowserOS neo, own tabs, `/live` at 375x812 and 1920x1080, `/schedule` at phone and desktop, and `/console/stage-monitor` (read-only). A logger in a `/live` tab recorded `/api/live-stream` (SSE) messages and a 1-second poll of `/api/live-status`. r2-admin ran the console (cue, done, announcement, reorder, reset) and r2-guest added sign-ups, so entries PK-008 … PK-014 appeared during the run.

## Summary

- `/live` follows the server well: SSE messages arrived in about 0.1 to 0.3 s after each change (see Lag). Announcement, cue, done and reorder all showed up on `/live` with no reload.
- `/schedule` does **not** follow anything. It loads once, never refreshes, and shows stale and contradictory states during the show (L-02, L-03).
- Two acts shown "On Stage" at once on the audience screens (L-03, the A-07 bug as guests see it).
- "Up next" on `/live` skips acts that have no track, and the list under it then looks out of order (L-04).
- TV view: long title is cut off on the big screen, QR still 56 px during the show (L-05, L-06).

## Findings

| ID | Sev | Screen | Summary |
|---|---|---|---|
| L-01 | Medium | /live (pre-show) | "Coming up · 5 scheduled" hides acts 01 and 02 while the lineup says "7 acts" |
| L-02 | High | /schedule | Never updates during the show (no SSE, no poll) |
| L-03 | High | /schedule, /live | Two acts marked "NOW ON STAGE" after a second cue (A-07 seen by guests) |
| L-04 | Medium | /live | "Up next" / "Then" skip no-track acts and can jump the numbering; "Up next" can vanish while 8 acts remain |
| L-05 | Medium | /live TV and phone | Long song title is cut with "…" on the stage card; full title never visible |
| L-06 | Medium | /live TV | QR 56 px in show mode (88 px pre-show), URL and nav small; M-04 still true |
| L-07 | Low | /live | Numbers in "Coming up" appear out of order after a reorder (04, 13, 05 …) |
| L-08 | Low | /live, /schedule | No H1 on either page (M-07 still true) |
| L-09 | Low | /live | No playing/paused cue on the audience screen; "Synced Xs ago" is the only health hint |
| L-10 | Low | /live (nav) | Console and Admin links shown to every guest on phone and TV (M-04) |

### L-01 Pre-show "Coming up" hides the first two acts (Medium)
- Steps: open `/live` before the start time (Dec 6 17:00, countdown running). Phone: `img/round2-live-375-preshow.jpg`; TV: `img/round2-live-1920-preshow.jpg`.
- Expected: all 7 acts in the list, or a clear "Up next" block above it.
- Actual: header says "5 scheduled", rows start at 03; footer says "7 acts on the program". Acts 01 and 02 are in the API `up_next` list, which the countdown screen does not draw. A guest sees the program start at 03.
- Fix idea: in the countdown mode render `up_next` plus `upcoming` together, or show "Opening acts" cards.

### L-02 /schedule never refreshes (High)
- Steps: open `/schedule` before the show (7 acts). Leave it open while r2-admin cues acts and guests sign up.
- Expected: it follows the running order, as `/live` does: the current act highlighted, new entries appear, done acts marked.
- Actual: after 6+ minutes it still showed "Lineup · 7", act 01 as "UP NEXT" while 01 was on stage, and none of PK-008 … PK-013. It only changes after a manual reload or the Refresh button. In `app/static/js/dashboard.js` there is no `setInterval`, no `EventSource`, only a one-time load plus an `online` handler. Guests at the venue will use `/schedule` on their phones, not the TV.
- Fix idea: subscribe to `/api/live-stream` (same as `/live`) and call `refreshAll()` on each message; also refresh on `visibilitychange`.

### L-03 Two "Now on stage" acts (High)
- Steps: r2-admin cued PK-001, then PK-003 without finishing 001. Reload `/schedule`: `img/round2-live-schedule-two-on-stage.jpg`.
- Actual: `/schedule` shows 02 Song One and 04 Group Number both "NOW ON STAGE" (green, play icon). The API at that moment: `now_performing` = PK-001 (status now) and `up_next` = [PK-002, PK-003] where PK-003 has `status:"now"`, `performance_status:"On Stage"`. On `/live` PK-003 was drawn as "THEN · 03" even though it was flagged on stage. This is A-07 from round 1, confirmed on live and visible to guests.
- Fix idea: cue sets any other On Stage act back to Upcoming in the same transaction (A-07 fix idea).

### L-04 "Up next" skips acts without tracks (Medium)
- Steps: with PK-003 on stage, `up_next` was only PK-004 (PK-005 has no track); a moment later a newly signed-up PK-013 (long title, has track) jumped into the "Then" slot, while 05 to 12 sat in "Coming up". When PK-013 was cued, `up_next` was empty and the whole "Up next / Then" row disappeared (`img/round2-live-1920-long-title-no-upnext.jpg`) with 8 acts still scheduled.
- Expected: Up next is the next act in the running order; if it has no track, say so to the operator, not hide it from the audience. The audience should never see an empty "next" row with 8 acts waiting.
- Actual: the rule "server sends at most two ready acts" mixes sound-readiness into an audience screen. Numbers in the cards (03, 13) contradict the list below.
- Fix idea: audience Up next = next two by order regardless of track; keep "ready" as an operator-only flag.

### L-05 Long title is truncated on stage cards (Medium)
- PK-013 title is 193 characters. TV: card shows two lines then "…" (`img/round2-live-1920-long-title-no-upnext.jpg`); phone: two lines, then "Title Group Long Titl…" (`img/round2-live-375-long-title.jpg`). The rest is invisible anywhere on `/live`. Layout does not break (good), but the full text is lost. In the Coming up list the same title is clamped to two lines too.
- Fix idea: shrink font in steps for long titles (the card already has an `is-long` class) and keep the full text in `title`/aria-label; set a sign-up limit (G-08).

### L-06 TV view: QR and small text (Medium, M-04 still reproduces in part)
- Measured at 1920x1080: QR 88 px pre-show, **56 px** once a show is running; URL text 24 px (CSS), stage name 80+ px, list rows 28 px, contrast 11 to 16:1 (good). The QR is still too small to scan from a hall. The top nav (Home, Schedule, Sign up, My entry, Live, Console, Admin) is still shown on the TV.
- Fixed since round 1: idle black photo box is not present while no gallery exists (no gallery images were set on the test event, so the gallery panel itself is **not tested**).
- Fix idea: kiosk mode (`?kiosk=1`, no nav), QR 200 px or more bottom-right, as in M-04.

### L-07 Numbers out of order after reorder (Low)
- After r2-admin moved PK-013 up, "Coming up" read 04, 13, 05, 06, … (screen `img/round2-live-1920-announcement-reorder.jpg`). Order is right, but the numbers are the sequence numbers, so it looks like a mistake. Later reorders (PK-004, PK-002 swapped into up_next and back) reached `/live` within about 1 s.
- Fix idea: show position (1, 2, 3 …) on the audience screen, or renumber on reorder. Admin side to confirm what Save Order does (A-25).

### L-08 No H1 on /live or /schedule (Low)
- Still true (M-07): `/live` and `/schedule` have no `<h1>` ("Schedule" is an h2; `/live` has none).

### L-09 No "playing / paused" and quiet failure state (Low)
- The audience screen cannot tell playing from silence; fine for audience. Offline behaviour: I blocked `fetch` in the page for 40 s (could not throttle the network with this tool). The text changed to "Synced 2m ago", the last state stayed on screen, no banner. After restoring, the next SSE message refreshed it. Acceptable; a "Connection lost, showing last update" line would be clearer on a TV.
- During the run SSE dropped and reopened twice by itself (16:39:39 and 16:49:17), reconnect took 3 s and 18 s. No visible glitch.

### L-10 Staff links on audience screens (Low)
- Console and Admin links show on `/live`, `/schedule` and the phone header for all visitors (on phone: top right of every page). Only matters for tidiness and as a prompt for PIN guessing.

## Lag (SSE vs polling)

`/live` listens to `/api/live-stream` and refetches `/api/live-status` on each message; fallback poll is 20 s (5 s if SSE errors). Measured with my 1 s poll beside the SSE log:

| Event | SSE message vs. state visible to a 1 s poll |
|---|---|
| New sign-up PK-008 | SSE at +0.2 s |
| Cue PK-001 | SSE at 16:25:45.77, change seen 16:25:45.95 |
| Done PK-001, cue PK-002 | change at 16:27:13.9 |
| Announcement | seen on all screens in the next second |

I could not get the console's own click times, so these are "SSE to visible", not "click to visible". Practical lag is under 1 s; I did not see any 20 s fallback poll needed. The SSE message counter also ticks every 10 s as a heartbeat.

## What works

- Pre-show countdown on phone and TV: big, clear digits, event name, "Starting soon" status, QR on TV.
- Show mode: Now on stage card, "Up next" and "Then", "Coming up" list, Completed counter ("Live · 4 of 13 performed"), all updating live without reload, on phone and TV.
- Announcement banner: bold gold strip at the top on the phone and at the bottom on TV, emoji fine, appears in under a second. Stage monitor shows it too.
- Stage monitor (`/console/stage-monitor`, opened in a second tab of the same browser as the console): "Connected to the console", showed name, song, "Audio track playing", elapsed 0:17 and the announcement. This is the same-browser case; see A-05 for the separate-device failure.
- Long names, group (three names), duet, junior ("ZZTEST Junior Kiddo (ZZTEST)"), emoji: all wrap without breaking layout. Entries without a song title ("ZZTEST Uma Solo") show the performer as the title and "Solo" as the line below.
- Contrast on TV 11:1 to 16:1; all interactive targets at phone size at least 44 px except the header logo (212x39).
- No phone numbers in any screen or API payload I read.

## Round 1 M- items re-checked (applicable to /live and /schedule)

| Item | Result |
|---|---|
| M-03 Past-event wording | Not applicable (event is upcoming); not re-tested |
| M-04 TV idle black box, small QR, nav on TV | QR still 56 px in show mode (88 px pre-show); nav still on TV; no black photo box (no gallery set, so untested) |
| M-07 No H1 on `/schedule` | Still reproduces; `/live` also has none |
| M-09 / M-17 test rows on `/schedule` | Test data is the point of this event; not judged |
| M-11 tap targets | `/live` and `/schedule`: only the logo link is under 44 px |
| M-14 / M-15 | Not checked |

## Not tested

- Gallery on `/live` (event has no gallery images); photo carousel on TV.
- Pause, fade, seek and the "on hold" list on the audience screen (r2-admin did not trigger "on hold" in my window).
- Finished state ("Show finished", all acts done): not reached while I watched.
- Stage monitor in a separate browser profile or device (my tab shares a profile with the console, so it connected); A-05 not re-proven on live.
- True offline (airplane mode) and slow networks; only a blocked-`fetch` simulation.
- Admin click timestamps, so only SSE-to-screen lag is measured.
- Real iOS Safari, VoiceOver, screen reader announcements of changes (the live region exists, `aria-live="polite"` on the announcement; not listened to).
- Distance readability: judged from measured font sizes and contrast, not on a real TV.

## Notes relayed by r2-admin (not verified by me)

- Cueing an act shows "NOW ON STAGE" on `/live` before Play is pressed (audience sees the act as on stage while the track has not started). Medium, by design or not: decide whether "cued" should show as "Up next".
- A stage note set on PK-004 in the console did not appear on `/live` (SPEC lists `stage_notes` as public on the live screen, so check whether per-act notes are meant to be public).
- Final server state when r2-admin stopped: PK-008 On Stage, PK-001 to 004 Performed (I did not see this phase, so the Performed list on `/live` is also not tested).

## Evidence (screenshots, no phone numbers)

`img/round2-live-375-preshow.jpg`, `round2-live-375-schedule-preshow.jpg`, `round2-live-1920-preshow.jpg`, `round2-live-375-cued-01.jpg`, `round2-live-1920-cued-01.jpg`, `round2-live-1920-cued-02-done-01.jpg`, `round2-live-1920-long-title-no-upnext.jpg`, `round2-live-375-long-title.jpg`, `round2-live-375-announcement.jpg`, `round2-live-1920-announcement-reorder.jpg`, `round2-live-schedule-two-on-stage.jpg`, `round2-live-stage-monitor.jpg`.
