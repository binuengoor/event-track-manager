# Handoff: E2E review round 2 (upcoming, live show, console) and clean-up

Paste the prompt below into a new Claude Code session opened in `~/Documents/Git/event-track-manager`.

---

```text
Continue the end-to-end UX review of Binu's live event app https://eventmanager.extonmalayali.org (repo: this folder).

Read first, in order:
1. docs/review-2026-11-28/README.md  (round 1 summary and improvement plan)
2. docs/review-2026-11-28/admin-console.md, guest-flows.md, mobile-a11y-design.md, code-review.md
3. README.md, docs/SPEC.md (event states, console, live), docs/RUNBOOK.md

Round 1 tested only the PAST-event state (event was Nov 21 2026). Your job is round 2: test every function as UPCOMING, DOORS OPEN / LIVE SHOW, and CONSOLE, from a UX standpoint, leave nothing out, then fold the results into the plan.

How to run it (Binu asked for separate Sonnet sessions + BrowserOS neo):
- Start 3 sessions with model claude-sonnet-5-5, use_worktree false, each using BrowserOS neo (mcp__browseros-neo__*, prefer `run`):
  a) guest upcoming flows (desktop + phone): countdown, schedule, sign-up all paths, My Entry edits, upload, potluck, family dish, closed/open states.
  b) live show at phone and TV size: /live and /schedule while acts are cued/playing/done, announcements, gallery, stage monitor.
  c) organiser: every /admin tab and the /console (cue, play, pause, fade, reorder, status, notes, offline vault, ZIP), with /live following.
- Do the setup step yourself (or in session c) BEFORE starting a) and b), then message them to begin.

Setup on LIVE (keeps real data safe; do not edit the real event's date):
1. Open /admin in BrowserOS neo. Never type the admin PIN yourself: if it asks, use request_human_help so Binu types it.
2. Note the active event id (expected `paattukoottam-2026`) and every setting you will change.
3. Admin → New event "ZZTEST E2E 2026-12" copied from paattukoottam-2026, date/time in the future (e.g. 2026-12-06 17:00 America/New_York), sign-up and edits ON. Activate it.
4. Seed acts only with names starting "ZZTEST", phones 610-555-01xx, short silent test tracks you generate (no copyrighted audio).
5. For the show-running state, move the start time to now (or use the console) so /live shows Now on Stage / Up next.

Safety:
- Real participants' data lives in paattukoottam-2026: never edit, delete or download it. Do not download exports (real phone numbers).
- Cloudflare challenge needing interaction → request_human_help; never bypass.
- Do not send messages or emails. Do not change the admin PIN.

Clean-up at the end (required):
- Re-activate paattukoottam-2026 and confirm /, /schedule, /live look as before.
- Leave the ZZTEST event inactive (delete it only if the app offers a safe delete and Binu agrees).
- Round 1 left 8 test entries in paattukoottam-2026: PK-015 … PK-022 and participants "ZZTEST Claude *" (Solo, Duet, Partner, Sibling, Potluck, Long Renamed, Group, XXXX…, <b>Bold</b>). Ask Binu before deleting them via admin (deleting is his call); they are listed in guest-flows.md.

Deliverables:
- Each session writes docs/review-2026-11-28/round2-<guest|live|admin>.md with IDs (U-, L-, O-), severity, steps, expected vs actual, evidence (screenshots in img/, never phone numbers), fix idea, what works, what was not tested.
- Then update docs/review-2026-11-28/README.md: merge round 2 + admin-console.md findings into "Top problems" and Phase D of the plan, and list what is still untested.
- Commit the review docs on main by explicit paths. Do not push without Binu's yes.

Known context: admin PIN on live is the public default (Blocker C-01); guests can edit/replace anyone's entry (G-01); 651 tests pass locally (`.venv/bin/python -m pytest -q`). Local copies for destructive tests: `uvicorn app.main:app --port 81xx` in the background with fresh EVENT_DIR, CACHE_DIR, TRACKS_DIR, GALLERY_DIR in a temp folder (see docs/REMAINING-WORK.md "Browser test isolation finding").
```
