# E2E review, round 1 (2026-11-28): summary and improvement plan

Live site: https://eventmanager.extonmalayali.org (event "Paattukoottam Sing & Serenade", Nov 21 2026, already over).
Round 1 tested the **past-event state** only. Round 2 (upcoming / show running / console on a future-dated test event) is not done yet: see [HANDOFF.md](HANDOFF.md).

## Reports in this folder

| File | Who | Scope | Findings |
|---|---|---|---|
| [guest-flows.md](guest-flows.md) | Sonnet session | Desktop guest flows on live + LOCAL copy | G-01 … G-17 |
| [mobile-a11y-design.md](mobile-a11y-design.md) | Sonnet session | Phone/tablet/TV, WCAG, design, copy, speed | M-01 … M-18 |
| [admin-console.md](admin-console.md) | Sonnet session | Admin + console: live read-only, LOCAL full | A-xx (session was still finishing when this summary was written: read it directly) |
| [code-review.md](code-review.md) | Opus (main) | Auth, guest write routes, deployment | C-01 … C-08 |

## Top problems (confirmed by at least two sources)

| # | Sev | Problem | Sources |
|---|---|---|---|
| 1 | Blocker | Live admin PIN is the public default `2026` (`/api/auth/pin-status` → `is_default: true`). Anyone can open admin and see phone numbers. | C-01, G-15 |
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

### Phase D: organiser UX
- Take from `admin-console.md` once complete, plus round 2 results (console and live during a show). Expected themes: event-day mobile running order, "who has no track", check-in, per-organiser accountability.

### Phase E: verification
- Run round 2 (see HANDOFF.md). Then real-device checks still open since `docs/REMAINING-WORK.md` section D: VoiceOver, iOS Safari, Firefox, real offline/reconnect in the console.

## Not covered in round 1
Upcoming and in-show states, console during a real run, `/live` following the console, real YouTube download, video upload, edit-verification ON, screen readers, iOS Safari, throttled networks.
