# E2E review, rounds 1 and 2 (2026-11-28/29): summary and improvement plan

Live site: https://eventmanager.extonmalayali.org (event "Paattukoottam Sing & Serenade", Nov 21 2026, already over).
Round 1 tested the **past-event state**. Round 2 (2026-11-29) tested the **upcoming, show-running and console** states on a separate test event `zztest-e2e-2026-12` on live (3 Sonnet sessions + BrowserOS neo).

## Reports in this folder

| File | Who | Scope | Findings |
|---|---|---|---|
| [guest-flows.md](guest-flows.md) | Sonnet session | Desktop guest flows on live + LOCAL copy | G-01 … G-17 |
| [mobile-a11y-design.md](mobile-a11y-design.md) | Sonnet session | Phone/tablet/TV, WCAG, design, copy, speed | M-01 … M-18 |
| [admin-console.md](admin-console.md) | Sonnet session | Admin + console: live read-only, LOCAL full | A-01 … A-26 |
| [code-review.md](code-review.md) | Opus (main) | Auth, guest write routes, deployment | C-01 … C-08 |
| [round2-guest.md](round2-guest.md) | Sonnet session | Guest flows, upcoming state, desktop + 375 px | U-01 … U-12 |
| [round2-live.md](round2-live.md) | Sonnet session | /live, /schedule, stage monitor at 375 px and TV during a show | L-01 … L-10 |
| [round2-admin.md](round2-admin.md) | Sonnet session | Test-event setup, admin, console run on live | O-01 … O-15 |

## Top problems (confirmed by at least two sources)

| # | Sev | Problem | Sources |
|---|---|---|---|
| 1 | Blocker | Live admin PIN is the public default `2026` (`/api/auth/pin-status` → `is_default: true`). Anyone can open admin and see phone numbers. | C-01, G-15, A-02 |
| 2 | Blocker | Any guest can edit, add songs to, rename, or replace the track of **any** entry, with no proof. Entry ids are public and sequential. Proven on test entries. | G-01, C-02, C-03 |
| 3 | High | Sign-up stays open after the event and still asks for the fee; home notes, nav, `/live` and QR still talk as if the event is ahead. | G-02, G-05, G-06, M-01, M-02, M-03 |
| 4 | High | No way for a guest to withdraw a song or registration. | G-03, C-06 |
| 5 | High | Test and placeholder data on the public schedule ("Oru Pushpam-test", "Song 1", "TBD"); nothing marked performed. **Plus 8 ZZTEST entries left by this review (PK-015 … PK-022) that an organiser must delete.** | G-07, M-09, M-17 |
| 6 | High | 10.4 MB hero GIF loaded on every home visit, gallery files sent `no-store`. | M-05, M-06 |
| 7 | Medium | Phone-number oracle: `family-dish-check` confirms whether a phone number signed up and returns the name. | G-04 |
| 8 | Medium | Inconsistent text limits (sign-up none, edit 150) and long text breaks Schedule/Live layout. | G-08 |
| 9 | Medium | Native `alert()`/`prompt()` for errors and dish proof; proof fails if you type the name as displayed. | G-10 |
| 10 | Medium | Possible shared lockout behind Cloudflare (`TRUST_CLOUDFLARE` not set in compose); admin session never expires server-side; one shared PIN, no "who did it". | C-04, C-05 |
| 11 | Medium | A11y: missing H1 on `/schedule`, `/my-entry`; small tap targets; double-announced errors; sticky Continue bar covers fields. | M-07, M-11, M-12, M-13, G-11 |
| 12 | Medium | Age group wording differs ("Adult (15 & Above)" in notes, "Senior" on form). | M-08, G-05 |
| 13 | High | Console does not notice it is signed out: cues are queued as "offline" and never reach the server, so /live and the stage do not move. | A-01, A-13 |
| 14 | High | Stage monitor only follows a console in the same browser (BroadcastChannel); a separate TV, laptop or phone cannot use it. Two console tabs also do not sync. | A-05, A-06 |
| 15 | High | No check-in / arrived marker, no no-show handling, no quick "move to end" for late acts. | A-17 |
| 16 | Medium | Cueing a new act leaves the previous one "On Stage", so "Up next" and counts are wrong. | A-07 |
| 17 | Medium | Server accepts garbage: blank names, unknown status, duplicate sequence numbers, `javascript:` URLs, unparsable start time. | A-10, A-11 |
| 18 | Medium | Last save wins between two admins; wizard and presets silently change the solo limit; "Switch to it now" is ticked by default on New event. | A-08, A-09, A-12 |
| 19 | Medium | Activity log misses settings, console and export actions; everyone is "Admin". | A-16, C-05, O-13 |

