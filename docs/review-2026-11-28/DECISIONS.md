# Review decisions (Binu, 2026-11-29)

Every recommendation from rounds 1 and 2 ([README.md](README.md)), folded into 22 decisions. Ordered by risk. "Sources" point to the finding ids in the reports.

Answer key: **Do** = build as written · **Change** = build with Binu's changes (in Notes) · **Later** = keep, not now · **Skip** = drop.

| # | Recommendation | Size | Sources | Decision | Notes |
|---|---|---|---|---|---|
| 1 | Set a long, non-default admin PIN on live; set `TRUST_CLOUDFLARE=true`; restart and confirm `is_default: false`. | Server setting, 10 min | Top 1, 10; C-01, C-04 | **Change** | Set `TRUST_CLOUDFLARE=true`. Keep PIN `2026`: small local event, default is fine. |
| 2 | Clean the finished event: turn sign-up and performer edits off; fix or remove "Oru Pushpam-test", "Song 1", "TBD" placeholders. | Admin clicks, 10 min | Top 3, 5; G-02, G-07 | **Do** | |
| 3 | Edit proof on every guest write (edit, add song, rename, upload): name + last 4 of phone, or a per-entry edit code shown at sign-up. Default on. | 1 day | Top 2, 20; G-01, C-02, C-03 | **Skip** | |
| 4 | Let a guest withdraw a song or their registration (behind the same proof). | Half day | Top 4; G-03, C-06 | **Skip** | |
| 5 | Rate-limit guest writes; `family-dish-check` only says "a family dish exists", never the name. | Half day | Top 7; G-04 | **Skip** | |
| 6 | Admin hardening: refuse default PIN outside localhost, server-side sessions that expire, "Your name" at login for the log, turn off `/docs` in production. | 1 day | Top 10, 19; C-05 | **Change** | Hide `/docs` (and `/openapi.json`) in production only. No session expiry, no name at sign-in. |
| 7 | Automatic event states (Upcoming → Live → Finished): close sign-up, fee, dish and upload prompts during and after the show; thank-you home page and `/live` "Show finished" after. | 1–2 days | Top 3, 26; Phase B; U-10 | **Do** | |
| 8 | Admin "Publish check" (placeholder songs, test names, missing tracks) and "Mark performed" so the schedule shows what happened. | 1 day | Top 5; Phase B | **Do** | Both: publish check and mark performed. |
| 9 | Console notices it is signed out: asks for PIN and retries instead of queuing cues as "offline". | Half day | Top 13, 21; A-01, A-13, O-01 | **Do** | |
| 10 | Multi-device show sync: stage monitor and consoles follow the server stream (any TV/laptop/phone works, two operators stay in sync, no drop when tab is in background); `/schedule` updates live; console reloads the running order. | 2 days | Top 14, 21, 22, 23, 29; A-05, A-06, O-02, O-04, L-02 | **Skip** | |
| 11 | Cueing a new act clears the previous "On Stage" (no more two acts on stage); "Up next" follows running order. | Half day | Top 16, 21, 27; A-07, L-01, L-04, L-07 | **Do** | |
| 12 | Event-day tools: check-in/arrived, no-show, "move to end", phone-sized run sheet, "needs a track" list to copy. | 2 days | Top 15; A-17, A-18, A-19 | **Change** | Move to end, phone run sheet, needs-track list. No check-in/no-show. |
| 13 | Server-side validation: no blank names, unknown status, duplicate order numbers, `javascript:` links, bad dates; require song title at sign-up. | 1 day | Top 17, 28; A-10, A-11, U-02 | **Change** | Validate everything, but song title stays optional at sign-up. |
| 14 | Two-admin safety and setup defaults: stop silent overwrites; wizard shows what it changes; New event not activated by default; no duplicate event names. | 1 day | Top 18; A-08, A-09, A-12 | **Do** | All four: stop overwrites, wizard shows changes, New event not live by default, no duplicate names. |
| 15 | Activity log covers settings, console and exports, with before/after and who did it. | 1 day | Top 19; A-16, O-13 | **Do** | |
| 16 | Copied events: notes, date, fee link start clean (no leaking old event text or hard-coded 5–9 PM); one date field. | Half day | Top 25; O-05, O-06, U-11 | **Change** | Copy notes visibly into the Notes box; no hidden fallback or hard-coded time; one date field. |
| 17 | Guest bugs: "No Track Needed" wipes the title (U-01), error on wrong step (U-03), silent audio passes upload check (U-05). | Half day | Top 24, 28 | **Do** | All three. |
| 18 | Guest UX polish: inline messages instead of pop-ups, dish proof accepts the displayed name, same text limits everywhere, long names don't break layout, "no dish / decide later", H1s, bigger tap targets, sticky bar padding, one age-group wording. | 2–3 days | Top 8, 9, 11, 12; Phase C | **Change** | No pop-ups, text limits + layout, accessibility + wording. No "no dish / decide later". |
| 19 | Speed: replace 10.4 MB hero GIF with a small video/poster, cache gallery files. | Half day | Top 6; M-05, M-06 | **Do** | |
| 20 | TV view: long titles wrap, bigger QR in show mode. | 2 hours | Top 30; L-05, L-06 | **Change** | Wrap long titles. Remove the QR code from the TV screen (don't enlarge it). |
| 21 | Real-device test pass: iPhone Safari, Firefox, VoiceOver, real offline/reconnect, two operators on two devices, stage monitor on a separate TV. Needs people and devices, not agents alone. | Half day with helpers | Phase E; "Still not tested" | **Skip** | |
| 22 | Remove the inactive test event `zztest-e2e-2026-12` (14 test acts, 1 dish) — the app has no delete, so its folder must be removed on the server. | 10 min on server | Test data | **Change** | Add a "Delete event" admin feature (confirm + snapshot first), then use it to remove `zztest-e2e-2026-12`. |

## Build list (from the decisions)
- **Small, now:** 1 (TRUST_CLOUDFLARE), 2 (close finished event), 6 (hide /docs), 20 (TV view), 17 (guest bugs), 11 (On Stage / Up next).
- **Show-day:** 9 (console sign-in), 12 (move to end, run sheet, needs-track list), 8 (publish check, mark performed).
- **Lifecycle and admin:** 7 (event states), 13 (validation, title optional), 14 (setup safety), 15 (activity log), 16 (copied events), 22 (delete event).
- **Polish:** 18 (no pop-ups, limits/layout, a11y/wording), 19 (speed).
- **Skipped by Binu:** 3 edit proof, 4 withdraw, 5 rate limit/dish-check, 10 multi-device sync, 21 real-device pass. PIN stays `2026`.

## Already done (2026-11-29)
- Built and merged on main (not deployed): 1 `TRUST_CLOUDFLARE=true` in docker-compose.yml · 6 `/docs` off unless `ENABLE_API_DOCS=true` · 11 one act On Stage (cue and status route), Up next = acts after the one on stage, then earlier unperformed (matches /schedule) · 17 U-01 title kept, U-03 error on act step, U-05 silent uploads rejected (< -60 dB) · 20 long titles wrap, sign-up QR removed from /live (phone and TV; post-event QR kept).
- Built and merged on main (not deployed), 2026-11-29 batch 2: 7 event phases (Upcoming/Live/Finished from start time + time range; server-enforced; home thank-you, /live "Show finished", /my-entry closed banner) · 8 publish check + Mark performed/Undo in admin · 9 console asks for PIN on 401/403 and retries (never "offline") · 12 "To end", `/run-sheet`, copy needs-track list · 13 server validation (title optional) · 14 stale-save 409s, wizard change list, New event unticked, no duplicate names · 15 activity log with before/after and local times · 16 copied events carry notes visibly, no fallback to other events, one date field, no 5–9 PM default · 18 inline messages instead of pop-ups, text limits, H1s, sticky bar, age wording · 19 hero GIF → MP4 + poster, gallery cached a day · 22 Delete event (typed name, backup to `events/.deleted/`).
- Checks: 737 Python tests pass; JS tests pass except 3 that failed before today; local smoke test of all pages and 6 flows passed. Not done: real-device/browser checks of every new UI, removing `zztest-e2e-2026-12` on live (needs deploy first).
- Item 2 on live: sign-ups, performer edits, track uploads and potluck switched off. 13 of 14 real acts still have placeholder/empty titles (left for Binu).
- Real event `paattukoottam-2026` re-activated on live; test event inactive.
- 8 ZZTEST acts (PK-015 … PK-022) deleted from the real event; snapshot `event_20261129-042816.db` kept as fallback.
- Review commits pushed to origin.