### Round 2 additions (confirmed on live during a show)

| # | Sev | Problem | Sources |
|---|---|---|---|
| 20 | Blocker | G-01 still reproduces: cookie-less edit with no or wrong proof returns 200. | U (read-first 1) |
| 21 | High | Console signed-out bug (A-01), no sync between consoles (A-06) and "two acts On Stage" (A-07) all reproduce on live. Guests see two "NOW ON STAGE" acts on /schedule and /live. | O-01, O-02, O-03, L-03 |
| 22 | High | `/schedule` never refreshes during the show (no SSE, no polling). `/live` itself updates in 0.1–0.3 s. | L-02 |
| 23 | High | Console keeps a stale running order once unlocked, with no refresh. | O-02 |
| 24 | High | My Entry "No Track Needed" on an act with a title and track blanks the title and flips it to Acoustic. | U-01 |
| 25 | Medium | Copied event publishes the old event's notes, date, fee link and coordinator phone on home, while the admin Notes box shows empty; blank time range falls back to a hard-coded 5–9 PM. Two date fields drift apart on save. | O-05, O-06, U-11 |
| 26 | Medium | Sign-up, fee link and "Bring a dish" stay open during the live show. | U-10 |
| 27 | Medium | "Up next" on /live skips acts with no track and shows numbers out of order; pre-show "Coming up" hides acts 01–02. | L-01, L-04, L-07, U-12 |
| 28 | Medium | Sign-up accepts an empty song title; junior-in-group error shows on the wrong step; silent audio passes the upload pre-check. | U-02, U-03, U-05 |
| 29 | Medium | Stage monitor drops to "Waiting for the console" when the console tab is in the background (A-05). | O-04 |
| 30 | Medium | TV view: long titles cut off, QR 56 px in show mode. | L-05, L-06 |

What works well (both guest reports agree): clear 3-step sign-up with error summary, Malayalam and emoji everywhere, family dish sharing, junior/guardian flow, upload pre-check, no phone numbers in any public page or API, HTML escaped correctly.

## Improvement plan

### Do now (before anything else, small)
1. Set a long, non-default `ADMIN_PIN` on the live server and set `TRUST_CLOUDFLARE=true`. Restart, confirm `/api/auth/pin-status` says `is_default: false`.
2. In `/admin`: delete PK-015 … PK-022 and participants named `ZZTEST Claude *`; fix or remove "Oru Pushpam-test" and placeholder songs; turn sign-up and performer edits **off** for the finished event.

### Phase A: trust and safety (1 to 2 days)
- One `require_edit_proof` dependency (name + phone last 4, or a per-entry edit code shown at sign-up and in the confirmation) on every guest write: edit, add song, rename, upload, and a new **withdraw** route. Default on.
- Rate-limit guest writes and `family-dish-check`; make the check return only "a family dish exists".
- Refuse the default PIN outside localhost; random server-side admin sessions with expiry; ask "Your name" at admin login and log it.
- Turn off `/docs` and `/openapi.json` in production.

### Phase B: event lifecycle (1 to 2 days)
- Automatic states from date/time: **Upcoming → Doors open → Live → Finished**. When finished: close sign-up and edits, hide Sign up / fee / upload prompts, swap home notes for a thank-you + photos/feedback link, `/live` shows "Show finished", QR points to the post-event link.
- Admin "Publish check" (extend readiness): flags placeholder songs, test names, missing tracks before the lineup goes public.
- "Mark performed" so the schedule shows what happened.

### Phase C: guest UX polish (2 to 3 days)
- Replace `alert/prompt` with inline forms; accept the displayed name for dish proof.
- Same length limits on sign-up and edit; `overflow-wrap:anywhere` on rows.
- Let performers choose "no dish / decide later", or say so on step 1.
- Fix sticky bar padding, H1s, 44 px targets, double announcements, age-group wording, "Up next" order on `/live`, one placeholder text.
- Compress hero (GIF → MP4/WebP poster, lazy load), cache gallery files.

### Phase D: organiser and show-day UX (admin-console.md + round 2)
- Console auth: probe an admin-only endpoint on load; any 401 opens the PIN dialog and retries, never "offline" (A-01, A-13).
- Stage monitor and console follow `/api/live-stream` so any device works and two operators stay in sync; warn when local state differs (A-05, A-06).
- Cueing resets the previous On Stage act in one transaction (A-07).
- Event-day tools: check-in / arrived, no-show, "move to end", a phone-sized run sheet page, copy/message "needs a track" list (A-17, A-18, A-19).
- Server-side validation for participant edits, payments, reorder and settings (http(s) URLs only, parsed dates) (A-10, A-11).
- Version stamps on saves to stop silent overwrites; keep unsaved payment ticks across sub-tabs (A-12).
- Wizard starts from current settings and shows "X changes from A to B"; New event not activated by default; refuse duplicate event names (A-08, A-09).
- Activity log with before/after for settings, console and exports; friendly action names; one time format; named PINs (A-16, A-03, A-04).
- Console: refresh button and auto-reload of the running order from the server; never keep a stale order after unlock (O-02).
- Audience: `/schedule` subscribes to `/api/live-stream` like `/live`; "Up next" follows sequence, not track status (L-02, L-04, L-07).
- Copied events: copy notes into the admin Notes box (or start empty), never fall back to old notes or a hard-coded time; one date field (O-05, O-06).
- Show state closes sign-up, fee and dish prompts automatically (U-10, ties into Phase B).
- Guest fixes: "No Track Needed" keeps title and track (U-01), require song title (U-02), show errors on the right step (U-03), detect silent audio (U-05).
- Smaller: re-probe duration after match/restore (A-14), decide on public `/api/stream` (A-15), show build version (A-24), merge the two Save Order buttons (A-25), "End event" close-out action (A-20, A-26).

### Phase E: verification
- Run round 2 (see HANDOFF.md). Then real-device checks still open since `docs/REMAINING-WORK.md` section D: VoiceOver, iOS Safari, Firefox, real offline/reconnect in the console.

## Still not tested after round 2
- Closed/open toggles (sign-up, potluck, uploads, edits off) and the "event ended" state on the test event.
- Real offline/slow network (BrowserOS refused network emulation) and console vault sync after reconnect.
- Real press-and-hold Done, real drag-and-drop reorder, real audio output, video tracks, lyrics, Screens sheet.
- Two operators on two separate devices; stage monitor on a separate device.
- Wizard, New event dialog in the UI, Delete/Add act, edit-participant modal, YouTube download, gallery/poster upload, edit verification ON.
- Admin and console on phone/tablet; screen readers, keyboard-only, iOS Safari, Firefox.

## Test data left on live (needs Binu's OK to delete)
- Real event `paattukoottam-2026`: round 1 entries PK-015 … PK-022 ("ZZTEST Claude *").
- Test event `zztest-e2e-2026-12`: PK-001 … PK-014 and a dish-only "ZZTEST Pooja Potluck" (all ZZTEST; lists in round2-admin.md and round2-guest.md). Leave the event inactive or delete it.
